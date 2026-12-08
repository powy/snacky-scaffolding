"""mypy runs in strict mode on this project, with two checks strict leaves out (ADR-0014).

Each case is a small file holding one deliberate fault, checked with the project's own
configuration; the test names the error code mypy must report on it.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

FAULTY_CODE = [
    pytest.param(
        "def double(number):\n    return number * 2\n",
        {"no-untyped-def"},
        id="function without types (strict)",
    ),
    pytest.param(
        "def first_item(items: list) -> object:\n    return items[0]\n",
        {"type-arg"},
        id="generic type without its parameter (strict)",
    ),
    pytest.param(
        "def describe(number: int) -> str:\n"
        "    if isinstance(number, int):\n"
        '        return "a number"\n'
        '    return "something else"\n',
        {"unreachable"},
        id="unreachable code",
    ),
    pytest.param(
        'LIMIT: int = "three"  # type: ignore\n',
        {"ignore-without-code"},
        id="type error silenced without its code",
    ),
]


def reported_error_codes(repository_root: Path, folder: Path, source: str) -> set[str]:
    checked_file = folder / "example.py"
    checked_file.write_text(source, encoding="utf-8")
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "mypy",
            "--output",
            "json",
            "--cache-dir",
            str(folder / "mypy-cache"),
            str(checked_file),
        ],
        capture_output=True,
        text=True,
        # mypy finds its configuration from the working directory: the project's own.
        cwd=repository_root / "scripts",
        check=False,
    )
    assert completed.returncode in {0, 1}, completed.stdout + completed.stderr
    reported_lines = [line for line in completed.stdout.splitlines() if line.strip()]
    return {str(json.loads(line)["code"]) for line in reported_lines}


@pytest.mark.parametrize(("source", "expected_codes"), FAULTY_CODE)
def test_a_fault_is_reported_with_its_error_code(
    repository_root: Path, tmp_path: Path, source: str, expected_codes: set[str]
) -> None:
    assert reported_error_codes(repository_root, tmp_path, source) == expected_codes


def test_typed_code_is_not_reported(repository_root: Path, tmp_path: Path) -> None:
    source = "def double(number: int) -> int:\n    return number * 2\n"

    assert reported_error_codes(repository_root, tmp_path, source) == set()
