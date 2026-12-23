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


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        # Past (-た / -だ)
        ("買った", Candidate("買う", Condition.V5U, ("past",))),
        ("待った", Candidate("待つ", Condition.V5T, ("past",))),
        ("走った", Candidate("走る", Condition.V5R, ("past",))),
        ("読んだ", Candidate("読む", Condition.V5M, ("past",))),
        ("遊んだ", Candidate("遊ぶ", Condition.V5B, ("past",))),
        ("死んだ", Candidate("死ぬ", Condition.V5N, ("past",))),
        ("書いた", Candidate("書く", Condition.V5K, ("past",))),
        ("泳いだ", Candidate("泳ぐ", Condition.V5G, ("past",))),
        ("話した", Candidate("話す", Condition.V5S, ("past",))),
        ("行った", Candidate("行く", Condition.V5K_S, ("past",))),
        # Te-form (-て / -で)
        ("買って", Candidate("買う", Condition.V5U, ("te-form",))),
        ("待って", Candidate("待つ", Condition.V5T, ("te-form",))),
        ("走って", Candidate("走る", Condition.V5R, ("te-form",))),
        ("読んで", Candidate("読む", Condition.V5M, ("te-form",))),
        ("遊んで", Candidate("遊ぶ", Condition.V5B, ("te-form",))),
        ("死んで", Candidate("死ぬ", Condition.V5N, ("te-form",))),
        ("書いて", Candidate("書く", Condition.V5K, ("te-form",))),
        ("泳いで", Candidate("泳ぐ", Condition.V5G, ("te-form",))),
        ("話して", Candidate("話す", Condition.V5S, ("te-form",))),
        ("行って", Candidate("行く", Condition.V5K_S, ("te-form",))),
    ],
)
def test_godan_te_ta_deinflection(surface: str, expected: Candidate) -> None:
    results = deinflect(surface)
    assert expected in results


def test_iku_uses_v5k_s_instead_of_v5k() -> None:
    iku_results = deinflect("行った")
    assert Candidate("行く", Condition.V5K_S, ("past",)) in iku_results
    assert Candidate("行く", Condition.V5K, ("past",)) not in iku_results

    kaku_results = deinflect("書いた")
    assert Candidate("書く", Condition.V5K, ("past",)) in kaku_results
    assert Candidate("書く", Condition.V5K_S, ("past",)) not in kaku_results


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
    ("suffix_only", "forbidden_texts"),
    [
        ("た", ("る",)),
        ("て", ("る",)),
        ("ない", ("る",)),
        ("かった", ("い",)),
        ("った", ("う", "つ", "る", "く")),
        ("って", ("う", "つ", "る", "く")),
        ("んだ", ("む", "ぶ", "ぬ")),
        ("んで", ("む", "ぶ", "ぬ")),
        ("いた", ("く",)),
        ("いて", ("く",)),
        ("いだ", ("ぐ",)),
        ("いで", ("ぐ",)),
        ("した", ("す",)),
        ("して", ("す",)),
    ],
)
def test_suffix_without_stem_does_not_produce_empty_stem(
    suffix_only: str,
    forbidden_texts: tuple[str, ...],
) -> None:
    results = deinflect(suffix_only)
    assert results[0] == Candidate(suffix_only, Condition.NONE, ())
    assert all(candidate.text not in forbidden_texts for candidate in results)


def test_rules_invariants() -> None:
    assert len(RULES) > 0
    for rule in RULES:
        assert rule.name != ""
        assert rule.match_suffix != ""
        assert rule.conditions_out != Condition.NONE
