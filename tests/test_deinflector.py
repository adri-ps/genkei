from collections import deque

import pytest

from genkei import deinflector as deinflector_mod
from genkei._normalize import normalize
from genkei.deinflector import Candidate, deinflect
from genkei.rules import INTERNAL_CONDITIONS, RULES, Condition, Rule


def _matches(
    results: tuple[Candidate, ...],
    text: str,
    condition: Condition,
    applied_rules: tuple[str, ...] | None = None,
) -> bool:
    return any(
        c.text == text
        and (
            c.conditions == Condition.NONE
            if condition == Condition.NONE
            else bool(c.conditions & condition)
        )
        and (applied_rules is None or c.applied_rules == applied_rules)
        for c in results
    )


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        ("食べた", "食べる", Condition.V1, ("past",)),
        ("食べて", "食べる", Condition.V1, ("te-form",)),
        ("食べない", "食べる", Condition.V1, ("negative",)),
        ("食べます", "食べる", Condition.V1, ("polite present",)),
        ("食べました", "食べる", Condition.V1, ("polite past",)),
        ("食べません", "食べる", Condition.V1, ("polite negative present",)),
        ("食べませんでした", "食べる", Condition.V1, ("polite negative past",)),
        ("食べましょう", "食べる", Condition.V1, ("polite volitional",)),
        ("食べよう", "食べる", Condition.V1, ("volitional",)),
        ("見よう", "見る", Condition.V1, ("volitional",)),
        ("食べれば", "食べる", Condition.V1, ("conditional (-ba)",)),
        ("見れば", "見る", Condition.V1, ("conditional (-ba)",)),
        ("食べろ", "食べる", Condition.V1, ("imperative",)),
        ("食べよ", "食べる", Condition.V1, ("imperative",)),
        ("見ろ", "見る", Condition.V1, ("imperative",)),
        ("見よ", "見る", Condition.V1, ("imperative",)),
        ("食べたい", "食べる", Condition.V1, ("desiderative",)),
        ("食べられる", "食べる", Condition.V1, ("passive/potential",)),
        ("食べれる", "食べる", Condition.V1, ("potential",)),
        ("食べさせる", "食べる", Condition.V1, ("causative",)),
        ("食べさす", "食べる", Condition.V1, ("short causative",)),
    ],
)
def test_ichidan_single_step_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        # Past (-た / -だ)
        ("買った", "買う", Condition.V5U, ("past",)),
        ("待った", "待つ", Condition.V5T, ("past",)),
        ("走った", "走る", Condition.V5R, ("past",)),
        ("読んだ", "読む", Condition.V5M, ("past",)),
        ("遊んだ", "遊ぶ", Condition.V5B, ("past",)),
        ("死んだ", "死ぬ", Condition.V5N, ("past",)),
        ("書いた", "書く", Condition.V5K, ("past",)),
        ("泳いだ", "泳ぐ", Condition.V5G, ("past",)),
        ("話した", "話す", Condition.V5S, ("past",)),
        ("行った", "行く", Condition.V5K_S, ("past",)),
        # Te-form (-て / -で)
        ("買って", "買う", Condition.V5U, ("te-form",)),
        ("待って", "待つ", Condition.V5T, ("te-form",)),
        ("走って", "走る", Condition.V5R, ("te-form",)),
        ("読んで", "読む", Condition.V5M, ("te-form",)),
        ("遊んで", "遊ぶ", Condition.V5B, ("te-form",)),
        ("死んで", "死ぬ", Condition.V5N, ("te-form",)),
        ("書いて", "書く", Condition.V5K, ("te-form",)),
        ("泳いで", "泳ぐ", Condition.V5G, ("te-form",)),
        ("話して", "話す", Condition.V5S, ("te-form",)),
        ("行って", "行く", Condition.V5K_S, ("te-form",)),
    ],
)
def test_godan_te_ta_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        ("買わない", "買う", Condition.V5U, ("negative",)),
        ("待たない", "待つ", Condition.V5T, ("negative",)),
        ("走らない", "走る", Condition.V5R, ("negative",)),
        ("読まない", "読む", Condition.V5M, ("negative",)),
        ("遊ばない", "遊ぶ", Condition.V5B, ("negative",)),
        ("死なない", "死ぬ", Condition.V5N, ("negative",)),
        ("書かない", "書く", Condition.V5K, ("negative",)),
        ("行かない", "行く", Condition.V5K_S, ("negative",)),
        ("泳がない", "泳ぐ", Condition.V5G, ("negative",)),
        ("話さない", "話す", Condition.V5S, ("negative",)),
    ],
)
def test_godan_negative_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("stem", "dictionary_form", "i_row", "condition"),
    [
        ("買", "買う", "い", Condition.V5U),
        ("待", "待つ", "ち", Condition.V5T),
        ("走", "走る", "り", Condition.V5R),
        ("読", "読む", "み", Condition.V5M),
        ("遊", "遊ぶ", "び", Condition.V5B),
        ("死", "死ぬ", "に", Condition.V5N),
        ("書", "書く", "き", Condition.V5K),
        ("行", "行く", "き", Condition.V5K_S),
        ("泳", "泳ぐ", "ぎ", Condition.V5G),
        ("話", "話す", "し", Condition.V5S),
    ],
)
@pytest.mark.parametrize(
    ("polite_suffix", "rule_name"),
    [
        ("ます", "polite present"),
        ("ました", "polite past"),
        ("ません", "polite negative present"),
        ("ませんでした", "polite negative past"),
        ("ましょう", "polite volitional"),
    ],
)
def test_godan_polite_deinflection(
    stem: str,
    dictionary_form: str,
    i_row: str,
    condition: Condition,
    polite_suffix: str,
    rule_name: str,
) -> None:
    surface = f"{stem}{i_row}{polite_suffix}"
    results = deinflect(surface)
    assert _matches(results, dictionary_form, condition, (rule_name,))


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        ("買いたい", "買う", Condition.V5U, ("desiderative",)),
        ("待ちたい", "待つ", Condition.V5T, ("desiderative",)),
        ("走りたい", "走る", Condition.V5R, ("desiderative",)),
        ("読みたい", "読む", Condition.V5M, ("desiderative",)),
        ("遊びたい", "遊ぶ", Condition.V5B, ("desiderative",)),
        ("死にたい", "死ぬ", Condition.V5N, ("desiderative",)),
        ("書きたい", "書く", Condition.V5K, ("desiderative",)),
        ("行きたい", "行く", Condition.V5K_S, ("desiderative",)),
        ("泳ぎたい", "泳ぐ", Condition.V5G, ("desiderative",)),
        ("話したい", "話す", Condition.V5S, ("desiderative",)),
    ],
)
def test_godan_desiderative_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        # Volitional (-おう)
        ("買おう", "買う", Condition.V5U, ("volitional",)),
        ("待とう", "待つ", Condition.V5T, ("volitional",)),
        ("走ろう", "走る", Condition.V5R, ("volitional",)),
        ("読もう", "読む", Condition.V5M, ("volitional",)),
        ("遊ぼう", "遊ぶ", Condition.V5B, ("volitional",)),
        ("死のう", "死ぬ", Condition.V5N, ("volitional",)),
        ("書こう", "書く", Condition.V5K, ("volitional",)),
        ("行こう", "行く", Condition.V5K_S, ("volitional",)),
        ("泳ごう", "泳ぐ", Condition.V5G, ("volitional",)),
        ("話そう", "話す", Condition.V5S, ("volitional",)),
        # Conditional (-えば)
        ("買えば", "買う", Condition.V5U, ("conditional (-ba)",)),
        ("待てば", "待つ", Condition.V5T, ("conditional (-ba)",)),
        ("走れば", "走る", Condition.V5R, ("conditional (-ba)",)),
        ("読めば", "読む", Condition.V5M, ("conditional (-ba)",)),
        ("遊べば", "遊ぶ", Condition.V5B, ("conditional (-ba)",)),
        ("死ねば", "死ぬ", Condition.V5N, ("conditional (-ba)",)),
        ("書けば", "書く", Condition.V5K, ("conditional (-ba)",)),
        ("行けば", "行く", Condition.V5K_S, ("conditional (-ba)",)),
        ("泳げば", "泳ぐ", Condition.V5G, ("conditional (-ba)",)),
        ("話せば", "話す", Condition.V5S, ("conditional (-ba)",)),
        # Imperative (e-stem)
        ("買え", "買う", Condition.V5U, ("imperative",)),
        ("待て", "待つ", Condition.V5T, ("imperative",)),
        ("走れ", "走る", Condition.V5R, ("imperative",)),
        ("読め", "読む", Condition.V5M, ("imperative",)),
        ("遊べ", "遊ぶ", Condition.V5B, ("imperative",)),
        ("死ね", "死ぬ", Condition.V5N, ("imperative",)),
        ("書け", "書く", Condition.V5K, ("imperative",)),
        ("行け", "行く", Condition.V5K_S, ("imperative",)),
        ("泳げ", "泳ぐ", Condition.V5G, ("imperative",)),
        ("話せ", "話す", Condition.V5S, ("imperative",)),
    ],
)
def test_godan_volitional_conditional_imperative(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        # Passive (-あれる)
        ("買われる", "買う", Condition.V5U, ("passive",)),
        ("待たれる", "待つ", Condition.V5T, ("passive",)),
        ("走られる", "走る", Condition.V5R, ("passive",)),
        ("飲まれる", "飲む", Condition.V5M, ("passive",)),
        ("遊ばれる", "遊ぶ", Condition.V5B, ("passive",)),
        ("死なれる", "死ぬ", Condition.V5N, ("passive",)),
        ("書かれる", "書く", Condition.V5K, ("passive",)),
        ("行かれる", "行く", Condition.V5K_S, ("passive",)),
        ("泳がれる", "泳ぐ", Condition.V5G, ("passive",)),
        ("話される", "話す", Condition.V5S, ("passive",)),
        # Potential (-える)
        ("買える", "買う", Condition.V5U, ("potential",)),
        ("待てる", "待つ", Condition.V5T, ("potential",)),
        ("走れる", "走る", Condition.V5R, ("potential",)),
        ("飲める", "飲む", Condition.V5M, ("potential",)),
        ("遊べる", "遊ぶ", Condition.V5B, ("potential",)),
        ("死ねる", "死ぬ", Condition.V5N, ("potential",)),
        ("書ける", "書く", Condition.V5K, ("potential",)),
        ("行ける", "行く", Condition.V5K_S, ("potential",)),
        ("泳げる", "泳ぐ", Condition.V5G, ("potential",)),
        ("話せる", "話す", Condition.V5S, ("potential",)),
        # Causative (-あせる)
        ("買わせる", "買う", Condition.V5U, ("causative",)),
        ("待たせる", "待つ", Condition.V5T, ("causative",)),
        ("走らせる", "走る", Condition.V5R, ("causative",)),
        ("飲ませる", "飲む", Condition.V5M, ("causative",)),
        ("遊ばせる", "遊ぶ", Condition.V5B, ("causative",)),
        ("死なせる", "死ぬ", Condition.V5N, ("causative",)),
        ("書かせる", "書く", Condition.V5K, ("causative",)),
        ("行かせる", "行く", Condition.V5K_S, ("causative",)),
        ("泳がせる", "泳ぐ", Condition.V5G, ("causative",)),
        ("話させる", "話す", Condition.V5S, ("causative",)),
        # Short causative (-あす, excluding V5S)
        ("買わす", "買う", Condition.V5U, ("short causative",)),
        ("待たす", "待つ", Condition.V5T, ("short causative",)),
        ("走らす", "走る", Condition.V5R, ("short causative",)),
        ("飲ます", "飲む", Condition.V5M, ("short causative",)),
        ("遊ばす", "遊ぶ", Condition.V5B, ("short causative",)),
        ("死なす", "死ぬ", Condition.V5N, ("short causative",)),
        ("書かす", "書く", Condition.V5K, ("short causative",)),
        ("行かす", "行く", Condition.V5K_S, ("short causative",)),
        ("泳がす", "泳ぐ", Condition.V5G, ("short causative",)),
    ],
)
def test_godan_voice_and_potential_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        # Irregular polite forms (-い + ます...)
        ("くださいます", "くださる", Condition.V5ARU, ("polite present",)),
        ("いらっしゃいました", "いらっしゃる", Condition.V5ARU, ("polite past",)),
        (
            "おっしゃいません",
            "おっしゃる",
            Condition.V5ARU,
            ("polite negative present",),
        ),
        ("なさいませんでした", "なさる", Condition.V5ARU, ("polite negative past",)),
        ("ございましょう", "ござる", Condition.V5ARU, ("polite volitional",)),
        # Irregular imperative (-い)
        ("ください", "くださる", Condition.V5ARU, ("imperative",)),
        ("いらっしゃい", "いらっしゃる", Condition.V5ARU, ("imperative",)),
        ("おっしゃい", "おっしゃる", Condition.V5ARU, ("imperative",)),
        ("なさい", "なさる", Condition.V5ARU, ("imperative",)),
        # Regular paradigm inherited via V5R | V5ARU
        ("くださった", "くださる", Condition.V5ARU, ("past",)),
        ("くださって", "くださる", Condition.V5ARU, ("te-form",)),
        ("くださらない", "くださる", Condition.V5ARU, ("negative",)),
        ("くだされば", "くださる", Condition.V5ARU, ("conditional (-ba)",)),
        ("くださったら", "くださる", Condition.V5ARU, ("conditional (-tara)", "past")),
        (
            "いらっしゃっている",
            "いらっしゃる",
            Condition.V5ARU,
            ("continuous", "te-form"),
        ),
        (
            "おっしゃっていた",
            "おっしゃる",
            Condition.V5ARU,
            ("past", "continuous", "te-form"),
        ),
        ("なさらなかった", "なさる", Condition.V5ARU, ("past", "negative")),
        ("おっしゃろう", "おっしゃる", Condition.V5ARU, ("volitional",)),
        ("おっしゃりたい", "おっしゃる", Condition.V5ARU, ("desiderative",)),
        ("おっしゃられる", "おっしゃる", Condition.V5ARU, ("passive",)),
        ("おっしゃれる", "おっしゃる", Condition.V5ARU, ("potential",)),
        ("おっしゃらせる", "おっしゃる", Condition.V5ARU, ("causative",)),
        ("おっしゃらす", "おっしゃる", Condition.V5ARU, ("short causative",)),
    ],
)
def test_v5aru_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        # Standalone する
        ("した", "する", Condition.VS_I, ("past",)),
        ("して", "する", Condition.VS_I, ("te-form",)),
        ("しない", "する", Condition.VS_I, ("negative",)),
        ("します", "する", Condition.VS_I, ("polite present",)),
        ("しました", "する", Condition.VS_I, ("polite past",)),
        ("しません", "する", Condition.VS_I, ("polite negative present",)),
        ("しませんでした", "する", Condition.VS_I, ("polite negative past",)),
        ("しましょう", "する", Condition.VS_I, ("polite volitional",)),
        ("しよう", "する", Condition.VS_I, ("volitional",)),
        ("すれば", "する", Condition.VS_I, ("conditional (-ba)",)),
        ("したら", "する", Condition.VS_I, ("conditional (-tara)", "past")),
        ("しろ", "する", Condition.VS_I, ("imperative",)),
        ("せよ", "する", Condition.VS_I, ("imperative",)),
        ("したい", "する", Condition.VS_I, ("desiderative",)),
        ("される", "する", Condition.VS_I, ("passive",)),
        ("させる", "する", Condition.VS_I, ("causative",)),
        ("さす", "する", Condition.VS_I, ("short causative",)),
        ("させられる", "する", Condition.VS_I, ("passive/potential", "causative")),
        ("さされる", "する", Condition.VS_I, ("passive", "short causative")),
        # Chained standalone する
        ("している", "する", Condition.VS_I, ("continuous", "te-form")),
        ("してる", "する", Condition.VS_I, ("short continuous", "te-form")),
        ("してしまう", "する", Condition.VS_I, ("completion/regret", "te-form")),
        ("しちゃう", "する", Condition.VS_I, ("short completion/regret", "te-form")),
        ("しておく", "する", Condition.VS_I, ("preparatory", "te-form")),
        ("しとく", "する", Condition.VS_I, ("short preparatory", "te-form")),
        ("しなかった", "する", Condition.VS_I, ("past", "negative")),
        (
            "しなかったら",
            "する",
            Condition.VS_I,
            ("conditional (-tara)", "past", "negative"),
        ),
        ("されなかった", "する", Condition.VS_I, ("past", "negative", "passive")),
        (
            "させられたら",
            "する",
            Condition.VS_I,
            ("conditional (-tara)", "past", "passive/potential", "causative"),
        ),
        # Compound する
        ("勉強した", "勉強する", Condition.VS_I, ("past",)),
        (
            "勉強してた",
            "勉強する",
            Condition.VS_I,
            ("past", "short continuous", "te-form"),
        ),
        (
            "勉強させられた",
            "勉強する",
            Condition.VS_I,
            ("past", "passive/potential", "causative"),
        ),
        (
            "勉強さされた",
            "勉強する",
            Condition.VS_I,
            ("past", "passive", "short causative"),
        ),
        (
            "勉強しなければ",
            "勉強する",
            Condition.VS_I,
            ("conditional (-ba)", "negative"),
        ),
    ],
)
def test_suru_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        # Kanji 来る
        ("来た", "来る", Condition.VK, ("past",)),
        ("来て", "来る", Condition.VK, ("te-form",)),
        ("来ない", "来る", Condition.VK, ("negative",)),
        ("来ます", "来る", Condition.VK, ("polite present",)),
        ("来ました", "来る", Condition.VK, ("polite past",)),
        ("来ません", "来る", Condition.VK, ("polite negative present",)),
        ("来ませんでした", "来る", Condition.VK, ("polite negative past",)),
        ("来ましょう", "来る", Condition.VK, ("polite volitional",)),
        ("来よう", "来る", Condition.VK, ("volitional",)),
        ("来れば", "来る", Condition.VK, ("conditional (-ba)",)),
        ("来たら", "来る", Condition.VK, ("conditional (-tara)", "past")),
        ("来い", "来る", Condition.VK, ("imperative",)),
        ("来たい", "来る", Condition.VK, ("desiderative",)),
        ("来られる", "来る", Condition.VK, ("passive/potential",)),
        ("来れる", "来る", Condition.VK, ("potential",)),
        ("来させる", "来る", Condition.VK, ("causative",)),
        ("来さす", "来る", Condition.VK, ("short causative",)),
        ("来させられる", "来る", Condition.VK, ("passive/potential", "causative")),
        ("来さされる", "来る", Condition.VK, ("passive", "short causative")),
        # Kana くる
        ("きた", "くる", Condition.VK, ("past",)),
        ("きて", "くる", Condition.VK, ("te-form",)),
        ("こない", "くる", Condition.VK, ("negative",)),
        ("きます", "くる", Condition.VK, ("polite present",)),
        ("きました", "くる", Condition.VK, ("polite past",)),
        ("きません", "くる", Condition.VK, ("polite negative present",)),
        ("きませんでした", "くる", Condition.VK, ("polite negative past",)),
        ("きましょう", "くる", Condition.VK, ("polite volitional",)),
        ("こよう", "くる", Condition.VK, ("volitional",)),
        ("くれば", "くる", Condition.VK, ("conditional (-ba)",)),
        ("きたら", "くる", Condition.VK, ("conditional (-tara)", "past")),
        ("こい", "くる", Condition.VK, ("imperative",)),
        ("きたい", "くる", Condition.VK, ("desiderative",)),
        ("こられる", "くる", Condition.VK, ("passive/potential",)),
        ("これる", "くる", Condition.VK, ("potential",)),
        ("こさせる", "くる", Condition.VK, ("causative",)),
        ("こさす", "くる", Condition.VK, ("short causative",)),
        ("こさせられる", "くる", Condition.VK, ("passive/potential", "causative")),
        ("こさされる", "くる", Condition.VK, ("passive", "short causative")),
        # Chained & compound 来る / くる
        ("来ている", "来る", Condition.VK, ("continuous", "te-form")),
        ("きている", "くる", Condition.VK, ("continuous", "te-form")),
        ("来てる", "来る", Condition.VK, ("short continuous", "te-form")),
        ("きてる", "くる", Condition.VK, ("short continuous", "te-form")),
        ("来てしまう", "来る", Condition.VK, ("completion/regret", "te-form")),
        ("きちゃう", "くる", Condition.VK, ("short completion/regret", "te-form")),
        ("来なかった", "来る", Condition.VK, ("past", "negative")),
        ("こなかった", "くる", Condition.VK, ("past", "negative")),
        (
            "来られなかった",
            "来る",
            Condition.VK,
            ("past", "negative", "passive/potential"),
        ),
        (
            "こられなかった",
            "くる",
            Condition.VK,
            ("past", "negative", "passive/potential"),
        ),
        ("持ってきた", "持ってくる", Condition.VK, ("past",)),
        ("持って来た", "持って来る", Condition.VK, ("past",)),
        ("持ってこい", "持ってくる", Condition.VK, ("imperative",)),
        ("持ってこなかった", "持ってくる", Condition.VK, ("past", "negative")),
        (
            "持ってきてた",
            "持ってくる",
            Condition.VK,
            ("past", "short continuous", "te-form"),
        ),
    ],
)
def test_kuru_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        # Regular i-adjectives
        ("高かった", "高い", Condition.ADJ_I, ("past",)),
        ("高くない", "高い", Condition.ADJ_I, ("negative",)),
        ("高くて", "高い", Condition.ADJ_I, ("te-form",)),
        ("高ければ", "高い", Condition.ADJ_I, ("conditional (-ba)",)),
        # Standalone いい (allow_empty_stem=True)
        ("よかった", "いい", Condition.ADJ_IX, ("past",)),
        ("よくない", "いい", Condition.ADJ_IX, ("negative",)),
        ("よくて", "いい", Condition.ADJ_IX, ("te-form",)),
        ("よければ", "いい", Condition.ADJ_IX, ("conditional (-ba)",)),
        # Compound いい
        ("かっこよかった", "かっこいい", Condition.ADJ_IX, ("past",)),
        ("かっこよくない", "かっこいい", Condition.ADJ_IX, ("negative",)),
        ("かっこよくて", "かっこいい", Condition.ADJ_IX, ("te-form",)),
        ("かっこよければ", "かっこいい", Condition.ADJ_IX, ("conditional (-ba)",)),
    ],
)
def test_adj_i_and_adj_ix_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        ("食べたら", "食べる", Condition.V1, ("conditional (-tara)", "past")),
        ("見たら", "見る", Condition.V1, ("conditional (-tara)", "past")),
        ("買ったら", "買う", Condition.V5U, ("conditional (-tara)", "past")),
        ("待ったら", "待つ", Condition.V5T, ("conditional (-tara)", "past")),
        ("走ったら", "走る", Condition.V5R, ("conditional (-tara)", "past")),
        ("読んだら", "読む", Condition.V5M, ("conditional (-tara)", "past")),
        ("遊んだら", "遊ぶ", Condition.V5B, ("conditional (-tara)", "past")),
        ("死んだら", "死ぬ", Condition.V5N, ("conditional (-tara)", "past")),
        ("書いたら", "書く", Condition.V5K, ("conditional (-tara)", "past")),
        ("行ったら", "行く", Condition.V5K_S, ("conditional (-tara)", "past")),
        ("泳いだら", "泳ぐ", Condition.V5G, ("conditional (-tara)", "past")),
        ("話したら", "話す", Condition.V5S, ("conditional (-tara)", "past")),
        ("高かったら", "高い", Condition.ADJ_I, ("conditional (-tara)", "past")),
        ("よかったら", "いい", Condition.ADJ_IX, ("conditional (-tara)", "past")),
        (
            "かっこよかったら",
            "かっこいい",
            Condition.ADJ_IX,
            ("conditional (-tara)", "past"),
        ),
    ],
)
def test_conditional_tara_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("expected_text", "expected_condition", "expected_rules"),
    [
        ("食べた", Condition.PAST, ("conditional (-tara)",)),
        ("食べる", Condition.V1, ("conditional (-tara)", "past")),
    ],
)
def test_tara_preserves_intermediate_past_candidate(
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect("食べたら")
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    (
        "surface",
        "dictionary_form",
        "expected_condition",
        "forbidden_condition",
        "expected_rules",
    ),
    [
        ("行った", "行く", Condition.V5K_S, Condition.V5K, ("past",)),
        (
            "行ったら",
            "行く",
            Condition.V5K_S,
            Condition.V5K,
            ("conditional (-tara)", "past"),
        ),
        ("書いた", "書く", Condition.V5K, Condition.V5K_S, ("past",)),
        (
            "書いたら",
            "書く",
            Condition.V5K,
            Condition.V5K_S,
            ("conditional (-tara)", "past"),
        ),
        ("行って", "行く", Condition.V5K_S, Condition.V5K, ("te-form",)),
        ("書いて", "書く", Condition.V5K, Condition.V5K_S, ("te-form",)),
    ],
)
def test_iku_uses_v5k_s_instead_of_v5k(
    surface: str,
    dictionary_form: str,
    expected_condition: Condition,
    forbidden_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, dictionary_form, expected_condition, expected_rules)
    assert not _matches(results, dictionary_form, forbidden_condition)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        ("食べなかった", "食べる", Condition.V1, ("past", "negative")),
        ("食べなくて", "食べる", Condition.V1, ("te-form", "negative")),
        ("食べなければ", "食べる", Condition.V1, ("conditional (-ba)", "negative")),
        (
            "食べなかったら",
            "食べる",
            Condition.V1,
            ("conditional (-tara)", "past", "negative"),
        ),
        ("買わなかった", "買う", Condition.V5U, ("past", "negative")),
        ("買わなくて", "買う", Condition.V5U, ("te-form", "negative")),
        ("飲まなければ", "飲む", Condition.V5M, ("conditional (-ba)", "negative")),
        (
            "飲まなかったら",
            "飲む",
            Condition.V5M,
            ("conditional (-tara)", "past", "negative"),
        ),
        ("行かなかった", "行く", Condition.V5K_S, ("past", "negative")),
        ("高くなかった", "高い", Condition.ADJ_I, ("past", "negative")),
        ("高くなくて", "高い", Condition.ADJ_I, ("te-form", "negative")),
        ("よくなかった", "いい", Condition.ADJ_IX, ("past", "negative")),
        ("よくなくて", "いい", Condition.ADJ_IX, ("te-form", "negative")),
        ("かっこよくなかった", "かっこいい", Condition.ADJ_IX, ("past", "negative")),
        # Desiderative chaining (2-step and 3-step)
        ("食べたかった", "食べる", Condition.V1, ("past", "desiderative")),
        ("食べたくない", "食べる", Condition.V1, ("negative", "desiderative")),
        ("食べたくて", "食べる", Condition.V1, ("te-form", "desiderative")),
        (
            "食べたくなかった",
            "食べる",
            Condition.V1,
            ("past", "negative", "desiderative"),
        ),
        (
            "食べたくなくて",
            "食べる",
            Condition.V1,
            ("te-form", "negative", "desiderative"),
        ),
        (
            "食べたくなければ",
            "食べる",
            Condition.V1,
            ("conditional (-ba)", "negative", "desiderative"),
        ),
        (
            "食べたかったら",
            "食べる",
            Condition.V1,
            ("conditional (-tara)", "past", "desiderative"),
        ),
        ("買いたかった", "買う", Condition.V5U, ("past", "desiderative")),
        ("買いたくない", "買う", Condition.V5U, ("negative", "desiderative")),
        ("買いたくて", "買う", Condition.V5U, ("te-form", "desiderative")),
        (
            "買いたくなかった",
            "買う",
            Condition.V5U,
            ("past", "negative", "desiderative"),
        ),
        (
            "行きたくなかった",
            "行く",
            Condition.V5K_S,
            ("past", "negative", "desiderative"),
        ),
    ],
)
def test_chained_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        # Long and short causative-passive
        ("食べさせられる", "食べる", Condition.V1, ("passive/potential", "causative")),
        ("食べさされる", "食べる", Condition.V1, ("passive", "short causative")),
        ("飲ませられる", "飲む", Condition.V5M, ("passive/potential", "causative")),
        ("飲まされる", "飲む", Condition.V5M, ("passive", "short causative")),
        ("買わされる", "買う", Condition.V5U, ("passive", "short causative")),
        ("書かされる", "書く", Condition.V5K, ("passive", "short causative")),
        ("行かされる", "行く", Condition.V5K_S, ("passive", "short causative")),
        ("話させられる", "話す", Condition.V5S, ("passive/potential", "causative")),
        # Chaining on passive / potential / causative (verifies Condition.V1)
        (
            "食べられなかった",
            "食べる",
            Condition.V1,
            ("past", "negative", "passive/potential"),
        ),
        ("食べれなかった", "食べる", Condition.V1, ("past", "negative", "potential")),
        (
            "食べさせられませんでした",
            "食べる",
            Condition.V1,
            ("polite negative past", "passive/potential", "causative"),
        ),
        ("飲まれなかった", "飲む", Condition.V5M, ("past", "negative", "passive")),
        ("飲めなかった", "飲む", Condition.V5M, ("past", "negative", "potential")),
        (
            "飲まされなかった",
            "飲む",
            Condition.V5M,
            ("past", "negative", "passive", "short causative"),
        ),
        (
            "飲まされたら",
            "飲む",
            Condition.V5M,
            ("conditional (-tara)", "past", "passive", "short causative"),
        ),
        (
            "飲まされれば",
            "飲む",
            Condition.V5M,
            ("conditional (-ba)", "passive", "short causative"),
        ),
        (
            "飲まされなかったら",
            "飲む",
            Condition.V5M,
            (
                "conditional (-tara)",
                "past",
                "negative",
                "passive",
                "short causative",
            ),
        ),
        (
            "飲ませられてた",
            "飲む",
            Condition.V5M,
            (
                "past",
                "short continuous",
                "te-form",
                "passive/potential",
                "causative",
            ),
        ),
        ("食べさせろ", "食べる", Condition.V1, ("imperative", "causative")),
        ("飲ませろ", "飲む", Condition.V5M, ("imperative", "causative")),
        ("食べさせよう", "食べる", Condition.V1, ("volitional", "causative")),
    ],
)
def test_voice_and_potential_chained_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("expected_text", "expected_condition", "expected_rules"),
    [
        ("食べない", Condition.ADJ_I, ("past",)),
        ("食べる", Condition.V1, ("past", "negative")),
    ],
)
def test_chained_negative_past_preserves_intermediate_candidate(
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect("食べなかった")
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("expected_text", "expected_condition", "expected_rules"),
    [
        ("食べたくない", Condition.ADJ_I, ("past",)),
        ("食べたい", Condition.ADJ_I, ("past", "negative")),
        ("食べる", Condition.V1, ("past", "negative", "desiderative")),
    ],
)
def test_chained_desiderative_preserves_intermediate_candidates(
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect("食べたくなかった")
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        # Ichidan
        ("食べている", "食べる", Condition.V1, ("continuous", "te-form")),
        ("食べてる", "食べる", Condition.V1, ("short continuous", "te-form")),
        # Godan unvoiced (て)
        ("買っている", "買う", Condition.V5U, ("continuous", "te-form")),
        ("買ってる", "買う", Condition.V5U, ("short continuous", "te-form")),
        ("待っている", "待つ", Condition.V5T, ("continuous", "te-form")),
        ("走ってる", "走る", Condition.V5R, ("short continuous", "te-form")),
        ("書いている", "書く", Condition.V5K, ("continuous", "te-form")),
        ("書いてる", "書く", Condition.V5K, ("short continuous", "te-form")),
        ("話している", "話す", Condition.V5S, ("continuous", "te-form")),
        ("行っている", "行く", Condition.V5K_S, ("continuous", "te-form")),
        ("行ってる", "行く", Condition.V5K_S, ("short continuous", "te-form")),
        # Godan voiced (で)
        ("読んでいる", "読む", Condition.V5M, ("continuous", "te-form")),
        ("読んでる", "読む", Condition.V5M, ("short continuous", "te-form")),
        ("遊んでいる", "遊ぶ", Condition.V5B, ("continuous", "te-form")),
        ("死んでいる", "死ぬ", Condition.V5N, ("continuous", "te-form")),
        ("泳いでいる", "泳ぐ", Condition.V5G, ("continuous", "te-form")),
        ("泳いでる", "泳ぐ", Condition.V5G, ("short continuous", "te-form")),
    ],
)
def test_continuous_forms(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        # Past & te-form
        ("食べていた", "食べる", Condition.V1, ("past", "continuous", "te-form")),
        ("食べてた", "食べる", Condition.V1, ("past", "short continuous", "te-form")),
        ("読んでいた", "読む", Condition.V5M, ("past", "continuous", "te-form")),
        ("読んでた", "読む", Condition.V5M, ("past", "short continuous", "te-form")),
        ("食べていて", "食べる", Condition.V1, ("te-form", "continuous", "te-form")),
        (
            "食べてて",
            "食べる",
            Condition.V1,
            ("te-form", "short continuous", "te-form"),
        ),
        # Negative & past negative (including contracted -てない)
        (
            "食べていない",
            "食べる",
            Condition.V1,
            ("negative", "continuous", "te-form"),
        ),
        (
            "食べてない",
            "食べる",
            Condition.V1,
            ("negative", "short continuous", "te-form"),
        ),
        (
            "食べていなかった",
            "食べる",
            Condition.V1,
            ("past", "negative", "continuous", "te-form"),
        ),
        (
            "食べてなかった",
            "食べる",
            Condition.V1,
            ("past", "negative", "short continuous", "te-form"),
        ),
        (
            "飲んでいなかった",
            "飲む",
            Condition.V5M,
            ("past", "negative", "continuous", "te-form"),
        ),
        (
            "飲んでなかった",
            "飲む",
            Condition.V5M,
            ("past", "negative", "short continuous", "te-form"),
        ),
        # Polite
        (
            "食べています",
            "食べる",
            Condition.V1,
            ("polite present", "continuous", "te-form"),
        ),
        (
            "食べてます",
            "食べる",
            Condition.V1,
            ("polite present", "short continuous", "te-form"),
        ),
        (
            "食べていました",
            "食べる",
            Condition.V1,
            ("polite past", "continuous", "te-form"),
        ),
        (
            "食べてました",
            "食べる",
            Condition.V1,
            ("polite past", "short continuous", "te-form"),
        ),
        (
            "読んでいません",
            "読む",
            Condition.V5M,
            ("polite negative present", "continuous", "te-form"),
        ),
        (
            "読んでいませんでした",
            "読む",
            Condition.V5M,
            ("polite negative past", "continuous", "te-form"),
        ),
        # Imperative & conditional on continuous
        (
            "待ってろ",
            "待つ",
            Condition.V5T,
            ("imperative", "short continuous", "te-form"),
        ),
        (
            "飲んでいれば",
            "飲む",
            Condition.V5M,
            ("conditional (-ba)", "continuous", "te-form"),
        ),
        # Desiderative (4- and 5-step chains)
        (
            "食べていたい",
            "食べる",
            Condition.V1,
            ("desiderative", "continuous", "te-form"),
        ),
        (
            "食べていたくない",
            "食べる",
            Condition.V1,
            ("negative", "desiderative", "continuous", "te-form"),
        ),
        (
            "食べていたくなかった",
            "食べる",
            Condition.V1,
            ("past", "negative", "desiderative", "continuous", "te-form"),
        ),
    ],
)
def test_continuous_chained_conjugations(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        ("食べてしまう", "食べる", Condition.V1, ("completion/regret", "te-form")),
        (
            "食べてしまった",
            "食べる",
            Condition.V1,
            ("past", "completion/regret", "te-form"),
        ),
        (
            "食べてしまおう",
            "食べる",
            Condition.V1,
            ("volitional", "completion/regret", "te-form"),
        ),
        ("食べちゃう", "食べる", Condition.V1, ("short completion/regret", "te-form")),
        (
            "食べちゃった",
            "食べる",
            Condition.V1,
            ("past", "short completion/regret", "te-form"),
        ),
        (
            "食べちゃって",
            "食べる",
            Condition.V1,
            ("te-form", "short completion/regret", "te-form"),
        ),
        (
            "食べちゃわない",
            "食べる",
            Condition.V1,
            ("negative", "short completion/regret", "te-form"),
        ),
        (
            "食べちゃいます",
            "食べる",
            Condition.V1,
            ("polite present", "short completion/regret", "te-form"),
        ),
        (
            "買っちゃった",
            "買う",
            Condition.V5U,
            ("past", "short completion/regret", "te-form"),
        ),
        (
            "行っちゃった",
            "行く",
            Condition.V5K_S,
            ("past", "short completion/regret", "te-form"),
        ),
        ("読んでしまう", "読む", Condition.V5M, ("completion/regret", "te-form")),
        ("読んじゃう", "読む", Condition.V5M, ("short completion/regret", "te-form")),
        (
            "読んじゃった",
            "読む",
            Condition.V5M,
            ("past", "short completion/regret", "te-form"),
        ),
        (
            "読んじゃわなかった",
            "読む",
            Condition.V5M,
            ("past", "negative", "short completion/regret", "te-form"),
        ),
        (
            "泳いじゃった",
            "泳ぐ",
            Condition.V5G,
            ("past", "short completion/regret", "te-form"),
        ),
        # Nested TE_FORM auxiliaries: -ちゃう + -てる
        (
            "食べちゃってる",
            "食べる",
            Condition.V1,
            ("short continuous", "te-form", "short completion/regret", "te-form"),
        ),
    ],
)
def test_shimau_and_chau_forms(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        ("食べておく", "食べる", Condition.V1, ("preparatory", "te-form")),
        ("食べておいた", "食べる", Condition.V1, ("past", "preparatory", "te-form")),
        ("食べとく", "食べる", Condition.V1, ("short preparatory", "te-form")),
        (
            "食べとけ",
            "食べる",
            Condition.V1,
            ("imperative", "short preparatory", "te-form"),
        ),
        (
            "食べといた",
            "食べる",
            Condition.V1,
            ("past", "short preparatory", "te-form"),
        ),
        (
            "食べといて",
            "食べる",
            Condition.V1,
            ("te-form", "short preparatory", "te-form"),
        ),
        (
            "食べとかない",
            "食べる",
            Condition.V1,
            ("negative", "short preparatory", "te-form"),
        ),
        (
            "食べときます",
            "食べる",
            Condition.V1,
            ("polite present", "short preparatory", "te-form"),
        ),
        ("買っとく", "買う", Condition.V5U, ("short preparatory", "te-form")),
        (
            "買っといた",
            "買う",
            Condition.V5U,
            ("past", "short preparatory", "te-form"),
        ),
        ("読んどく", "読む", Condition.V5M, ("short preparatory", "te-form")),
        (
            "読んどいた",
            "読む",
            Condition.V5M,
            ("past", "short preparatory", "te-form"),
        ),
        ("行っとく", "行く", Condition.V5K_S, ("short preparatory", "te-form")),
        (
            "行っといた",
            "行く",
            Condition.V5K_S,
            ("past", "short preparatory", "te-form"),
        ),
        (
            "泳いどいた",
            "泳ぐ",
            Condition.V5G,
            ("past", "short preparatory", "te-form"),
        ),
        ("読んでおく", "読む", Condition.V5M, ("preparatory", "te-form")),
    ],
)
def test_oku_and_toku_forms(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("expected_text", "expected_condition", "expected_rules"),
    [
        ("食べている", Condition.V1, ("past",)),
        ("食べて", Condition.TE_FORM, ("past", "continuous")),
        ("食べる", Condition.V1, ("past", "continuous", "te-form")),
    ],
)
def test_te_form_auxiliary_preserves_intermediate_candidates(
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect("食べていた")
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        # Irregular imperative (standalone empty stem and compound)
        ("くれ", "くれる", Condition.V1_S, ("imperative",)),
        ("教えてくれ", "教えてくれる", Condition.V1_S, ("imperative",)),
        # Regular ichidan paradigm inherited via V1 | V1_S
        ("くれた", "くれる", Condition.V1_S, ("past",)),
        ("くれて", "くれる", Condition.V1_S, ("te-form",)),
        ("くれない", "くれる", Condition.V1_S, ("negative",)),
        ("くれます", "くれる", Condition.V1_S, ("polite present",)),
        ("くれました", "くれる", Condition.V1_S, ("polite past",)),
        ("くれません", "くれる", Condition.V1_S, ("polite negative present",)),
        ("くれませんでした", "くれる", Condition.V1_S, ("polite negative past",)),
        ("くれましょう", "くれる", Condition.V1_S, ("polite volitional",)),
        ("くれよう", "くれる", Condition.V1_S, ("volitional",)),
        ("くれれば", "くれる", Condition.V1_S, ("conditional (-ba)",)),
        ("くれたい", "くれる", Condition.V1_S, ("desiderative",)),
        ("くれられる", "くれる", Condition.V1_S, ("passive/potential",)),
        ("くれれる", "くれる", Condition.V1_S, ("potential",)),
        ("くれさせる", "くれる", Condition.V1_S, ("causative",)),
        ("くれさす", "くれる", Condition.V1_S, ("short causative",)),
        # Chained forms
        ("くれている", "くれる", Condition.V1_S, ("continuous", "te-form")),
        ("くれていた", "くれる", Condition.V1_S, ("past", "continuous", "te-form")),
        (
            "くれなかったら",
            "くれる",
            Condition.V1_S,
            ("conditional (-tara)", "past", "negative"),
        ),
        ("くれさせろ", "くれる", Condition.V1_S, ("imperative", "causative")),
    ],
)
def test_v1_s_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        ("勉強する", "勉強", Condition.VS, ("suru-verb",)),
        ("勉強した", "勉強", Condition.VS, ("past", "suru-verb")),
        ("勉強している", "勉強", Condition.VS, ("continuous", "te-form", "suru-verb")),
        ("勉強しなかった", "勉強", Condition.VS, ("past", "negative", "suru-verb")),
        (
            "勉強させられなかったら",
            "勉強",
            Condition.VS,
            (
                "conditional (-tara)",
                "past",
                "negative",
                "passive/potential",
                "causative",
                "suru-verb",
            ),
        ),
    ],
)
def test_vs_noun_suru_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


@pytest.mark.parametrize(
    ("surface", "expected_text", "expected_condition", "expected_rules"),
    [
        # Plain copula だ
        ("だった", "だ", Condition.COP, ("past",)),
        ("だったら", "だ", Condition.COP, ("conditional (-tara)", "past")),
        ("じゃない", "だ", Condition.COP, ("negative",)),
        ("じゃなかった", "だ", Condition.COP, ("past", "negative")),
        ("じゃなくて", "だ", Condition.COP, ("te-form", "negative")),
        ("じゃなければ", "だ", Condition.COP, ("conditional (-ba)", "negative")),
        (
            "じゃなかったら",
            "だ",
            Condition.COP,
            ("conditional (-tara)", "past", "negative"),
        ),
        ("ではない", "だ", Condition.COP, ("negative",)),
        ("ではなかった", "だ", Condition.COP, ("past", "negative")),
        ("ではなくて", "だ", Condition.COP, ("te-form", "negative")),
        ("ではなければ", "だ", Condition.COP, ("conditional (-ba)", "negative")),
        (
            "ではなかったら",
            "だ",
            Condition.COP,
            ("conditional (-tara)", "past", "negative"),
        ),
        ("なら", "だ", Condition.COP, ("conditional",)),
        ("ならば", "だ", Condition.COP, ("conditional (-ba)",)),
        ("だろう", "だ", Condition.COP, ("presumptive",)),
        # Polite copula です
        ("でした", "です", Condition.COP, ("past",)),
        ("でしたら", "です", Condition.COP, ("conditional (-tara)", "past")),
        ("でしょう", "です", Condition.COP, ("presumptive",)),
    ],
)
def test_copula_deinflection(
    surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(surface)
    assert _matches(results, expected_text, expected_condition, expected_rules)


def test_documented_edge_cases() -> None:
    # ある (v5r-i) shares the regular v5r past form あった;
    # its negative ない is a separate lemma
    assert _matches(deinflect("あった"), "ある", Condition.V5R, ("past",))
    # Unconstrained V1 -> V1 stacking is consciously accepted in v0.1.0
    # (not resolved downstream)
    assert _matches(
        deinflect("食べられられる"),
        "食べる",
        Condition.V1,
        ("passive/potential", "passive/potential"),
    )


@pytest.mark.parametrize(
    ("surface", "forbidden_text", "forbidden_condition"),
    [
        # i-adjectives (くて/よくて) must not chain into TE_FORM verb auxiliaries
        ("高くている", "高い", Condition.ADJ_I),
        ("高くてしまう", "高い", Condition.ADJ_I),
        ("よくておく", "いい", Condition.ADJ_IX),
        # V5K_S past/te-form (った/って -> く) must not trigger V5K preparatory (-とく)
        ("食べとった", "食べる", Condition.V1),
        ("食べとって", "食べる", Condition.V1),
        # Voiced/unvoiced te-form and -tara mismatches must not resolve
        ("読んている", "読む", Condition.V5M),
        ("食べじゃった", "食べる", Condition.V1),
        ("読んとく", "読む", Condition.V5M),
        ("読んたら", "読む", Condition.V5M),
        ("食べだら", "食べる", Condition.V1),
        # Short causative (-さす / -さされる) on V5S is intentionally out of scope
        ("話さす", "話す", Condition.V5S),
        ("話さされる", "話す", Condition.V5S),
        # Irregular verbs must not accept regular godan patterns
        ("くらない", "くる", Condition.VK),
        ("くった", "くる", Condition.VK),
        ("くって", "くる", Condition.VK),
        ("さない", "する", Condition.VS_I),
        # V5R and V5ARU must stay isolated on polite and imperative forms
        ("走います", "走る", Condition.V5R),
        ("走いました", "走る", Condition.V5R),
        ("走いません", "走る", Condition.V5R),
        ("走いませんでした", "走る", Condition.V5R),
        ("走いましょう", "走る", Condition.V5R),
        ("帰い", "帰る", Condition.V5R),
        ("くださります", "くださる", Condition.V5ARU),
        ("くださりました", "くださる", Condition.V5ARU),
        ("くださりません", "くださる", Condition.V5ARU),
        ("くださりませんでした", "くださる", Condition.V5ARU),
        ("くださりましょう", "くださる", Condition.V5ARU),
        ("くだされ", "くださる", Condition.V5ARU),
        # Same-ending classes (る and い) must stay isolated on divergent forms
        ("食べった", "食べる", Condition.V1),
        ("走た", "走る", Condition.V5R),
        ("いかった", "いい", Condition.ADJ_IX),
        # V1 and V1_S must stay isolated on imperative forms
        ("くれ", "くれる", Condition.V1),
        ("食べろ", "食べる", Condition.V1_S),
        ("食べよ", "食べる", Condition.V1_S),
        ("くれろ", "くれる", Condition.V1_S),
        ("くれよ", "くれる", Condition.V1_S),
        # VS must not strip する from non-VS_I stems or leave an empty stem
        ("かすった", "か", Condition.VS),
        ("する", "", Condition.VS),
        ("した", "", Condition.VS),
    ],
)
def test_rule_isolation_and_exclusions(
    surface: str,
    forbidden_text: str,
    forbidden_condition: Condition,
) -> None:
    results = deinflect(surface)
    assert not _matches(results, forbidden_text, forbidden_condition)


def test_expected_grammatical_overlaps() -> None:
    # 待て: V5T imperative vs V1 te-form
    mate_results = deinflect("待て")
    assert _matches(mate_results, "待つ", Condition.V5T, ("imperative",))
    assert _matches(mate_results, "待る", Condition.V1, ("te-form",))

    # 食べられた: V1 passive/potential vs V5R passive
    taberareta_results = deinflect("食べられた")
    assert _matches(
        taberareta_results, "食べる", Condition.V1, ("past", "passive/potential")
    )
    assert _matches(taberareta_results, "食べる", Condition.V5R, ("past", "passive"))

    # 食べる: matches V5B potential (-べる -> -ぶ); dictionary lookup filters 食ぶ out
    taberu_results = deinflect("食べる")
    assert _matches(taberu_results, "食べる", Condition.NONE, ())
    assert _matches(taberu_results, "食ぶ", Condition.V5B, ("potential",))


def test_empty_input_returns_empty_tuple() -> None:
    assert deinflect("") == ()


@pytest.mark.parametrize("word", ["飲む", "見る", "猫"])
def test_uninflected_word_returns_only_original(word: str) -> None:
    assert deinflect(word) == (Candidate(word, Condition.NONE, ()),)


def test_original_candidate_is_preserved_first() -> None:
    results = deinflect("食べた")
    assert results[0] == Candidate("食べた", Condition.NONE, ())


@pytest.mark.parametrize(
    (
        "raw_surface",
        "normalized_surface",
        "expected_text",
        "expected_condition",
        "expected_rules",
    ),
    [
        # NFD combining dakuten shrinks length (4 -> 3 chars)
        ("たへ\u3099た", "たべた", "たべる", Condition.V1, ("past",)),
        # Half-width katakana with voiced mark shrinks length (6 -> 5 chars)
        ("ｺﾋﾟｰした", "コピーした", "コピーする", Condition.VS_I, ("past",)),
    ],
)
def test_deinflect_normalizes_input_with_nfkc(
    raw_surface: str,
    normalized_surface: str,
    expected_text: str,
    expected_condition: Condition,
    expected_rules: tuple[str, ...],
) -> None:
    results = deinflect(raw_surface)
    assert results[0] == Candidate(normalized_surface, Condition.NONE, ())
    assert _matches(results, expected_text, expected_condition, expected_rules)


def test_deinflect_nfkc_expanding_compatibility_character() -> None:
    # Single compatibility char expands under NFKC (1 -> 4 chars)
    assert deinflect("㌀") == (Candidate("アパート", Condition.NONE, ()),)


@pytest.mark.parametrize(
    ("raw_surface", "normalized_surface"),
    [
        # Half-width katakana normalizes to full-width,
        # but no katakana->hiragana folding
        ("ﾀﾍﾞﾀ", "タベタ"),
        # Trailing whitespace is preserved (no implicit strip)
        ("食べた ", "食べた "),
    ],
)
def test_deinflect_normalization_policy_limits(
    raw_surface: str,
    normalized_surface: str,
) -> None:
    results = deinflect(raw_surface)
    assert results == (Candidate(normalized_surface, Condition.NONE, ()),)


def test_deinflect_results_are_ordered_by_chain_length() -> None:
    results = deinflect("食べさせられなかった")
    chain_lengths = [len(c.applied_rules) for c in results]
    assert chain_lengths[0] == 0
    assert chain_lengths == sorted(chain_lengths)


@pytest.mark.parametrize(
    ("suffix_only", "forbidden_texts"),
    [
        ("た", ("る",)),
        ("て", ("る",)),
        ("ない", ("る",)),
        ("ます", ("る",)),
        ("ました", ("る",)),
        ("ません", ("る",)),
        ("ませんでした", ("る",)),
        ("ましょう", ("る",)),
        ("よう", ("る",)),
        ("れば", ("る",)),
        ("ろ", ("る",)),
        ("よ", ("る",)),
        ("たい", ("る",)),
        ("かった", ("い",)),
        ("くない", ("い",)),
        ("くて", ("い",)),
        ("ければ", ("い",)),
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
        ("わない", ("う",)),
        ("たない", ("つ",)),
        ("らない", ("る",)),
        ("まない", ("む",)),
        ("ばない", ("ぶ",)),
        ("なない", ("ぬ",)),
        ("かない", ("く",)),
        ("がない", ("ぐ",)),
        ("さない", ("す",)),
        ("おう", ("う",)),
        ("たら", ("た",)),
        ("だら", ("だ",)),
        ("い", ("る",)),
        ("います", ("る",)),
    ],
)
def test_suffix_without_stem_does_not_produce_empty_stem(
    suffix_only: str,
    forbidden_texts: tuple[str, ...],
) -> None:
    results = deinflect(suffix_only)
    assert results[0] == Candidate(suffix_only, Condition.NONE, ())
    assert all(candidate.text not in forbidden_texts for candidate in results)


def test_all_non_empty_stem_rules_reject_bare_suffix() -> None:
    for rule in RULES:
        if rule.allow_empty_stem:
            continue
        results = deinflect(rule.match_suffix)
        assert not _matches(
            results,
            rule.replacement_suffix,
            rule.conditions_out,
            (rule.name,),
        )


@pytest.mark.parametrize(
    "surface",
    [
        "ていた",
        "でいた",
        "てた",
        "でた",
        "てたら",
        "でたら",
        "ちゃった",
        "じゃった",
        "ちゃったら",
        "といた",
        "どいた",
        "といたら",
    ],
)
def test_bare_chained_auxiliaries_do_not_yield_empty_stem(surface: str) -> None:
    results = deinflect(surface)
    assert not any(len(c.text) == 1 for c in results)


@pytest.mark.parametrize(
    "surface",
    [
        "食べなかった",
        "食べたくなかった",
        "食べていたくなかった",
        "食べちゃってる",
        "買っといた",
        "飲まされなかったら",
        "飲ませられてた",
        "勉強させられなかったら",
        "持ってこられなかった",
        "おっしゃっていなかった",
    ],
)
def test_deinflect_returns_unique_text_condition_states(surface: str) -> None:
    results = deinflect(surface)
    states = [(c.text, c.conditions) for c in results]
    assert len(states) == len(set(states))


def test_deinflect_handles_self_cycle() -> None:
    cyclic_rules = (Rule("self-loop", Condition.V1, Condition.V1, "る", "る"),)

    results = deinflect("食べる", rules=cyclic_rules)
    assert results == (
        Candidate("食べる", Condition.NONE, ()),
        Candidate("食べる", Condition.V1, ("self-loop",)),
    )


def test_deinflect_handles_multi_step_cycle() -> None:
    cyclic_rules = (
        Rule("ta-to-ru", Condition.V1, Condition.V1, "た", "る"),
        Rule("ru-to-ta", Condition.V1, Condition.V1, "る", "た"),
    )

    results = deinflect("食べた", rules=cyclic_rules)
    assert results == (
        Candidate("食べた", Condition.NONE, ()),
        Candidate("食べる", Condition.V1, ("ta-to-ru",)),
        Candidate("食べた", Condition.V1, ("ta-to-ru", "ru-to-ta")),
    )


def test_deinflect_deduplicates_diamond_and_keeps_shortest_path() -> None:
    # Longer path rules are placed first to verify BFS depth beats rule order
    diamond_rules = (
        Rule("step-1", Condition.V1, Condition.V1, "x", "y"),
        Rule("step-2", Condition.V1, Condition.V1, "y", "z"),
        Rule("direct", Condition.V1, Condition.V1, "x", "z"),
    )

    results = deinflect("ax", rules=diamond_rules)
    assert Candidate("az", Condition.V1, ("direct",)) in results
    assert Candidate("az", Condition.V1, ("step-1", "step-2")) not in results


def test_deinflect_preserves_same_text_with_different_conditions() -> None:
    ambiguous_rules = (
        Rule("as-v1", Condition.NONE, Condition.V1, "た", "る"),
        Rule("as-v5r", Condition.NONE, Condition.V5R, "た", "る"),
    )

    results = deinflect("見た", rules=ambiguous_rules)
    assert Candidate("見る", Condition.V1, ("as-v1",)) in results
    assert Candidate("見る", Condition.V5R, ("as-v5r",)) in results


def test_rules_invariants() -> None:
    lexical = ~INTERNAL_CONDITIONS

    assert len(RULES) > 0
    assert len(RULES) == len(set(RULES))
    for rule in RULES:
        assert rule.name != ""
        assert rule.match_suffix != ""
        assert rule.match_suffix == normalize(rule.match_suffix)
        assert rule.replacement_suffix == normalize(rule.replacement_suffix)
        assert rule.conditions_out != Condition.NONE
        assert not (
            (rule.conditions_out & INTERNAL_CONDITIONS)
            and (rule.conditions_out & lexical)
        )
        if rule.allow_empty_stem:
            assert rule.replacement_suffix != ""
        if len(rule.replacement_suffix) > len(rule.match_suffix):
            assert rule.conditions_in == Condition.NONE


def _linear_deinflect(
    text: str,
    *,
    rules: tuple[Rule, ...] = RULES,
) -> tuple[Candidate, ...]:
    """Unindexed linear BFS reference oracle for differential testing."""
    text = normalize(text)
    if not text:
        return ()

    initial = Candidate(text, Condition.NONE, ())
    visited: set[tuple[str, Condition]] = {(initial.text, initial.conditions)}
    queue: deque[Candidate] = deque([initial])
    results: list[Candidate] = [initial]

    while queue:
        current = queue.popleft()
        for rule in rules:
            if (
                (
                    current.conditions == Condition.NONE
                    or rule.conditions_in & current.conditions
                )
                and current.text.endswith(rule.match_suffix)
                and (
                    rule.allow_empty_stem or len(current.text) > len(rule.match_suffix)
                )
            ):
                replaced_text = (
                    current.text.removesuffix(rule.match_suffix)
                    + rule.replacement_suffix
                )
                state = (replaced_text, rule.conditions_out)
                if state in visited:
                    continue
                visited.add(state)
                candidate = Candidate(
                    replaced_text,
                    rule.conditions_out,
                    current.applied_rules + (rule.name,),
                )
                results.append(candidate)
                queue.append(candidate)

    return tuple(results)


def test_empty_match_suffix_raises_value_error() -> None:
    bad_rules = (Rule("bad", Condition.NONE, Condition.V1, "", "る"),)
    with pytest.raises(ValueError, match="non-empty match_suffix"):
        deinflect("食べる", rules=bad_rules)


def test_empty_intermediate_text_does_not_crash() -> None:
    shrinking_rules = (
        Rule(
            "strip-all",
            Condition.NONE,
            Condition.V1,
            "た",
            "",
            allow_empty_stem=True,
        ),
        Rule("after-empty", Condition.V1, Condition.V1, "る", "す"),
    )
    assert deinflect("た", rules=shrinking_rules) == (
        Candidate("た", Condition.NONE, ()),
        Candidate("", Condition.V1, ("strip-all",)),
    )


def test_bucket_preserves_rule_order_for_same_last_char() -> None:
    same_last_char_rules = (
        Rule("first", Condition.NONE, Condition.V1, "た", "る"),
        Rule("second", Condition.NONE, Condition.V5R, "た", "る"),
        Rule("third", Condition.NONE, Condition.V5K, "いた", "く"),
    )
    assert deinflect("書いた", rules=same_last_char_rules) == (
        Candidate("書いた", Condition.NONE, ()),
        Candidate("書いる", Condition.V1, ("first",)),
        Candidate("書いる", Condition.V5R, ("second",)),
        Candidate("書く", Condition.V5K, ("third",)),
    )


def test_empty_rules_table_returns_only_original() -> None:
    assert deinflect("食べた", rules=()) == (Candidate("食べた", Condition.NONE, ()),)


def test_rebound_module_rules_does_not_use_stale_default_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    custom_rules = (Rule("only-rule", Condition.NONE, Condition.V1, "た", "x"),)
    monkeypatch.setattr(deinflector_mod, "RULES", custom_rules)
    assert deinflect("食べた", rules=custom_rules) == (
        Candidate("食べた", Condition.NONE, ()),
        Candidate("食べx", Condition.V1, ("only-rule",)),
    )


def test_deinflect_matches_linear_oracle_on_default_rules() -> None:
    bare_suffixes = dict.fromkeys(rule.match_suffix for rule in RULES)
    samples = (
        "",
        "食べる",
        "日本",
        "に",
        "する",
        "大きい",
        "食べた",
        "食べなかった",
        "食べさせられなかった",
        "飲まされなかったら",
        "飲ませられてた",
        "住んでいる",
        "勉強しています",
        "勉強させられなかったら",
        "書かされた",
        "大きくなかった",
        "静かだった",
        "行っちゃう",
        "来ていた",
        "持ってこられなかった",
        "おっしゃっていなかった",
        "よかったら",
        "じゃなかったら",
        "待て",
        "食べられた",
        "くれ",
        "あった",
        "たへ\u3099た",
        "ｺﾋﾟｰした",
        "アドリアン",
        "hello",
        *bare_suffixes,
    )
    for surface in samples:
        assert deinflect(surface) == _linear_deinflect(surface)


def test_deinflect_matches_linear_oracle_on_custom_rules() -> None:
    custom_rules = (
        Rule("a-v1", Condition.NONE, Condition.V1, "た", "る"),
        Rule("b-v5r", Condition.NONE, Condition.V5R, "た", "る"),
        Rule("c-long", Condition.NONE, Condition.V5K, "いた", "く"),
        Rule(
            "d-empty",
            Condition.NONE,
            Condition.V1,
            "x",
            "",
            allow_empty_stem=True,
        ),
        Rule("e-expand", Condition.NONE, Condition.V1_S, "くれ", "くれる"),
        Rule("f-chain", Condition.V1, Condition.V5S, "る", "す"),
    )
    for surface in ("書いた", "食べた", "x", "くれ", "ax", "猫", ""):
        assert deinflect(surface, rules=custom_rules) == _linear_deinflect(
            surface, rules=custom_rules
        )
