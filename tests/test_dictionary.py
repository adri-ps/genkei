from pathlib import Path

import pytest

from genkei.dictionary import Dictionary, Entry, parse_jmdict

# In-memory Dictionary unit tests


def test_lookup_by_kanji_and_reading() -> None:
    taberu = Entry(
        id="1358280",
        kanji=("食べる",),
        readings=("たべる",),
        pos=("v1",),
        glosses=("to eat",),
    )
    dictionary = Dictionary([taberu])

    assert dictionary.lookup("食べる") == (taberu,)
    assert dictionary.lookup("たべる") == (taberu,)


def test_lookup_homophones() -> None:
    bridge = Entry(
        id="1236150",
        kanji=("橋",),
        readings=("はし",),
        pos=("n",),
        glosses=("bridge",),
    )
    chopsticks = Entry(
        id="1474630",
        kanji=("箸",),
        readings=("はし",),
        pos=("n",),
        glosses=("chopsticks",),
    )
    dictionary = Dictionary([bridge, chopsticks])

    assert dictionary.lookup("はし") == (bridge, chopsticks)


def test_lookup_missing_term_returns_empty_tuple() -> None:
    dictionary = Dictionary([])

    assert dictionary.lookup("存在しない") == ()


def test_duplicate_key_in_same_entry_is_indexed_once() -> None:
    overlap = Entry(
        id="9999999",
        kanji=("はし",),
        readings=("はし",),
        pos=("n",),
        glosses=("test overlap",),
    )
    dictionary = Dictionary([overlap])

    assert dictionary.lookup("はし") == (overlap,)


# JMdict XML parsing and loading tests

SAMPLE_XML = Path(__file__).parent / "fixtures" / "jmdict_sample.xml"


@pytest.fixture(scope="module")
def sample_dictionary() -> Dictionary:
    return Dictionary.from_jmdict(SAMPLE_XML)


def test_from_jmdict_extracts_fields_and_expands_entities(
    sample_dictionary: Dictionary,
) -> None:
    assert sample_dictionary.lookup("食べる") == (
        Entry(
            id="1358280",
            kanji=("食べる",),
            readings=("たべる",),
            pos=("Ichidan verb",),
            glosses=("to eat",),
        ),
    )


def test_from_jmdict_deduplicates_pos_and_collects_multiple_senses(
    sample_dictionary: Dictionary,
) -> None:
    (kiru,) = sample_dictionary.lookup("切る")

    assert kiru.pos == ("Godan verb with 'ru' ending",)
    assert kiru.glosses == ("to cut", "to cut through", "to disconnect")


def test_from_jmdict_handles_kana_only_and_multiple_forms(
    sample_dictionary: Dictionary,
) -> None:
    (suru,) = sample_dictionary.lookup("する")
    assert suru.kanji == ()
    assert suru.readings == ("する",)

    (iku,) = sample_dictionary.lookup("行く")
    assert iku.kanji == ("行く", "往く")
    assert iku.readings == ("いく", "ゆく")
    assert sample_dictionary.lookup("往く") == (iku,)
    assert sample_dictionary.lookup("ゆく") == (iku,)


def test_from_jmdict_indexes_homophones(sample_dictionary: Dictionary) -> None:
    kiru_entries = sample_dictionary.lookup("きる")
    assert [e.id for e in kiru_entries] == ["1423310", "1383880"]
    assert sample_dictionary.lookup("存在しない") == ()


def test_parse_jmdict_raises_on_missing_ent_seq(tmp_path: Path) -> None:
    broken_xml = tmp_path / "broken.xml"
    broken_xml.write_text(
        "<JMdict><entry><r_ele><reb>テスト</reb></r_ele></entry></JMdict>",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="ent_seq"):
        list(parse_jmdict(broken_xml))


# Unicode normalization tests


@pytest.mark.parametrize(
    ("query", "expected_id"),
    [
        ("食べる", "1358280"),
        ("食へ\u3099る", "1358280"),  # NFD decomposed dakuten in kanji+kana
        ("たへ\u3099る", "1358280"),  # NFD decomposed dakuten in reading
    ],
)
def test_lookup_normalizes_unicode(
    sample_dictionary: Dictionary,
    query: str,
    expected_id: str,
) -> None:
    entries = sample_dictionary.lookup(query)
    assert [entry.id for entry in entries] == [expected_id]


def test_lookup_normalizes_halfwidth_katakana_and_fullwidth_ascii() -> None:
    ramen = Entry(
        id="1",
        kanji=(),
        readings=("ラーメン",),
        pos=("noun",),
        glosses=("ramen",),
    )
    pc = Entry(
        id="2",
        kanji=("ＰＣ",),
        readings=("ピーシー",),
        pos=("noun",),
        glosses=("personal computer",),
    )
    dictionary = Dictionary([ramen, pc])

    assert dictionary.lookup("ﾗｰﾒﾝ") == (ramen,)
    assert dictionary.lookup("PC") == (pc,)
    assert dictionary.lookup("ＰＣ") == (pc,)
