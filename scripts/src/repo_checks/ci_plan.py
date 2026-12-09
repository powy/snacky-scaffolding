"""Which CI jobs a change needs, from the paths it touches (ADR-0037).

The workflow starts each job only when it is listed here, and the final check reads the
same list to know which jobs had to run (`repo_checks.ci_verdict`).
"""

import sys

# Every job the workflow may start. The workflow's own two jobs (the one that calls this
# module, and the final check) always run and are not listed.
ALL_JOBS = frozenset({"lint", "typecheck", "unit"})


def jobs_for_changed_paths(changed_paths: list[str]) -> frozenset[str]:
    """Return the jobs a change to these paths needs; a path no rule knows needs them all."""
    raise NotImplementedError


def main(arguments: list[str], changed_paths_text: str) -> int:
    """Append `jobs=<JSON list>` to the output file GitHub gives the step.

    `arguments` holds that file's path; `changed_paths_text` holds the changed paths as
    `git diff --name-only -z` prints them, each ended by a NUL character.
    """
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], sys.stdin.read()))
