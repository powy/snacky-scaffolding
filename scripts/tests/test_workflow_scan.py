"""The pinned zizmor refuses the unsafe workflow forms the decision records name (ADR-0037, ADR-0078).

Each case is a small workflow holding one deliberate fault, scanned by the zizmor that
`mise.toml` pins; the test names the finding zizmor must report. A finding that stops
being reported after an upgrade fails here.
"""

import json
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

# `--offline`: the scan reads the files only, with no token and no network.
# `--pedantic`: at its default level zizmor stays silent on `permissions: write-all` in a
# workflow that runs on pull requests.
SCAN_OPTIONS = ["--offline", "--pedantic"]

SAFE_WORKFLOW = """\
name: Example

on:
  pull_request:

permissions:
  contents: read

concurrency:
  group: example-${{ github.ref }}
  cancel-in-progress: true

jobs:
  example:
    name: Example
    runs-on: ubuntu-24.04
    steps:
      - name: Check out
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - name: Print the title
        env:
          TITLE: ${{ github.event.pull_request.title }}
        run: echo "$TITLE"
"""

FAULTY_WORKFLOWS = [
    pytest.param(
        SAFE_WORKFLOW.replace(
            "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1",
            "actions/checkout@v7",
        ),
        "unpinned-uses",
        id="an action referenced by tag",
    ),
    pytest.param(
        SAFE_WORKFLOW.replace('echo "$TITLE"', 'echo "${{ github.event.pull_request.title }}"'),
        "template-injection",
        id="pull request text written inside a run block",
    ),
    pytest.param(
        SAFE_WORKFLOW.replace("permissions:\n  contents: read", "permissions: write-all"),
        "excessive-permissions",
        id="every permission granted",
    ),
    pytest.param(
        SAFE_WORKFLOW.replace("permissions:\n  contents: read\n\n", ""),
        "excessive-permissions",
        id="no permissions stated, so the repository's default applies",
    ),
    pytest.param(
        SAFE_WORKFLOW.replace("        with:\n          persist-credentials: false\n", ""),
        "artipacked",
        id="the token left in the checked-out repository",
    ),
    pytest.param(
        SAFE_WORKFLOW.replace("  pull_request:", "  pull_request_target:"),
        "dangerous-triggers",
        id="a trigger that gives secrets to code from a fork",
    ),
]


def reported_findings(tmp_path: Path, workflow: str) -> set[str]:
    zizmor = shutil.which("zizmor")
    assert zizmor is not None, "zizmor is not on the path; run the tests with `mise run test:unit`"
    workflow_file = tmp_path / ".github" / "workflows" / "example.yml"
    workflow_file.parent.mkdir(parents=True)
    workflow_file.write_text(workflow, encoding="utf-8")
    completed = subprocess.run(
        [zizmor, *SCAN_OPTIONS, "--no-progress", "--format", "json", str(workflow_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.stdout, completed.stderr
    return {
        str(finding["ident"]) for finding in json.loads(completed.stdout) if not finding["ignored"]
    }


@pytest.mark.parametrize(("workflow", "expected_finding"), FAULTY_WORKFLOWS)
def test_an_unsafe_form_is_reported(tmp_path: Path, workflow: str, expected_finding: str) -> None:
    assert reported_findings(tmp_path, workflow) == {expected_finding}


def test_a_safe_workflow_is_not_reported(tmp_path: Path) -> None:
    assert reported_findings(tmp_path, SAFE_WORKFLOW) == set()


def test_the_lint_command_scans_the_workflows(repository_root: Path) -> None:
    mise_configuration = tomllib.loads((repository_root / "mise.toml").read_text(encoding="utf-8"))

    lint_commands = [str(command) for command in mise_configuration["tasks"]["lint"]["run"]]

    scans = [command for command in lint_commands if command.startswith("zizmor ")]
    assert len(scans) == 1, lint_commands
    assert scans[0].split()[-1] == ".github"
    assert set(SCAN_OPTIONS) <= set(scans[0].split())


def test_no_workflow_silences_a_finding_in_a_comment(repository_root: Path) -> None:
    # An exception goes in the tool's exception file, with its reason and expiry date
    # (ADR-0078); a `zizmor: ignore` comment has neither.
    silencing_files = [
        str(workflow_file.relative_to(repository_root))
        for workflow_file in sorted((repository_root / ".github").rglob("*.y*ml"))
        if "zizmor: ignore" in workflow_file.read_text(encoding="utf-8")
    ]

    assert silencing_files == []
