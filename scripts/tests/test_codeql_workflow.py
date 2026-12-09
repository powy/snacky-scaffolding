"""CodeQL, the deeper code analysis of a public repository (ADR-0078).

A workflow of the repository runs it, so that pull requests from forks are analyzed too.
Its job is the only one that may write anything: it sends its results to GitHub's code
scanning. In exchange, it runs nothing but the checkout and the analysis itself.
"""

import json
import re
from pathlib import Path
from typing import Any

import pytest
from workflows import read_workflow

CODEQL_ACTION = re.compile(r"github/codeql-action/(?P<part>init|analyze)@(?P<commit>[0-9a-f]{40})")
# The languages the repository holds today; JavaScript and TypeScript come with the frontend.
LANGUAGES = {"actions", "python"}


@pytest.fixture(scope="module")
def codeql_workflow(repository_root: Path) -> dict[Any, Any]:
    return read_workflow(repository_root / ".github" / "workflows" / "codeql.yml")


@pytest.fixture(scope="module")
def analysis_job(codeql_workflow: dict[Any, Any]) -> dict[str, Any]:
    jobs = codeql_workflow["jobs"]
    assert set(jobs) == {"analyze"}
    job = jobs["analyze"]
    assert isinstance(job, dict)
    return job


def test_every_pull_request_is_analyzed_whatever_it_changes(
    codeql_workflow: dict[Any, Any],
) -> None:
    # PyYAML reads the key `on` as the boolean true.
    triggers = codeql_workflow[True]

    # No path filter: the merge rule waits for the results of every pull request.
    assert "pull_request" in triggers
    assert not triggers["pull_request"]


def test_the_default_branch_is_analyzed_at_each_merge_and_each_week(
    codeql_workflow: dict[Any, Any],
) -> None:
    triggers = codeql_workflow[True]

    # A pull request's alerts are the ones its base branch does not have; a query added
    # by a new version of CodeQL is run on code that did not change.
    assert triggers["push"] == {"branches": ["main"]}
    assert len(triggers["schedule"]) == 1
    assert set(triggers) == {"pull_request", "push", "schedule"}


def test_the_job_may_send_its_results_and_nothing_else(analysis_job: dict[str, Any]) -> None:
    assert analysis_job["permissions"] == {"contents": "read", "security-events": "write"}


def test_the_job_runs_nothing_but_the_checkout_and_the_analysis(
    analysis_job: dict[str, Any],
) -> None:
    # A job that may write must not run a command, a script or the code it analyzes.
    steps = analysis_job["steps"]

    assert all("run" not in step for step in steps)
    assert [step["uses"].split("@")[0] for step in steps] == [
        "actions/checkout",
        "github/codeql-action/init",
        "github/codeql-action/analyze",
    ]
    assert steps[0]["with"]["persist-credentials"] is False
    assert "secrets." not in json.dumps(analysis_job)


def test_the_two_parts_of_the_action_are_pinned_to_the_same_commit(
    analysis_job: dict[str, Any],
) -> None:
    pins = [CODEQL_ACTION.fullmatch(step["uses"]) for step in analysis_job["steps"][1:]]

    assert all(pins)
    assert len({pin["commit"] for pin in pins if pin}) == 1


def test_each_language_of_the_repository_is_analyzed_without_building_it(
    analysis_job: dict[str, Any],
) -> None:
    assert set(analysis_job["strategy"]["matrix"]["language"]) == LANGUAGES
    # One language that fails must not hide the result of the other.
    assert analysis_job["strategy"]["fail-fast"] is False
    initialization = analysis_job["steps"][1]["with"]
    assert initialization["languages"] == "${{ matrix.language }}"
    assert initialization["build-mode"] == "none"


def test_an_alert_of_any_severity_blocks_the_merge_for_everyone(repository_root: Path) -> None:
    ruleset_file = repository_root / ".github" / "rulesets" / "main-code-scanning.json"
    ruleset = json.loads(ruleset_file.read_text(encoding="utf-8"))

    assert ruleset["target"] == "branch"
    assert ruleset["enforcement"] == "active"
    assert ruleset["conditions"] == {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}}
    # Nobody is exempt, the merge queue included: it merges what a person sent to it, and
    # that person may not have looked at the alerts.
    assert ruleset["bypass_actors"] == []
    assert ruleset["rules"] == [
        {
            "type": "code_scanning",
            "parameters": {
                "code_scanning_tools": [
                    {
                        "tool": "CodeQL",
                        "alerts_threshold": "all",
                        "security_alerts_threshold": "all",
                    }
                ]
            },
        }
    ]
