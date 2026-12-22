import unicodedata
import xml.etree.ElementTree as ET
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self
from xml.parsers import expat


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
    try:
        entity_codes = _parse_dtd_entities(path)
        context = ET.iterparse(path, events=("start", "end"))
        # Capture root via "start" so we can clear it after each entry and
        # prevent ElementTree from retaining empty entry shells in RAM.
        _, root = next(context)

        for event, elem in context:
            if event == "end" and elem.tag == "entry":
                yield _parse_jmdict_entry(elem, entity_codes)
                elem.clear()
                root.clear()
    except (ET.ParseError, expat.ExpatError) as exc:
        msg = f"Invalid JMdict XML: {exc}"
        raise ValueError(msg) from exc


def _parse_jmdict_entry(elem: ET.Element, entity_codes: dict[str, str]) -> Entry:
    ent_seq = elem.findtext("ent_seq")
    if not ent_seq:
        msg = "JMdict entry is missing ent_seq"
        raise ValueError(msg)

    kanji = tuple(keb.text for keb in elem.findall("k_ele/keb") if keb.text is not None)
    readings = tuple(
        reb.text for reb in elem.findall("r_ele/reb") if reb.text is not None
    )

    pos_codes: list[str] = []
    for p in elem.findall("sense/pos"):
        if p.text is None:
            continue
        code = entity_codes.get(p.text)
        if code is None:
            msg = f"Unmapped or ambiguous <pos> value in entry {ent_seq}: {p.text!r}"
            raise ValueError(msg)
        pos_codes.append(code)
    # Deduplicate while preserving XML order
    pos = tuple(dict.fromkeys(pos_codes))

    glosses = tuple(g.text for g in elem.findall("sense/gloss") if g.text is not None)

    return Entry(
        id=ent_seq,
        kanji=kanji,
        readings=readings,
        pos=pos,
        glosses=glosses,
    )


def _parse_dtd_entities(path: Path) -> dict[str, str]:
    """Extract reverse DTD entity map ({description: code}) from a JMdict XML header."""
    entities: dict[str, str] = {}
    collisions: set[str] = set()
    done = False

    def on_entity_decl(
        entity_name: str,
        _is_parameter_entity: int,
        value: str | None,
        _base: str | None,
        _system_id: str | None,
        _public_id: str | None,
        _notation_name: str | None,
    ) -> None:
        if value is None:
            return
        if value in entities and entities[value] != entity_name:
            collisions.add(value)
        else:
            entities[value] = entity_name

    def on_start_element(_name: str, _attrs: dict[str, str]) -> None:
        nonlocal done
        done = True

    parser = expat.ParserCreate()
    parser.EntityDeclHandler = on_entity_decl
    parser.StartElementHandler = on_start_element

    with path.open("rb") as f:
        while not done:
            chunk = f.read(8192)
            if not chunk:
                break
            parser.Parse(chunk, False)

    for value in collisions:
        entities.pop(value, None)

    return entities
