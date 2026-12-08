# Win-CodexBar fork: patch stack

This branch holds no upstream code. It holds what this fork changes, as
patches and files applied onto a `nesszer/Win-CodexBar` commit to produce the
fork's build tree. Syncing with upstream means re-applying the patches on the
new upstream commit, not merging upstream into a long-lived branch.

Current upstream base: see `fork/upstream-base`.

| Path | Role |
| --- | --- |
| `patches/00NN-*.patch` | Changes sent (or ready to send) upstream as single-purpose PRs. Each has its own branch. Delete the patch once upstream merges it. |
| `patches/01NN-*.patch` | Fork features, one theme per patch, in dependency order. Parts may go upstream later. |
| `patches/9NNN-*.patch` | Fork-only changes that never go upstream: identity, updater channel, release scripts, docs. |
| `fork/upstream-base` | The upstream commit the patches were last applied and tested on. |
| `fork/delete-paths.txt` | Upstream paths the fork removes (git pathspecs; globs also catch new files of the same kind). |
| `overlay/` | Fork-only files copied in: personal workflows, installer, `docs/personal/`, design specs. |
| `scripts/apply-fork.sh` | Applies the patches with `git am -3 --keep-cr`, then the deletions and overlay. |
| `tools/` | How the 01NN/9NNN patches were cut from `personal` (`split_delta.py`, `build_stack.sh`, commit messages). |
| `drafts/fork-build.yml` | Draft CI workflow; inactive while it sits outside `.github/workflows/`. |
| `docs/pilot-report-2026-12-08.md` | Why this layout was chosen and what the first sync found. |

## Patches

| Patch | Contents | Upstream |
| --- | --- | --- |
| `0001-pi-session-test-short-names` | Pi session cost test compares the canonical home path (macOS/Windows short names) | branch `fix/pi-session-test-short-names` |
| `0002-claude-login-test-pid-read` | Claude login test waits until the pid file is fully written | branch `fix/claude-login-test-pid-read` |
| `0003-claude-cli-source-uses-cli-login` | Explicit CLI source for Claude uses the CLI login, not a saved cookie/token account | branch `fix/claude-cli-source-uses-cli-account` |
| `0004-monthly-lane-pace` | Pace for the monthly (tertiary) lane in `usage` text/JSON and the dashboard | branch `feat/monthly-lane-pace` |
| `0101-test-and-toolchain-fixes` | Clippy and test-fixture fixes for the fork's toolchain | not sent (needs the pinned toolchain to verify) |
| `0102-claude-cli-without-oauth-fallback` | Claude CLI source never falls back to OAuth; workspace-trust prompt reported | no (policy) |
| `0103-antigravity-local-only` | Remote OAuth compiled out, `agy` CLI usage, keep last good snapshot | no (policy) |
| `0104-usage-pace-lanes` | Elapsed/reset times, per-lane pace in provider detail, hidden Codex Spark rows | parts, later |
| `0105-float-bar` | Three-slot used-quota strip and Float Bar options | options maybe (opt-in redesign) |
| `9001-fork-identity-updater` | `personal-latest` SHA updater, URLs, installer metadata, release scripts, CI | no |
| `9002-fork-docs` | Fork sections in AGENTS, ARCHITECTURE, BUILDING, WINDOWS_PROOF, ADRs | no |

The 00NN patches are the format-patch output of their PR branches, so the
patch and the PR stay the same change. When a PR changes in review, export
the branch again over the patch.

## Build the fork tree

```bash
git -C <repo> fetch upstream main
git -C <repo> worktree add --detach /tmp/fork-tree upstream/main
scripts/apply-fork.sh /tmp/fork-tree
```

The result is one commit per patch plus a last commit with the deletions and
overlay files.

## Sync with a new upstream

1. Build the tree on the new `upstream/main` as above.
2. On a conflict the script stops with `git am` in progress. Resolve it in
   that worktree, `git add` the files, and run
   `scripts/apply-fork.sh /tmp/fork-tree --continue`.
3. Export every patch that changed back over its file:
   ```bash
   git -C /tmp/fork-tree format-patch -1 --zero-commit --no-signature --stdout <commit> > patches/<name>.patch
   ```
4. If upstream merged a 00NN PR, delete that patch (`git am` reports it as
   empty or already applied).
5. Test the tree, write the new commit into `fork/upstream-base`, and commit
   the patch changes here.

Resolution rules:

- A patch that deletes or rewrites upstream code means the fork chose that.
  When upstream changed the same code, keep the patch's intent on the new
  upstream code; do not keep both sides.
- When upstream deleted code the patch only touched (tests it called
  low-value, renamed URLs), follow upstream.
- Docs: take upstream's text and re-add only the fork's lines. Fork-only
  notes go in a "This fork" section so they do not interleave with upstream
  paragraphs.

## Tests

On Linux (with the WebKitGTK dev packages for the Tauri crate):

```bash
cd rust && cargo test -p codexbar
cargo test -p codexbar-desktop-tauri
cd apps/desktop-tauri && pnpm install --frozen-lockfile && pnpm exec tsc --noEmit && pnpm exec vitest run
```

Four tests fail on Linux on plain upstream too and are not fork problems:
`quota_requests_carry_bearer_and_hub_user_agent`,
`failed_switch_does_not_leave_the_target_isolated`,
`chosen_directories_must_be_absolute_single_line_paths` (codexbar) and
`matches_exe_file_name_across_install_dirs` (desktop-tauri).

Windows-only checks (the 0002 test, CUA proof for UI patches, the installer)
need a Windows run.
