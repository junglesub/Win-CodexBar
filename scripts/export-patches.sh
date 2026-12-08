#!/usr/bin/env bash
# Write the patch commits of a built fork tree back over patches/*.patch.
#
# Usage: export-patches.sh <fork-tree-worktree>
# The worktree is one that scripts/apply-fork.sh built (all patches applied,
# with or without its last "Apply fork deletions" commit). Each commit after
# the upstream base is written over the patch it came from, in order, and
# patches listed as dropped are deleted. Edit, reword or squash commits in the
# worktree first (git commit --amend, git rebase), then run this.
#
# A new patch: commit it in the worktree in the right place, then add a line
# with its name to <git-dir>/fork-applied at the matching position (or create
# patches/<name>.patch empty and rebuild).
set -euo pipefail

fork_dir=$(cd "$(dirname "$0")/.." && pwd)
tree=$1
cd "$tree"
state() { git rev-parse --git-path "fork-$1"; }
base=$(cat "$(state base)")

mapfile -t names < "$(state applied)"
mapfile -t commits < <(git rev-list --reverse "$base..HEAD")
last=${commits[${#commits[@]}-1]}
if [ "$(git log -1 --format=%s "$last")" = "Apply fork deletions and fork-only files" ]; then
  unset 'commits[${#commits[@]}-1]'
fi
if [ "${#commits[@]}" -ne "${#names[@]}" ]; then
  echo "error: $tree has ${#commits[@]} patch commits but fork-applied lists ${#names[@]} patches" >&2
  exit 1
fi

for i in "${!commits[@]}"; do
  out="$fork_dir/patches/${names[$i]}.patch"
  new=$(git -c core.abbrev=12 format-patch -1 --zero-commit --no-signature --stdout "${commits[$i]}")
  if [ ! -f "$out" ] || [ "$new" != "$(cat "$out")" ]; then
    printf '%s\n' "$new" > "$out"
    echo "updated ${names[$i]}"
  fi
done

if [ -s "$(state dropped)" ]; then
  while IFS= read -r name; do
    rm -f "$fork_dir/patches/$name.patch"
    echo "deleted $name (upstream has it)"
  done < "$(state dropped)"
fi
