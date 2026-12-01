"""
Test Fixtures

Shared fixtures building throwaway consumer repositories on disk.
"""

# MARK: Imports

import sys
from pathlib import Path
from typing import Callable

import pytest

from docket.core.config import Config, loadConfig
from docket.core.store import Store

# MARK: Constants

# A configuration carrying comments and a deliberately non-alphabetical key order, so round-trip tests have something to lose.
SAMPLE_CONFIG: str = """\
# Docket configuration for the test repository.
root = "docs/tickets"
todoDir = "todo"
doneDir = "done"
defaultPriority = 2
maxPriority = 4

[keys]
# The engine itself.
CORE = "tactical-sim core"
GEN = "map generation"
HEAD = "Godot frontend and seam"
# The strategic layer is a distinct area.
META = "campaign and progression"
"""

# How wide `rich` renders during tests, in columns.
CONSOLE_WIDTH: str = "400" # Avoids word wraps

# What the stand-in editor appends to the file it is handed, so a test can tell the editor really reached it.
EDITED_MARKER: str = "Edited by the stand-in editor."

# The stand-in editor itself. It exits with the status named first, and either appends the marker to the file named last or, told to wipe it, replaces the whole file with the marker. That is everything a test needs from an editor without one ever waiting on a person.
FAKE_EDITOR_SOURCE: str = f"""import sys

with open(sys.argv[-1], "w" if sys.argv[2] == "wipe" else "a", encoding="utf-8") as handle:
    handle.write({EDITED_MARKER!r} + "\\n")

sys.exit(int(sys.argv[1]))
"""

# MARK: Fixtures


@pytest.fixture(autouse=True)
def fixedConsoleWidth(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Pin the width `rich` renders to for every test.

    Captured output is not a terminal, so `rich` falls back to eighty columns and wraps. Several messages embed a temporary path whose length differs by platform, which moves where that wrap lands and can split a phrase an assertion is looking for across two lines. Pinning the width makes rendered output identical everywhere.

    monkeypatch: The pytest-provided environment patcher.
    """

    monkeypatch.setenv("COLUMNS", CONSOLE_WIDTH)


@pytest.fixture
def repoDir(tmp_path: Path) -> Path:
    """
    Build a directory that looks like a deployed consumer repository.

    tmp_path: The pytest-provided temporary directory.

    Returns the repository root.
    """

    # A `.git` entry marks the boundary the configuration walk must stop at.
    (tmp_path / ".git").mkdir()

    # Lay out the ticket directories the store expects.
    (tmp_path / "docs" / "tickets" / "todo").mkdir(parents=True)
    (tmp_path / "docs" / "tickets" / "done").mkdir(parents=True)

    # Write the configuration with its comments intact.
    (tmp_path / ".docket.toml").write_text(SAMPLE_CONFIG, encoding="utf-8", newline="\n")

    return tmp_path


@pytest.fixture
def config(repoDir: Path) -> Config:
    """
    Load the configuration from a throwaway repository.

    repoDir: The repository root fixture.

    Returns the loaded `Config`.
    """

    return loadConfig(repoDir / ".docket.toml")


@pytest.fixture
def store(config: Config) -> Store:
    """
    Build a store over a throwaway repository.

    config: The configuration fixture.

    Returns the store.
    """

    return Store(config)


@pytest.fixture
def editedMarker() -> str:
    """
    Provide what the stand-in editor appends, so a test can tell the editor really reached a file without importing from this module.

    Returns the marker text.
    """

    return EDITED_MARKER


@pytest.fixture
def fakeEditor(tmp_path: Path) -> Callable[..., str]:
    """
    Write a stand-in editor and build the editor strings that launch it.

    The string quotes both paths the way a person would quote an editor living under `Program Files`, so every launch also exercises the splitting of a quoted command.

    tmp_path: The pytest-provided temporary directory.

    Returns a function taking the exit status the editor should report and whether it should wipe the file, and returning the editor string for `$EDITOR`.
    """

    script: Path = tmp_path / "fakeEditor.py"
    script.write_text(FAKE_EDITOR_SOURCE, encoding="utf-8")

    def build(exitCode: int = 0, wipe: bool = False) -> str:
        return f'"{sys.executable}" "{script}" {exitCode} {"wipe" if wipe else "append"}'

    return build
