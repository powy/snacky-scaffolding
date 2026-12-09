"""Two decision records never share a number (ADR-0005).

Two branches can each take the next free number; the second to merge must renumber.
"""

import sys


def records_sharing_a_number(file_names: list[str]) -> dict[str, list[str]]:
    """Return each number carried by several record files, with those files, sorted.

    A record file is named `NNNN-<slug>.md`; other files of the folder are ignored.
    """
    raise NotImplementedError


def main(arguments: list[str]) -> int:
    """Check the records folder given as the only argument; return the exit code."""
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
