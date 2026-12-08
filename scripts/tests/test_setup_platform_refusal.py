"""`mise run setup` refuses native Windows before installing anything (ADR-0088).

On native Windows, mise runs a task's `run_windows` instead of its `run`, so the refusal
needs no interpreter and no detection code of ours. These tests keep the refusal and its
message in place; the refusal itself is seen on a Windows runner, started by hand.
"""

import tomllib
from pathlib import Path

CHARACTERS_THE_WINDOWS_SHELL_INTERPRETS = frozenset('&|<>^%"()!')


def setup_commands_on_windows(repository_root: Path) -> list[str]:
    mise_configuration = tomllib.loads((repository_root / "mise.toml").read_text(encoding="utf-8"))
    commands = mise_configuration["tasks"]["setup"].get("run_windows", [])
    assert isinstance(commands, list)
    return [str(command) for command in commands]


def test_setup_on_windows_ends_by_failing(repository_root: Path) -> None:
    commands = setup_commands_on_windows(repository_root)

    assert commands, "the setup task has no Windows variant, so it would install on native Windows"
    assert commands[-1] == "exit 1"


def test_setup_on_windows_only_prints_before_failing(repository_root: Path) -> None:
    commands_before_the_failure = setup_commands_on_windows(repository_root)[:-1]

    assert commands_before_the_failure
    assert all(command.startswith("echo ") for command in commands_before_the_failure)


def test_the_refusal_says_what_to_do_and_why(repository_root: Path) -> None:
    message = " ".join(setup_commands_on_windows(repository_root))

    assert "does not run on native Windows" in message
    assert "WSL 2" in message
    assert "psycopg" in message
    assert "docs/adr/0088-development-platforms.md" in message


def test_the_refusal_holds_no_character_the_windows_shell_interprets(repository_root: Path) -> None:
    printed_lines = [
        command.removeprefix("echo ") for command in setup_commands_on_windows(repository_root)[:-1]
    ]

    assert printed_lines
    lines_with_interpreted_characters = [
        line for line in printed_lines if CHARACTERS_THE_WINDOWS_SHELL_INTERPRETS.intersection(line)
    ]
    assert lines_with_interpreted_characters == []
