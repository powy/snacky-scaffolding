"""A git repository in a temporary folder, for the tests that run the real tools in it."""

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

# Fake, never a real credential: it only has the form of a GitHub token. Written in parts,
# so that this file itself holds nothing a scanner reports.
SCANNER_BAIT_START = "R8kqZ3vN1xW5tY7uB2"
SCANNER_BAIT_END = "mC4dF6gH9jL0pQsEaX"
SCANNER_BAIT = "ghp_" + SCANNER_BAIT_START + SCANNER_BAIT_END


@dataclass(frozen=True)
class Outcome:
    exit_code: int
    output: str


@dataclass(frozen=True)
class TemporaryRepository:
    folder: Path
    environment: dict[str, str]

    def run(self, *command: str) -> Outcome:
        program = shutil.which(command[0], path=self.environment["PATH"])
        assert program is not None, f"{command[0]} is not installed"
        completed = subprocess.run(
            [program, *command[1:]],
            cwd=self.folder,
            env=self.environment,
            capture_output=True,
            text=True,
            check=False,
        )
        return Outcome(completed.returncode, completed.stdout + completed.stderr)

    def git(self, *arguments: str) -> Outcome:
        return self.run("git", *arguments)

    def succeed(self, *command: str) -> str:
        outcome = self.run(*command)
        assert outcome.exit_code == 0, outcome.output
        return outcome.output

    def write(self, file_path: str, content: str) -> None:
        target = self.folder / file_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def read(self, file_path: str) -> str:
        return (self.folder / file_path).read_text(encoding="utf-8")

    def committed(self, file_path: str) -> str:
        return self.succeed("git", "show", f"HEAD:{file_path}")

    def commit_count(self) -> int:
        return int(self.succeed("git", "rev-list", "--count", "HEAD"))
