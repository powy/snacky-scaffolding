"""Two decision records never share a number (ADR-0005).

Two branches can each take the next free number; the second to merge must renumber.
"""

import re
import sys
from pathlib import Path

RECORD_FILE = re.compile(r"(?P<number>[0-9]{4})-.+\.md")


def records_sharing_a_number(file_names: list[str]) -> dict[str, list[str]]:
    """Return each number carried by several record files, with those files, sorted.

    A record file is named `NNNN-<slug>.md`; other files of the folder are ignored.
    """
    files_by_number: dict[str, list[str]] = {}
    for file_name in sorted(file_names):
        record = RECORD_FILE.fullmatch(file_name)
        if record is not None:
            files_by_number.setdefault(record["number"], []).append(file_name)
    return {number: files for number, files in files_by_number.items() if len(files) > 1}


def main(arguments: list[str]) -> int:
    """Check the records folder given as the only argument; return the exit code."""
    records_folder = Path(arguments[0])
    file_names = (
        [entry.name for entry in records_folder.iterdir()] if records_folder.is_dir() else []
    )
    if not any(RECORD_FILE.fullmatch(file_name) for file_name in file_names):
        # A folder without a record means the check read nothing: it must not pass.
        sys.stderr.write(f"record numbers: no decision record found in {records_folder}.\n")
        return 1
    shared_numbers = records_sharing_a_number(file_names)
    for number, files in shared_numbers.items():
        sys.stderr.write(
            f"record numbers: {number} is carried by {', '.join(files)}. Give the newer "
            "record the next free number (docs/adr/README.md).\n"
        )
    if shared_numbers:
        return 1
    sys.stdout.write("Every decision record has its own number.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
