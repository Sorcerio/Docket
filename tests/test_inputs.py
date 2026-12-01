"""
Input Tests

Cover the checks applied to values a caller supplied, which neither shell may be trusted to have made.
"""

# MARK: Imports

from pathlib import Path

import pytest

from docket.core.errors import EmptyValueError, OutputPathError
from docket.core.inputs import requireInsideRoot, requireText, requireWritableFile, writeFile

# MARK: Tests


@pytest.mark.parametrize("value", ["Skirmish setup", " padded ", "0"])
def testTextPasses(value: str) -> None:
    """
    Anything carrying a character survives unchanged, including surrounding whitespace, since trimming is not this check's job.

    value: The value under test.
    """

    assert requireText(value, "title") == value


@pytest.mark.parametrize("value", ["", " ", "\t", "\n"])
def testEmptyTextIsRefused(value: str) -> None:
    """
    Whitespace is as unusable as nothing, so both are refused rather than written and left to render as a blank cell.

    value: The value under test.
    """

    with pytest.raises(EmptyValueError) as raised:
        requireText(value, "title")

    # The message names the field, since a caller passing several values needs to know which one was empty.
    assert "title" in str(raised.value)


def testWritableFileAcceptsANewPath(tmp_path: Path) -> None:
    """
    A destination whose parent does not exist yet is accepted, because writing it creates the tree.
    """

    target: Path = tmp_path / "nested" / "graph.mmd"

    assert requireWritableFile(str(target), "--output path") == target


def testWritableFileRefusesAnEmptyPath() -> None:
    """
    An empty path resolves to the working directory, which is how this reached the filesystem as a directory write before.
    """

    with pytest.raises(EmptyValueError):
        requireWritableFile("", "--output path")


def testWritableFileRefusesADirectory(tmp_path: Path) -> None:
    """
    A directory can never be opened as a file, and saying so beats the operating system's own message for it.
    """

    with pytest.raises(OutputPathError) as raised:
        requireWritableFile(str(tmp_path), "--output path")

    assert "is a directory" in str(raised.value)


def testWriteFileWritesTheTree(tmp_path: Path) -> None:
    """
    The parent tree is created on the way, so a destination nested under nothing still lands.
    """

    target: Path = tmp_path / "nested" / "deeper" / "graph.mmd"

    assert writeFile(target, "graph TD\n", "--output path") == target
    assert target.read_text(encoding="utf-8") == "graph TD\n"


def testWriteFileTranslatesARefusal(tmp_path: Path) -> None:
    """
    A refusal the checks could not predict still has to arrive as a docket error, since a traceback is not a message.
    """

    # A path whose parent is an existing file cannot be created, and no prior check rejects it.
    blocker: Path = tmp_path / "blocker"
    blocker.write_text("not a directory", encoding="utf-8")

    with pytest.raises(OutputPathError):
        writeFile(blocker / "graph.mmd", "graph TD\n", "--output path")


def testInsideRootReadsARelativePathAgainstTheRoot(tmp_path: Path) -> None:
    """
    A relative destination means the same file wherever the process happens to be running.
    """

    assert requireInsideRoot("docs/plan.md", tmp_path, "output path") == (tmp_path / "docs" / "plan.md").resolve()


def testInsideRootAcceptsAnAbsolutePathInsideTheRoot(tmp_path: Path) -> None:
    """
    The boundary is the directory rather than the spelling, so an absolute path inside it passes.
    """

    target: Path = tmp_path / "plan.md"

    assert requireInsideRoot(str(target), tmp_path, "output path") == target.resolve()


def testInsideRootAcceptsATraversalThatStaysInside(tmp_path: Path) -> None:
    """
    A `..` segment is judged by where it lands, so one that steps out and back in is no different from the direct path.
    """

    assert requireInsideRoot(f"../{tmp_path.name}/plan.md", tmp_path, "output path") == (tmp_path / "plan.md").resolve()


@pytest.mark.parametrize("path", ["../escaped.md", "docs/../../escaped.md"])
def testInsideRootRefusesATraversalOut(tmp_path: Path, path: str) -> None:
    """
    A `..` segment that lands outside the root is refused, however contained its spelling looks.

    path: The destination under test.
    """

    with pytest.raises(OutputPathError) as raised:
        requireInsideRoot(path, tmp_path / "repo", "output path")

    assert "outside the repository" in str(raised.value)


def testInsideRootRefusesAnAbsolutePathOutside(tmp_path: Path) -> None:
    """
    An absolute destination is held to the same boundary as a relative one.
    """

    with pytest.raises(OutputPathError):
        requireInsideRoot(str(tmp_path / "escaped.md"), tmp_path / "repo", "output path")


def testInsideRootRefusesAnEmptyPath(tmp_path: Path) -> None:
    """
    An empty path would resolve to the root itself, which is a directory and never a document.
    """

    with pytest.raises(EmptyValueError):
        requireInsideRoot("", tmp_path, "output path")
