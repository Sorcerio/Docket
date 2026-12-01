"""
Editor Tests

Cover how the CLI decides on an editor, reads its command, and launches it, without ever waiting on a real one.
"""

# MARK: Imports

from pathlib import Path
from typing import Callable

import pytest

from docket.cli.editor import FALLBACK_EDITOR_POSIX, FALLBACK_EDITOR_WINDOWS, FALLBACK_SOURCE, openInEditor, resolveEditor, splitEditorCommand
from docket.core.errors import EditorError

from conftest import EDITED_MARKER

# MARK: Tests


def testVisualWinsOverEditor() -> None:
    """
    `VISUAL` names the editor a person prefers whenever one can run, so it is honored ahead of `EDITOR`.
    """

    assert resolveEditor({"VISUAL": "code --wait", "EDITOR": "nano"}, isWindows=False) == ("code --wait", "$VISUAL")


def testEditorIsUsedWithoutVisual() -> None:
    """
    `EDITOR` alone is enough.
    """

    assert resolveEditor({"EDITOR": "nano"}, isWindows=False) == ("nano", "$EDITOR")


@pytest.mark.parametrize("blank", ["", " ", "\t"])
def testABlankVariableIsTreatedAsUnset(blank: str) -> None:
    """
    A variable set to nothing names no editor, so the next one is consulted rather than launching nothing.

    blank: The empty value under test.
    """

    assert resolveEditor({"VISUAL": blank, "EDITOR": "nano"}, isWindows=False) == ("nano", "$EDITOR")


@pytest.mark.parametrize(("isWindows", "expected"), [(True, FALLBACK_EDITOR_WINDOWS), (False, FALLBACK_EDITOR_POSIX)])
def testThePlatformDefaultIsTheFallback(isWindows: bool, expected: str) -> None:
    """
    With no variable set, each platform falls back to the editor it always ships.

    isWindows: Whether to resolve as Windows.
    expected: The fallback that platform should get.
    """

    assert resolveEditor({}, isWindows=isWindows) == (expected, FALLBACK_SOURCE)


@pytest.mark.parametrize(
    ("editor", "expected"),
    [
        ("vim", ["vim"]),
        ("code --wait", ["code", "--wait"]),
        ("'/opt/My Editor/edit' -n", ["/opt/My Editor/edit", "-n"]),
        ('"/opt/My Editor/edit" -n', ["/opt/My Editor/edit", "-n"]),
    ],
)
def testPosixSplittingHonorsQuotes(editor: str, expected: list[str]) -> None:
    """
    A POSIX editor string splits the way a shell would split it.

    editor: The editor string under test.
    expected: The command and arguments it should become.
    """

    assert splitEditorCommand(editor, "$EDITOR", isWindows=False) == expected


@pytest.mark.parametrize(
    ("editor", "expected"),
    [
        ("notepad", ["notepad"]),
        ("code --wait", ["code", "--wait"]),
        ('"C:\\Program Files\\Notepad++\\notepad++.exe" -multiInst -nosession', ["C:\\Program Files\\Notepad++\\notepad++.exe", "-multiInst", "-nosession"]),
        ("C:\\Tools\\edit.exe", ["C:\\Tools\\edit.exe"]),
    ],
)
def testWindowsSplittingKeepsBackslashes(editor: str, expected: list[str]) -> None:
    """
    A Windows path keeps its backslashes and loses only the quotes that grouped it.

    editor: The editor string under test.
    expected: The command and arguments it should become.
    """

    assert splitEditorCommand(editor, "$EDITOR", isWindows=True) == expected


@pytest.mark.parametrize("isWindows", [True, False])
def testAnUnbalancedQuoteIsRefused(isWindows: bool) -> None:
    """
    A string that cannot be split is named as a quoting problem rather than launched as whatever it happens to split into.

    isWindows: Whether to split by Windows rules.
    """

    with pytest.raises(EditorError) as raised:
        splitEditorCommand('"/opt/edit -n', "$EDITOR", isWindows=isWindows)

    assert "$EDITOR" in str(raised.value)
    assert "quoting" in str(raised.value)


@pytest.mark.parametrize("isWindows", [True, False])
def testAnEditorOfOnlyQuotesIsRefused(isWindows: bool) -> None:
    """
    An editor string that splits into an empty command names nothing to launch.

    isWindows: Whether to split by Windows rules.
    """

    with pytest.raises(EditorError) as raised:
        splitEditorCommand('""', "$VISUAL", isWindows=isWindows)

    assert "names no command" in str(raised.value)


def testTheEditorReceivesTheFileAndIsWaitedOn(tmp_path: Path, fakeEditor: Callable[[int], str]) -> None:
    """
    The file is handed to the editor last, after the editor's own arguments, and the call returns only once the editor has finished with it.
    """

    target: Path = tmp_path / "ticket.md"
    target.write_text("", encoding="utf-8")

    openInEditor(target, {"EDITOR": fakeEditor(0)})

    assert EDITED_MARKER in target.read_text(encoding="utf-8")


def testAMissingEditorIsNamed(tmp_path: Path) -> None:
    """
    An editor that is not on the path is named, along with the variable that asked for it.
    """

    with pytest.raises(EditorError) as raised:
        openInEditor(tmp_path / "ticket.md", {"VISUAL": "docket-no-such-editor --wait"})

    assert "docket-no-such-editor" in str(raised.value)
    assert "$VISUAL" in str(raised.value)


def testAFailingEditorIsReported(tmp_path: Path, fakeEditor: Callable[[int], str]) -> None:
    """
    An editor reporting a failure is not quietly taken as a finished edit.
    """

    target: Path = tmp_path / "ticket.md"
    target.write_text("", encoding="utf-8")

    with pytest.raises(EditorError) as raised:
        openInEditor(target, {"EDITOR": fakeEditor(3)})

    assert "status 3" in str(raised.value)
