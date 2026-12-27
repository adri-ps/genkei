import pytest

from genkei.dictionary import Dictionary, Entry

pytestmark = pytest.mark.slow


def test_real_jmdict_satisfies_parser_invariants(
    jmdict_entries: tuple[Entry, ...],
) -> None:
    has_kana_only = False
    has_multiple_kanji = False
    has_multiple_readings = False
    has_multiple_glosses = False

    for entry in jmdict_entries:
        assert entry.id
        assert len(entry.readings) >= 1
        assert len(entry.pos) >= 1
        assert len(entry.glosses) >= 1
        assert len(entry.pos) == len(set(entry.pos))
        if not entry.kanji:
            has_kana_only = True
        if len(entry.kanji) > 1:
            has_multiple_kanji = True
        if len(entry.readings) > 1:
            has_multiple_readings = True
        if len(entry.glosses) > 1:
            has_multiple_glosses = True

    assert len(jmdict_entries) > 200_000
    assert has_kana_only
    assert has_multiple_kanji
    assert has_multiple_readings
    assert has_multiple_glosses


def test_real_jmdict_maps_pos_entity_codes_and_indexes_entries(
    jmdict_dictionary: Dictionary,
) -> None:
    (taberu,) = jmdict_dictionary.lookup("食べる")
    assert taberu.id == "1358280"
    assert "たべる" in taberu.readings
    assert "v1" in taberu.pos
    assert "to eat" in taberu.glosses

    assert len(jmdict_dictionary.lookup("はし")) >= 2
    assert len(jmdict_dictionary.lookup("きる")) >= 2
    assert len(jmdict_dictionary.lookup("する")) >= 1
    assert jmdict_dictionary.lookup("存在しない単語テスト") == ()
