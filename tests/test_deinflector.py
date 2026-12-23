import pytest

from genkei.deinflector import Candidate, deinflect
from genkei.rules import RULES, Condition


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        ("食べた", Candidate("食べる", Condition.V1, ("past",))),
        ("食べて", Candidate("食べる", Condition.V1, ("te-form",))),
        ("食べない", Candidate("食べる", Condition.V1, ("negative",))),
        ("高かった", Candidate("高い", Condition.ADJ_I, ("past",))),
    ],
)
def test_single_step_deinflection(surface: str, expected: Candidate) -> None:
    results = deinflect(surface)
    assert expected in results


def test_chained_negative_past() -> None:
    results = deinflect("食べなかった")
    assert Candidate("食べない", Condition.ADJ_I, ("past",)) in results
    assert Candidate("食べる", Condition.V1, ("past", "negative")) in results


def test_empty_input_returns_empty_tuple() -> None:
    assert deinflect("") == ()


@pytest.mark.parametrize("word", ["食べる", "猫"])
def test_uninflected_word_returns_only_original(word: str) -> None:
    assert deinflect(word) == (Candidate(word, Condition.NONE, ()),)


def test_original_candidate_is_preserved_first() -> None:
    results = deinflect("食べた")
    assert results[0] == Candidate("食べた", Condition.NONE, ())


@pytest.mark.parametrize(
    ("suffix_only", "forbidden_text"),
    [
        ("た", "る"),
        ("て", "る"),
        ("ない", "る"),
        ("かった", "い"),
    ],
)
def test_suffix_without_stem_does_not_produce_empty_stem(
    suffix_only: str,
    forbidden_text: str,
) -> None:
    results = deinflect(suffix_only)
    assert results[0] == Candidate(suffix_only, Condition.NONE, ())
    assert all(candidate.text != forbidden_text for candidate in results)


def test_rules_invariants() -> None:
    assert len(RULES) > 0
    for rule in RULES:
        assert rule.name != ""
        assert rule.match_suffix != ""
        assert rule.conditions_out != Condition.NONE
