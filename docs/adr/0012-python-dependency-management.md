# ADR-0012: Python dependency management: uv

- **Status:** Accepted
- **Date:** 2026-12-05 (converted from the earlier register; its history is in the [changelog](changelog.md))
- **Topic:** Backend

| Option | Pros | Cons |
| --- | --- | --- |
| **uv (chosen)** | Very fast; manages Python versions, virtualenv, lockfile and command execution; standard `pyproject.toml`; same commands on Linux, macOS and Windows | Young tool backed by a single company (Astral) |
| Poetry | Mature, well known | Slower; historically non-standard metadata; does not manage Python versions |
| pip + pip-tools | Base tools, no vendor dependency | Manual assembly of virtualenv, lock and Python version; more commands to remember |

**Justification.** uv replaces pip, venv, pip-tools and pyenv with one fast tool, with the same commands on every platform. The vendor risk is limited but real: `pyproject.toml` is standard and portable, while `uv.lock` and uv commands are not directly interchangeable with other tools. The interpreter is pinned exactly with `.python-version`; the `requires-python` range in `pyproject.toml` only states compatibility.

**Version: at least 3.14, one number kept equal by a test.** As for PostgreSQL (ADR-0007), the register states a minimum and each project has one number, in `.python-version`, set at its start to the current stable version, at least the minimum. uv reads `.python-version` from the folder of each Python project, not from the repository root: the repository holds one file per Python project, and a test keeps them equal. Moving to a newer version later is each project's decision.

| Option | Pros | Cons |
| --- | --- | --- |
| **At least 3.14 (chosen)** | The UUIDv7 generator of ADR-0084 is in the standard library; a year of corrections since its release | A library without support for it could not be used |
| At least 3.13 | The widest library support | One more library, for identifiers; one year less of support |

- **Check when the project is built.** Every dependency that contains compiled code (pydantic-core, psycopg, argon2-cffi, obstore) must publish a ready-made package for the chosen version, on Linux (x86-64 and arm64) and on macOS (arm64) (ADR-0088). If one does not, the project uses 3.13 with a proven UUIDv7 library, and this minimum is lowered in the register.
- The foundation's own value is 3.14, so that the minimum is tested.
