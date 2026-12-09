# ADR-0043: Merge queue and CI insights: Mergify

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Tooling, CI/CD and license

**Why this decision exists.** The main reason is agent-driven development. When agents open several PRs in parallel, PRs that each pass CI on their own are merged close together, and two green PRs can still break `main` once combined. Requiring every branch to be up to date before merging then either serializes all the work or gets bypassed. A merge queue re-tests each PR against `main` plus the PRs ahead of it before merging, so `main` stays green while agents keep working in parallel.

**Availability of GitHub's native queue.** It exists only on public repositories owned by an organization, and on private repositories of organizations on GitHub Enterprise Cloud. On a personal account, or a private repository on the Free, Pro or Team plans, it is not available; this is the strongest practical argument for an external queue.

Mergify is a set of products sharing one GitHub App and one configuration file (`.mergify.yml`); each is decided separately.

| Component | What it does | Native or other alternative | Proposed use |
| --- | --- | --- | --- |
| **Merge Queue** | Tests each PR against the latest `main` plus the PRs ahead of it, merges only if green; batching, priorities, two-step CI | GitHub merge queue (groups PRs and tests them together, configurable group size) where available; Aviator, Trunk | Yes, as soon as agents open PRs in parallel; parallel checks and two-step CI, no batching |
| **Workflow Automation** | Rules acting on PRs matching conditions: queue, label, update branches, backport, comment | GitHub auto-merge plus custom Actions workflows | Not as rules (Mergify is removing `pull_request_rules`): the queue's own entry setting is enough; Renovate allowlist (ADR-0038) |
| **Merge Protections** | Conditions that block merging: scheduled freezes, PR dependencies | GitHub rulesets | Later, with a production release cycle |
| **CI Insights** | Job health, failure rates, flaky jobs, automatic retry rules | GitHub Actions run history; third-party CI analytics | Trial: auto-retry on known transient failures; dashboards judged after a month |
| **Test Insights** | Flaky detection and quarantine per test, from uploaded JUnit reports | Trunk Flaky Tests; rerun plugins | Later, once the suite is large |
| **Stacks** | Mergify's own tool for chains of PRs | Plain branches and GitHub's retargeting | No: stacks are plain branches (below) |

| Option (as a whole) | Pros | Cons |
| --- | --- | --- |
| **Mergify (chosen)** | Queue available on any repository type, personal and private included; rules versioned in the repository; CI Insights in the same tool; free for open source and private repositories with up to 5 seats; EU company | External GitHub App with write access; paid per seat beyond 5 seats on private repositories; one more service and configuration to learn |
| GitHub native queue + auto-merge | Built in, no extra service or permissions; groups PRs | Only on organization public repositories or Enterprise Cloud private ones; fewer rules; automation written as custom workflows |
| No queue: required checks + up-to-date branches | Simplest | Each PR updated and re-tested after every merge; with many agent PRs this serializes the work or invites merging stale PRs |
| Other vendors (Aviator, Trunk, Graphite) | Comparable queues; Trunk strong on flaky tests, Graphite on stacked PRs | Each covers a subset; same external-service cost |

**Justification.** The justification is parallel PRs from agents, not team size. A merge queue lets agents work in parallel without breaking `main` or updating branches by hand. Mergify is proposed over GitHub's native queue because the native one is unavailable on personal and non-Enterprise private repositories; on a public organization repository, the native queue is a credible free alternative and this choice is revisited. A queue protects the tested combination of changes, not against every regression: tests remain the safety net. Integrating it now costs nothing at this stage: the free plan covers open-source repositories and private ones with up to five seats, and the setup is one GitHub App and one versioned file. Agent-driven work is expected to keep increasing the number of parallel PRs, so the queue is part of the foundation from the start rather than added after main has already been broken.

**Discussion.**

- **When it is not worth it.** One developer merging a few PRs a day without parallel agents: required checks and up-to-date branches suffice, and the queue only adds a service, permissions and a configuration to maintain.
- **CI Insights at small scale: what helps.** Automatic retry of jobs that fail on known transient causes (network timeouts, registry rate limits), matched on job name and log pattern. This keeps agent PRs from stalling on a red check nobody looks at. A summary of which job failed and why also saves time on each failure.
- **CI Insights at small scale: what does not.** Trends and flaky detection need volume and history: Mergify flags a job as flaky when the same job gives different results on the same commit, which requires reruns. Third-party listings report short data retention on the free plan, which limits trend analysis. Retries can also hide real flakiness, so retry rules stay narrow and every retry stays visible.
- **Parallel checks, on temporary pull requests.** The queue tests up to five pull requests at once (Mergify's default), each together with `main` and the ones ahead of it, on draft pull requests it opens and closes (`mergify/merge-queue/…`). These use up pull request numbers; that was accepted, since numbers are only labels. Testing one at a time on the pull request's own branch avoids them, but makes every pull request wait for the ones before it.
- **Interaction with CI (ADR-0037): two steps.** Each pull request runs lint, type checks, unit and integration tests. End-to-end tests, the slowest, run only in the queue, so workflows must run on its draft pull requests and not skip drafts there. Nothing reaches `main` through the queue without them; the cost is that an end-to-end failure shows up late, once the pull request is queued. A draft's description is Mergify's own text, so checks that read a pull request's title or description skip these drafts. A project without a merge queue runs end-to-end tests on every pull request.
- **One owner per branch.** Mergify and GitHub's native queue cannot both manage merges into `main`.
- **Rules as code.** `.mergify.yml` is reviewed like any file and summarized in `CONTRIBUTING.md` (ADR-0004), so agents know PRs are merged by the queue, and never merge one themselves.
- **Merge commits (ADR-0048).** The queue merges each pull request with its own merge commit, which keeps the branch's commits and their hashes. One pull request per batch, so no merge commit holds two. The queue rule:

  ```yaml
  merge_queue:
    max_parallel_checks: 5          # Mergify's default
  queue_rules:
    - name: default
      queue_conditions:
        - base = main
        - label = queue
        - check-success = checks
        - check-success = pr-text
      merge_conditions:
        - check-success = checks      # again, on the combined code
        - check-success = end-to-end  # added with the end-to-end tests
      merge_method: merge
      batch_size: 1
      commit_message_format:
        title: pr-title   # "<title> (#<number>)"
        body: pr-body
  merge_protections_settings:
    auto_merge_conditions:
      - label = queue
  ```

  The queue tests on its drafts and leaves the pull request's branch alone. `commit_message_format` is versioned with the code; the repository's default merge message is set to the title and description too, for a merge done outside the queue.
- **Entry by a label.** A pull request enters the queue when a person who has read it adds the label `queue`, through Mergify's auto-merge setting (`merge_protections_settings`); green checks alone never queue it, and an agent never adds the label. A required approval cannot play this part: GitHub refuses an author's approval of their own pull request, and where agents push with one person's account every pull request has that author. For the same reason there is no code-owner review.
- **The ruleset of `main`** is a file, `.github/rulesets/main.json`, sent to GitHub as it is, so a change to the rule is reviewed like code. It refuses a deletion and a force-push, asks for a pull request merged with a merge commit, and requires the two checks `checks` (ADR-0037) and `pr-text` (ADR-0048), accepted from GitHub Actions only. It does not require the end-to-end check (Mergify applies required checks to queue entry too, and this one cannot pass before the queue), nor an up-to-date branch, which would serialize every merge. Mergify is the only exemption, in the `exempt` mode its documentation asks for; nobody else bypasses the rule.
- **Merging by hand stays possible.** The ruleset asks for a pull request and green checks, whoever merges. A rule letting only Mergify update `main` was not kept: an outage of the queue would then block every merge until the ruleset is edited. A hand merge skips the test of the combination, so it is the exception, for a branch that is up to date with `main`.
- **Stacked pull requests.** Each child targets its parent's branch. The queue takes only pull requests that target `main`, so a child waits; when its parent merges, the parent's branch is deleted and GitHub retargets the child to `main`. This gives dependency order with no rebase and no stacking tool. CI runs on every pull request, whatever its base. Mergify treats plain branch chains as unrelated pull requests unless they carry its `Depends-On:` marker; without the `base=main` condition it could merge a child into its parent's branch.
- **To confirm when the repository exists.** The exact auto-queue setting; that a child is retargeted after the queue merges its parent, and its checks run again; that the merge commit carries the title, number and description; that end-to-end tests really run on the queue's drafts and not before; whether Mergify needs to be exempted in the ruleset. Trial pull requests, none of which deploys: two independent ones from the same `main`, a stack of three merged one at a time, and one with a real conflict.
- **Plan limits.** GitHub offers rulesets and branch protection on a private repository only from a paid plan. On a free private repository, nothing but the convention stops a merge outside the queue or a force-push to `main`.
- **Validation.** A one-month trial measures how many queued PRs the queue rejected (conflicts caught), how many auto-retries turned a failure green, and the time from approval to merge. Only components that showed value are kept.
- **Exit cost.** If Mergify is dropped, merging falls back to GitHub's native queue where available, or to required checks; rules are rewritten as Actions workflows. Nothing in the application code depends on it.

**Depends on:** ADR-0037. Integrates with ADR-0038 (auto-merge of dependency updates).

## Sources

- [Mergify, queue rules](https://docs.mergify.com/merge-queue/rules/)
- [Mergify, merge strategies](https://docs.mergify.com/merge-queue/merge-strategies/)
- [Mergify, two-step CI](https://docs.mergify.com/merge-queue/two-step/)
- [Mergify, rulesets](https://docs.mergify.com/merge-queue/github-rulesets/)
- [Mergify, stacks](https://docs.mergify.com/merge-queue/stacks/)
- [Mergify, merge action and commit message format](https://docs.mergify.com/workflow/actions/merge/)
- [Mergify pricing](https://next.mergify.com/pricing)
- [Mergify vs GitHub merge queue (vendor comparison)](https://mergify.com/compare-mergify)
- [GitHub merge queue general availability and plans](https://github.blog/changelog/2023-07-12-pull-request-merge-queue-is-now-generally-available/)
- [Mergify CI Insights: flaky detection](https://docs.mergify.com/ci-insights/)
- [Mergify CI Insights: auto-retry](https://docs.mergify.com/ci-insights/auto-retry)
