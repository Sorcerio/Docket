"""
Docket Ids

Key parsing, id formatting, next-number allocation, and filename slug generation.
"""

# MARK: Imports

import re
import unicodedata
from typing import Iterable, Optional

import textcase

from docket.core.errors import InvalidIdError, InvalidKeyError

# MARK: Constants

# A key is uppercase alphanumeric and must start with a letter.
KEY_PATTERN: re.Pattern[str] = re.compile(r"^[A-Z][A-Z0-9]*$")

# A ticket id is a key, a hyphen, and a positive integer with no leading zeros.
ID_PATTERN: re.Pattern[str] = re.compile(r"^([A-Z][A-Z0-9]*)-([1-9][0-9]*)$")

# Every run of characters outside this set separates one slug token from the next.
SLUG_SEPARATOR_PATTERN: re.Pattern[str] = re.compile(r"[^A-Za-z0-9]+")

# Apostrophes are deleted rather than treated as separators, so a contraction or possessive like `Won't` or `FEAT-22's` stays one word instead of growing a capitalized tail.
# The typographic forms (U+2018, U+2019, and U+02BC) are listed even though the ASCII fold would drop them anyway, so the rule does not rest on that side effect.
SLUG_ELIDED_PATTERN: re.Pattern[str] = re.compile(r"['‘’ʼ]")

# The slug is capped so a filename stays comfortably inside every filesystem's limit.
SLUG_MAX_LENGTH: int = 48

# Used when a title contains nothing that survives normalization, for example a title of only emoji.
SLUG_FALLBACK: str = "untitled"

# MARK: Functions


def isValidKey(key: str) -> bool:
    """
    Report whether a key matches the required form.

    Args:
        key: The key to test.

    Returns:
        `True` when the key is well formed.
    """

    return bool(KEY_PATTERN.match(key))


def requireValidKey(key: str) -> str:
    """
    Return the key unchanged, raising when it is malformed.

    Args:
        key: The key to check.

    Returns:
        The same key.

    Raises:
        InvalidKeyError: Key '{key}' is malformed. A key must be uppercase alphanumeric and start with a letter, for example 'CORE'.
    """

    # Reject anything that is not uppercase alphanumeric starting with a letter.
    if not isValidKey(key):
        raise InvalidKeyError(f"Key '{key}' is malformed. A key must be uppercase alphanumeric and start with a letter, for example 'CORE'.")

    return key


def isValidId(ticketId: str) -> bool:
    """
    Report whether a ticket id matches the required form.

    This is the asking half of `parseId`, for a caller deciding what a token is rather than one that already knows.

    Args:
        ticketId: The id to test.

    Returns:
        `True` when the id is well formed.
    """

    return bool(ID_PATTERN.match(ticketId))


def parseId(ticketId: str) -> tuple[str, int]:
    """
    Split a ticket id into its key and its number.

    Args:
        ticketId: The id to split, for example `CORE-14`.

    Returns:
        A `(key, number)` pair.

    Raises:
        InvalidIdError: Id '{ticketId}' is malformed. An id must be a key, a hyphen, and a positive number, for example 'CORE-14'.
    """

    # Match the whole id so a trailing or leading fragment cannot slip through.
    match: Optional[re.Match[str]] = ID_PATTERN.match(ticketId)
    if match is None:
        raise InvalidIdError(f"Id '{ticketId}' is malformed. An id must be a key, a hyphen, and a positive number, for example 'CORE-14'.")

    return match.group(1), int(match.group(2))


def formatId(key: str, number: int) -> str:
    """
    Build a ticket id from a key and a number.

    Args:
        key: The key the ticket belongs to.
        number: The sequential number within that key.

    Returns:
        The formatted id.

    Raises:
        InvalidIdError: Number {number} is invalid. Ticket numbers start at 1.
    """

    # Validate both halves here so a malformed id can never be constructed.
    requireValidKey(key)
    if number < 1:
        raise InvalidIdError(f"Number {number} is invalid. Ticket numbers start at 1.")

    return f"{key}-{number}"


def keyOf(ticketId: str) -> str:
    """
    Extract the key from a ticket id.

    Args:
        ticketId: The id to read.

    Returns:
        The key portion.
    """

    return parseId(ticketId)[0]


def nextNumber(key: str, existingIds: Iterable[str]) -> int:
    """
    Derive the next available number for a key by scanning existing ids.

    The result is always one past the highest number seen, never the lowest unused gap, so a deleted ticket's number is not reused.

    Args:
        key: The key to allocate within.
        existingIds: Every ticket id currently in the set, of any key.

    Returns:
        The next number to use.
    """

    requireValidKey(key)

    # Collect the numbers already taken under this key, ignoring ids belonging to other keys.
    highest: int = 0
    for existingId in existingIds:
        match: Optional[re.Match[str]] = ID_PATTERN.match(existingId)
        if match is None or match.group(1) != key:
            continue

        highest = max(highest, int(match.group(2)))

    return highest + 1


def nextId(key: str, existingIds: Iterable[str]) -> str:
    """
    Derive the next available id for a key.

    Args:
        key: The key to allocate within.
        existingIds: Every ticket id currently in the set.

    Returns:
        The formatted next id.
    """

    return formatId(key, nextNumber(key, existingIds))


def slugify(title: str) -> str:
    """
    Convert a free-text title into a camelCase filename slug.

    A title is untrusted input, so this works from an allowlist of characters rather than a blocklist.
    Path separators, `..`, quotes, and control characters are discarded as a consequence of that rule rather than by explicit rejection.
    Apostrophes are the one exception, deleted outright rather than splitting, so `Won't` becomes `wont` rather than `wonT`.

    The slug is cut at the cap wherever that lands, mid-word included, since the id prefix is what makes the filename unique.

    Args:
        title: The ticket title to convert.

    Returns:
        The slug, or `untitled` when nothing survives.
    """

    # Delete apostrophes before anything else, so the split below never sees them as a word boundary.
    elided: str = SLUG_ELIDED_PATTERN.sub("", title)

    # Fold accented characters onto their ASCII bases, then drop anything still outside ASCII.
    normalized: str = unicodedata.normalize("NFKD", elided)
    asciiOnly: str = normalized.encode("ascii", "ignore").decode("ascii")

    # Split on every run of non-alphanumeric characters, which is what makes traversal impossible by construction.
    # This is also what feeds the casing below a clean word list, since the runs it drops are the boundaries camel case would otherwise have to find for itself.
    tokens: list[str] = [token for token in SLUG_SEPARATOR_PATTERN.split(asciiOnly) if token]
    if not tokens:
        return SLUG_FALLBACK

    # The tokens are already alphanumeric, so the split boundary is narrowed to whitespace and punctuation stripping is left off. Neither has anything left to do, and both would only risk splitting a token that survived the allowlist.
    # An acronym like `HTTP` becomes `Http` rather than shouting, which is what camel case does to a token that is not the first.
    slug: str = textcase.camel(" ".join(tokens), boundaries=[textcase.SPACE], strip_punctuation=False)

    # Cut at the cap wherever it lands. The id prefix is what makes the filename unique, so a slug ending mid-word costs nothing.
    return slug[:SLUG_MAX_LENGTH]


def buildFilename(ticketId: str, title: str) -> str:
    """
    Build the on-disk filename for a ticket.

    The id prefix is what makes the filename unique, which is why a slug collision between two titles is harmless and why a slug matching a Windows reserved device name is harmless too.

    Args:
        ticketId: The ticket's id, which is validated here.
        title: The title the slug derives from.

    Returns:
        The filename, including the `.md` extension.
    """

    # Validate the id rather than trusting it, since this result is used as a path.
    parseId(ticketId)

    return f"{ticketId}_{slugify(title)}.md"
