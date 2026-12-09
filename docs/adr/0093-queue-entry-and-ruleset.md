# ADR-0093: Entry to the merge queue by a label, and the rulesets of `main`

- **Status:** Accepted
- **Date:** 2026-12-09
- **Topic:** Tooling, CI/CD and license
- **Related:** supersedes ADR-0043's entry to the queue (automatic, once the required reviews are given); a third ruleset, with nobody exempt, is added by ADR-0095

## Context

ADR-0043 lets a pull request enter the merge queue on its own once its checks are green and its required reviews are given. The review is what makes a person read the change before it merges.

GitHub refuses an author's approval of their own pull request. Where coding agents push with one person's account, every pull request has that person as its author: a required approval can never be given, and neither can a code-owner review. Without another gate, green checks alone would merge a change nobody has read.

ADR-0043 also left open how `main` is protected on GitHub, and whether Mergify must be exempt from that protection.

## Decision

**A pull request enters the queue when a person who has read it adds the label `queue`.**

| Option | Pros | Cons |
| --- | --- | --- |
| **A label added by a person (chosen)** | Works with one account; one click; visible in the pull request's history; Mergify's entry setting takes a label | A label is not tied to a commit: it stays after a later push |
| A required approval | GitHub ties it to a commit and can dismiss it on a push | Impossible when the reader is the author |
| A second account for the agents | Makes approvals possible | A second identity to pay for, secure and keep; commits no longer carry their real author |
| Automatic entry on green checks | Nothing to do | Changes merge unread |

- **The queue's entry setting.** `merge_protections_settings.auto_merge_conditions` holds `label = queue`, and the queue rule asks for the label too. Mergify is removing `pull_request_rules` and its `queue` action, so they are not used.
- **A push after the label.** The label stays, so the queue would take the new commits unread. The rule: no push to a pull request that carries the label; to correct it, the label is removed first, and added again after the new reading. An agent never adds the label and never pushes to a labeled pull request.
- **Dependency updates.** The allow-list of ADR-0038 is the one case where no person adds the label: Renovate's configuration puts it on the updates of that list, and on nothing else.
- **Pull requests from forks.** The repository asks for an approval before running workflows for every outside contributor, so a fork's push cannot turn its checks green by itself.

**The rules of `main` are two ruleset files in the repository, sent to GitHub as they are**, so a change to a rule is reviewed like code. They are two because an exemption covers every rule of its ruleset.

- **`main-history.json`** refuses a deletion and a force-push of `main`. Nobody is exempt, the queue included: it merges, and needs neither.
- **`main-pull-requests.json`** asks for a pull request, merged with a merge commit (ADR-0048), and requires two checks: `checks` (ADR-0037) and `pr-text` (ADR-0048). Both are accepted from GitHub Actions only: a check of the same name sent by another application does not count. Mergify is exempt from this ruleset, in the `exempt` mode its documentation asks for; nobody else is.
- No end-to-end check is required: Mergify applies required checks to queue entry too, and this one cannot pass before the queue. No up-to-date branch is required, which would serialize every merge; the queue tests the combination instead.
- No approval is required, for the reason above.
- **The text check on the queue's drafts.** A skipped required check counts as passed, and anyone can give a branch the name of a queue draft. So `pr-text` always runs, and skips its steps only on a draft opened by Mergify's account from the repository itself.

**Merging by hand stays possible.** The rulesets ask everyone but the queue for a pull request and green checks. A rule letting only Mergify update `main` was not kept: an outage of the queue would then block every merge until the ruleset is edited. A hand merge skips the test of the combination, so it is the exception, and by convention only for a branch that is up to date with `main`.

## Consequences

- The label is a convention as much as a control: whoever can write to the repository can add it. It records that a person decided, it does not prove it.
- Once Mergify is exempt, `.mergify.yml` on `main` decides what the queue merges. A change to that file starts every CI job, and the tests of the merge rules fail if its conditions are loosened.
- A new repository starts without these rules: `docs/starting-a-project.md` lists the settings, the label and the command that sends the rulesets.
- A project with several people's accounts can go back to required approvals: it sets the count in `main-pull-requests.json` and replaces the label by the review in `.mergify.yml`, in a record of its own.
- Whoever holds an administrator's token can change or delete the rulesets on GitHub without touching the files. The files say what the rules should be; they do not watch GitHub.
- A private repository on GitHub's free plan has no rulesets (ADR-0043, plan limits).

**Depends on:** ADR-0037, ADR-0038, ADR-0043, ADR-0048.

## Sources

- [Mergify, auto-merge and its conditions](https://docs.mergify.com/merge-protections/auto-merge)
- [Mergify, the queue action (deprecated)](https://docs.mergify.com/workflow/actions/queue/)
- [Mergify, configuration file format](https://docs.mergify.com/configuration/file-format/)
- [Mergify, GitHub rulesets](https://docs.mergify.com/merge-queue/github-rulesets/)
- [GitHub Docs, about pull request reviews](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/about-pull-request-reviews)
- [GitHub Docs, REST API for repository rulesets](https://docs.github.com/en/rest/repos/rules)
- [GitHub Docs, approving workflow runs from forks](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/approve-runs-from-forks)
