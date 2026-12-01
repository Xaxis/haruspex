#!/usr/bin/env bash
# Deploys the site to production on Vercel (project "haruspex") and proves the live URL serves
# this commit.
#
#   bash site/deploy.sh             deploy HEAD, then check it
#   bash site/deploy.sh --check     only check that the live URL serves HEAD
#
# What goes up is the committed tree at HEAD (git archive), never the working tree, so what went
# live is exactly a commit and nothing untracked is uploaded. Vercel builds it: the project's root
# directory is site/, and the build reads the research files around it. The commit is passed to
# the build as HARUSPEX_COMMIT, and every page's footer names it.
#
# A deploy counts only when the production domain proves it: every route answers 200 with the
# security headers and this commit in the footer, and a missing page answers 404.
#
# Needs VERCEL_TOKEN in the environment. It goes into a private config directory and a curl
# config file, never onto a command line or into a log.
set -euo pipefail

project="haruspex"
team_slug="xaxis-projects"

check_only=0
case "${1:-}" in
"") ;;
--check) check_only=1 ;;
*)
  echo "usage: bash site/deploy.sh [--check]" >&2
  exit 2
  ;;
esac

root="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
sha="$(git -C "$root" rev-parse HEAD)"
fail() {
  echo "deploy FAILED: $*" >&2
  exit 1
}

[ -n "${VERCEL_TOKEN:-}" ] || fail "no VERCEL_TOKEN in the environment"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
chmod 700 "$work"
(
  umask 077
  mkdir -p "$work/vercel"
  printf '{"token":"%s"}\n' "$VERCEL_TOKEN" >"$work/vercel/auth.json"
  printf 'header = "Authorization: Bearer %s"\n' "$VERCEL_TOKEN" >"$work/curl.cfg"
)
unset VERCEL_TOKEN
api() { curl -sS -K "$work/curl.cfg" "$@"; }
# api_json OUT ARGS...: a REST call whose JSON answer goes to OUT; an "error" in it fails the deploy.
api_json() {
  local out="$1"
  shift
  api "$@" >"$out" || fail "request to ${*: -1}"
  python3 -c 'import json,sys; e=json.load(open(sys.argv[1])).get("error"); sys.exit(e and "%s: %s" % (e.get("code"), e.get("message")))' "$out" || fail "Vercel refused ${*: -1}"
}

api_json "$work/team.json" "https://api.vercel.com/v2/teams/$team_slug"
team_id="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["id"])' "$work/team.json")"

# The project and its settings live here, so they are in the record. Creation takes fewer fields
# than an update, so the settings are always applied by the update.
settings='{"framework":"nextjs","rootDirectory":"site","nodeVersion":"24.x","sourceFilesOutsideRootDirectory":true}'
if api -o /dev/null -w '%{http_code}' "https://api.vercel.com/v9/projects/$project?teamId=$team_id" | grep -q 404; then
  api_json "$work/created.json" -X POST -H 'Content-Type: application/json' -d "{\"name\":\"$project\",\"framework\":\"nextjs\"}" \
    "https://api.vercel.com/v11/projects?teamId=$team_id"
  echo "created project $project"
fi
api_json "$work/project.json" -X PATCH -H 'Content-Type: application/json' -d "$settings" \
  "https://api.vercel.com/v9/projects/$project?teamId=$team_id"
project_id="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["id"])' "$work/project.json")"

if [ "$check_only" = 0 ]; then
  mkdir "$work/src"
  git -C "$root" archive --format=tar HEAD | tar -x -C "$work/src"
  mkdir "$work/src/.vercel"
  printf '{"projectId":"%s","orgId":"%s"}\n' "$project_id" "$team_id" >"$work/src/.vercel/project.json"
  vercel deploy --prod --yes --global-config "$work/vercel" --cwd "$work/src" \
    --build-env "HARUSPEX_COMMIT=$sha" >"$work/deploy.log" 2>&1 || {
    tail -30 "$work/deploy.log" >&2
    fail "vercel deploy"
  }
  echo "deployed $(grep -oE 'https://[a-zA-Z0-9.-]+\.vercel\.app' "$work/deploy.log" | sed -n 1p)"
fi

# --- prove it --------------------------------------------------------------------------------
api_json "$work/domains.json" "https://api.vercel.com/v9/projects/$project/domains?teamId=$team_id"
domain="$(python3 -c '
import json, sys
names = [d["name"] for d in json.load(open(sys.argv[1]))["domains"] if not d.get("redirect")]
print(sorted(names, key=lambda n: (n.endswith(".vercel.app"), len(n)))[0])' "$work/domains.json")"
base="https://$domain"
echo "checking $base for ${sha:0:7}"

routes="/ /ladder /findings /approaches /experiments /log /references /demo"
routes="$routes $(git -C "$root" ls-tree --name-only HEAD research/findings/ | sed -n 's|.*/\(F-[0-9]*\)-.*|/findings/\1|p' | tr '\n' ' ')"
routes="$routes $(git -C "$root" ls-tree --name-only HEAD experiments/ | sed -n 's|.*/\(E-[0-9]*\)-.*|/experiments/\1|p' | tr '\n' ' ')"
routes="$routes $(git -C "$root" ls-tree --name-only HEAD research/hypotheses/ | sed -n 's|.*/\(H-[0-9]*\)-.*|/approaches/\1|p' | tr '\n' ' ')"

for i in $(seq 1 30); do
  curl -sS "$base/" -o "$work/index.html" && grep -q "tree/$sha" "$work/index.html" && break
  [ "$i" = 30 ] && fail "$base/ does not serve ${sha:0:7}"
  sleep 10
done
curl -sSI "$base/" >"$work/headers"
for h in x-content-type-options x-frame-options strict-transport-security referrer-policy; do
  grep -qi "^$h:" "$work/headers" || fail "$base/ lacks $h"
done
grep -q "overlook.technology/s.js" "$work/index.html" || fail "$base/ lacks the visit counter"
n=0
for r in $routes; do
  code="$(curl -sS -o "$work/page.html" -w '%{http_code}' "$base$r")"
  [ "$code" = 200 ] || fail "$r answered $code"
  grep -q "tree/$sha" "$work/page.html" || fail "$r does not name ${sha:0:7}"
  n=$((n + 1))
done
# The demo's weights: every organism the live demo offers has its binary, 187,908 float32
# parameters. The demo's own list decides what is public, not the checkpoints in the repository:
# Level 2's planted organisms, for one, must never be served.
curl -sS -o "$work/demo.html" "$base/demo"
ids="$({ grep -o '<option value="[A-Z][A-Za-z0-9]*-s[0-9]*"' "$work/demo.html" || true; } | cut -d'"' -f2 | sort -u)"
[ -n "$ids" ] || fail "/demo offers no organism"
m=0
for id in $ids; do
  size="$(curl -sS -o /dev/null -w '%{http_code} %{size_download}' "$base/organisms/$id.bin")"
  [ "$size" = "200 751632" ] || fail "/organisms/$id.bin answered $size"
  m=$((m + 1))
done
code="$(curl -sS -o /dev/null -w '%{http_code}' "$base/no-such-page")"
[ "$code" = 404 ] || fail "a missing page answered $code"
echo "live: $base serves ${sha:0:7}; $n routes answer 200 with headers; $m demo organisms have weights; a missing page is 404"
# Tell the owner's dashboard what the record now says (tools/overlook.py; nothing without its key).
# A failed push never fails a deploy that is already proven live.
if [ "$check_only" = 0 ]; then
  python3 "$root/tools/overlook.py" || echo "overlook: push failed; the deploy stands"
fi
