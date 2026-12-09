"""The single required check is green only when every job the change needs succeeded (ADR-0037).

GitHub lets a job run after a skipped or canceled one as if it had succeeded. The check
reads each result itself: a failed or canceled job, and a job skipped although the change
needed it, each make it fail.
"""

import json

import pytest

from repo_checks.ci_verdict import main, problems_in_job_results

EVERY_JOB = frozenset({"lint", "typecheck", "unit"})


def test_every_needed_job_succeeded() -> None:
    result_by_job = {
        "changes": "success",
        "lint": "success",
        "typecheck": "success",
        "unit": "success",
    }

    assert problems_in_job_results(result_by_job, EVERY_JOB) == []


def test_a_change_to_documents_skips_every_job_and_passes() -> None:
    result_by_job = {
        "changes": "success",
        "lint": "skipped",
        "typecheck": "skipped",
        "unit": "skipped",
    }

    assert problems_in_job_results(result_by_job, frozenset()) == []


def test_a_job_the_change_does_not_need_may_be_skipped() -> None:
    result_by_job = {
        "changes": "success",
        "lint": "success",
        "typecheck": "skipped",
        "unit": "skipped",
    }

    assert problems_in_job_results(result_by_job, frozenset({"lint"})) == []


@pytest.mark.parametrize("result", ["failure", "cancelled", "skipped"])
def test_a_needed_job_that_did_not_succeed_fails_the_check(result: str) -> None:
    result_by_job = {
        "changes": "success",
        "lint": "success",
        "typecheck": result,
        "unit": "success",
    }

    problems = problems_in_job_results(result_by_job, EVERY_JOB)

    assert len(problems) == 1
    assert "typecheck" in problems[0]
    assert result in problems[0]


@pytest.mark.parametrize("result", ["failure", "cancelled"])
def test_a_job_the_change_does_not_need_still_fails_the_check_when_it_ran_and_failed(
    result: str,
) -> None:
    result_by_job = {
        "changes": "success",
        "lint": "success",
        "typecheck": result,
        "unit": "skipped",
    }

    problems = problems_in_job_results(result_by_job, frozenset({"lint"}))

    assert len(problems) == 1
    assert "typecheck" in problems[0]


@pytest.mark.parametrize("result", ["failure", "cancelled", "skipped"])
def test_nothing_is_green_when_the_planning_job_did_not_succeed(result: str) -> None:
    result_by_job = {
        "changes": result,
        "lint": "skipped",
        "typecheck": "skipped",
        "unit": "skipped",
    }

    problems = problems_in_job_results(result_by_job, frozenset())

    assert len(problems) == 1
    assert "changes" in problems[0]


def test_a_needed_job_the_check_does_not_depend_on_fails_the_check() -> None:
    # The workflow forgot to list the job in the check's `needs`: its result is unknown.
    result_by_job = {"changes": "success", "lint": "success", "typecheck": "success"}

    problems = problems_in_job_results(result_by_job, EVERY_JOB)

    assert len(problems) == 1
    assert "unit" in problems[0]


def test_the_planning_job_missing_from_the_results_fails_the_check() -> None:
    problems = problems_in_job_results({"lint": "success"}, frozenset({"lint"}))

    assert len(problems) == 1
    assert "changes" in problems[0]


def test_a_result_github_does_not_document_fails_the_check() -> None:
    result_by_job = {"changes": "success", "lint": "neutral"}

    problems = problems_in_job_results(result_by_job, frozenset())

    assert len(problems) == 1
    assert "lint" in problems[0]


def test_every_problem_is_reported_at_once() -> None:
    result_by_job = {
        "changes": "success",
        "lint": "failure",
        "typecheck": "cancelled",
        "unit": "skipped",
    }

    assert len(problems_in_job_results(result_by_job, EVERY_JOB)) == 3


def needs_context(result_by_job: dict[str, str]) -> str:
    """Return GitHub's `needs` context as `toJSON(needs)` writes it."""
    return json.dumps(
        {job: {"result": result, "outputs": {}} for job, result in result_by_job.items()}
    )


def test_the_check_passes_from_the_values_github_gives() -> None:
    environment = {
        "NEEDS": needs_context({"changes": "success", "lint": "success"}),
        "JOBS": '["lint"]',
    }

    assert main(environment) == 0


def test_the_check_fails_from_the_values_github_gives(
    capsys: pytest.CaptureFixture[str],
) -> None:
    environment = {
        "NEEDS": needs_context({"changes": "success", "lint": "cancelled"}),
        "JOBS": '["lint"]',
    }

    assert main(environment) == 1
    assert "lint" in capsys.readouterr().err


@pytest.mark.parametrize(
    "environment",
    [
        pytest.param({}, id="no value"),
        pytest.param({"NEEDS": needs_context({"changes": "success"})}, id="no planned jobs"),
        pytest.param(
            {"NEEDS": needs_context({"changes": "success"}), "JOBS": ""},
            id="empty planned jobs, as when the planning job wrote nothing",
        ),
        pytest.param(
            {"NEEDS": needs_context({"changes": "success"}), "JOBS": "lint"},
            id="planned jobs that are not JSON",
        ),
        pytest.param(
            {"NEEDS": needs_context({"changes": "success"}), "JOBS": '{"lint": true}'},
            id="planned jobs that are not a list",
        ),
        pytest.param(
            {"NEEDS": needs_context({"changes": "success"}), "JOBS": "[1]"},
            id="a planned job that is not a name",
        ),
        pytest.param({"NEEDS": "", "JOBS": "[]"}, id="empty results"),
        pytest.param({"NEEDS": "[]", "JOBS": "[]"}, id="results that are not an object"),
        pytest.param(
            {"NEEDS": '{"changes": "success"}', "JOBS": "[]"},
            id="a job without its result field",
        ),
        pytest.param(
            {"NEEDS": '{"changes": {"result": 1}}', "JOBS": "[]"},
            id="a result that is not text",
        ),
    ],
)
def test_values_that_cannot_be_read_fail_the_check(environment: dict[str, str]) -> None:
    assert main(environment) == 1
