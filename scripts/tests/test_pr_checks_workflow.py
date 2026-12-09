"""The pull request workflow runs the repository's own tested check (ADR-0048).

The title, description and author are untrusted text: they reach the check through
environment variables only (ADR-0037).
"""

from pathlib import Path
from typing import Any

import pytest
from workflows import read_workflow


@pytest.fixture
def pr_checks_workflow(repository_root: Path) -> dict[Any, Any]:
    return read_workflow(repository_root / ".github" / "workflows" / "pr-checks.yml")


@pytest.fixture
def pr_text_job(pr_checks_workflow: dict[Any, Any]) -> dict[str, Any]:
    job = pr_checks_workflow["jobs"]["pr-text"]
    assert isinstance(job, dict)
    return job


def commands_of(job: dict[str, Any]) -> list[str]:
    return [str(step["run"]) for step in job["steps"] if "run" in step]


def test_the_text_check_runs_the_tested_module(pr_text_job: dict[str, Any]) -> None:
    assert any("python -m repo_checks.pr_text" in command for command in commands_of(pr_text_job))


def test_the_text_check_starts_whatever_the_pull_request_changes(
    pr_checks_workflow: dict[Any, Any],
) -> None:
    # PyYAML reads the key `on` as the boolean True.
    trigger = pr_checks_workflow[True]["pull_request"]

    assert "paths" not in trigger
    assert "paths-ignore" not in trigger
    # `edited`: a new title or description is checked again.
    assert set(trigger["types"]) == {"opened", "edited", "synchronize", "reopened"}


def test_untrusted_text_reaches_the_check_through_the_environment(
    pr_text_job: dict[str, Any],
) -> None:
    steps_reading_the_text = [
        step for step in pr_text_job["steps"] if "repo_checks.pr_text" in str(step.get("run", ""))
    ]

    assert len(steps_reading_the_text) == 1
    assert steps_reading_the_text[0]["env"] == {
        "TITLE": "${{ github.event.pull_request.title }}",
        "BODY": "${{ github.event.pull_request.body }}",
        "AUTHOR": "${{ github.event.pull_request.user.login }}",
    }


def test_no_command_of_the_job_holds_an_expression(pr_text_job: dict[str, Any]) -> None:
    assert all("${{" not in command for command in commands_of(pr_text_job))
