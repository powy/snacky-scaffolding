"""The format of a pull request's title, description and report (ADR-0048).

The title and description become the merge commit on `main`. They are untrusted text: the
workflow passes them in environment variables, and nothing here runs or evaluates them.
"""

import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

# Renovate writes its own descriptions, with a generated-by footer (ADR-0038).
ACCOUNTS_EXEMPT_FROM_ATTRIBUTION = frozenset({"renovate[bot]"})


@dataclass(frozen=True)
class PullRequestText:
    """What a pull request says about itself, as GitHub gives it."""

    title: str
    description: str
    author: str


def problems_in_pull_request_text(text: PullRequestText) -> list[str]:
    """Return one sentence per rule the title and description break; none when they pass."""
    raise NotImplementedError


def report_paths_linked_in(description: str) -> list[str]:
    """Return every path under `docs/reports/` the description names, in order, once each."""
    raise NotImplementedError


def problems_in_report(report_path: str, report_text: str | None) -> list[str]:
    """Return what is wrong with a linked report; none when it follows the format.

    `report_path` is relative to the repository; `report_text` is the file's content, or
    `None` when the pull request holds no file at that path.
    """
    raise NotImplementedError


def main(environment: Mapping[str, str], repository_root: Path) -> int:
    """Check the pull request named by `TITLE`, `BODY` and `AUTHOR`; return the exit code.

    A missing variable is a failure: the check must never pass because it read nothing.
    """
    raise NotImplementedError


if __name__ == "__main__":
    import os

    sys.exit(main(os.environ, Path.cwd()))
