import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from genkei.dictionary import Dictionary, Entry
from genkei.resolver import ResolvedMatch, resolve

DEFAULT_DICT_PATH = Path("data/JMdict_e")


def format_entry(entry: Entry) -> str:
    readings = ", ".join(entry.readings)
    header = f"{', '.join(entry.kanji)} [{readings}]" if entry.kanji else readings
    pos = "; ".join(entry.pos)
    glosses = "; ".join(entry.glosses)
    return f"{header}\n  pos: {pos}\n  gloss: {glosses}"


def format_match(match: ResolvedMatch) -> str:
    base = format_entry(match.entry)
    if not match.applied_rules:
        return base
    chain = " -> ".join(reversed(match.applied_rules))
    return f"{base}\n  inflection: {chain}"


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
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "lookup":
        dict_path: Path = args.dict_path
        term: str = args.term

        try:
            dictionary = Dictionary.from_jmdict(dict_path)
        except FileNotFoundError:
            print(f"Error: dictionary file not found: {dict_path}", file=sys.stderr)
            return 2
        except (OSError, ValueError) as exc:
            print(
                f"Error: failed to load dictionary '{dict_path}': {exc}",
                file=sys.stderr,
            )
            return 2

        matches = resolve(term, dictionary)
        if not matches:
            print(f"No entries found for '{term}'.", file=sys.stderr)
            return 1

        print("\n\n".join(format_match(match) for match in matches))
        return 0

    msg = f"Unhandled command: {args.command!r}"
    raise AssertionError(msg)
