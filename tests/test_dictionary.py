from pathlib import Path

import pytest

from genkei.dictionary import Dictionary, Entry, parse_jmdict

# Helper function to create mock entries


def make_entry(
    *,
    entry_id: str = "1000000",
    kanji: tuple[str, ...] = (),
    readings: tuple[str, ...] = (),
    pos: tuple[str, ...] = ("n",),
    glosses: tuple[str, ...] = ("dummy",),
) -> Entry:
    return Entry(
        id=entry_id,
        kanji=kanji,
        readings=readings,
        pos=pos,
        glosses=glosses,
    )


# In-memory Dictionary unit tests


def test_lookup_by_kanji_and_reading() -> None:
    taberu = make_entry(kanji=("食べる",), readings=("たべる",))
    dictionary = Dictionary([taberu])

    assert dictionary.lookup("食べる") == (taberu,)
    assert dictionary.lookup("たべる") == (taberu,)


def test_lookup_homophones() -> None:
    bridge = make_entry(entry_id="1", kanji=("橋",), readings=("はし",))
    chopsticks = make_entry(entry_id="2", kanji=("箸",), readings=("はし",))
    dictionary = Dictionary([bridge, chopsticks])

    assert dictionary.lookup("はし") == (bridge, chopsticks)


def test_lookup_missing_term_returns_empty_tuple() -> None:
    dictionary = Dictionary([])

    assert dictionary.lookup("存在しない") == ()


def test_duplicate_key_in_same_entry_is_indexed_once() -> None:
    overlap = make_entry(kanji=("はし",), readings=("はし",))
    dictionary = Dictionary([overlap])

    assert dictionary.lookup("はし") == (overlap,)


# JMdict XML parsing and loading tests

SAMPLE_XML = Path(__file__).parent / "fixtures" / "jmdict_sample.xml"


@pytest.fixture(scope="module")
def sample_dictionary() -> Dictionary:
    return Dictionary.from_jmdict(SAMPLE_XML)


def test_from_jmdict_extracts_fields_and_maps_pos_entity_codes(
    sample_dictionary: Dictionary,
) -> None:
    assert sample_dictionary.lookup("食べる") == (
        Entry(
            id="1358280",
            kanji=("食べる",),
            readings=("たべる",),
            pos=("v1",),
            glosses=("to eat",),
        ),
    )


def test_from_jmdict_deduplicates_pos_and_collects_multiple_senses(
    sample_dictionary: Dictionary,
) -> None:
    (kiru,) = sample_dictionary.lookup("切る")

    assert kiru.pos == ("v5r",)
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


@pytest.mark.parametrize(
    ("entry_xml", "expected_error"),
    [
        pytest.param(
            "<entry><r_ele><reb>たべる</reb></r_ele>"
            "<sense><pos>&v1;</pos><gloss>to eat</gloss></sense></entry>",
            "missing ent_seq",
            id="missing-ent-seq",
        ),
        pytest.param(
            "<entry><ent_seq>   </ent_seq><r_ele><reb>たべる</reb></r_ele>"
            "<sense><pos>&v1;</pos><gloss>to eat</gloss></sense></entry>",
            "missing ent_seq",
            id="whitespace-ent-seq",
        ),
        pytest.param(
            "<entry><ent_seq>1</ent_seq><k_ele><keb/></k_ele>"
            "<r_ele><reb>たべる</reb></r_ele>"
            "<sense><pos>&v1;</pos><gloss>to eat</gloss></sense></entry>",
            "empty kanji",
            id="empty-keb",
        ),
        pytest.param(
            "<entry><ent_seq>1</ent_seq><r_ele><reb>   </reb></r_ele>"
            "<sense><pos>&v1;</pos><gloss>to eat</gloss></sense></entry>",
            "empty reading",
            id="whitespace-reb",
        ),
        pytest.param(
            "<entry><ent_seq>1</ent_seq><k_ele><keb>食べる</keb></k_ele>"
            "<sense><pos>&v1;</pos><gloss>to eat</gloss></sense></entry>",
            "missing a valid reading",
            id="missing-reading",
        ),
        pytest.param(
            "<entry><ent_seq>1</ent_seq><r_ele><reb>たべる</reb></r_ele>"
            "<sense><gloss>to eat</gloss></sense></entry>",
            "missing a valid pos",
            id="missing-pos",
        ),
        pytest.param(
            "<entry><ent_seq>1</ent_seq><r_ele><reb>たべる</reb></r_ele>"
            "<sense><pos>&v1;</pos></sense></entry>",
            "missing a valid gloss",
            id="missing-gloss",
        ),
        pytest.param(
            "<entry><ent_seq>1</ent_seq><r_ele><reb>たべる</reb></r_ele>"
            '<sense><pos>&v1;</pos><gloss xml:lang="fre"'
            ">manger</gloss></sense></entry>",
            "missing a valid gloss",
            id="only-non-english-gloss",
        ),
    ],
)
def test_parse_jmdict_rejects_invalid_entry_fields(
    tmp_path: Path,
    entry_xml: str,
    expected_error: str,
) -> None:
    xml_path = tmp_path / "invalid.xml"
    xml_path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE JMdict [<!ENTITY v1 "Ichidan verb">]>\n'
        f"<JMdict>{entry_xml}</JMdict>\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match=expected_error):
        list(parse_jmdict(xml_path))


def test_parse_jmdict_keeps_only_english_glosses(tmp_path: Path) -> None:
    xml_path = tmp_path / "multilingual.xml"
    xml_path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE JMdict [<!ENTITY v1 "Ichidan verb">]>\n'
        "<JMdict><entry>"
        "<ent_seq>1358280</ent_seq>"
        "<k_ele><keb>食べる</keb></k_ele>"
        "<r_ele><reb>たべる</reb></r_ele>"
        "<sense>"
        "<pos>&v1;</pos>"
        "<gloss>to eat</gloss>"
        '<gloss xml:lang="eng">to live on</gloss>'
        '<gloss xml:lang="fre">manger</gloss>'
        '<gloss xml:lang="ger">essen</gloss>'
        "</sense>"
        "</entry></JMdict>\n",
        encoding="utf-8",
    )

    entries = list(parse_jmdict(xml_path))

    assert len(entries) == 1
    assert entries[0].glosses == ("to eat", "to live on")


# Unicode normalization tests


@pytest.mark.parametrize(
    ("kanji", "readings", "query"),
    [
        pytest.param(
            ("食べる",),
            ("たべる",),
            "食べる",
            id="already-normalized",
        ),
        pytest.param(
            ("食べる",),
            ("たべる",),
            "食へ\u3099る",
            id="nfd-decomposed-dakuten-kanji",
        ),
        pytest.param(
            ("食べる",),
            ("たべる",),
            "たへ\u3099る",
            id="nfd-decomposed-dakuten-reading",
        ),
        pytest.param(
            (),
            ("ギンコウ",),
            "ｷﾞﾝｺｳ",
            id="half-width-kana-with-dakuten",
        ),
        pytest.param(
            (),
            ("キロ",),
            "㌔",
            id="length-changing-compat-char",
        ),
        pytest.param(
            ("ＰＣ",),
            ("ピーシー",),
            "PC",
            id="full-width-latin-indexed-entry",
        ),
        pytest.param(
            ("PC",),
            ("ピーシー",),
            "ＰＣ",
            id="full-width-latin-query",
        ),
    ],
)
def test_lookup_normalizes_unicode_nfkc(
    kanji: tuple[str, ...],
    readings: tuple[str, ...],
    query: str,
) -> None:
    entry = make_entry(entry_id="1", kanji=kanji, readings=readings)
    dictionary = Dictionary([entry])

    assert dictionary.lookup(query) == (entry,)


@pytest.mark.parametrize(
    ("kanji", "readings", "query"),
    [
        pytest.param(
            (),
            ("ぎんこう",),
            "ギンコウ",
            id="no-kana-folding-katakana",
        ),
        pytest.param(
            (),
            ("ぎんこう",),
            "ｷﾞﾝｺｳ",
            id="no-kana-folding-half-width-katakana",
        ),
        pytest.param(
            ("ＰＣ",),
            ("ピーシー",),
            "pc",
            id="no-latin-case-folding",
        ),
        pytest.param(
            ("食べる",),
            ("たべる",),
            "食べる ",
            id="no-trailing-whitespace-trim",
        ),
        pytest.param(
            ("食べる",),
            ("たべる",),
            " 食べる",
            id="no-leading-whitespace-trim",
        ),
        pytest.param(
            ("食べる",),
            ("たべる",),
            "",
            id="empty-query",
        ),
    ],
)
def test_lookup_normalization_policy_boundaries(
    kanji: tuple[str, ...],
    readings: tuple[str, ...],
    query: str,
) -> None:
    entry = make_entry(entry_id="1", kanji=kanji, readings=readings)
    dictionary = Dictionary([entry])

    assert dictionary.lookup(query) == ()
