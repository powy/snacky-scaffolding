# ADR-0038: Dependency updates: Renovate

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Tooling, CI/CD and license

| Option | Pros | Cons |
| --- | --- | --- |
| **Renovate (chosen)** | Groups updates; auto-merges minor and patch updates when CI passes; supports uv, pnpm, Docker, GitHub Actions and mise | Richer configuration to understand |
| Dependabot | Built into GitHub, nothing to install | Grouping supported, but fewer scheduling and auto-merge options; fewer package managers supported |
| Manual updates | Full control | Forgotten in practice; known vulnerabilities accumulate |

**Justification.** Dependencies must stay up to date with little effort. Renovate groups and auto-merges what is safe, which keeps PR noise low; CI is the safety net.

**Discussion.**

- **What both tools do.** They watch the dependency files (`pyproject.toml` and `uv.lock`, `package.json` and `pnpm-lock.yaml`, Dockerfiles, GitHub Actions versions) and open a PR when a newer version exists. CI (ADR-0037) then tells whether the update is safe.
- **Where Renovate is stronger.** Grouping (for example all lint tools in one PR), schedules (updates on Monday morning only), a dependency dashboard issue listing everything pending, periodic lockfile refresh for transitive dependencies, and support for more managers, including the tool versions in `mise.toml` (ADR-0035).
- **Where Dependabot is stronger.** Zero setup, and GitHub's security alerts and automatic security PRs are built on it. The two are not exclusive: Dependabot security alerts stay enabled for visibility while Renovate handles the update PRs.
- **Auto-merge policy.** Auto-merge applies only to an explicit allowlist of packages and update types, through the merge queue when one is used (ADR-0043); everything else waits for review. Green CI means the tests passed, not that an update is safe: a patch release can break behavior or ship malicious code, including development tools that run in CI. Security fixes have a fast path and are opened immediately, outside the weekly schedule. The policy lives in `renovate.json`, versioned and reviewed. The allowlist is empty at first, so every update waits for review. The periodic lockfile refresh stays off: it takes the newest release of every indirect dependency, past the waiting period of ADR-0078.
- **Renovate's branches and commits.** Renovate writes its own commit messages, which ADR-0048's commit rules do not cover, and rebases or force-pushes its own branches: nothing else builds on them. This is the one exception to not rewriting published branches.
- **Noise control.** Without grouping and scheduling, a project gets several PRs a day; with them, typically a handful per week.
- **Titles in the project's format.** CI rejects a title that is not in Conventional Commits form (ADR-0048), and Renovate only guesses whether a repository uses it, from a history that is one commit long in a new project. `renovate.json` therefore turns semantic commits on explicitly, with the prefixes of Renovate's recommended configuration: `fix(deps): update dependency httpx to v0.28.1` for a runtime dependency, `chore(deps): …` for tools and everything else. Renovate's pull requests pass the title check like any other; they have no exemption from it.
- **Descriptions left as Renovate writes them.** A Renovate description holds the release notes of the update and ends with a line saying Renovate generated it. Both stay: the release notes are what a reviewer reads, and remain in the merge commit on `main`, where they help find the update that broke something; the footer states real authorship, since the bot wrote the pull request. Renovate's pull requests are therefore exempt from ADR-0048's short-description rule and from its attribution check. CI recognizes them by their author account (`renovate[bot]`), never by their text, which anyone can imitate. Configuring Renovate to drop the release notes and the footer was the alternative: a uniform history, at the cost of reviewers losing the release notes in the pull request.

**Depends on:** ADR-0037. Integrates with ADR-0043 when a merge queue is used.

## Sources

- [Renovate, semantic commits](https://docs.renovatebot.com/semantic-commits)
- [Renovate, presets config](https://docs.renovatebot.com/presets-config/)
