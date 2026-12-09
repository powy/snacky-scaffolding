"""Every exception to a security scan has a reason and an expiry date (ADR-0078).

Two files hold exceptions: the secret scanner's ignore file, a plain list where the date
goes in a comment of a fixed form, and the dependency scanner's configuration, which has
fields for both. An exception that is past, or has no date, fails the check.
"""

import re
import sys
import tomllib
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

# The secret scanner reads the first of these it finds (ADR-0092).
SECRET_EXCEPTION_FILES = (".betterleaksignore", ".gitleaksignore")
DEPENDENCY_EXCEPTION_FILE = "osv-scanner.toml"

DATED_COMMENT = re.compile(r"# expires (?P<expiry>[0-9]{4}-[0-9]{2}-[0-9]{2}): \S.*")
# The keys by which an override ignores something, instead of stating a license.
IGNORING_KEYS = (("ignore",), ("vulnerability", "ignore"), ("license", "ignore"))


def problems_in_secret_exceptions(ignore_file_text: str, today: date) -> list[str]:
    """Return what is wrong with the exceptions of the secret scanner; none when all hold.

    Each entry is a fingerprint line, and the line just above it must read
    `# expires YYYY-MM-DD: <reason>`.
    """
    lines = ignore_file_text.splitlines()
    problems: list[str] = []
    for index, line in enumerate(lines):
        fingerprint = line.strip()
        if not fingerprint or fingerprint.startswith("#"):
            continue
        line_above = lines[index - 1] if index > 0 else ""
        dated_comment = DATED_COMMENT.fullmatch(line_above.strip())
        expiry = _date_written_as(dated_comment["expiry"]) if dated_comment else None
        if expiry is None:
            problems.append(
                f"{fingerprint}: the line above must read '# expires YYYY-MM-DD: <reason>'."
            )
        elif expiry < today:
            problems.append(f"{fingerprint}: the exception expired on {expiry.isoformat()}.")
    return problems


def _date_written_as(text: str) -> date | None:
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def problems_in_dependency_exceptions(configuration_text: str, today: date) -> list[str]:
    """Return what is wrong with the exceptions of the dependency scanner; none when all hold.

    An ignored vulnerability, and an override that ignores a package, its vulnerabilities
    or its license, need `reason` and `effectiveUntil`. An override that only states a
    package's real license is a correction of data, not an exception: it needs a reason.
    """
    try:
        configuration = tomllib.loads(configuration_text)
    except tomllib.TOMLDecodeError as error:
        return [f"the file cannot be read as TOML: {error}."]
    problems: list[str] = []
    for ignored in _entries(configuration, "IgnoredVulns"):
        name = str(ignored.get("id", "an ignored vulnerability without id"))
        problems.extend(_problems_in_entry(name, ignored, today, needs_a_date=True))
    for override in _entries(configuration, "PackageOverrides"):
        name = str(override.get("name", "an override without name"))
        ignores_something = any(_value_at(override, keys) is True for keys in IGNORING_KEYS)
        problems.extend(_problems_in_entry(name, override, today, needs_a_date=ignores_something))
    return problems


def _entries(configuration: dict[str, Any], table_name: str) -> list[dict[str, Any]]:
    entries = configuration.get(table_name, [])
    if not isinstance(entries, list):
        return []
    return [entry for entry in entries if isinstance(entry, dict)]


def _value_at(entry: dict[str, Any], keys: tuple[str, ...]) -> object:
    value: object = entry
    for key in keys:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def _problems_in_entry(
    name: str, entry: dict[str, Any], today: date, *, needs_a_date: bool
) -> list[str]:
    problems: list[str] = []
    reason = entry.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        problems.append(f"{name}: add a reason.")
    expiry = entry.get("effectiveUntil")
    if isinstance(expiry, datetime):
        expiry = expiry.date()
    if isinstance(expiry, date):
        if expiry < today:
            problems.append(f"{name}: the exception expired on {expiry.isoformat()}.")
    elif needs_a_date or expiry is not None:
        problems.append(f"{name}: add effectiveUntil = YYYY-MM-DD, a date and not a text.")
    return problems


def main(arguments: list[str], today: date) -> int:
    """Check the exception files of the repository given as the only argument."""
    if len(arguments) != 1:
        sys.stderr.write("exception dates: give the repository's folder as the only argument.\n")
        return 1
    repository_root = Path(arguments[0])
    problems: list[str] = []
    for file_name in SECRET_EXCEPTION_FILES:
        text = _text_of(repository_root / file_name)
        if text is not None:
            problems.extend(
                f"{file_name}: {problem}" for problem in problems_in_secret_exceptions(text, today)
            )
    text = _text_of(repository_root / DEPENDENCY_EXCEPTION_FILE)
    if text is not None:
        problems.extend(
            f"{DEPENDENCY_EXCEPTION_FILE}: {problem}"
            for problem in problems_in_dependency_exceptions(text, today)
        )
    for problem in problems:
        # `::error::` shows the sentence on the pull request's page, not only in the log.
        sys.stderr.write(f"::error::exception dates: {problem}\n")
    if problems:
        sys.stderr.write("See ADR-0078, blocking policy.\n")
        return 1
    sys.stdout.write("Every exception to a security scan has a reason and a date not yet past.\n")
    return 0


def _text_of(exception_file: Path) -> str | None:
    if not exception_file.is_file():
        return None
    return exception_file.read_text(encoding="utf-8-sig", errors="replace")


if __name__ == "__main__":
    # The clock is read here, at the edge: the checks above receive the date.
    sys.exit(main(sys.argv[1:], datetime.now(UTC).date()))
