import unicodedata
import xml.etree.ElementTree as ET
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self


def _normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text)


@dataclass(frozen=True, slots=True)
class Entry:
    """A single dictionary entry."""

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
            # Avoid indexing the same entry twice if kanji and reading match
            for key in {_normalize(k) for k in (*entry.kanji, *entry.readings)}:
                temp.setdefault(key, []).append(entry)
        self._index: dict[str, tuple[Entry, ...]] = {
            key: tuple(items) for key, items in temp.items()
        }

    @classmethod
    def from_jmdict(cls, path: Path) -> Self:
        return cls(parse_jmdict(path))

    def lookup(self, term: str) -> tuple[Entry, ...]:
        return self._index.get(_normalize(term), ())


def parse_jmdict(path: Path) -> Iterator[Entry]:
    """Stream Entry objects from a JMdict XML file with constant XML memory."""
    context = ET.iterparse(path, events=("start", "end"))
    # Capture root via "start" so we can clear it after each entry and
    # prevent ElementTree from retaining empty entry shells in RAM.
    _, root = next(context)

    for event, elem in context:
        if event == "end" and elem.tag == "entry":
            yield _parse_jmdict_entry(elem)
            elem.clear()
            root.clear()


def _parse_jmdict_entry(elem: ET.Element) -> Entry:
    ent_seq = elem.findtext("ent_seq")
    if not ent_seq:
        msg = "JMdict entry is missing ent_seq"
        raise ValueError(msg)

    kanji = tuple(keb.text for keb in elem.findall("k_ele/keb") if keb.text is not None)
    readings = tuple(
        reb.text for reb in elem.findall("r_ele/reb") if reb.text is not None
    )
    pos = tuple(
        # Deduplicate while preserving XML order
        dict.fromkeys(p.text for p in elem.findall("sense/pos") if p.text is not None)
    )
    glosses = tuple(g.text for g in elem.findall("sense/gloss") if g.text is not None)

    return Entry(
        id=ent_seq,
        kanji=kanji,
        readings=readings,
        pos=pos,
        glosses=glosses,
    )
