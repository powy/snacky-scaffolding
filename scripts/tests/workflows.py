"""Reading the repository's GitHub Actions workflows, for the tests that check them."""

from pathlib import Path
from typing import Any

import yaml


def workflow_files(repository_root: Path) -> list[Path]:
    """Return every workflow; GitHub runs both `.yml` and `.yaml` files."""
    workflows_folder = repository_root / ".github" / "workflows"
    return sorted([*workflows_folder.glob("*.yml"), *workflows_folder.glob("*.yaml")])


def read_workflow(workflow_file: Path) -> dict[Any, Any]:
    workflow = yaml.safe_load(workflow_file.read_text(encoding="utf-8"))
    assert isinstance(workflow, dict)
    return workflow
