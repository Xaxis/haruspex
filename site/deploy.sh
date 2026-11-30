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

team_id="$(api "https://api.vercel.com/v2/teams/$team_slug" | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')" || fail "team $team_slug"

# The project and its settings live here, so they are in the record.
settings='{"framework":"nextjs","rootDirectory":"site","nodeVersion":"24.x","sourceFilesOutsideRootDirectory":true}'
if api -o /dev/null -w '%{http_code}' "https://api.vercel.com/v9/projects/$project?teamId=$team_id" | grep -q 404; then
  api -X POST -H 'Content-Type: application/json' "https://api.vercel.com/v11/projects?teamId=$team_id" \
    -d "{\"name\":\"$project\",${settings#\{}" >/dev/null || fail "create project"
  echo "created project $project"
fi
api -X PATCH -H 'Content-Type: application/json' "https://api.vercel.com/v9/projects/$project?teamId=$team_id" -d "$settings" >"$work/project.json" || fail "project settings"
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
domain="$(api "https://api.vercel.com/v9/projects/$project/domains?teamId=$team_id" | python3 -c '
import json, sys
names = [d["name"] for d in json.load(sys.stdin)["domains"] if not d.get("redirect")]
print(sorted(names, key=lambda n: (n.endswith(".vercel.app"), len(n)))[0])')"
base="https://$domain"
echo "checking $base for ${sha:0:7}"

routes="/ /ladder /findings /approaches /experiments /log /references"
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
n=0
for r in $routes; do
  code="$(curl -sS -o "$work/page.html" -w '%{http_code}' "$base$r")"
  [ "$code" = 200 ] || fail "$r answered $code"
  grep -q "tree/$sha" "$work/page.html" || fail "$r does not name ${sha:0:7}"
  n=$((n + 1))
done
code="$(curl -sS -o /dev/null -w '%{http_code}' "$base/no-such-page")"
[ "$code" = 404 ] || fail "a missing page answered $code"
echo "live: $base serves ${sha:0:7}; $n routes answer 200 with headers; a missing page is 404"
