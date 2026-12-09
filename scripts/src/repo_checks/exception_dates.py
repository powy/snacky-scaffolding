"""Every exception to a security scan has a reason and an expiry date (ADR-0078).

Two files hold exceptions: the secret scanner's ignore file, a plain list where the date
goes in a comment of a fixed form, and the dependency scanner's configuration, which has
fields for both. An exception that is past, or has no date, fails the check.
"""

import sys
from datetime import UTC, date, datetime

# The secret scanner reads the first of these it finds (ADR-0092).
SECRET_EXCEPTION_FILES = (".betterleaksignore", ".gitleaksignore")
DEPENDENCY_EXCEPTION_FILE = "osv-scanner.toml"


def problems_in_secret_exceptions(ignore_file_text: str, today: date) -> list[str]:
    """Return what is wrong with the exceptions of the secret scanner; none when all hold.

    Each entry is a fingerprint line, and the line just above it must read
    `# expires YYYY-MM-DD: <reason>`.
    """
    raise NotImplementedError


def problems_in_dependency_exceptions(configuration_text: str, today: date) -> list[str]:
    """Return what is wrong with the exceptions of the dependency scanner; none when all hold.

    An ignored vulnerability, and an override that ignores a package, its vulnerabilities
    or its license, need `reason` and `effectiveUntil`. An override that only states a
    package's real license is a correction of data, not an exception: it needs a reason.
    """
    raise NotImplementedError


def main(arguments: list[str], today: date) -> int:
    """Check the exception files of the repository given as the only argument."""
    raise NotImplementedError


if __name__ == "__main__":
    # The clock is read here, at the edge: the checks above receive the date.
    sys.exit(main(sys.argv[1:], datetime.now(UTC).date()))
