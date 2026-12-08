"""The format of a commit message (ADR-0048), checked by the `commit-msg` hook (ADR-0036)."""

import re
import sys
from pathlib import Path

TITLE = re.compile(
    r"(feat|fix|refactor|perf|test|docs|build|ci|chore|revert)"
    r"(\([a-z0-9][a-z0-9-]*\))?!?: (?P<summary>\S.*)"
)
GENERIC_SUMMARIES = frozenset(
    {
        "fix",
        "fixes",
        "update",
        "updates",
        "change",
        "changes",
        "wip",
        "feedback",
        "fix tests",
        "address review",
        "initialization",
    }
)
TOOL_ATTRIBUTION = re.compile(
    r"co-authored-by:.*(claude|anthropic|copilot|cursor|codex|openai|gemini|devin)"
    r"|generated (with|by) .*(claude|copilot|cursor|codex|chatgpt|gemini|devin)",
    re.IGNORECASE,
)
# Git writes these itself for a merge and for a revert: they need no justification.
WRITTEN_BY_GIT = re.compile(
    r'Merge (branch|branches|remote-tracking branch|tag|commit) |Revert "|Reapply "'
)
# With `git commit -v`, Git adds this line and the staged diff under it; neither is recorded.
CUT_LINE = " ------------------------ >8 ------------------------"

TITLE_PROBLEM = (
    "The title must look like 'type(scope): what changes', for example "
    "'fix(auth): expire sessions on password change'. "
    "Types: feat fix refactor perf test docs build ci chore revert."
)
GENERIC_PROBLEM = (
    "The title is generic: say what was wrong and how it is corrected, "
    "so the history tells what each commit changed."
)
BLANK_LINE_PROBLEM = "Leave a blank line between the title and the body."
BODY_PROBLEM = "Add a body: what changes and why it is needed."
ATTRIBUTION_PROBLEM = (
    "Remove the tool attribution line (Co-Authored-By for a tool, 'Generated with…')."
)


def problems_in_commit_message(message: str) -> list[str]:
    """Return one sentence per rule the message breaks; an empty list when it follows them all.

    `message` is the text Git is about to record, comment lines included.
    """
    lines = _lines_git_records(message)
    title = lines[0] if lines else ""
    problems: list[str] = []
    if not WRITTEN_BY_GIT.match(title):
        problems.extend(_title_and_body_problems(title, lines[1:]))
    if TOOL_ATTRIBUTION.search("\n".join(lines)):
        problems.append(ATTRIBUTION_PROBLEM)
    return problems


def _lines_git_records(message: str) -> list[str]:
    """Drop what Git removes after the hook: the diff of `-v`, comments, leading blank lines.

    Known limit: a line starting with `#` is dropped even when Git would keep it
    (`git commit -m`), and a custom comment character is not read.
    """
    recorded_lines: list[str] = []
    for line in message.splitlines():
        if line.endswith(CUT_LINE):
            break
        if not line.startswith("#"):
            recorded_lines.append(line)
    first_text_line = next(
        (index for index, line in enumerate(recorded_lines) if line.strip()), len(recorded_lines)
    )
    return recorded_lines[first_text_line:]


def _title_and_body_problems(title: str, lines_after_title: list[str]) -> list[str]:
    problems: list[str] = []
    conventional_title = TITLE.fullmatch(title)
    if conventional_title is None:
        problems.append(TITLE_PROBLEM)
    elif conventional_title["summary"].strip().rstrip(".").lower() in GENERIC_SUMMARIES:
        problems.append(GENERIC_PROBLEM)
    if not any(line.strip() for line in lines_after_title):
        problems.append(BODY_PROBLEM)
    elif lines_after_title[0].strip():
        problems.append(BLANK_LINE_PROBLEM)
    return problems


def main(arguments: list[str]) -> int:
    """Check the message file Git gives the hook; print the problems and return the exit code."""
    message = Path(arguments[0]).read_text(encoding="utf-8")
    problems = problems_in_commit_message(message)
    for problem in problems:
        sys.stderr.write(f"commit message: {problem}\n")
    if problems:
        sys.stderr.write("See CONTRIBUTING.md, section Commits.\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
