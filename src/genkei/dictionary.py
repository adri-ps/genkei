import unicodedata
import xml.etree.ElementTree as ET
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Self
from xml.parsers import expat

_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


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
            for key in dict.fromkeys(
                _normalize(k) for k in (*entry.kanji, *entry.readings)
            ):
                temp.setdefault(key, []).append(entry)
        self._index: dict[str, tuple[Entry, ...]] = {
            key: tuple(items) for key, items in temp.items()
        }

    @classmethod
    def from_jmdict(cls, path: Path) -> Self:
        return cls(parse_jmdict(path))

    def lookup(self, term: str) -> tuple[Entry, ...]:
        """
        Normalization policy:
            Indexed forms and lookup queries are normalized strictly with Unicode
            NFKC (unifying full-width/half-width forms, NFD combining marks, and
            compatibility characters). Lookup is exact otherwise: it does not
            perform kana folding (katakana/hiragana), Latin case folding, or
            whitespace trimming.
        """
        return self._index.get(_normalize(term), ())


def parse_jmdict(path: Path) -> Iterator[Entry]:
    """Stream Entry objects from a JMdict XML file with constant XML memory.
    Only keeps english gloss."""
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


def _extract_non_empty_texts(
    elem: ET.Element,
    path: str,
    *,
    ent_seq: str,
    field: str,
    required: bool = False,
) -> tuple[str, ...]:
    values: list[str] = []
    for e in elem.findall(path):
        if e.text is not None and e.text.strip():
            values.append(e.text)
        else:
            msg = f"JMdict entry {ent_seq} has an empty {field}"
            raise ValueError(msg)
    if required and not values:
        msg = f"JMdict entry {ent_seq} is missing a valid {field}"
        raise ValueError(msg)
    return tuple(values)


def _parse_jmdict_entry(elem: ET.Element, entity_codes: dict[str, str]) -> Entry:
    ent_seq = elem.findtext("ent_seq")
    if ent_seq is None or not ent_seq.strip():
        msg = "JMdict entry is missing ent_seq"
        raise ValueError(msg)
    kanji = _extract_non_empty_texts(
        elem,
        "k_ele/keb",
        ent_seq=ent_seq,
        field="kanji",
        required=False,
    )
    readings = _extract_non_empty_texts(
        elem,
        "r_ele/reb",
        ent_seq=ent_seq,
        field="reading",
        required=True,
    )
    raw_pos = _extract_non_empty_texts(
        elem,
        "sense/pos",
        ent_seq=ent_seq,
        field="pos",
        required=True,
    )
    pos_codes: list[str] = []
    for pos_text in raw_pos:
        code = entity_codes.get(pos_text)
        if code is None:
            msg = f"Unmapped or ambiguous <pos> value in entry {ent_seq}: {pos_text!r}"
            raise ValueError(msg)
        pos_codes.append(code)
    # Deduplicate while preserving XML order
    pos = tuple(dict.fromkeys(pos_codes))
    gloss_values: list[str] = []
    for gloss in elem.findall("sense/gloss"):
        if gloss.attrib.get(_XML_LANG, "eng") != "eng":
            continue
        if gloss.text is not None and gloss.text.strip():
            gloss_values.append(gloss.text)
        else:
            msg = f"JMdict entry {ent_seq} has an empty gloss"
            raise ValueError(msg)
    if not gloss_values:
        msg = f"JMdict entry {ent_seq} is missing a valid gloss"
        raise ValueError(msg)
    glosses = tuple(gloss_values)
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
