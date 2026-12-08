Automated upstream synchronization.

Fork main before sync:
`{{OLD_SHA}}`

Upstream main:
`{{NEW_SHA}}`

This PR merges `main` into `personal` with normal Git ancestry.
Do not squash or rebase this PR. GitHub merge conflicts and final merge
approval are intentionally manual.

### Paths changed by both branches

Review each path for product-level duplication even if Git reports no textual
conflict. Preserve the personal behavior documented in
`docs/personal/commits-after-main.md` unless a developer explicitly chooses the
main behavior.

```
{{OVERLAP_FILES}}
```

### Local conflict resolution

Conflicts are expected. Resolve them on `sync/upstream`, never on `personal`
(`origin` is `junglesub/Win-CodexBar`; a local clone may call it `junglesub`):

```bash
git fetch origin
git checkout -B sync/upstream origin/sync/upstream
git merge origin/personal

# Resolve conflicts, run the Done criteria checks, commit, and push.
git push origin sync/upstream
```

- Never force-push `sync/upstream`. If a push is rejected because the sync
  workflow added commits meanwhile, run
  `git pull --no-rebase origin sync/upstream` and push again.
- If the sync workflow fails with "New main changes conflict with
  sync/upstream", newer upstream changes conflict with the resolution: run
  `git merge origin/main` on `sync/upstream`, resolve, and push.
- Never merge upstream into `personal` locally and push it. Merge only this PR,
  and only after `pr-check.yml` is green.

### Agent prompt

Copy this block to the agent that resolves the sync:

~~~text
Resolve the open upstream sync PR in junglesub/Win-CodexBar
(head sync/upstream, base personal).
Fork main before sync: {{OLD_SHA}}
Upstream main: {{NEW_SHA}}

Read first, in order, and follow them:
1. AGENTS.md
2. UPSTREAM_SYNC_RESOLUTION_PROMPT.md, including its Done criteria
3. docs/personal/commits-after-main.md: active Personal policy,
   collision map, and post-merge consistency gates
(docs/personal/sync-history.md is background only, not rules.)

The PR body lists the paths both branches changed. Review each one
for product-level collisions even when Git merged it cleanly.

Rules:
- Resolve on sync/upstream by merging personal into it. Never commit
  to or push personal.
- Never force-push sync/upstream. If a push is rejected, pull
  (merge) origin/sync/upstream and retry.
- Ask the developer about any ambiguous policy collision before
  committing. Do not merge the PR.

Done only when every Done criterion holds and pr-check.yml is green
on this PR. Report as described in the prompt's Final Report section.
~~~
