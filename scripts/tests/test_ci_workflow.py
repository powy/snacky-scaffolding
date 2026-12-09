"""The CI workflow is wired to the plan and to the single required check (ADR-0037).

The decisions are taken by `repo_checks.ci_plan` and `repo_checks.ci_verdict`, which have
their own tests; these tests keep the workflow from bypassing them: a job added without
its condition, or left out of what the final check depends on, fails here.
"""

from pathlib import Path
from typing import Any

import pytest
import yaml

from repo_checks.ci_plan import ALL_JOBS
from repo_checks.ci_verdict import PLANNING_JOB

FINAL_CHECK = "checks"


def workflow_files(repository_root: Path) -> list[Path]:
    return sorted((repository_root / ".github" / "workflows").glob("*.yml"))


def read_workflow(workflow_file: Path) -> dict[Any, Any]:
    workflow = yaml.safe_load(workflow_file.read_text(encoding="utf-8"))
    assert isinstance(workflow, dict)
    return workflow


def names_in(needs: object) -> set[str]:
    """Return the job names of a `needs` value, which GitHub accepts as a name or a list."""
    if isinstance(needs, str):
        return {needs}
    assert isinstance(needs, list)
    return {str(name) for name in needs}


@pytest.fixture
def ci_jobs(repository_root: Path) -> dict[str, dict[str, Any]]:
    workflow = read_workflow(repository_root / ".github" / "workflows" / "ci.yml")
    jobs = workflow["jobs"]
    assert isinstance(jobs, dict)
    return jobs


def test_the_workflow_runs_on_pull_requests(repository_root: Path) -> None:
    workflow = read_workflow(repository_root / ".github" / "workflows" / "ci.yml")

    # YAML reads the key `on` as the boolean true.
    triggers = workflow[True]

    assert set(triggers) == {"pull_request"}


def test_the_workflow_holds_the_planned_jobs_and_its_own_two(
    ci_jobs: dict[str, dict[str, Any]],
) -> None:
    assert set(ci_jobs) == ALL_JOBS | {PLANNING_JOB, FINAL_CHECK}


@pytest.mark.parametrize("job_name", sorted(ALL_JOBS))
def test_a_planned_job_starts_only_when_the_plan_lists_it(
    ci_jobs: dict[str, dict[str, Any]], job_name: str
) -> None:
    job = ci_jobs[job_name]

    assert names_in(job["needs"]) == {PLANNING_JOB}
    assert job["if"] == (
        f"${{{{ contains(fromJSON(needs.{PLANNING_JOB}.outputs.jobs), '{job_name}') }}}}"
    )


def test_the_planning_job_always_runs(ci_jobs: dict[str, dict[str, Any]]) -> None:
    planning_job = ci_jobs[PLANNING_JOB]

    assert "if" not in planning_job
    assert "needs" not in planning_job


def test_the_final_check_always_runs_and_depends_on_every_other_job(
    ci_jobs: dict[str, dict[str, Any]],
) -> None:
    final_check = ci_jobs[FINAL_CHECK]

    # Without `always()`, GitHub skips the check when a job it depends on fails, and a
    # skipped required check counts as passed.
    assert final_check["if"] == "${{ always() }}"
    assert names_in(final_check["needs"]) == set(ci_jobs) - {FINAL_CHECK}


def test_the_final_check_reads_the_results_and_the_plan_from_github(
    ci_jobs: dict[str, dict[str, Any]],
) -> None:
    steps_reading_the_results = [
        step for step in ci_jobs[FINAL_CHECK]["steps"] if "NEEDS" in step.get("env", {})
    ]

    assert len(steps_reading_the_results) == 1
    assert steps_reading_the_results[0]["env"] == {
        "NEEDS": "${{ toJSON(needs) }}",
        "JOBS": f"${{{{ needs.{PLANNING_JOB}.outputs.jobs }}}}",
    }
    assert "repo_checks.ci_verdict" in steps_reading_the_results[0]["run"]


def test_every_workflow_asks_for_read_access_only(repository_root: Path) -> None:
    permissions_by_workflow = {
        workflow_file.name: read_workflow(workflow_file).get("permissions")
        for workflow_file in workflow_files(repository_root)
    }

    assert permissions_by_workflow, "no workflow found"
    assert set(permissions_by_workflow) >= {"ci.yml"}
    wider_permissions = {
        name: permissions
        for name, permissions in permissions_by_workflow.items()
        if permissions != {"contents": "read"}
    }
    assert wider_permissions == {}


def test_no_job_widens_its_own_permissions(repository_root: Path) -> None:
    jobs_with_permissions = [
        f"{workflow_file.name}: {job_name}"
        for workflow_file in workflow_files(repository_root)
        for job_name, job in read_workflow(workflow_file)["jobs"].items()
        if "permissions" in job
    ]

    assert jobs_with_permissions == []


def test_every_job_names_its_runner_image_by_version(repository_root: Path) -> None:
    # `ubuntu-latest` moves to a new image on GitHub's schedule, not on the project's.
    runner_by_job = {
        f"{workflow_file.name}: {job_name}": str(job["runs-on"])
        for workflow_file in workflow_files(repository_root)
        for job_name, job in read_workflow(workflow_file)["jobs"].items()
    }

    assert runner_by_job
    moving_runners = {
        job: runner for job, runner in runner_by_job.items() if runner.endswith("-latest")
    }
    assert moving_runners == {}
