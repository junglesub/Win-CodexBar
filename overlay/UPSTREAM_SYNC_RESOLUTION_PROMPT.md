# Upstream Sync Resolution Prompt

Resolve the open upstream sync PR for `junglesub/Win-CodexBar`.

## Done criteria (read first)

The sync is not done, and must not be reported as done, until all of these hold.
A check that cannot run counts as failed.

1. It lands through the `sync/upstream` PR with `pr-check.yml` green. Never merge
   upstream locally and push to `personal`.
2. `cargo clippy --workspace --all-targets -- -D warnings` and
   `cargo test --workspace` pass (no test target fails to compile).
3. Generated bindings are regenerated from the merged Rust, show no diff
   (`scripts/local-check.ps1`), and `pnpm exec tsc --noEmit` passes.
4. Snapshot and wire-fixture tests pass; snapshots change only for recorded
   Personal rules.
5. Personal UI in any tab upstream restyled matches the new pattern, with a
   screenshot.
6. The sync record in `docs/personal/commits-after-main.md` cites the command or
   test behind each claim.

Details: **Post-merge consistency gates** in `docs/personal/commits-after-main.md`.

## Goal

- Preserve the product values, behavior, and intentional deletions of `personal` by default.
- If conflicts (concept or merge collisions) arise, prioritize ignoring or dropping conflicting upstream changes (`personal` takes precedence).
- Add every non-overlapping change from `main`.
- If both branches changed the same feature or policy differently, do not decide silently. Ask the developer.
- Preserve normal merge ancestry. Do not squash or rebase.

## Preparation

1. Read the root `AGENTS.md` and `docs/personal/commits-after-main.md`, especially the concept snapshot, collision map, and post-merge consistency gates. Older records are in `docs/personal/sync-history.md`; read them only for background.
2. Run `git fetch --prune junglesub`.
3. Record the current SHAs of `junglesub/personal`, `junglesub/main`, and `junglesub/sync/upstream`. Read back the open PR from the exact `junglesub/Win-CodexBar` repository (use `gh` when available or the read-only GitHub REST API otherwise). If it does not target `personal` from `sync/upstream`, stop and report it.
4. Start a normal merge:

   ```powershell
   git checkout -B sync/upstream junglesub/sync/upstream
   git merge junglesub/personal
   ```

5. Review paths changed by both branches, including files Git merged automatically. Also review policy-bearing files changed only by `main` when their content can contradict `personal`, especially `AGENTS.md`, CI/release documentation, and `scripts/gh-safe.sh`.

## Resolution Rules

- In this merge direction, `ours` is upstream `main` and `theirs` is `personal`.
- Preserve behavior changed only by `personal`.
- Accept features and fixes changed only by `main`.
- When changes in the same file are independent, retain both.
- **Conflict priority (충돌 시 무시 우선):** When upstream changes collide or conflict with `personal` features, policies, or intentional behavior, prioritize ignoring, skipping, or dropping the conflicting upstream changes over forcing a merge or overwriting `personal`. The default is to preserve `personal` as-is and ignore the conflicting upstream delta.
- Compare the result with both parents. During the merge, `HEAD` is the `main`
  parent and `MERGE_HEAD` is the `personal` parent; use result-vs-parent diffs
  to distinguish newly accepted upstream work from the large staged
  `personal` delta.
- When both branches implement the same feature differently and cannot be safely ignored, ask the developer and include:
  - the file and relevant symbol;
  - the `personal` behavior;
  - the `main` behavior;
  - the available choices and their effects.
- Never apply `--ours` or `--theirs` across the entire repository.

## Intentional Deletions

Treat deletions on `personal` as deliberate product decisions, not as missing upstream content.

- Inspect paths deleted by `personal` since the merge base before accepting additions from `main`.
- Keep only the canonical English `README.md`.
- Keep localized `README.*.md` files deleted, including languages newly added by `main`.
- Do not restore a deleted documentation, workflow, release, or delivery category without explicit developer approval.
- If `main` adds a new file belonging to a category removed by `personal`, delete it from the merge result or ask the developer when the category is ambiguous.

## Personal Policies That Must Be Preserved

**Single source of truth:** `docs/personal/commits-after-main.md` (the **Concept snapshot** and latest **Sync resolution record** sections) owns every active per-feature, per-provider, CI/scripts, toolchain, updater, and fork-identity policy for `personal`. Do not duplicate per-feature rules here.

When resolving a sync PR:

- Read `docs/personal/commits-after-main.md` first and preserve every active `personal` rule recorded there (including Antigravity remote OAuth disablement, Float Bar rules, fork identity/updater, `gh-safe.sh` binding, and personal CI/scripts).
- When a new personal-branch policy or collision decision is made, record it in `docs/personal/commits-after-main.md` only.
- Ask the developer whenever an upstream change creates an ambiguous policy collision (such as `.github/workflows/pr-check.yml`) or contradicts a recorded rule.

## Decision Gate

If any ambiguous collision remains, resolve only the unambiguous conflicts and stop before committing or pushing. Ask the developer for the missing decisions.

## Verification

After every decision is resolved, verify that no unmerged entries or whitespace conflict markers remain:

```powershell
git diff --check
git diff --name-only --diff-filter=U
git ls-files -u
```

Pass every item in **Done criteria** above.

Run focused tests for the changed areas. Do not build the application unless the user explicitly requests it. Do not add dependencies.

Run `cargo fmt --all --check` and both Rust Clippy manifests with
`-D warnings` when Rust changed. If a gate exposes a failure in a file unchanged
by the merge, first verify that the file is identical on both parents and
reproduce the failure. Do not silently mix unrelated cleanup into the merge;
apply only a minimal behavior-preserving integration fix when it is necessary
for the selected hosted gate, and document it in the final report.

For frontend tests, use the repository-pinned pnpm version. If Node.js 20 is
not already installed, do not install or switch tooling without approval; run
only compatible checks with the available runtime and report the exact version
mismatch.

If the merge changes documented behavior, update the existing related documentation.

## Commit and Push

Create a normal merge commit. Do not squash, rebase, or amend it.

Before committing, verify that the commit will have exactly two intended
parents: `main` as the first parent and `personal` as the second. Before
pushing, read back the `junglesub` remote URL and PR head/base from the exact
repository. Abort on any repository or PR mismatch.

```powershell
git push junglesub sync/upstream
```

Update the sync PR through the branch push, but do not merge the PR. Route any required GitHub mutation through `scripts/gh-safe.sh` with the exact repository and object binding required by `AGENTS.md`.

## Final Report

Report:

- the important decisions that preserved `personal`;
- the intentional deletions retained, including newly added files removed by category policy;
- the important changes accepted from `main`;
- every overlapping decision confirmed by the developer;
- any behavior-preserving integration fix added solely to keep the selected CI gate green;
- tests run and their results;
- the exact local Node.js/pnpm versions used for frontend verification when they differ from the pinned CI toolchain;
- the merge commit SHA;
- the PR mergeability and check status.
