# ADR-0037: CI execution platform: GitHub Actions

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Tooling, CI/CD and license

Continuous integration is a practice, not a tool: every change is merged into `main` often, verified automatically, and `main` stays releasable. In this project it is made of several decisions:

| Part of CI | What it answers | Decision |
| --- | --- | --- |
| Pipeline content | What runs on every change: lint and type checks, generated-client check, backend and frontend tests, image build; end-to-end tests in the merge queue only (ADR-0043) | ADR-0013, ADR-0014, ADR-0027, ADR-0029, ADR-0030–ADR-0034 |
| Execution platform | Where and on what machines the pipeline runs | ADR-0037 (this decision) |
| Merge gating | When a PR may land: required checks, reviews, merge queue | ADR-0043 |
| Early feedback | Fast checks before code reaches CI | ADR-0036 |
| Dependency flow | How updates enter the pipeline | ADR-0038 |

| Option | Pros | Cons |
| --- | --- | --- |
| **GitHub Actions (chosen)** | Integrated with GitHub repositories and PRs; service containers for Postgres; free for public repositories; huge catalog of actions | Tied to GitHub; verbose YAML |
| GitLab CI | Very complete; registry and environments built in | Requires hosting the code on GitLab |
| CircleCI or Buildkite | Fast, good caching; Buildkite runs on your own machines | One more external service to configure and pay for |

**Justification.** Code is hosted on GitHub, so running the pipeline there keeps results on each PR with no extra service. Workflows use path filters so unchanged parts are skipped, and they also run on merge-queue events (ADR-0043).

**Discussion.**

- **Required checks and path filters.** A workflow skipped by a path filter leaves its required check pending forever. A small aggregate job always runs, reports the result of the jobs that did run, and is the single required check of the code workflow; the check of the pull request's text is required beside it, from its own workflow (ADR-0048), so that an edited title does not start every job again. It inspects the result of each job it depends on, and fails if one failed, was canceled, or was skipped when its path filter says it should have run: a skipped or canceled dependency otherwise counts as a success, and the required check is green although a check never ran. Test: a deliberately canceled job makes the aggregate job fail.
- **Merge-queue events.** GitHub's native queue triggers workflows with the `merge_group` event; Mergify uses its own temporary branches. Workflows are configured for the queue actually in use (ADR-0043).
- **Runner images.** A job names its runner image by version (`ubuntu-24.04`), never `-latest`: the image changes when the project chooses, not on GitHub's schedule.
- **Container engine.** Runners and service containers use Docker Engine; the same engine is used locally so that tests behave the same in both places (ADR-0086).
- **Security.** Workflows get minimal permissions, third-party actions are pinned to a commit SHA (Renovate keeps them current), and secrets are never exposed to workflows running untrusted code from forks.
- **Pull-request text is untrusted.** Anyone opening a pull request writes its title, description and branch name. A workflow that reads them runs on `pull_request`, with read-only permissions, so a pull request from a fork gets no secrets. The value reaches a script only through an environment variable (`env: TITLE: ${{ github.event.pull_request.title }}`, read as `"$TITLE"`), never as `${{ … }}` inside a `run:` block: the expression is substituted before the shell runs, so a crafted title would become a command. zizmor (ADR-0078) rejects the unsafe form.

**Depends on:** ADR-0036, ADR-0038, ADR-0043, ADR-0078, ADR-0086.

## Sources

- [GitHub Docs, script injections](https://docs.github.com/en/actions/concepts/security/script-injections)
- [GitHub Blog, four tips to keep your GitHub Actions workflows secure](https://github.blog/security/application-security/four-tips-to-keep-your-github-actions-workflows-secure/)
- [GitHub Security Lab, untrusted input](https://securitylab.github.com/research/github-actions-untrusted-input)
