#!/bin/sh
# Install the repository's git hooks, in a clone or a worktree (their hooks folder is shared): the
# public-record check before every commit and merge commit, and the frozen files' check before every
# push (tools/check.py). Install them in every clone a Level 3 step runs in, before the registration.
set -e
root="$(git rev-parse --show-toplevel)"
hooks="$(git rev-parse --git-path hooks)"
mkdir -p "$hooks"
install -m 755 "$root/tools/pre-commit" "$hooks/pre-commit"
install -m 755 "$root/tools/pre-commit" "$hooks/pre-merge-commit"
install -m 755 "$root/tools/pre-push" "$hooks/pre-push"
echo "installed pre-commit, pre-merge-commit and pre-push in $hooks"
