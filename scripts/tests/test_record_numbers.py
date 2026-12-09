"""Two decision records never share a number (ADR-0005).

Two branches can each take the next free number: the check makes the second one renumber.
"""

from pathlib import Path

import pytest

from repo_checks.record_numbers import main, records_sharing_a_number


def test_records_with_different_numbers_pass() -> None:
    file_names = ["0001-repository-layout.md", "0003-code-organization.md", "0093-queue-entry.md"]

    assert records_sharing_a_number(file_names) == {}


def test_two_records_with_the_same_number_are_reported() -> None:
    file_names = [
        "0094-rate-limits.md",
        "0001-repository-layout.md",
        "0094-avatar-storage.md",
    ]

    assert records_sharing_a_number(file_names) == {
        "0094": ["0094-avatar-storage.md", "0094-rate-limits.md"]
    }


def test_every_shared_number_is_reported() -> None:
    file_names = ["0010-a.md", "0010-b.md", "0010-c.md", "0020-d.md", "0020-e.md", "0030-f.md"]

    assert records_sharing_a_number(file_names) == {
        "0010": ["0010-a.md", "0010-b.md", "0010-c.md"],
        "0020": ["0020-d.md", "0020-e.md"],
    }


def test_files_that_are_not_records_are_ignored() -> None:
    file_names = ["README.md", "_template.md", "changelog.md", "0001-repository-layout.md"]

    assert records_sharing_a_number(file_names) == {}


def test_the_records_of_this_repository_have_one_number_each(repository_root: Path) -> None:
    assert main([str(repository_root / "docs" / "adr")]) == 0


def test_the_command_refuses_a_folder_with_a_shared_number(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "0094-rate-limits.md").write_text("# ADR-0094\n", encoding="utf-8")
    (tmp_path / "0094-avatar-storage.md").write_text("# ADR-0094\n", encoding="utf-8")

    exit_code = main([str(tmp_path)])

    assert exit_code == 1
    error = capsys.readouterr().err
    assert "0094-avatar-storage.md" in error
    assert "0094-rate-limits.md" in error


def test_the_command_fails_on_a_folder_without_any_record(tmp_path: Path) -> None:
    # An empty or wrong folder means the check read nothing: it must not pass.
    assert main([str(tmp_path)]) == 1
