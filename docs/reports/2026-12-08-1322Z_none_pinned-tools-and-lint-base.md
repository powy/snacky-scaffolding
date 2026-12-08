# build(tooling): pin uv, select the lint and type rules, refuse native Windows

- **Task ID:** 2026-12-08-1322Z_none_pinned-tools-and-lint-base
- **Spec / slice:** none
- **Ticket:** none
- **PR:** https://github.com/powy/snacky-scaffolding/pull/1 · base: main
- **Feature flag:** none

## Context
The repository held documents only. This pull request adds the first tools: uv pinned in `mise.toml`, the `scripts/` Python project, one Ruff configuration for the whole repository, mypy for `scripts/`, the commands `setup`, `lint`, `typecheck` and `test:unit`, and the refusal of native Windows. There is no application code yet, so each rule is proven on a deliberate fault kept as a test.

## Decisions made during the work

1. **`mise.toml` pins uv only.** A tool is pinned by the change that first uses it; Node, pnpm, lefthook and the scanners of ADR-0035's sample have nothing to run yet. Alternative: pin them all now, with versions nobody exercises. Promoted: comment in `mise.toml`.
2. **One `ruff.toml` at the root, Ruff installed once** (in `scripts/`) and run over every Python file. Alternative: one `[tool.ruff]` per `pyproject.toml`, which lets the projects drift apart. ADR-0013 is corrected for the file's location only. Whether the shared file also binds later Python projects, such as the authentication package (ADR-0046), is for the owner to confirm; a record follows if it does.
3. **The selection replaces Ruff's default set.** Ruff 0.17 enables several hundred rules by default. `select` lists the usual base (`E`, `W`, `F`, `I`, `UP`, `B`) and the rules a decision record asks for; each of the latter has its deliberate fault. Alternative: keep the defaults and add to them, which makes the active rules depend on the Ruff version. Promoted: comments in `ruff.toml`, map entry in `AGENTS.md`.
4. **Only libraries with no allowed use are banned now** (`requests`, `urllib.request`, `structlog`, `loguru`). The bans of ADR-0047 that point to a helper (`datetime.now`, `os.environ`, `uuid4`) arrive with that helper, and the docstring rules with the first public interface: a ban whose message names a function that does not exist cannot be obeyed.
5. **A silent `except` is reported whatever the exception type** (`check-typed-exception = true`). Ruff's default reports only `except:` and `except Exception:`; ADR-0091 makes no such exception.
6. **`subprocess` is allowed in `scripts/tests/` only**, as a dated exception to a security rule (`S603`, ADR-0078), written with its reason in `ruff.toml`. Ruff reports every `subprocess` call, and these tests run Ruff and mypy that way. The first version ignored `S603` in every `tests/` folder; the review narrowed it, since ADR-0078 allows only `assert` there.
7. **Markdown files are excluded from Ruff.** See Findings.
8. **mypy: strict, plus `warn_unreachable` and `ignore-without-code`**, two checks strict leaves out. Each Python project holds its own mypy configuration, since mypy finds it from the working directory.
9. **`uv … --locked`, not `--frozen`.** `--frozen` uses the lockfile without checking it; `--locked` fails when the lockfile no longer matches `pyproject.toml`, which is what pnpm's `--frozen-lockfile` does. Promoted: ADR-0035, sentence and sample corrected.
10. **Native Windows is refused by the setup task's `run_windows`**, which mise runs in place of `run` there: a few `echo` lines and `exit 1`. Alternative: a Python script detecting the platform, with unit tests; it would need uv, Python and the dependencies installed before it could refuse. Approved by the owner on 2026-12-08. Promoted: ADR-0035's sample.
11. **mise's automatic install stays on** (see Findings). Turning it off would let a command run with an older uv after a version bump.
12. **`min_version` in `mise.toml`**, set to the mise version the Windows workflow uses: an older mise that does not know `run_windows` would install on native Windows instead of refusing.

## What was tried

- **One `.python-version` at the repository root.** uv ignored it for `--project scripts` and took the machine's Python 3.15. The file moved to `scripts/`.
- **Running `ruff format` on the repository as it was.** It wanted to rewrite two decision records (see Findings).

## Findings

- **uv reads `.python-version` from the project's own folder**, not from a parent outside the project. There will be one file per Python project; `test_every_python_version_file_holds_the_same_exact_version` keeps them equal. ADR-0012 now says so.
- **Ruff 0.17 formats the Python samples inside Markdown files.** The samples of the decision records are aligned by hand; `extend-exclude = ["*.md"]` is the documented way to leave them alone.
- **mise installs every missing pinned tool before it runs a task** (seen on Linux, on a fresh clone with an empty tool folder; the documentation does not say it). On Windows the refusal is therefore expected after the download of uv, and before any interpreter or dependency. The Windows run will confirm it.
- **Half of the tests passed before any configuration existed** (26 of 52): six faults are already in Ruff's default rules, and the version tests passed because the pins were exact from the start. These tests guard against a later regression; they were not seen failing in the first run. The version test was then seen failing on a deliberate fault (below).
- **`TID251` reports the import line and attribute access by full name**, not a bare name used after `from loguru import logger`. The import line is enough: the library cannot be used without it.
- **A manual workflow can only be started once its file is on the default branch.**

## Open points

- **The refusal was seen on Windows after the merge**: [run 48100631106](https://github.com/powy/snacky-scaffolding/actions/runs/48100631106) on a `windows-latest` runner. mise downloaded uv 0.13.13, the five lines were printed on standard output, the task failed, and no dependency was installed.
- **No CI job runs `lint`, `typecheck` or `test:unit` yet**, and no hook either: the new rules are enforced by nobody until those arrive. zizmor has not checked the new workflow.
- ADR-0036's hook sample runs `uv run ruff` from `backend/` and `packages/auth/`, which supposes a Ruff installed in each project. Settled with the hooks: one job for every staged Python file.
- Three points need a change to the approved tests: a fault for `W`, `UP` and `B`; the limit cases of complexity 10 and five arguments (today a lower limit would pass); `!` in the list of characters `cmd` interprets.
- No `mise.lock` yet: mise verifies uv's checksum and attestation at download, but the checksum is not committed. To decide with the dependency updates (ADR-0038). Renovate will also need a rule for the mise version written in the workflow.

## Verification
`mise run lint`, `typecheck` and `test:unit` pass (52 tests). Review: three blocking findings accepted and corrected (the `S603` exception was too wide; "one fault per rule" was not true of the base families; the ADR-0013 correction said more than a correction may). Deliberate faults:

| Check | Fault | Result |
| --- | --- | --- |
| `mise run lint` (rules) | `print(number)` in a new file | `T201`, exit 1 |
| `mise run lint` (format) | `number*2` | "1 file would be reformatted", exit 1 |
| `mise run typecheck` | function without types | `no-untyped-def`, exit 1 |
| `mise run lint` with a stale lockfile | `ruff==0.17.5` in `pyproject.toml`, lockfile untouched | "The lockfile at `uv.lock` needs to be updated, but `--locked` was provided", exit 1 |
| Exact versions | `uv = "0.13"` in `mise.toml` | `test_every_mise_tool_is_pinned_to_an_exact_version` fails: `{'uv': '0.13'}` |
| Ruff rules asked by a record, mypy checks | one fault each, kept in `scripts/tests/` | 26 tests failed before the configuration was written, 0 after |
| Fresh clone, empty tool folder | — | `mise run setup` installs uv 0.13.13 and Python 3.14.10; the three commands pass |
