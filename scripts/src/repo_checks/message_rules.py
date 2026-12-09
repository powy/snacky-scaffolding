"""The rules a commit message and a pull request share (ADR-0048).

One place, so the `commit-msg` hook and the pull request check cannot drift apart.
"""

import re

# The scope is a feature's folder name, which may hold an underscore.
TITLE = re.compile(
    r"(feat|fix|refactor|perf|test|docs|build|ci|chore|revert)"
    r"(\([a-z0-9][a-z0-9-]*\))?!?: (?P<summary>\S.*)"
)
# A tool's signature is a line of its own: a sentence that only mentions a tool passes.
TOOL_ATTRIBUTION = re.compile(
    r"co-authored-by:.*(claude|anthropic|copilot|cursor|codex|openai|gemini|devin)"
    r"|generated (with|by) .*(claude|copilot|cursor|codex|chatgpt|gemini|devin)",
    re.IGNORECASE,
)
