# ADR-0092: Secret scanner: Betterleaks

- **Status:** Accepted
- **Date:** 2026-12-09
- **Topic:** Tooling, CI/CD and license
- **Related:** supersedes ADR-0078's choice of Gitleaks

## Context

ADR-0078 scans for committed secrets twice: in the `pre-commit` hook (ADR-0036) and in CI, on the commits a pull request introduces. It chose Gitleaks.

Gitleaks has since stopped evolving. Its README says: "Gitleaks is feature complete. I'm not merging new features into Gitleaks. Future releases will be security patches only. I'm shifting my focus to Betterleaks." A secret scanner is only as good as its rules: new token formats appear every year, and a scanner that receives no new rule slowly stops seeing them.

The switch is made before the first hook is written, so nothing has to be migrated.

## Decision

| Option | Pros | Cons |
| --- | --- | --- |
| **Betterleaks (chosen)** | The successor of Gitleaks, by the same maintainers, original author included; actively developed; version 1 keeps Gitleaks's command line and reads its ignore file, so ADR-0078's design applies unchanged; MIT; one binary, pinned in `mise.toml` | A young project (first release in 2026); version 2, in release candidate, changes the command line and the ignore file |
| Gitleaks | Known everywhere; stable | No new feature; security patches only; its author sends users to Betterleaks |
| TruffleHog | Verifies found secrets against the providers; many detectors | AGPL; heavier; by default it sends each found secret to its provider to verify it |
| GitHub secret scanning only | Nothing to install; push protection | Runs on the server, after the push or at the push, never in the hook; depends on the hosting plan |

Betterleaks replaces Gitleaks wherever ADR-0078 and ADR-0036 name it: the hook on staged changes, and CI on the commits of a pull request.

- **Version 1, pinned exactly.** The project uses the latest stable release of version 1. Version 2 is adopted by its own pull request once it is stable, with the hook command and the ignore file adapted, and the hook test with the fake secret run again.
- **No validation against live services.** Betterleaks can check a found secret against its provider. It does so only when asked (`--validation`), and the project never asks, in the hook or in CI: a scanner that sends what it finds to the network is a leak of its own.
- **Default rules.** Betterleaks does not load a configuration file found in the repository by itself. If the project ever needs its own rules, the file is passed with `--config`. A developer's `BETTERLEAKS_CONFIG` or `GITLEAKS_CONFIG` variable would replace the rules in their hook; CI, which sets none, is the reference.
- **Exceptions** follow ADR-0078 unchanged: one versioned ignore file, each entry with its scope, reason and expiry date. An inline `gitleaks:allow` or `betterleaks:allow` comment is not an exception: it has no reason and no date, so the hook and CI pass `--ignore-gitleaks-allow`.
- **The binary** is installed by mise from the project's GitHub releases, at the exact version of `mise.toml`, with the checksum and attestation checks mise applies to that source (ADR-0035).

## Consequences

- The hook and CI name `betterleaks`; `mise.toml` pins it.
- The fake secret used to test the hook must be one Betterleaks reports by itself. A lone AWS access key identifier is not reported without its secret key; a GitHub token is.
- The move to version 2 is known work: its migration guide removes `--pre-commit` and `--staged`, and replaces the ignore file's format.
- If Betterleaks were abandoned, Gitleaks remains a drop-in fallback for version 1's command line.

**Depends on:** ADR-0035, ADR-0036, ADR-0078.

## Sources

- [Gitleaks README, statement on its future](https://github.com/gitleaks/gitleaks)
- [Betterleaks](https://github.com/betterleaks/betterleaks)
- [Betterleaks, version 2 migration guide](https://github.com/betterleaks/betterleaks/blob/main/docs/v2_migration.md)
