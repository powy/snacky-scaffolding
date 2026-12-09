# ADR-0078: Automated security checks

- **Status:** Accepted; its choice of secret scanner (Gitleaks) is superseded by [ADR-0092](0092-secret-scanner.md): read Betterleaks wherever this record names Gitleaks
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Tooling, CI/CD and license

*Reviewed by a second opinion and a final assessment, whose corrections are included: secrets checked in CI and not only in a hook, a blocking policy and dated exceptions, scanners pinned by commit SHA, paid GitHub features not assumed, limits stated.*

**Why it matters.** Security checks that depend on someone remembering to run them are not run. Set up once in the foundation, every project gets them from its first commit, when they cost least: no existing alert to triage.

**Systematic by default, enabled by what the repository contains.**

| Check | Tool | Enabled | Blocks the merge |
| --- | --- | --- | --- |
| Dangerous Python patterns | Ruff `S` rules (Bandit's rules), in the existing lint (ADR-0013) | Always (Python present) | Yes |
| Committed secrets | Gitleaks: pre-commit hook (ADR-0036) and CI on the commits the PR introduces | Always | Yes |
| Known vulnerable dependencies | OSV-Scanner on `uv.lock` and `pnpm-lock.yaml` | Always (lockfile present) | Yes |
| Licenses of dependencies | OSV-Scanner's license option, with a list of accepted licenses (ADR-0039) | Always (lockfile present) | Yes |
| GitHub Actions workflows | zizmor: injections, excessive permissions, unpinned actions | Always (workflow present) | Yes |
| Container image | Trivy on the final image meant for deployment | Only if the project builds an image | Yes |
| Deeper code analysis | CodeQL, Python and JavaScript/TypeScript | Only if the repository is public | Yes |
| Nightly scan | OSV-Scanner (and Trivy if there is an image), on the main branch | From the first deployment | Opens or updates a single GitHub issue |

**1. Each check, in short.**

- **Ruff `S`** detects dangerous Python patterns (shell injection, unsafe deserialization, hard-coded passwords). It does not prove the code is safe. `assert` (S101) is allowed in tests through `per-file-ignores`.
- **Gitleaks.** The hook is a help, not a guarantee: it can be missing or bypassed. CI therefore scans every commit of the PR, since a secret added then removed stays in the history. CI runs after the secret has reached the server: a real leak is answered by revoking or rotating the secret, not only by deleting the line. The pinned binary is run directly; the official GitHub action requires a license key for organization repositories.
- **OSV-Scanner** reports what is vulnerable today, even when no update exists yet. Renovate (ADR-0038) keeps dependencies up to date; the two are complementary.
- **zizmor** checks the workflows themselves, which run with access to the repository. It runs at its strictest level (`--pedantic`): at the default one it says nothing of `permissions: write-all` in a workflow that runs on pull requests. It reads the files only (`--offline`), so it needs no token.
- **Trivy** scans the image actually deployed, not only the source. Grype is a direct replacement if needed.
- **CodeQL** is free on public repositories. On a private repository it requires a paid GitHub plan, so the foundation does not depend on it.
- GitHub secret scanning and push protection are free on public repositories and paid on private ones: a bonus when available, never a dependency.

**2. The scanners are themselves an attack surface.** In March 2026, almost all version tags of `trivy-action` were force-pushed to malicious code that stole the secrets of the pipelines using them. Pipelines that referenced the action by a mutable tag were affected.

- Every GitHub Action is referenced by its full commit SHA, never by a tag (checked by zizmor).
- Scan jobs run with minimal permissions and no secrets.
- Renovate updates the SHAs, and waits a few days after a release before proposing it (`minimumReleaseAge`), so a compromised release is usually detected before it is adopted.

**3. Blocking policy.**

- One mode everywhere: every finding of the checks above blocks the merge, including any known dependency vulnerability whatever its severity. The consequence is intended and stated: an advisory newly published on a dependency already in use blocks every open pull request, including those that do not touch it, until the dependency is fixed or given a dated exception. Blocking only the pull requests that touch the dependency was the alternative: merges would continue while the vulnerability stays in production. On a small project the volume is low and the rule is unambiguous. If exceptions become frequent (roughly more than one a month), the threshold moves to high and critical.
- A prototype gets no lighter mode: a prototype that survives becomes a project, and two modes cost more to maintain than an occasional exception. A project that really needs to differ records it in its own decision; the foundation does not change.
- **Exceptions** live in one versioned file per tool (for example `osv-scanner.toml`, `.gitleaksignore`), each with a precise scope, a reason and an expiry date. Some of these files are plain lists with no date field (`.gitleaksignore`): the date is then written in a comment in a fixed format, and a small check in CI fails when it is missing or past, so that the expiry is enforced for every tool: the line above the entry reads `# expires YYYY-MM-DD: <reason>`. For every tool, the date is the first day the exception no longer holds. Never a global deactivation to get a PR through.
- **A failing scanner fails the check.** It never counts as "no vulnerability".
- **No fix available does not hide a vulnerability.** The options are to disable the feature, replace the dependency, or accept the risk with a dated exception. Hiding unfixed vulnerabilities is not the default report.

**4. The nightly scan triggers a visible action.** A red workflow nobody watches is useless. The nightly scan opens or updates a single GitHub issue listing current findings. It is enabled at the first deployment: on a dormant repository it produces alerts nobody handles.

**5. Limits stated.**

- On a private repository without CodeQL, the project's own TypeScript code has no deep security analysis. React escapes HTML by default, and Biome's `noDangerouslySetInnerHtml` rule covers the classic case. A project handling sensitive data adds a static analysis tool (Semgrep or another).
- No scanner proves that an account cannot reach another organization's data. Authorization and isolation tests remain necessary (ADR-0044, ADR-0054).
- Rescanning the image digest actually running in production depends on each project's deployment (ADR-0040) and is left to projects.

**Depends on:** ADR-0013, ADR-0027, ADR-0036, ADR-0037, ADR-0038, ADR-0040, ADR-0044, ADR-0054.

## Sources

- [OSV-Scanner, supported lockfiles](https://google.github.io/osv-scanner/supported-languages-and-lockfiles/)
- [Gitleaks](https://github.com/gitleaks/gitleaks)
- [gitleaks-action](https://github.com/gitleaks/gitleaks-action)
- [zizmor](https://docs.zizmor.sh/)
- [Ruff, flake8-bandit rules](https://docs.astral.sh/ruff/rules/#flake8-bandit-s)
- [GitHub Docs, CodeQL in a private repository](https://docs.github.com/en/code-security/how-tos/scan-code-for-vulnerabilities/troubleshooting/troubleshooting-analysis-errors/cannot-enable-codeql-in-a-private-repository)
- [Aqua Security, Trivy supply chain attack](https://www.aquasec.com/blog/trivy-supply-chain-attack-what-you-need-to-know/)
- [Renovate, minimumReleaseAge](https://docs.renovatebot.com/configuration-options/#minimumreleaseage)
