"""Shared fixtures for the tests of the repository's checks and tool configuration."""

from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def repository_root() -> Path:
    return Path(__file__).resolve().parents[2]
