"""Deliberate faults for a throwaway proof. Never merge this file."""

import hashlib
import tempfile


def password_digest(password: str) -> str:
    return hashlib.md5(password.encode()).hexdigest()  # noqa: S324


def scratch_file_name() -> str:
    return tempfile.mktemp()  # noqa: S306
