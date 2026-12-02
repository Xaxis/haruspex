#!/bin/sh
# Install the repository's git hooks, in a clone or a worktree (their hooks folder is shared): the
# public-record check before every commit and merge commit, and main's check before every push
# (tools/check.py, tools/pre-push). Install them in every clone before its first commit or push: git
# copies no hooks into a clone. It also sets pull.rebase false, so that a push refused because main
# moved is reconciled by a merge: a rebase strands the run records of unpushed step commits (the
# eleventh review's S-1).
set -e
root="$(git rev-parse --show-toplevel)"
hooks="$(git rev-parse --git-path hooks)"
mkdir -p "$hooks"
install -m 755 "$root/tools/pre-commit" "$hooks/pre-commit"
install -m 755 "$root/tools/pre-commit" "$hooks/pre-merge-commit"
install -m 755 "$root/tools/pre-push" "$hooks/pre-push"
git config pull.rebase false
echo "installed pre-commit, pre-merge-commit and pre-push in $hooks"
