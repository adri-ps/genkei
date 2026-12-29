import argparse
import io
import os
import sys
import unicodedata
from collections.abc import Sequence
from pathlib import Path

from genkei.dictionary import Dictionary, Entry
from genkei.resolver import ResolvedMatch, resolve
from genkei.scanner import Token, scan

DEFAULT_DICT_PATH = Path("data/JMdict_e")
MAX_COMPACT_GLOSSES = 2
MAX_ALIGN_WIDTH = 20


def _escape_char(ch: str) -> str:
    code = ord(ch)
    if code <= 0xFF:
        return f"\\x{code:02x}"
    if code <= 0xFFFF:
        return f"\\u{code:04x}"
    return f"\\U{code:08x}"


def _sanitize_surface(text: str) -> str:
    return "".join(
        _escape_char(ch) if unicodedata.category(ch)[0] == "C" else ch for ch in text
    )


def _display_width(text: str) -> int:
    width = 0
    for ch in text:
        if unicodedata.category(ch) in {"Mn", "Me"}:
            continue
        width += 2 if unicodedata.east_asian_width(ch) in {"F", "W"} else 1
    return width


def _unmatched_label(surface: str) -> str:
    if not surface:
        return "[unknown]"
    categories = {unicodedata.category(ch)[0] for ch in surface}
    if categories == {"C"}:
        return "[control]"
    if categories == {"P"}:
        return "[punct]"
    if categories == {"S"}:
        return "[symbol]"
    return "[unknown]"


def _format_header(entry: Entry) -> str:
    readings = ", ".join(entry.readings)
    return f"{', '.join(entry.kanji)} [{readings}]" if entry.kanji else readings


def format_entry(entry: Entry) -> str:
    header = _format_header(entry)
    pos = "; ".join(entry.pos)
    glosses = "; ".join(entry.glosses)
    return f"{header}\n  pos: {pos}\n  gloss: {glosses}"


def format_match(match: ResolvedMatch) -> str:
    base = format_entry(match.entry)
    if not match.applied_rules:
        return base
    chain = " -> ".join(reversed(match.applied_rules))
    return f"{base}\n  inflection: {chain}"


def _format_scan_match(match: ResolvedMatch, *, verbose: bool) -> str:
    entry = match.entry
    parts = [_format_header(entry)]
    if entry.pos:
        parts.append(f"({'; '.join(entry.pos)})")
    if match.applied_rules:
        chain = " -> ".join(reversed(match.applied_rules))
        parts.append(f"[{chain}]")

    prefix = " ".join(parts)
    if not entry.glosses:
        return prefix

    if verbose or len(entry.glosses) <= MAX_COMPACT_GLOSSES:
        glosses = "; ".join(entry.glosses)
    else:
        glosses = f"{'; '.join(entry.glosses[:MAX_COMPACT_GLOSSES])} ..."
    return f"{prefix}: {glosses}"


def format_token(
    token: Token,
    *,
    surface_width: int = 0,
    verbose: bool = False,
) -> str | None:
    if not token.matches and token.surface.isspace():
        return None

    display_surface = _sanitize_surface(token.surface)
    padding = " " * (max(0, surface_width - _display_width(display_surface)) + 2)

    if not token.matches:
        return f"{display_surface}{padding}{_unmatched_label(token.surface)}"

    if verbose and len(token.matches) > 1:
        lines = [display_surface]
        lines.extend(
            f"  {_format_scan_match(match, verbose=True)}" for match in token.matches
        )
        return "\n".join(lines)

    first = _format_scan_match(token.matches[0], verbose=verbose)
    extra = len(token.matches) - 1
    suffix = f" (+{extra} more)" if extra > 0 else ""
    return f"{display_surface}{padding}-> {first}{suffix}"


def format_scan(tokens: Sequence[Token], *, verbose: bool = False) -> str:
    visible = [
        token for token in tokens if token.matches or not token.surface.isspace()
    ]
    if not visible:
        return ""

    widths = [_display_width(_sanitize_surface(token.surface)) for token in visible]
    surface_width = max(
        (width for width in widths if width <= MAX_ALIGN_WIDTH),
        default=0,
    )
    lines = [
        formatted
        for token in visible
        if (
            formatted := format_token(
                token,
                surface_width=surface_width,
                verbose=verbose,
            )
        )
        is not None
    ]
    return "\n".join(lines)


def _load_dictionary(dict_path: Path) -> Dictionary | None:
    try:
        return Dictionary.from_jmdict(dict_path)
    except FileNotFoundError:
        print(f"Error: dictionary file not found: {dict_path}", file=sys.stderr)
        return None
    except (OSError, ValueError) as exc:
        print(
            f"Error: failed to load dictionary '{dict_path}': {exc}",
            file=sys.stderr,
        )
        return None


def _write_stdout(text: str) -> int:
    try:
        print(text)
        sys.stdout.flush()
    except BrokenPipeError:
        try:
            stdout_fd = sys.stdout.fileno()
        except (AttributeError, io.UnsupportedOperation, OSError, ValueError):
            return 1
        devnull_fd = os.open(os.devnull, os.O_WRONLY)
        try:
            os.dup2(devnull_fd, stdout_fd)
        finally:
            os.close(devnull_fd)
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="genkei",
        description="Offline Japanese dictionary lookup and deinflection engine.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    lookup_parser = subparsers.add_parser(
        "lookup",
        help="Look up a Japanese term (exact or inflected) in JMdict.",
    )
    lookup_parser.add_argument(
        "term",
        help="Japanese term (kanji or kana) to look up.",
    )
    lookup_parser.add_argument(
        "-d",
        "--dict",
        dest="dict_path",
        type=Path,
        default=DEFAULT_DICT_PATH,
        help=f"Path to JMdict XML file (default: {DEFAULT_DICT_PATH}).",
    )

    scan_parser = subparsers.add_parser(
        "scan",
        help="Scan an unsegmented Japanese sentence.",
    )
    scan_parser.add_argument(
        "text",
        help="Unsegmented Japanese text to scan.",
    )
    scan_parser.add_argument(
        "-d",
        "--dict",
        dest="dict_path",
        type=Path,
        default=DEFAULT_DICT_PATH,
        help=f"Path to JMdict XML file (default: {DEFAULT_DICT_PATH}).",
    )
    scan_parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Show all candidate matches and full glosses for each token.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    dict_path: Path = args.dict_path

    if args.command == "lookup":
        term: str = args.term
        dictionary = _load_dictionary(dict_path)
        if dictionary is None:
            return 2

        matches = resolve(term, dictionary)
        if not matches:
            print(
                f"No entries found for '{_sanitize_surface(term)}'.",
                file=sys.stderr,
            )
            return 1

        return _write_stdout("\n\n".join(format_match(match) for match in matches))

    if args.command == "scan":
        text: str = args.text
        verbose: bool = args.verbose
        dictionary = _load_dictionary(dict_path)
        if dictionary is None:
            return 2

        output = format_scan(scan(text, dictionary), verbose=verbose)
        if output:
            return _write_stdout(output)
        return 0

    msg = f"Unhandled command: {args.command!r}"
    raise AssertionError(msg)
