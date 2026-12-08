#!/usr/bin/env bash
# Rebuild the pilot patch stack: split personal vs main, then commit each theme
# on top of the base in a scratch worktree.
# Usage: build_stack.sh <repo> <worktree> [base-ref] [target-ref] [branch]
set -euo pipefail
repo=$1
wt=$2
tools=$(cd "$(dirname "$0")" && pwd)
split=$(dirname "$wt")/split
base=${3:-origin/main}
personal=${4:-origin/personal}
branch=${5:-pilot/patch-stack}

rm -rf "$split"
python3 -I "$tools/split_delta.py" "$repo" "$base" "$personal" "$split"
# Whole new or deleted files that belong to a feature patch.
git -C "$repo" diff --binary "$base" "$personal" -- \
  apps/desktop-tauri/src/lib/paceAux.ts apps/desktop-tauri/src/lib/paceAux.test.ts \
  >> "$split/0104-usage-pace-lanes.diff"
git -C "$repo" diff --binary "$base" "$personal" -- \
  apps/desktop-tauri/src/floatbar/FloatBar.display.test.tsx \
  >> "$split/0105-float-bar.diff"

git -C "$wt" checkout -q -B "$branch" "$base"
for diff in "$split"/[0-9]*.diff; do
  theme=$(basename "$diff" .diff)
  git -C "$wt" apply --index --whitespace=nowarn "$diff"
  git -C "$wt" -c user.name=junglesub -c user.email=junglesub@users.noreply.github.com \
    commit -q -F "$tools/messages/$theme.txt"
  echo "applied $theme"
done
