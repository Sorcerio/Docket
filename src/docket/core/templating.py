"""
Docket Templating

The environment every document docket renders is built through, and the rule for where a rendered document lands.

This holds the settings and the destination rule and nothing else. What each document says belongs to the module that renders it, so a second document costs another renderer rather than another environment.
"""

# MARK: Imports

from pathlib import Path
from typing import Optional

from jinja2 import Environment, StrictUndefined, Template

from docket.core.config import Config
from docket.core.inputs import requireWritableFile, writeFile
from docket.core.resources import readPackageText

# MARK: Constants

# The directory inside the package holding documents written to be read by someone, kept apart from `templates` because those are files a repository receives rather than text a person is handed.
DOCS_DIRECTORY: str = "docs"

# MARK: Functions


def buildEnvironment() -> Environment:
    """
    Build the environment every shipped document renders through.

    Autoescaping is off because the output is markdown a person reads, and escaping it would corrupt the very syntax a brief may be teaching. An undefined name raises rather than rendering as nothing, so a template naming something the context does not carry fails here instead of reaching the reader as a hole in a sentence.

    Returns:
        The environment.
    """

    return Environment(undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=True, autoescape=False)


def readDocument(name: str) -> str:
    """
    Read a document shipped inside the package.

    Args:
        name: The document filename.

    Returns:
        The document text.
    """

    return readPackageText(DOCS_DIRECTORY, name)


def renderDocument(name: str, context: dict[str, object]) -> str:
    """
    Render one shipped document against a context.

    Reading and rendering are one step here because no caller has ever wanted one without the other, and keeping them together is what leaves each document's module holding only its own context.

    Args:
        name: The document filename.
        context: The names the template renders against.

    Returns:
        The rendered document.
    """

    template: Template = buildEnvironment().from_string(readDocument(name))

    return template.render(context)


def documentPath(config: Optional[Config], filename: str) -> Path:
    """
    Place a shipped document's prescribed destination.

    A document belongs to the repository it describes, so it lands beside the configuration that governs it. Run outside a repository there is no such place, and the working directory is the only honest fallback, which is the same reasoning that lets the brief render without a configuration at all.

    Args:
        config: The configuration governing the document, or `None` when none was found.
        filename: What the document is called.

    Returns:
        The path to write to unless the caller names another.
    """

    return (config.repoRoot if config is not None else Path.cwd()) / filename


def writeDocument(text: str, destination: Optional[str], name: str, defaultPath: Optional[Path] = None, toPrint: bool = False) -> Optional[Path]:
    """
    Write rendered text to the file it belongs in, when it belongs in one at all.

    Every surface that renders a document decides its destination through here, so the CLI and the server cannot disagree about where a document lands. A named destination always wins. Without one, the prescribed path is written unless printing was asked for instead, since printing replaces the file rather than adding to it. What printing means is left to the surface, which is why it only ever learns whether a file was written.

    Args:
        text: The rendered text, already in the plain form a file holds.
        destination: The path the caller named, or `None` when none was named.
        name: What to name the destination in an error message, for example `--output path`.
        defaultPath: The path to write when none was named, or `None` to leave printing as the only destination.
        toPrint: Whether the caller asked for the text to be printed.

    Returns:
        The path written, or `None` when nothing was.
    """

    chosen: Optional[str] = destination

    # Fall back to the prescribed path, which printing replaces rather than adds to, so a bare print stays clean enough to pipe.
    if chosen is None and defaultPath is not None and not toPrint:
        chosen = str(defaultPath)

    # Nothing names a file, so the text has nowhere to go but back to the caller.
    if chosen is None:
        return None

    # Check the destination before the filesystem is touched, and translate whatever it still refuses, so no write failure escapes as a bare `OSError`.
    return writeFile(requireWritableFile(chosen, name), text, name)
