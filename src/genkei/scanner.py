"""Greedy longest-match scanner over NFKC-normalized Japanese text."""

import unicodedata
from dataclasses import dataclass

from genkei._normalize import normalize
from genkei.dictionary import Dictionary
from genkei.resolver import ResolvedMatch, resolve

# Covers 99.92% of JMdict_e keys (p99.9 = 20) while leaving room for
# multi-step inflected verb chains without inflating O(nW) lookup cost.
DEFAULT_MAX_WINDOW = 20

# Non-ASCII Unicode major categories merged into a single unknown token:
# L (letters, including Lm like ー and 々), M (combining marks), N (numbers).
# P, S, Z, C (punctuation, symbols, separators, control) are emitted one by one.
_MERGEABLE_CATEGORIES: frozenset[str] = frozenset({"L", "M", "N"})


@dataclass(frozen=True, slots=True)
class Token:
    """A contiguous slice of NFKC-normalized text and its resolved matches.

    Offsets ``[start, end)`` index the normalized input string so that
    ``normalized[start:end] == surface``. ``matches`` preserves ``resolve()``
    BFS order, or is ``()`` for unrecognized spans.
    """

    start: int
    end: int
    surface: str
    matches: tuple[ResolvedMatch, ...]


def _is_mergeable_unknown(ch: str) -> bool:
    """Return whether unrecognized *ch* merges with adjacent unknowns."""
    return unicodedata.category(ch)[0] in _MERGEABLE_CATEGORIES


def _is_atomic_alnum(ch: str) -> bool:
    """Return whether *ch* is ASCII alphanumeric (no internal splits)."""
    return ch.isascii() and ch.isalnum()


def scan(
    text: str,
    dictionary: Dictionary,
    *,
    max_window: int = DEFAULT_MAX_WINDOW,
) -> tuple[Token, ...]:
    """Segment *text* into non-overlapping tokens via greedy longest-match.

    Input is NFKC-normalized via ``genkei._normalize.normalize`` on entry, so
    ``Token.start``, ``Token.end``, and ``Token.surface`` index the normalized
    string (not raw *text* when NFKC changes length) and partition it without
    gaps. At each position, the longest substring up to ``max_window`` with a
    ``resolve()`` hit wins, preserving BFS order inside ``Token.matches``.

    Token boundaries cannot fall inside a contiguous ASCII alphanumeric run
    (after NFKC): this prevents JMdict's 1-character Latin and digit keys from
    shredding runs like ``Python3`` or ``2026`` while keeping mixed entries
    such as ``Tシャツ``, ``CD-ROM``, and ``ビタミンC`` matchable. When no match
    succeeds at the start of an ASCII alphanumeric run, the whole run is
    emitted as a single ``matches == ()`` token. Remaining unrecognized runs in
    Unicode categories ``L``, ``M``, and ``N`` merge into a single
    ``matches == ()`` token (which, like an unmatched ASCII run, may exceed
    ``max_window``) without merging across adjacent ASCII tokens; ``P``,
    ``S``, ``Z``, and ``C`` characters are emitted individually. Raises
    ``ValueError`` if ``max_window`` is zero or negative. Worst-case cost is
    ``O(nW)`` calls to ``resolve()``.
    """
    if max_window <= 0:
        msg = f"max_window cannot be zero or negative: {max_window}"
        raise ValueError(msg)

    text = normalize(text)
    start = 0
    scanned: list[Token] = []
    unknown_start: int | None = None

    while start < len(text):
        for end in range(min(start + max_window, len(text)), start, -1):
            if (
                end < len(text)
                and _is_atomic_alnum(text[end - 1])
                and _is_atomic_alnum(text[end])
            ):
                # Never cut inside an ASCII run (avoids P|y|..., 20|26, ビタミンC|D).
                continue
            surface = text[start:end]
            matches = resolve(surface, dictionary)
            if matches:
                token = Token(start, end, surface, matches)
                break
        else:
            surface = text[start]
            if _is_atomic_alnum(surface):
                # Consume the full run so the next iteration never starts inside it.
                end = start + 1
                while end < len(text) and _is_atomic_alnum(text[end]):
                    end += 1
                token = Token(start, end, text[start:end], ())
            elif _is_mergeable_unknown(surface):
                # Defer emitting: the next character may start a dictionary match.
                if unknown_start is None:
                    unknown_start = start
                start += 1
                continue
            else:
                token = Token(start, start + 1, surface, ())

        # Flush any open unknown run before emitting the current token.
        if unknown_start is not None:
            scanned.append(Token(unknown_start, start, text[unknown_start:start], ()))
            unknown_start = None
        scanned.append(token)
        start = token.end

    # Flush a trailing unknown run at end of input.
    if unknown_start is not None:
        scanned.append(Token(unknown_start, start, text[unknown_start:start], ()))

    return tuple(scanned)
