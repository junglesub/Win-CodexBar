#!/usr/bin/env bash
# Build the fork tree: apply patches/*.patch onto an upstream checkout, then
# remove fork/delete-paths.txt and copy overlay/ in, as one last commit.
#
# Usage: apply-fork.sh <upstream-worktree> [--continue]
# The worktree must be clean and checked out at the upstream commit to build.
# On a patch conflict the script stops with `git am` still in progress. Resolve
# the conflict there, `git add` the files, then rerun with --continue. Export
# fixed patches back with format-patch (see README).
set -euo pipefail

fork_dir=$(cd "$(dirname "$0")/.." && pwd)
target=$1
mode=${2:-}

# A fixed committer keeps the build commit SHA the same for the same inputs.
export GIT_COMMITTER_NAME="Win-CodexBar fork build"
export GIT_COMMITTER_EMAIL="fork-build@users.noreply.github.com"

cd "$target"
base_file="$(git rev-parse --git-path fork-base)"
if [ "$mode" = --continue ]; then
  git am --keep-cr --continue
  base=$(cat "$base_file")
else
  base=$(git rev-parse HEAD)
  echo "$base" > "$base_file"
fi
done_count=$(git rev-list --count "$base..HEAD")

index=0
for patch in "$fork_dir"/patches/*.patch; do
  name=$(basename "$patch")
  index=$((index + 1))
  if [ "$index" -le "$done_count" ]; then
    continue
  fi
  export GIT_COMMITTER_DATE
  GIT_COMMITTER_DATE=$(sed -n 's/^Date: //p' "$patch" | head -1)
  if ! git am --quiet --3way --keep-cr "$patch"; then
    echo "::error::$name does not apply to $(git rev-parse --short HEAD^{commit} 2>/dev/null || echo upstream)" >&2
    git diff --name-only --diff-filter=U | sed 's/^/  conflict: /' >&2
    exit 1
  fi
  echo "applied $name"
done

grep -v -e '^#' -e '^$' "$fork_dir/fork/delete-paths.txt" | while IFS= read -r spec; do
  git rm -r -q --ignore-unmatch -- "$spec"
done
cp -R "$fork_dir/overlay/." .
git add -A
# Some overlay paths sit under upstream .gitignore rules (docs/*).
(cd "$fork_dir/overlay" && find . -type f -print0) | xargs -0 git add -f --
export GIT_COMMITTER_DATE="$(git log -1 --format=%cI)"
git -c user.name="$GIT_COMMITTER_NAME" -c user.email="$GIT_COMMITTER_EMAIL" \
  commit --quiet --allow-empty --date="$GIT_COMMITTER_DATE" \
  -m "Apply fork deletions and fork-only files"
echo "fork tree: $(git rev-parse HEAD)"
