"""The format of a commit message (ADR-0048), checked by the `commit-msg` hook (ADR-0036)."""

import sys


def problems_in_commit_message(message: str) -> list[str]:
    """Return one sentence per rule the message breaks; an empty list when it follows them all.

    `message` is the text Git is about to record, comment lines included.
    """
    raise NotImplementedError


def main(arguments: list[str]) -> int:
    """Check the message file Git gives the hook; print the problems and return the exit code."""
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
