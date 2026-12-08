# build(tooling): add the git hooks, the commit message check and the secret scan

- **Task ID:** 2026-12-08-1602Z_none_git-hooks
- **Spec / slice:** none
- **Ticket:** none
- **PR:** base: main
- **Feature flag:** none

## Context
The repository had commands but nothing ran them at commit time. This pull request adds the hooks of ADR-0036: Ruff and the secret scan before a commit, the message format when it is written, mypy before a push. While reading the scanner's documentation, Gitleaks turned out to be frozen; the owner chose its successor.

## Decisions made during the work

1. **Betterleaks replaces Gitleaks.** Decided by the owner on 2026-12-09: Betterleaks is the successor of Gitleaks, whose development has stopped. Version 1 is pinned, since version 2 is a release candidate that removes the options the hook uses. Promoted: ADR-0092.
2. **One Ruff job for every staged Python file**, run from the root with the Ruff of `scripts/`. ADR-0036's sample had one job per project, each with its own Ruff; the repository has one Ruff and one rule file. Promoted: ADR-0036, sample corrected.
3. **`scripts/` is an installable package** (`src/repo_checks`, build backend `uv_build`), so the hook runs the check as `python -m repo_checks.commit_message`. Alternative: a script path and `PYTHONPATH`, which every later check would have to repeat.
4. **The message check returns every problem at once**, as a list of sentences; the hook prints them. A function that stops at the first problem makes the author commit three times.
5. **`fixup!` and `squash!` titles are refused.** ADR-0048 lets through only what Git writes for a merge and a revert. They are still checked for tool attribution.
6. **A body is any line after the title.** A message whose body is only a reference (`Refs: #142`) passes: telling a reference from an explanation needs rules ADR-0048 does not give, and it leaves that judgment to the author and the reviewer.
7. **Hooks call `uv run --locked`**, like the commands: a stale lockfile stops a commit instead of being rewritten by a hook.

## What was tried

- **A fake AWS access key as the test's secret.** Betterleaks does not report an access key identifier alone, without its secret key. The test uses a string with the form of a GitHub token, written in two parts so the test file itself holds nothing a scanner reports.
- **Hook tests sharing the environment the tests run in** (`UV_PROJECT_ENVIRONMENT`), to save time. uv re-installed the package there from the temporary folder, so a test run left the real environment pointing at a deleted path. Each temporary repository now gets its own environment from uv's cache, in the same time. This changed the fixture of an approved test, with the owner's agreement.

## Findings

- **The check ADR-0036 asks for passes on lefthook 2.3.2**: with a file holding a staged fixable fault and an unstaged change, the fix is committed, and the unstaged change is neither committed nor lost. lefthook's documentation does not describe this case; `test_a_fix_does_not_pull_unstaged_changes_into_the_commit` keeps it checked.
- **Betterleaks 1 does not load a configuration file found in the repository** unless asked (`--unsafe-auto-load-config`); the default rules are used.
- **Ruff run from the root did not know `repo_checks` was the repository's own package** and wanted its import sorted as a third party. `src = ["scripts/src"]` in `ruff.toml` says where the packages are.
- **Ruff's rule against partial program paths (`S607`) applies to the tests**: they find `git` and `lefthook` with `shutil.which` instead of naming them.
- The hooks take about 100 ms on a commit of this repository.

## Open points

- CI does not run these checks yet, and a hook can be skipped: until then nothing enforces them.
- `pre-push` checks the types of `scripts/` only; each later Python project adds its job.
- Betterleaks version 2 will need its own change: new command for staged changes, new ignore file format (ADR-0092).
- Carried from the earlier tooling report, still to decide: faults for the `W`, `UP` and `B` families, the limit cases of complexity and argument count, and `!` in the list of characters `cmd` interprets.

## Verification
To fill after the checks and the review.
