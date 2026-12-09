"""A commit message has a Conventional Commits title and a body, and no tool attribution.

The rules are those of ADR-0048; merge and revert messages written by Git pass as they are.
"""

import pytest

from repo_checks.commit_message import problems_in_commit_message

BODY = "\n\nTwo concurrent requests could consume the same token.\n"
# What `git commit -v` adds under the message; Git records none of it.
DIFF_OF_VERBOSE_COMMIT = (
    "# ------------------------ >8 ------------------------\n"
    "# Do not modify or remove the line above.\n"
    "# Everything below it will be ignored.\n"
    "diff --git a/notes.txt b/notes.txt\n"
    "+Co-Authored-By: Claude <noreply@anthropic.com>\n"
)


@pytest.mark.parametrize(
    "message",
    [
        pytest.param(
            "fix(auth): prevent concurrent refresh token reuse" + BODY, id="type and scope"
        ),
        pytest.param("docs: describe the commit rules" + BODY, id="no scope"),
        pytest.param("feat(auth)!: drop the legacy session cookie" + BODY, id="breaking change"),
        pytest.param("build(deps-dev): update Ruff" + BODY, id="scope with a hyphen"),
        pytest.param(
            "fix(auth): prevent concurrent refresh token reuse" + BODY + "\nRefs: #142\n",
            id="body and a reference",
        ),
        pytest.param(
            "fix(auth): prevent concurrent refresh token reuse"
            + BODY
            + "# Please enter the commit message for your changes.\n# On branch main\n",
            id="Git's comment lines after the body",
        ),
        pytest.param("fix(tests): fix tests that depended on the clock" + BODY, id="says what"),
        pytest.param(
            "# This is a combination of 2 commits.\n# This is the 1st commit message:\n\n"
            "fix(auth): prevent concurrent refresh token reuse" + BODY,
            id="comment and blank lines before the title, as in a squash",
        ),
        pytest.param(
            "fix(auth): prevent concurrent refresh token reuse" + BODY + DIFF_OF_VERBOSE_COMMIT,
            id="the diff of `git commit -v`, holding attribution text",
        ),
    ],
)
def test_a_message_with_a_conventional_title_and_a_body_passes(message: str) -> None:
    assert problems_in_commit_message(message) == []


@pytest.mark.parametrize(
    "title",
    [
        pytest.param("prevent concurrent refresh token reuse", id="no type"),
        pytest.param("bugfix(auth): prevent token reuse", id="unknown type"),
        pytest.param("Fix(auth): prevent token reuse", id="type in capitals"),
        pytest.param("fix(Auth): prevent token reuse", id="scope in capitals"),
        pytest.param("fix(auth) prevent token reuse", id="no colon"),
        pytest.param("fix(auth):prevent token reuse", id="no space after the colon"),
        pytest.param("fix(auth): ", id="nothing after the colon"),
        pytest.param("fix(): prevent token reuse", id="empty scope"),
        pytest.param("fixup! fix(auth): prevent token reuse", id="fixup commit"),
        pytest.param("Merge the two settings loaders", id="hand-written title starting with Merge"),
    ],
)
def test_a_title_that_is_not_conventional_is_refused(title: str) -> None:
    problems = problems_in_commit_message(title + BODY)

    assert len(problems) == 1
    assert "type(scope): what changes" in problems[0]


@pytest.mark.parametrize(
    "summary",
    [
        "fix",
        "fixes",
        "updates",
        "changes",
        "WIP",
        "wip",
        "feedback",
        "fix tests",
        "address review",
        "initialization",
        "Updates.",
    ],
)
def test_a_generic_title_is_refused(summary: str) -> None:
    problems = problems_in_commit_message(f"fix(auth): {summary}" + BODY)

    assert len(problems) == 1
    assert "say what" in problems[0]


@pytest.mark.parametrize(
    "message",
    [
        pytest.param("fix(auth): prevent token reuse", id="title only"),
        pytest.param("fix(auth): prevent token reuse\n", id="title and a line end"),
        pytest.param("fix(auth): prevent token reuse\n\n\n", id="blank lines only"),
        pytest.param(
            "fix(auth): prevent token reuse\n\n# Please enter the commit message.\n",
            id="Git's comment lines only",
        ),
        pytest.param(
            "fix(auth): prevent token reuse\n" + DIFF_OF_VERBOSE_COMMIT,
            id="only the diff of `git commit -v`",
        ),
    ],
)
def test_a_message_without_a_body_is_refused(message: str) -> None:
    problems = problems_in_commit_message(message)

    assert len(problems) == 1
    assert "body" in problems[0]


def test_a_body_stuck_to_the_title_is_refused() -> None:
    message = "fix(auth): prevent token reuse\nTwo requests could consume the same token.\n"

    problems = problems_in_commit_message(message)

    assert len(problems) == 1
    assert "blank line" in problems[0]


@pytest.mark.parametrize(
    "attribution",
    [
        "Co-Authored-By: Claude <noreply@anthropic.com>",
        "co-authored-by: Copilot <copilot@github.com>",
        "Generated with Claude Code",
        "🤖 Generated with [Claude Code](https://claude.com/claude-code)",
        "Generated by Cursor",
    ],
)
def test_a_tool_attribution_line_is_refused(attribution: str) -> None:
    message = "fix(auth): prevent concurrent refresh token reuse" + BODY + "\n" + attribution + "\n"

    problems = problems_in_commit_message(message)

    assert len(problems) == 1
    assert "attribution" in problems[0]


def test_a_person_credited_as_co_author_passes() -> None:
    message = (
        "fix(auth): prevent concurrent refresh token reuse"
        + BODY
        + "\nCo-Authored-By: Ada Lovelace <ada@example.org>\n"
    )

    assert problems_in_commit_message(message) == []


def test_every_broken_rule_is_reported_at_once() -> None:
    problems = problems_in_commit_message("WIP\n\nGenerated with Claude Code\n")

    assert len(problems) == 2


@pytest.mark.parametrize(
    "message",
    [
        pytest.param("Merge branch 'main' into feat/12-full-refund\n", id="merge of a branch"),
        pytest.param(
            "Merge remote-tracking branch 'origin/main' into fix/session-expiry\n",
            id="merge of a remote branch",
        ),
        pytest.param(
            "Merge branch 'main' into feat/12-full-refund\n\n# Conflicts:\n#\tREADME.md\n",
            id="merge with conflicts",
        ),
        pytest.param(
            'Revert "fix(auth): prevent concurrent refresh token reuse"\n\n'
            "This reverts commit 5ebb4a91041c88b291ff087881cc91146ba9887d.\n",
            id="revert",
        ),
        pytest.param(
            'Reapply "fix(auth): prevent concurrent refresh token reuse"\n\n'
            "This reverts commit 363b319f0a2d4c1e8b7a6f5d4c3b2a1908f7e6d5.\n",
            id="revert of a revert",
        ),
    ],
)
def test_a_merge_or_revert_message_written_by_git_passes(message: str) -> None:
    assert problems_in_commit_message(message) == []


def test_a_merge_message_with_a_tool_attribution_is_still_refused() -> None:
    message = "Merge branch 'main' into feat/12-full-refund\n\nGenerated with Claude Code\n"

    problems = problems_in_commit_message(message)

    assert len(problems) == 1
    assert "attribution" in problems[0]


def test_a_scope_with_an_underscore_passes() -> None:
    # The scope is a feature's folder name (ADR-0048), and a Python package may hold one.
    message = (
        "feat(refund_limits): cap a refund at the payment's amount\n\nA refund could exceed it.\n"
    )

    assert problems_in_commit_message(message) == []


@pytest.mark.parametrize(
    "body",
    [
        "The API client is generated by the build; Codex and Cursor read it like any file.",
        "Tests now cover text generated with a template, as Copilot's review asked.",
    ],
)
def test_a_body_that_only_mentions_a_tool_passes(body: str) -> None:
    # A tool's signature is a line of its own; a sentence about a tool is not one.
    assert (
        problems_in_commit_message(f"docs(agents): describe the generated client\n\n{body}\n") == []
    )
