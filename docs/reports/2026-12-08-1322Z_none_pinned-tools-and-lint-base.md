# build(tooling): pin uv, select the lint and type rules, refuse native Windows

- **Task ID:** 2026-12-08-1322Z_none_pinned-tools-and-lint-base
- **Spec / slice:** none
- **Ticket:** none
- **PR:** to add when the pull request is opened · base: main
- **Feature flag:** none

## Context
The repository held documents only. This pull request adds the first tools: uv pinned in `mise.toml`, the `scripts/` Python project, one Ruff configuration for the whole repository, mypy for `scripts/`, the commands `setup`, `lint`, `typecheck` and `test:unit`, and the refusal of native Windows. There is no application code yet, so each rule is proven on a deliberate fault kept as a test.

## Decisions made during the work

1. **`mise.toml` pins uv only.** A tool is pinned by the change that first uses it; Node, pnpm, lefthook and the scanners of ADR-0035's sample have nothing to run yet. Alternative: pin them all now, with versions nobody exercises. Promoted: comment in `mise.toml`.
2. **One `ruff.toml` at the root, Ruff installed once** (in `scripts/`) and run over every Python file. Alternative: one `[tool.ruff]` per `pyproject.toml`, which lets the projects drift apart. Promoted: ADR-0013, sentence corrected.
3. **The selection replaces Ruff's default set.** Ruff 0.17 enables several hundred rules by default; `select` lists only the families a decision record asks for, so a rule arrives with its reason and its deliberate fault. Alternative: keep the defaults and add to them, which makes the active rules depend on the Ruff version. Promoted: comments in `ruff.toml`, map entry in `AGENTS.md`.
4. **Only libraries with no allowed use are banned now** (`requests`, `urllib.request`, `structlog`, `loguru`). The bans of ADR-0047 that point to a helper (`datetime.now`, `os.environ`, `uuid4`) arrive with that helper, and the docstring rules with the first public interface: a ban whose message names a function that does not exist cannot be obeyed.
5. **A silent `except` is reported whatever the exception type** (`check-typed-exception = true`). Ruff's default reports only `except:` and `except Exception:`; ADR-0091 makes no such exception.
6. **Tests may use `assert` and `subprocess`** (`S101`, `S603` ignored under `**/tests/**`). Ruff reports every `subprocess` call, and the tests of the configuration run Ruff and mypy that way. Both rules stay active outside tests, with a fault proving it.
7. **Markdown files are excluded from Ruff.** See Findings.
8. **mypy: strict, plus `warn_unreachable` and `ignore-without-code`**, two checks strict leaves out. Each Python project holds its own mypy configuration, since mypy finds it from the working directory.
9. **`uv … --locked`, not `--frozen`.** `--frozen` uses the lockfile without checking it; `--locked` fails when the lockfile no longer matches `pyproject.toml`, which is what pnpm's `--frozen-lockfile` does. Promoted: ADR-0035, sentence and sample corrected.
10. **Native Windows is refused by the setup task's `run_windows`**, which mise runs in place of `run` there: a few `echo` lines and `exit 1`. Alternative: a Python script detecting the platform, with unit tests; it would need uv, Python and the dependencies installed before it could refuse. Approved by the owner on 2026-12-08. Promoted: ADR-0035's sample.
11. **mise's automatic install stays on**, although it downloads the pinned tools before the refusal (see Findings). Turning it off would let a command run with an older uv after a version bump.

## What was tried

- **One `.python-version` at the repository root.** uv ignored it for `--project scripts` and took the machine's Python 3.15. The file moved to `scripts/`.
- **Running `ruff format` on the repository as it was.** It wanted to rewrite two decision records (see Findings).

## Findings

- **uv reads `.python-version` from the project's own folder**, not from a parent outside the project. There will be one file per Python project; `test_every_python_version_file_holds_the_same_exact_version` keeps them equal. ADR-0012 now says so.
- **Ruff 0.17 formats the Python samples inside Markdown files.** The samples of the decision records are aligned by hand; `extend-exclude = ["*.md"]` is the documented way to leave them alone.
- **mise installs every missing pinned tool before it runs any task**, the Windows variant included (seen on a fresh clone with an empty tool folder; the documentation does not say it). On Windows the refusal therefore comes after the download of uv, and before any interpreter or dependency.
- **Half of the tests passed before any configuration existed** (26 of 52): six faults are already in Ruff's default rules, and the version tests passed because the pins were exact from the start. These tests guard against a later regression; they were not seen failing in the first run. The version test was then seen failing on a deliberate fault (below).
- **`TID251` reports the import line and attribute access by full name**, not a bare name used after `from loguru import logger`. The import line is enough: the library cannot be used without it.
- **A manual workflow can only be started once its file is on the default branch.**

## Deliberate faults

| Check | Fault | Result |
| --- | --- | --- |
| `mise run lint` (rules) | `print(number)` in a new file | `T201`, exit 1 |
| `mise run lint` (format) | `number*2` | "1 file would be reformatted", exit 1 |
| `mise run typecheck` | function without types | `no-untyped-def`, exit 1 |
| `mise run lint` with a stale lockfile | `ruff==0.17.5` in `pyproject.toml`, lockfile untouched | "The lockfile at `uv.lock` needs to be updated, but `--locked` was provided", exit 1 |
| Exact versions | `uv = "0.13"` in `mise.toml` | `test_every_mise_tool_is_pinned_to_an_exact_version` fails: `{'uv': '0.13'}` |
| Each Ruff rule and mypy check | one fault per rule, kept in `scripts/tests/` | 26 tests failed before the configuration was written, 0 after |
| Fresh clone, empty tool folder | — | `mise run setup` installs uv 0.13.13 and Python 3.14.10; the three commands pass |

## Open points

- **The refusal has not been seen on Windows yet.** The tests check the content of `run_windows`, not its behavior under `cmd`. The workflow `windows-setup-refusal.yml` shows it on a Windows runner; the link to its run is to add here.
- No `mise.lock` yet: mise verifies uv's checksum and attestation at download, but the checksum is not committed. To decide with the dependency updates (ADR-0038).
- The version of mise itself is set in the workflow only; nothing sets it for a developer's machine.

## Verification
To fill after the checks and the review.
