from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Entry:
    "A single dictionary entry"

    id: str
    kanji: tuple[str, ...]
    readings: tuple[str, ...]
    pos: tuple[str, ...]  # Part of speech
    glosses: tuple[str, ...]  # English meanings


class Dictionary:
    """In-memory index mapping kanji and reading forms to dictionary entries."""

    def __init__(self, entries: Iterable[Entry]) -> None:
        temp: dict[str, list[Entry]] = {}
        for entry in entries:
            for key in set((*entry.kanji, *entry.readings)):
                temp.setdefault(key, []).append(entry)
        self._index: dict[str, tuple[Entry, ...]] = {
            key: tuple(items) for key, items in temp.items()
        }

    def lookup(self, term: str) -> tuple[Entry, ...]:
        return self._index.get(term, ())
