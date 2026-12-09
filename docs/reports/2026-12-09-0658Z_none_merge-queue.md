# ci: add the merge queue and the rulesets of main

- **Task ID:** 2026-12-09-0658Z_none_merge-queue
- **Spec / slice:** none
- **Ticket:** none
- **PR:** base: main
- **Feature flag:** none

## Context
`main` had no protection on GitHub, and pull requests were merged by hand. ADR-0043 chose Mergify's queue and left several points to confirm once the repository existed. This pull request adds the queue's configuration and the rulesets as files; the rules reach GitHub only once the files are on `main` and the rulesets are sent.

## Decisions made during the work
1. **A pull request enters the queue by a label a person adds**, not on its own once reviewed: an author cannot approve their own pull request. Promoted: ADR-0093, which supersedes that part of ADR-0043.
2. **The rulesets are files, sent to GitHub as they are.** Alternative: the settings page, which nobody reviews and which drifts. Promoted: ADR-0093.
3. **Two rulesets, not one.** An exemption covers every rule of its ruleset, so one file would have let the queue delete or force-push `main`. Promoted: ADR-0093.
4. **The text check always runs, and skips its steps only on the queue's own drafts**, recognized by Mergify's account and the repository, not by the branch name alone. Promoted: ADR-0093, ADR-0048.
5. **No CODEOWNERS file**: a code-owner review is an approval, which cannot be given here.
6. **Merging by hand stays possible**, as the exception. Promoted: ADR-0093.
7. **No push to a pull request that carries the label**, as a written rule. A workflow removing the label at each push was not built: for pull requests from forks it needs the `pull_request_target` trigger, which the workflow scan refuses.
8. **No tool added to validate `.mergify.yml`**: tests of the repository's own check its conditions, and Mergify checks the file on each pull request.

## What was tried
- **Editing ADR-0043 in place.** The edit changed a decision, which the register forbids; the record went back to its text and ADR-0093 was written.
- **Mergify's `queue` action under `pull_request_rules`**, as older examples show: both are deprecated. The current way is `merge_protections_settings.auto_merge_conditions`.

## Findings
- A label is not tied to a commit: it stays after a push. GitHub's dismissal of stale approvals has no equivalent for labels.
- A skipped required check counts as passed, for GitHub's ruleset as for a dependent job.
- On `pull_request`, the workflow files come from the pull request itself: a fork can rewrite the jobs that report the required checks. The setting that asks for an approval before running an outside contributor's workflows is the guard, with the reading before the label.

## Open points
- **Nothing here is proven on GitHub yet.** The queue reads its configuration from `main`, so the proofs come after this pull request is merged: a green pull request merged through the queue with its title, number and description; one that is red once combined, and one with a real conflict, not merged; the text check on a draft; a direct push and a force-push to `main` refused. They are recorded in the report of the next pull request.
- To confirm in those trials: that the label alone queues a pull request; that Mergify accepts not being exempt from the deletion and force-push ruleset; that a pull request cannot change the queue's rules it is merged by.
- Still open from ADR-0043: two independent pull requests from the same `main`; the retargeting of a child after its parent merges; end-to-end tests on the drafts only.
- Whoever holds an administrator's token can change the rulesets on GitHub without touching the files.
- The allow-listed dependency updates get the label from Renovate's configuration, to build with the dependency updates (ADR-0038).

## Set on GitHub after the merge
- The label `queue` exists.
- The two rulesets were sent as the files are, and GitHub accepted them without a change: `main: no deletion, no force-push` (id 29085731, nobody exempt) and `main: pull requests and checks` (id 29085741, Mergify exempt in the `exempt` mode). `gh api repos/<owner>/<repository>/rules/branches/main` lists the four rules as applied to `main`.
- The application ids in the ruleset are the ones GitHub gives: `gh api apps/mergify` answers 10562, `gh api apps/github-actions` answers 15368.
- Mergify reported nothing on the pull request that added `.mergify.yml`: with no configuration on `main` yet, its check of the file stayed queued. Its verdict on the file is read on the first pull request after it.

## Verification
`mise run lint`, `typecheck` and `test:unit` pass (213 tests). Review: three blocking findings accepted (a decision changed inside an accepted record; the dependency updates' way into the queue; the label surviving a push), and the exemption and the skip of the text check narrowed.
