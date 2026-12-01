"""
Docket CLI Editor

Opens a file in the text editor a person has configured for their terminal.

This is a CLI concern alone. An agent edits a ticket through the MCP tools rather than through an editor, so nothing here belongs to the core.
"""

# MARK: Imports

import os
import shlex
import shutil
import subprocess
from pathlib import Path
from typing import Mapping, Optional

from docket.core.errors import EditorError

# MARK: Constants

# The environment variables naming an editor, in the order they are honored. `VISUAL` comes first because it names the fuller editor a person wants whenever one can run, which is the convention git and most Unix tools follow.
EDITOR_VARIABLES: tuple[str, ...] = ("VISUAL", "EDITOR")

# The editor used when no variable names one. Windows always ships Notepad, and POSIX guarantees `vi`, which is also git's default.
FALLBACK_EDITOR_WINDOWS: str = "notepad"
FALLBACK_EDITOR_POSIX: str = "vi"

# How the fallback is named when a message has to say where the editor came from.
FALLBACK_SOURCE: str = "the platform default"

# The characters that may wrap a token in an editor string read in Windows mode.
_QUOTES: str = "\"'"

# MARK: Functions


def resolveEditor(environ: Optional[Mapping[str, str]] = None, isWindows: Optional[bool] = None) -> tuple[str, str]:
    """
    Decide which editor to launch, and where that choice came from.

    A variable that is set to nothing or to whitespace is treated as unset, since it names no editor and launching it could only fail.

    Args:
        environ: The environment to read, defaulting to `os.environ`.
        isWindows: Whether to use the Windows fallback, defaulting to whether this is Windows.

    Returns:
        The editor string as written, and its source for naming in a message, for example `$EDITOR`.
    """

    environment: Mapping[str, str] = os.environ if environ is None else environ
    windows: bool = os.name == "nt" if isWindows is None else isWindows

    # Take the first variable that actually names something.
    for variable in EDITOR_VARIABLES:
        value: str = environment.get(variable, "").strip()

        if value:
            return value, f"${variable}"

    return (FALLBACK_EDITOR_WINDOWS if windows else FALLBACK_EDITOR_POSIX), FALLBACK_SOURCE


def splitEditorCommand(editor: str, source: str, isWindows: Optional[bool] = None) -> list[str]:
    """
    Split an editor string into the command and the arguments it carries, such as `code --wait`.

    POSIX rules would read every backslash in a Windows path as an escape, so on Windows the string is split without them and each token is then unwrapped from its quotes instead. That is what lets `"C:\\Program Files\\Notepad++\\notepad++.exe" -multiInst` arrive intact.

    Args:
        editor: The editor string to split.
        source: Where the string came from, named in an error.
        isWindows: Whether to split by Windows rules, defaulting to whether this is Windows.

    Returns:
        The command followed by its arguments.

    Raises:
        EditorError: Cannot read the editor named by {source}: {error}. Check its quoting.
        EditorError: The editor named by {source} names no command.
    """

    windows: bool = os.name == "nt" if isWindows is None else isWindows

    try:
        tokens: list[str] = shlex.split(editor, posix=not windows)
    except ValueError as error:
        raise EditorError(f"Cannot read the editor named by {source}: {error}. Check its quoting.") from error

    # Windows mode keeps the quotes that grouped a token, so take them off the way the command line itself would.
    if windows:
        tokens = [_unquote(token) for token in tokens]

    # A string of nothing but quotes splits into an empty command, which would otherwise surface as a confusing launch failure.
    if not tokens or not tokens[0]:
        raise EditorError(f"The editor named by {source} names no command.")

    return tokens


def openInEditor(path: Path, environ: Optional[Mapping[str, str]] = None, isWindows: Optional[bool] = None) -> None:
    """
    Open a file in the configured editor and wait for the editor to close.

    Waiting is what lets a caller act on the file once the person is done with it. The command runs without a shell, so nothing in the path is ever read as shell syntax, and its name is resolved through `PATH` first, which on Windows is also what finds an editor installed as a `.cmd` launcher.

    Args:
        path: The file to open.
        environ: The environment to read the editor from, defaulting to `os.environ`.
        isWindows: Whether to follow Windows rules, defaulting to whether this is Windows.

    Raises:
        EditorError: Cannot find the editor '{name}' named by {source}. Set VISUAL or EDITOR to an editor on your PATH.
        EditorError: Cannot launch the editor '{name}': {error}.
        EditorError: The editor '{name}' exited with status {code}.
    """

    editor, source = resolveEditor(environ, isWindows)
    command: list[str] = splitEditorCommand(editor, source, isWindows)

    # Resolve the command up front, so a missing editor is named plainly rather than reported as whatever the launch happens to raise.
    executable: Optional[str] = shutil.which(command[0])

    if executable is None:
        raise EditorError(f"Cannot find the editor '{command[0]}' named by {source}. Set VISUAL or EDITOR to an editor on your PATH.")

    # Launch the editor and hold until it closes.
    try:
        completed: subprocess.CompletedProcess[bytes] = subprocess.run([executable, *command[1:], str(path)], check=False)
    except OSError as error:
        raise EditorError(f"Cannot launch the editor '{command[0]}': {error.strerror or error}.") from error

    if completed.returncode != 0:
        raise EditorError(f"The editor '{command[0]}' exited with status {completed.returncode}.")


def _unquote(token: str) -> str:
    """
    Remove one pair of matching quotes wrapping a token.

    Args:
        token: The token to unwrap.

    Returns:
        The token without its wrapping quotes, or unchanged when it has none.
    """

    if len(token) >= 2 and token[0] in _QUOTES and token[0] == token[-1]:
        return token[1:-1]

    return token
