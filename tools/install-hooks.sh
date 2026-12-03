#!/bin/sh
# Install the repository's git hooks, in a clone or a worktree (their hooks folder is shared): the
# public-record check before every commit and merge commit, and main's check before every push
# (tools/check.py, tools/pre-push). Install them in every clone before its first commit or push: git
# copies no hooks into a clone. It also sets pull.rebase false, so that a push refused because main
# moved is reconciled by a merge: a rebase strands the run records of unpushed step commits (the
# eleventh review's S-1). Once PR-008 is registered (this checkout's harness/freeze.py, main's or
# origin's sets V1), it installs only V1's hooks: it refuses a hook file that differs from V1's, since
# V1's check is the guard's floor and every worktree of a clone shares one hooks folder. A hook change
# is tried in a scratch clone of its own, installed there by hand (the fourteenth review's S-2).
set -e
root="$(git rev-parse --show-toplevel)"
hooks="$(git rev-parse --git-path hooks)"
export GIT_NO_REPLACE_OBJECTS=1
v1=""
for rev in HEAD refs/heads/main refs/remotes/origin/main; do
  v1="$(git show "$rev:harness/freeze.py" 2>/dev/null | sed -n 's/^V1 = "\([0-9a-f]\{40\}\)"$/\1/p' | head -n 1)"
  if [ -n "$v1" ]; then break; fi
done
if [ -n "$v1" ]; then
  for f in pre-commit pre-push; do
    if ! git show "$v1:tools/$f" | cmp -s - "$root/tools/$f"; then
      echo "PR-008 is registered: tools/$f here is not V1's, and every worktree of this clone shares its hooks. Install the hooks from main; try a hook change in a scratch clone of its own" >&2
      exit 1
    fi
  done
fi
mkdir -p "$hooks"
install -m 755 "$root/tools/pre-commit" "$hooks/pre-commit"
install -m 755 "$root/tools/pre-commit" "$hooks/pre-merge-commit"
install -m 755 "$root/tools/pre-push" "$hooks/pre-push"
git config pull.rebase false
echo "installed pre-commit, pre-merge-commit and pre-push in $hooks"
