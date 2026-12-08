# ADR-0013: Python lint and format: Ruff

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Backend

| Option | Pros | Cons |
| --- | --- | --- |
| **Ruff (chosen)** | Lint and format in one tool; extremely fast; implements the rules of Flake8, isort, pyupgrade and many plugins | Does not cover some deep analyses of Pylint |
| Black + isort + Flake8 | Historical, well-known combination | Three tools and three configurations; slower |
| Pylint | Deeper analysis | Slow, noisy, heavy configuration to make usable |

**Justification.** One tool covers lint and format and is fast enough to run on every save and in the pre-commit hook; CI is what enforces it. The rule set is selected explicitly in one `ruff.toml` at the repository root, shared by every Python project of the repository, since Ruff reimplements many plugins but not all of them.
