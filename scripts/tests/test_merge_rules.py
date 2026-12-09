"""`main` moves only through the merge queue, one merge commit per pull request (ADR-0043, ADR-0048).

Two files hold the rules: `.mergify.yml` for the queue, and `.github/rulesets/main.json`,
the ruleset of `main` as it is sent to GitHub. These tests keep the two files, and the
names of the checks they wait for, in step with the workflows.
"""

import json
from pathlib import Path
from typing import Any

import pytest
import yaml

# The checks a pull request needs before it can enter the queue or merge.
REQUIRED_CHECKS = {"checks", "pr-text"}
# GitHub's identifiers of the two applications the ruleset names.
GITHUB_ACTIONS_APPLICATION = 15368
MERGIFY_APPLICATION = 10562
QUEUE_BRANCH_PREFIX = "mergify/merge-queue/"


@pytest.fixture
def queue_configuration(repository_root: Path) -> dict[str, Any]:
    configuration = yaml.safe_load((repository_root / ".mergify.yml").read_text(encoding="utf-8"))
    assert isinstance(configuration, dict)
    return configuration


@pytest.fixture
def queue_rule(queue_configuration: dict[str, Any]) -> dict[str, Any]:
    queue_rules = queue_configuration["queue_rules"]
    assert len(queue_rules) == 1, "one queue: a second one could merge what the first refuses"
    rule = queue_rules[0]
    assert isinstance(rule, dict)
    return rule


@pytest.fixture
def ruleset(repository_root: Path) -> dict[str, Any]:
    ruleset_file = repository_root / ".github" / "rulesets" / "main.json"
    loaded = json.loads(ruleset_file.read_text(encoding="utf-8"))
    assert isinstance(loaded, dict)
    return loaded


def rule_of_type(ruleset: dict[str, Any], rule_type: str) -> dict[str, Any]:
    rules = [rule for rule in ruleset["rules"] if rule["type"] == rule_type]
    assert len(rules) == 1, f"the ruleset holds {len(rules)} rules of type {rule_type}"
    rule = rules[0]
    assert isinstance(rule, dict)
    return rule


def conditions(rule: dict[str, Any], name: str) -> set[str]:
    """Return a list of conditions without the spaces Mergify allows around `=`."""
    return {str(condition).replace(" ", "") for condition in rule[name]}


def job_names(repository_root: Path) -> set[str]:
    names: set[str] = set()
    for workflow_file in (repository_root / ".github" / "workflows").glob("*.y*ml"):
        workflow = yaml.safe_load(workflow_file.read_text(encoding="utf-8"))
        names |= {str(job.get("name", job_id)) for job_id, job in workflow["jobs"].items()}
    return names


def test_a_pull_request_enters_the_queue_only_with_the_label_and_green_checks(
    queue_rule: dict[str, Any],
) -> None:
    # The label is added by a person who has read the pull request (ADR-0043).
    assert conditions(queue_rule, "queue_conditions") == {
        "base=main",
        "label=queue",
        *(f"check-success={check}" for check in REQUIRED_CHECKS),
    }


def test_the_label_is_what_sends_a_pull_request_to_the_queue(
    queue_configuration: dict[str, Any],
) -> None:
    settings = queue_configuration["merge_protections_settings"]

    assert conditions(settings, "auto_merge_conditions") == {"label=queue"}


def test_the_queue_merges_only_when_the_combined_code_passes(
    queue_rule: dict[str, Any],
) -> None:
    # On the queue's draft the title is Mergify's own, so the text check is not asked again.
    assert conditions(queue_rule, "merge_conditions") == {"check-success=checks"}


def test_the_queue_writes_one_merge_commit_per_pull_request(
    queue_rule: dict[str, Any],
) -> None:
    assert queue_rule["merge_method"] == "merge"
    assert queue_rule["batch_size"] == 1
    # "<title> (#<number>)", then the description (ADR-0048).
    assert queue_rule["commit_message_format"] == {"title": "pr-title", "body": "pr-body"}


def test_the_queue_configuration_uses_no_key_mergify_is_removing(
    queue_configuration: dict[str, Any],
) -> None:
    assert "pull_request_rules" not in queue_configuration


def test_the_ruleset_applies_to_the_default_branch_and_is_enforced(
    ruleset: dict[str, Any],
) -> None:
    assert ruleset["target"] == "branch"
    assert ruleset["enforcement"] == "active"
    assert ruleset["conditions"] == {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}}


def test_the_ruleset_refuses_a_deletion_and_a_force_push(ruleset: dict[str, Any]) -> None:
    rule_types = {rule["type"] for rule in ruleset["rules"]}

    assert {"deletion", "non_fast_forward"} <= rule_types


def test_the_ruleset_asks_for_a_pull_request_merged_with_a_merge_commit(
    ruleset: dict[str, Any],
) -> None:
    parameters = rule_of_type(ruleset, "pull_request")["parameters"]

    assert parameters["allowed_merge_methods"] == ["merge"]
    # The author of a pull request cannot approve it, and every pull request has the same
    # author here: a required approval could never be given.
    assert parameters["required_approving_review_count"] == 0


def test_the_ruleset_requires_the_checks_from_github_actions_only(
    ruleset: dict[str, Any],
) -> None:
    parameters = rule_of_type(ruleset, "required_status_checks")["parameters"]

    # A check of the same name sent by another application could pass in its place.
    assert {
        (check["context"], check["integration_id"])
        for check in parameters["required_status_checks"]
    } == {(check, GITHUB_ACTIONS_APPLICATION) for check in REQUIRED_CHECKS}
    # The queue tests the combination; an up-to-date branch would serialize every merge.
    assert parameters["strict_required_status_checks_policy"] is False


def test_only_the_queue_is_exempt_from_the_ruleset(ruleset: dict[str, Any]) -> None:
    assert ruleset["bypass_actors"] == [
        {"actor_id": MERGIFY_APPLICATION, "actor_type": "Integration", "bypass_mode": "exempt"}
    ]


def test_every_required_check_is_a_job_of_a_workflow(repository_root: Path) -> None:
    assert job_names(repository_root) >= REQUIRED_CHECKS


def test_the_text_check_skips_the_drafts_of_the_queue(repository_root: Path) -> None:
    workflow = yaml.safe_load(
        (repository_root / ".github" / "workflows" / "pr-checks.yml").read_text(encoding="utf-8")
    )

    assert workflow["jobs"]["pr-text"]["if"] == (
        f"${{{{ !startsWith(github.head_ref, '{QUEUE_BRANCH_PREFIX}') }}}}"
    )
