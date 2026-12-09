"""Throwaway, never merged: passes on its own branch, fails once combined with the pull
request that adds a section to the report of the merge queue."""

from pathlib import Path


def test_the_report_has_no_section_on_what_was_set_on_github(repository_root: Path) -> None:
    report = repository_root / "docs" / "reports" / "2026-12-09-0658Z_none_merge-queue.md"

    assert "## Set on GitHub after the merge" not in report.read_text(encoding="utf-8")
