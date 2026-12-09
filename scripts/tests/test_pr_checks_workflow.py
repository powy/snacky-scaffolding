"""The pull request workflow runs the repository's own tested checks (ADR-0048).

The title, description and author are untrusted text: they reach the checks through
environment variables only (ADR-0037).
"""

from pathlib import Path
from typing import Any

import pytest
from workflows import read_workflow


@pytest.fixture
def text_check(repository_root: Path) -> dict[str, Any]:
    workflow = read_workflow(repository_root / ".github" / "workflows" / "pr-checks.yml")
    job = workflow["jobs"]["pr-text"]
    assert isinstance(job, dict)
    return job


def commands_of(job: dict[str, Any]) -> list[str]:
    return [str(step["run"]) for step in job["steps"] if "run" in step]


def test_the_text_check_runs_the_tested_module(text_check: dict[str, Any]) -> None:
    assert any("python -m repo_checks.pr_text" in command for command in commands_of(text_check))


def test_the_record_number_check_runs_on_every_pull_request(text_check: dict[str, Any]) -> None:
    # This workflow starts whatever the change touches, documents included.
    assert any(
        "python -m repo_checks.record_numbers docs/adr" in command
        for command in commands_of(text_check)
    )


def test_untrusted_text_reaches_the_check_through_the_environment(
    text_check: dict[str, Any],
) -> None:
    steps_reading_the_text = [
        step for step in text_check["steps"] if "repo_checks.pr_text" in str(step.get("run", ""))
    ]

    assert len(steps_reading_the_text) == 1
    assert steps_reading_the_text[0]["env"] == {
        "TITLE": "${{ github.event.pull_request.title }}",
        "BODY": "${{ github.event.pull_request.body }}",
        "AUTHOR": "${{ github.event.pull_request.user.login }}",
    }


def test_no_command_of_the_workflow_holds_an_expression(text_check: dict[str, Any]) -> None:
    assert all("${{" not in command for command in commands_of(text_check))
