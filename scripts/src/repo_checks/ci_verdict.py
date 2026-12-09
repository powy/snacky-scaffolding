"""The result of the single required check, from the results of the other jobs (ADR-0037).

GitHub counts a skipped or canceled job as a success for a job that depends on it. This
check does not: every job must have succeeded, or have been skipped because the change
did not need it.
"""

import os
import sys

# The job that lists the jobs to run. It always runs, and nothing is known without it.
PLANNING_JOB = "changes"


def problems_in_job_results(
    result_by_job: dict[str, str], jobs_the_change_needs: frozenset[str]
) -> list[str]:
    """Return one sentence per job whose result does not allow a merge; none means green.

    `result_by_job` holds GitHub's result for each job the check depends on: `success`,
    `failure`, `cancelled` or `skipped`.
    """
    raise NotImplementedError


def main(environment: dict[str, str]) -> int:
    """Read `NEEDS` (GitHub's `needs` context as JSON) and `JOBS` (the planned jobs as a
    JSON list) from the environment; print the problems and return the exit code.

    Text that cannot be read as these two values is a problem, never a pass.
    """
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main(dict(os.environ)))
