#!/bin/sh
# Install the repository's git hooks.
set -e
root="$(git rev-parse --show-toplevel)"
install -m 755 "$root/tools/pre-commit" "$root/.git/hooks/pre-commit"
echo "installed .git/hooks/pre-commit"
