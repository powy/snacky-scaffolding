# ci: queue a pull request only once CodeQL's check has passed

- **Task ID:** 2026-12-10-1428Z_none_codeql-alert-and-queue-wait
- **Spec / slice:** none
- **Ticket:** none
- **PR:** base: main
- **Feature flag:** none

## Context
The first analyses of `main` left one open alert, a false alarm, and the trial of the code scanning ruleset showed that the queue tests a pull request the ruleset then refuses.

## Decisions made during the work
1. **Rename instead of dismissing the alert.** A dismissal lives on GitHub and would be done again in every repository made from this one. Excluding the rule would hide real findings.
2. **The queue waits for `CodeQL`, only to enter.** Its drafts are not asked for it.

## Findings
- The code scanning rule stops the merge queue: on a throwaway pull request (#23) with two high alerts, every other check passed, the queue's draft (#24) passed, and GitHub then refused the merge ("CodeQL has detected 2 security relevant alerts"). Mergify removed the pull request from the queue.
- "No alert" on a pull request covers only what it changes: the false alarm was in code already there, and showed up in the analysis of `main`.

## Open points
- Whether the rename closes the alert shows only once `main` is analyzed again. CodeQL also reads names such as "key" or "token" as sensitive.
- The failure threshold of GitHub's `CodeQL` check is a repository setting, and can let through an alert the ruleset blocks.
- Not seen yet: whether a pull request's results still count after `main` has moved, and a pull request from a fork.

## Verification
`mise run lint`, `typecheck` and `test:unit` pass (381 tests). Review: no blocking finding; the documents no longer say that every alert keeps a pull request out of the queue.
