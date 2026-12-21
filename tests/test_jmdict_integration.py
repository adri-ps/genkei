from pathlib import Path

import pytest

from genkei.dictionary import Dictionary, parse_jmdict

JMDICT_PATH = Path(__file__).parent.parent / "data" / "JMdict_e"

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(
        not JMDICT_PATH.exists(),
        reason="Real JMdict_e file not found in data/JMdict_e",
    ),
]


@pytest.fixture(scope="session")
def real_dictionary() -> Dictionary:
    return Dictionary.from_jmdict(JMDICT_PATH)


def test_real_jmdict_satisfies_parser_invariants() -> None:
    count = 0
    has_kana_only = False
    has_multiple_kanji = False
    has_multiple_readings = False
    has_multiple_glosses = False

    for entry in parse_jmdict(JMDICT_PATH):
        count += 1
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

    assert count > 200_000
    assert has_kana_only
    assert has_multiple_kanji
    assert has_multiple_readings
    assert has_multiple_glosses


def test_real_jmdict_expands_entities_and_indexes_entries(
    real_dictionary: Dictionary,
) -> None:
    (taberu,) = real_dictionary.lookup("食べる")
    assert taberu.id == "1358280"
    assert "たべる" in taberu.readings
    assert "Ichidan verb" in taberu.pos
    assert "to eat" in taberu.glosses

    assert len(real_dictionary.lookup("はし")) >= 2
    assert len(real_dictionary.lookup("きる")) >= 2
    assert len(real_dictionary.lookup("する")) >= 1
    assert real_dictionary.lookup("存在しない単語テスト") == ()
