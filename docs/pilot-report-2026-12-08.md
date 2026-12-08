# Patch-stack pilot report (2026-12-08)

> Written for the pilot. Patch numbers here are the pilot's (`0001`–`0005`); the
> current stack renumbers them (`01NN`) and adds the upstream PR patches (`00NN`).
> See the README for the current list.

Question: should the fork stop merging upstream into `personal` and instead
keep its changes as patches applied onto upstream, as `orca-tuned` does?

Inputs: `origin/main` = `c286fa2` (personal's merge base), `origin/personal`
= `4975676`, upstream `nesszer/Win-CodexBar` `main` = `be81fa1`, 56 commits
(PRs up to #1195) ahead of the fork's `main`. No existing branch was changed.

## 1. The patches reproduce personal

The personal delta against `main` (182 non-merge commits, 172 files,
+10.6k / −7.0k lines) was cut into 7 patches, a delete list and an overlay.
Applied onto `main`, they rebuild `personal` byte for byte, with one
exception: `README.pt-BR.md` (see 4.2).

| Patch | Files | Size |
| --- | --- | --- |
| 0001-test-and-toolchain-fixes | 7 | 14 KB |
| 0002-claude-cli-source | 6 | 13 KB |
| 0003-antigravity-local-only | 8 | 27 KB |
| 0004-usage-pace-lanes | 49 | 59 KB |
| 0005-float-bar | 45 | 366 KB |
| 9001-fork-identity-updater | 27 | 101 KB |
| 9002-fork-docs | 19 | 263 KB |

## 2. Applying to the next upstream (56 commits)

| | Merge (`personal` ← upstream) | Patch stack |
| --- | --- | --- |
| Files in conflict | 6 | 6 (in 5 patches) |
| Conflict blocks | 5 + 1 modify/delete | 5 + 1 modify/delete |
| Where | one merge commit, all at once | named per patch: 0002 Claude tests, 0004 pace tests, 0005 locale tests + `bridge.test.ts`, 9001 URL tests, 9002 `PROVIDERS.md` |

Every conflict this round came from upstream deleting tests ("Delete
low-value tests", "Delete low-value provider tests") or rewriting a doc. The
count is the same either way; what changes is that each conflict is a small
decision inside one theme.

Resolution rules that worked:

- The patch deletes or rewrites upstream code on purpose: keep the patch.
  Example: 0002 removes upstream's Claude CLI → OAuth fallback (`5a77d86`).
  Keeping both sides compiled into a test that called removed functions; the
  Rust build caught it.
- Upstream deletes code the patch only touched: follow upstream.
- Docs: take upstream's text, keep only the fork lines.

## 3. Result on the new upstream

The fork tree built from upstream `be81fa1` plus the refreshed patches:

- `cargo test -p codexbar`: 5834 passed, 3 failed. The same 3 fail on plain
  upstream and on current `personal` in this Linux container (Windows-only
  expectations), so the patches add no failure.
- `pnpm exec tsc --noEmit`: passes. `vitest run`: 178 files, 1845 tests pass.
- Not run: `codexbar-desktop-tauri` tests, Clippy and binding regeneration
  (need Windows / WebKit), the installer build, the PowerShell tests.

The refreshed patches are in this branch's second commit; their diff shows
the actual maintenance cost of one upstream round.

## 4. Findings the pilot surfaced

1. **Docs drift.** Much of `9002-fork-docs` is not fork content but older
   upstream text that past merges kept. Closest older upstream version of
   each personal doc: `ARCHITECTURE.md` = upstream 2026-07-26 + 1 line,
   `BUILDING.md` = 2026-08-28 + 10 lines, `AGENTS.md` = 2026-09-17 + 17
   lines, `WINDOWS_PROOF.md` = 2026-10-17 + 49 lines. The fork's real doc
   edits are those few lines; everything upstream changed since is missing.
2. **`README.pt-BR.md` exists on `personal`** although the recorded policy
   is to delete every localized README. The delete list uses a glob, so the
   pilot removes it; personal still has it.
3. **`scripts/gh-safe.sh`** on `personal` is upstream's 2026-09-05 version
   plus 8 lines, changed only by merges; 53 lines of later upstream changes
   are absent. Check whether that was meant.
4. **Generated files** (bindings, wire fixtures, registry snapshot) are a
   recurring conflict source and belong in a regenerate step, not in patches.

## 5. Recommendation

Adopt it in stages:

1. Fix the drift first, while still on the merge flow: rebase
   `9002-fork-docs` onto current upstream docs (keep only fork lines),
   decide on `README.pt-BR.md` and `gh-safe.sh`.
2. Run the next one or two upstream syncs both ways (this branch +
   `drafts/fork-build.yml` on a test branch) and compare.
3. Switch: make this branch the fork's default, have `fork-build` push
   `build/personal`, point `personal-release.yml` at it, retire
   `upstream-sync.yml`. Keep `personal` read-only as history.
4. Send upstream what fits (0001, 0004, the opt-in Float Bar options) and
   delete those patches as they land; that is where conflicts actually drop.

Costs to accept: patch files are reviewed as diffs of diffs; the large
`0005-float-bar` should be split (three-slot model vs opt-in options) before
upstreaming; the Windows-only checks need the Windows job in the draft
workflow.
