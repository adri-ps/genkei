import pytest

from genkei import deinflector
from genkei.deinflector import Candidate, deinflect
from genkei.rules import RULES, Condition, Rule


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        ("食べた", Candidate("食べる", Condition.V1, ("past",))),
        ("食べて", Candidate("食べる", Condition.V1, ("te-form",))),
        ("食べない", Candidate("食べる", Condition.V1, ("negative",))),
        ("食べます", Candidate("食べる", Condition.V1, ("polite present",))),
        ("食べました", Candidate("食べる", Condition.V1, ("polite past",))),
        ("食べません", Candidate("食べる", Condition.V1, ("polite negative present",))),
        (
            "食べませんでした",
            Candidate("食べる", Condition.V1, ("polite negative past",)),
        ),
        ("食べましょう", Candidate("食べる", Condition.V1, ("polite volitional",))),
        ("食べよう", Candidate("食べる", Condition.V1, ("volitional",))),
        ("見よう", Candidate("見る", Condition.V1, ("volitional",))),
        ("食べれば", Candidate("食べる", Condition.V1, ("conditional (-ba)",))),
        ("見れば", Candidate("見る", Condition.V1, ("conditional (-ba)",))),
        ("食べろ", Candidate("食べる", Condition.V1, ("imperative",))),
        ("食べよ", Candidate("食べる", Condition.V1, ("imperative",))),
        ("見ろ", Candidate("見る", Condition.V1, ("imperative",))),
        ("見よ", Candidate("見る", Condition.V1, ("imperative",))),
        ("食べたい", Candidate("食べる", Condition.V1, ("desiderative",))),
        ("食べられる", Candidate("食べる", Condition.V1, ("passive/potential",))),
        ("食べれる", Candidate("食べる", Condition.V1, ("potential",))),
        ("食べさせる", Candidate("食べる", Condition.V1, ("causative",))),
        ("食べさす", Candidate("食べる", Condition.V1, ("short causative",))),
    ],
)
def test_ichidan_single_step_deinflection(
    surface: str,
    expected: Candidate,
) -> None:
    results = deinflect(surface)
    assert expected in results


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        # Past (-た / -だ)
        ("買った", Candidate("買う", Condition.V5U, ("past",))),
        ("待った", Candidate("待つ", Condition.V5T, ("past",))),
        ("走った", Candidate("走る", Condition.V5R | Condition.V5ARU, ("past",))),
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
        ("走って", Candidate("走る", Condition.V5R | Condition.V5ARU, ("te-form",))),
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


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        ("買わない", Candidate("買う", Condition.V5U, ("negative",))),
        ("待たない", Candidate("待つ", Condition.V5T, ("negative",))),
        ("走らない", Candidate("走る", Condition.V5R | Condition.V5ARU, ("negative",))),
        ("読まない", Candidate("読む", Condition.V5M, ("negative",))),
        ("遊ばない", Candidate("遊ぶ", Condition.V5B, ("negative",))),
        ("死なない", Candidate("死ぬ", Condition.V5N, ("negative",))),
        ("書かない", Candidate("書く", Condition.V5K | Condition.V5K_S, ("negative",))),
        ("行かない", Candidate("行く", Condition.V5K | Condition.V5K_S, ("negative",))),
        ("泳がない", Candidate("泳ぐ", Condition.V5G, ("negative",))),
        ("話さない", Candidate("話す", Condition.V5S, ("negative",))),
    ],
)
def test_godan_negative_deinflection(surface: str, expected: Candidate) -> None:
    results = deinflect(surface)
    assert expected in results


@pytest.mark.parametrize(
    ("stem", "dictionary_form", "i_row", "condition"),
    [
        ("買", "買う", "い", Condition.V5U),
        ("待", "待つ", "ち", Condition.V5T),
        ("走", "走る", "り", Condition.V5R),
        ("読", "読む", "み", Condition.V5M),
        ("遊", "遊ぶ", "び", Condition.V5B),
        ("死", "死ぬ", "に", Condition.V5N),
        ("書", "書く", "き", Condition.V5K | Condition.V5K_S),
        ("行", "行く", "き", Condition.V5K | Condition.V5K_S),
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
    assert Candidate(dictionary_form, condition, (rule_name,)) in results


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        ("買いたい", Candidate("買う", Condition.V5U, ("desiderative",))),
        ("待ちたい", Candidate("待つ", Condition.V5T, ("desiderative",))),
        (
            "走りたい",
            Candidate("走る", Condition.V5R | Condition.V5ARU, ("desiderative",)),
        ),
        ("読みたい", Candidate("読む", Condition.V5M, ("desiderative",))),
        ("遊びたい", Candidate("遊ぶ", Condition.V5B, ("desiderative",))),
        ("死にたい", Candidate("死ぬ", Condition.V5N, ("desiderative",))),
        (
            "書きたい",
            Candidate("書く", Condition.V5K | Condition.V5K_S, ("desiderative",)),
        ),
        (
            "行きたい",
            Candidate("行く", Condition.V5K | Condition.V5K_S, ("desiderative",)),
        ),
        ("泳ぎたい", Candidate("泳ぐ", Condition.V5G, ("desiderative",))),
        ("話したい", Candidate("話す", Condition.V5S, ("desiderative",))),
    ],
)
def test_godan_desiderative_deinflection(
    surface: str,
    expected: Candidate,
) -> None:
    results = deinflect(surface)
    assert expected in results


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        # Volitional (-おう)
        ("買おう", Candidate("買う", Condition.V5U, ("volitional",))),
        ("待とう", Candidate("待つ", Condition.V5T, ("volitional",))),
        ("走ろう", Candidate("走る", Condition.V5R | Condition.V5ARU, ("volitional",))),
        ("読もう", Candidate("読む", Condition.V5M, ("volitional",))),
        ("遊ぼう", Candidate("遊ぶ", Condition.V5B, ("volitional",))),
        ("死のう", Candidate("死ぬ", Condition.V5N, ("volitional",))),
        ("書こう", Candidate("書く", Condition.V5K | Condition.V5K_S, ("volitional",))),
        ("行こう", Candidate("行く", Condition.V5K | Condition.V5K_S, ("volitional",))),
        ("泳ごう", Candidate("泳ぐ", Condition.V5G, ("volitional",))),
        ("話そう", Candidate("話す", Condition.V5S, ("volitional",))),
        # Conditional (-えば)
        ("買えば", Candidate("買う", Condition.V5U, ("conditional (-ba)",))),
        ("待てば", Candidate("待つ", Condition.V5T, ("conditional (-ba)",))),
        (
            "走れば",
            Candidate("走る", Condition.V5R | Condition.V5ARU, ("conditional (-ba)",)),
        ),
        ("読めば", Candidate("読む", Condition.V5M, ("conditional (-ba)",))),
        ("遊べば", Candidate("遊ぶ", Condition.V5B, ("conditional (-ba)",))),
        ("死ねば", Candidate("死ぬ", Condition.V5N, ("conditional (-ba)",))),
        (
            "書けば",
            Candidate("書く", Condition.V5K | Condition.V5K_S, ("conditional (-ba)",)),
        ),
        (
            "行けば",
            Candidate("行く", Condition.V5K | Condition.V5K_S, ("conditional (-ba)",)),
        ),
        ("泳げば", Candidate("泳ぐ", Condition.V5G, ("conditional (-ba)",))),
        ("話せば", Candidate("話す", Condition.V5S, ("conditional (-ba)",))),
        # Imperative (e-stem)
        ("買え", Candidate("買う", Condition.V5U, ("imperative",))),
        ("待て", Candidate("待つ", Condition.V5T, ("imperative",))),
        ("走れ", Candidate("走る", Condition.V5R, ("imperative",))),
        ("読め", Candidate("読む", Condition.V5M, ("imperative",))),
        ("遊べ", Candidate("遊ぶ", Condition.V5B, ("imperative",))),
        ("死ね", Candidate("死ぬ", Condition.V5N, ("imperative",))),
        ("書け", Candidate("書く", Condition.V5K | Condition.V5K_S, ("imperative",))),
        ("行け", Candidate("行く", Condition.V5K | Condition.V5K_S, ("imperative",))),
        ("泳げ", Candidate("泳ぐ", Condition.V5G, ("imperative",))),
        ("話せ", Candidate("話す", Condition.V5S, ("imperative",))),
    ],
)
def test_godan_volitional_conditional_imperative(
    surface: str,
    expected: Candidate,
) -> None:
    results = deinflect(surface)
    assert expected in results


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        # Passive (-あれる)
        ("買われる", Candidate("買う", Condition.V5U, ("passive",))),
        ("待たれる", Candidate("待つ", Condition.V5T, ("passive",))),
        ("走られる", Candidate("走る", Condition.V5R | Condition.V5ARU, ("passive",))),
        ("飲まれる", Candidate("飲む", Condition.V5M, ("passive",))),
        ("遊ばれる", Candidate("遊ぶ", Condition.V5B, ("passive",))),
        ("死なれる", Candidate("死ぬ", Condition.V5N, ("passive",))),
        ("書かれる", Candidate("書く", Condition.V5K | Condition.V5K_S, ("passive",))),
        ("行かれる", Candidate("行く", Condition.V5K | Condition.V5K_S, ("passive",))),
        ("泳がれる", Candidate("泳ぐ", Condition.V5G, ("passive",))),
        ("話される", Candidate("話す", Condition.V5S, ("passive",))),
        # Potential (-える)
        ("買える", Candidate("買う", Condition.V5U, ("potential",))),
        ("待てる", Candidate("待つ", Condition.V5T, ("potential",))),
        ("走れる", Candidate("走る", Condition.V5R | Condition.V5ARU, ("potential",))),
        ("飲める", Candidate("飲む", Condition.V5M, ("potential",))),
        ("遊べる", Candidate("遊ぶ", Condition.V5B, ("potential",))),
        ("死ねる", Candidate("死ぬ", Condition.V5N, ("potential",))),
        (
            "書ける",
            Candidate("書く", Condition.V5K | Condition.V5K_S, ("potential",)),
        ),
        (
            "行ける",
            Candidate("行く", Condition.V5K | Condition.V5K_S, ("potential",)),
        ),
        ("泳げる", Candidate("泳ぐ", Condition.V5G, ("potential",))),
        ("話せる", Candidate("話す", Condition.V5S, ("potential",))),
        # Causative (-あせる)
        ("買わせる", Candidate("買う", Condition.V5U, ("causative",))),
        ("待たせる", Candidate("待つ", Condition.V5T, ("causative",))),
        (
            "走らせる",
            Candidate("走る", Condition.V5R | Condition.V5ARU, ("causative",)),
        ),
        ("飲ませる", Candidate("飲む", Condition.V5M, ("causative",))),
        ("遊ばせる", Candidate("遊ぶ", Condition.V5B, ("causative",))),
        ("死なせる", Candidate("死ぬ", Condition.V5N, ("causative",))),
        (
            "書かせる",
            Candidate("書く", Condition.V5K | Condition.V5K_S, ("causative",)),
        ),
        (
            "行かせる",
            Candidate("行く", Condition.V5K | Condition.V5K_S, ("causative",)),
        ),
        ("泳がせる", Candidate("泳ぐ", Condition.V5G, ("causative",))),
        ("話させる", Candidate("話す", Condition.V5S, ("causative",))),
        # Short causative (-あす, excluding V5S)
        ("買わす", Candidate("買う", Condition.V5U, ("short causative",))),
        ("待たす", Candidate("待つ", Condition.V5T, ("short causative",))),
        (
            "走らす",
            Candidate("走る", Condition.V5R | Condition.V5ARU, ("short causative",)),
        ),
        ("飲ます", Candidate("飲む", Condition.V5M, ("short causative",))),
        ("遊ばす", Candidate("遊ぶ", Condition.V5B, ("short causative",))),
        ("死なす", Candidate("死ぬ", Condition.V5N, ("short causative",))),
        (
            "書かす",
            Candidate("書く", Condition.V5K | Condition.V5K_S, ("short causative",)),
        ),
        (
            "行かす",
            Candidate("行く", Condition.V5K | Condition.V5K_S, ("short causative",)),
        ),
        ("泳がす", Candidate("泳ぐ", Condition.V5G, ("short causative",))),
    ],
)
def test_godan_voice_and_potential_deinflection(
    surface: str,
    expected: Candidate,
) -> None:
    results = deinflect(surface)
    assert expected in results


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        # Irregular polite forms (-い + ます...)
        ("くださいます", Candidate("くださる", Condition.V5ARU, ("polite present",))),
        (
            "いらっしゃいました",
            Candidate("いらっしゃる", Condition.V5ARU, ("polite past",)),
        ),
        (
            "おっしゃいません",
            Candidate("おっしゃる", Condition.V5ARU, ("polite negative present",)),
        ),
        (
            "なさいませんでした",
            Candidate("なさる", Condition.V5ARU, ("polite negative past",)),
        ),
        (
            "ございましょう",
            Candidate("ござる", Condition.V5ARU, ("polite volitional",)),
        ),
        # Irregular imperative (-い)
        ("ください", Candidate("くださる", Condition.V5ARU, ("imperative",))),
        ("いらっしゃい", Candidate("いらっしゃる", Condition.V5ARU, ("imperative",))),
        ("おっしゃい", Candidate("おっしゃる", Condition.V5ARU, ("imperative",))),
        ("なさい", Candidate("なさる", Condition.V5ARU, ("imperative",))),
        # Regular paradigm inherited via V5R | V5ARU
        (
            "くださった",
            Candidate("くださる", Condition.V5R | Condition.V5ARU, ("past",)),
        ),
        (
            "くださって",
            Candidate("くださる", Condition.V5R | Condition.V5ARU, ("te-form",)),
        ),
        (
            "くださらない",
            Candidate("くださる", Condition.V5R | Condition.V5ARU, ("negative",)),
        ),
        (
            "くだされば",
            Candidate(
                "くださる", Condition.V5R | Condition.V5ARU, ("conditional (-ba)",)
            ),
        ),
        (
            "くださったら",
            Candidate(
                "くださる",
                Condition.V5R | Condition.V5ARU,
                ("conditional (-tara)", "past"),
            ),
        ),
        (
            "いらっしゃっている",
            Candidate(
                "いらっしゃる",
                Condition.V5R | Condition.V5ARU,
                ("continuous", "te-form"),
            ),
        ),
        (
            "おっしゃっていた",
            Candidate(
                "おっしゃる",
                Condition.V5R | Condition.V5ARU,
                ("past", "continuous", "te-form"),
            ),
        ),
        (
            "なさらなかった",
            Candidate("なさる", Condition.V5R | Condition.V5ARU, ("past", "negative")),
        ),
    ],
)
def test_v5aru_deinflection(surface: str, expected: Candidate) -> None:
    results = deinflect(surface)
    assert expected in results


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        # Standalone する
        ("した", Candidate("する", Condition.VS_I, ("past",))),
        ("して", Candidate("する", Condition.VS_I, ("te-form",))),
        ("しない", Candidate("する", Condition.VS_I, ("negative",))),
        ("します", Candidate("する", Condition.VS_I, ("polite present",))),
        ("しました", Candidate("する", Condition.VS_I, ("polite past",))),
        ("しません", Candidate("する", Condition.VS_I, ("polite negative present",))),
        (
            "しませんでした",
            Candidate("する", Condition.VS_I, ("polite negative past",)),
        ),
        ("しましょう", Candidate("する", Condition.VS_I, ("polite volitional",))),
        ("しよう", Candidate("する", Condition.VS_I, ("volitional",))),
        ("すれば", Candidate("する", Condition.VS_I, ("conditional (-ba)",))),
        ("したら", Candidate("する", Condition.VS_I, ("conditional (-tara)", "past"))),
        ("しろ", Candidate("する", Condition.VS_I, ("imperative",))),
        ("せよ", Candidate("する", Condition.VS_I, ("imperative",))),
        ("したい", Candidate("する", Condition.VS_I, ("desiderative",))),
        ("される", Candidate("する", Condition.VS_I, ("passive",))),
        ("させる", Candidate("する", Condition.VS_I, ("causative",))),
        ("さす", Candidate("する", Condition.VS_I, ("short causative",))),
        (
            "させられる",
            Candidate("する", Condition.VS_I, ("passive/potential", "causative")),
        ),
        (
            "さされる",
            Candidate("する", Condition.VS_I, ("passive", "short causative")),
        ),
        # Chained standalone する
        ("している", Candidate("する", Condition.VS_I, ("continuous", "te-form"))),
        ("してる", Candidate("する", Condition.VS_I, ("short continuous", "te-form"))),
        (
            "してしまう",
            Candidate("する", Condition.VS_I, ("completion/regret", "te-form")),
        ),
        (
            "しちゃう",
            Candidate("する", Condition.VS_I, ("short completion/regret", "te-form")),
        ),
        ("しておく", Candidate("する", Condition.VS_I, ("preparatory", "te-form"))),
        (
            "しとく",
            Candidate("する", Condition.VS_I, ("short preparatory", "te-form")),
        ),
        ("しなかった", Candidate("する", Condition.VS_I, ("past", "negative"))),
        (
            "しなかったら",
            Candidate(
                "する", Condition.VS_I, ("conditional (-tara)", "past", "negative")
            ),
        ),
        (
            "されなかった",
            Candidate("する", Condition.VS_I, ("past", "negative", "passive")),
        ),
        (
            "させられたら",
            Candidate(
                "する",
                Condition.VS_I,
                ("conditional (-tara)", "past", "passive/potential", "causative"),
            ),
        ),
        # Compound する
        ("勉強した", Candidate("勉強する", Condition.VS_I, ("past",))),
        (
            "勉強してた",
            Candidate(
                "勉強する", Condition.VS_I, ("past", "short continuous", "te-form")
            ),
        ),
        (
            "勉強させられた",
            Candidate(
                "勉強する", Condition.VS_I, ("past", "passive/potential", "causative")
            ),
        ),
        (
            "勉強さされた",
            Candidate(
                "勉強する", Condition.VS_I, ("past", "passive", "short causative")
            ),
        ),
        (
            "勉強しなければ",
            Candidate("勉強する", Condition.VS_I, ("conditional (-ba)", "negative")),
        ),
    ],
)
def test_suru_deinflection(surface: str, expected: Candidate) -> None:
    results = deinflect(surface)
    assert expected in results


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        # Kanji 来る
        ("来た", Candidate("来る", Condition.VK, ("past",))),
        ("来て", Candidate("来る", Condition.VK, ("te-form",))),
        ("来ない", Candidate("来る", Condition.VK, ("negative",))),
        ("来ます", Candidate("来る", Condition.VK, ("polite present",))),
        ("来ました", Candidate("来る", Condition.VK, ("polite past",))),
        ("来ません", Candidate("来る", Condition.VK, ("polite negative present",))),
        (
            "来ませんでした",
            Candidate("来る", Condition.VK, ("polite negative past",)),
        ),
        ("来ましょう", Candidate("来る", Condition.VK, ("polite volitional",))),
        ("来よう", Candidate("来る", Condition.VK, ("volitional",))),
        ("来れば", Candidate("来る", Condition.VK, ("conditional (-ba)",))),
        ("来たら", Candidate("来る", Condition.VK, ("conditional (-tara)", "past"))),
        ("来い", Candidate("来る", Condition.VK, ("imperative",))),
        ("来たい", Candidate("来る", Condition.VK, ("desiderative",))),
        ("来られる", Candidate("来る", Condition.VK, ("passive/potential",))),
        ("来れる", Candidate("来る", Condition.VK, ("potential",))),
        ("来させる", Candidate("来る", Condition.VK, ("causative",))),
        ("来さす", Candidate("来る", Condition.VK, ("short causative",))),
        (
            "来させられる",
            Candidate("来る", Condition.VK, ("passive/potential", "causative")),
        ),
        (
            "来さされる",
            Candidate("来る", Condition.VK, ("passive", "short causative")),
        ),
        # Kana くる
        ("きた", Candidate("くる", Condition.VK, ("past",))),
        ("きて", Candidate("くる", Condition.VK, ("te-form",))),
        ("こない", Candidate("くる", Condition.VK, ("negative",))),
        ("きます", Candidate("くる", Condition.VK, ("polite present",))),
        ("きました", Candidate("くる", Condition.VK, ("polite past",))),
        ("きません", Candidate("くる", Condition.VK, ("polite negative present",))),
        (
            "きませんでした",
            Candidate("くる", Condition.VK, ("polite negative past",)),
        ),
        ("きましょう", Candidate("くる", Condition.VK, ("polite volitional",))),
        ("こよう", Candidate("くる", Condition.VK, ("volitional",))),
        ("くれば", Candidate("くる", Condition.VK, ("conditional (-ba)",))),
        ("きたら", Candidate("くる", Condition.VK, ("conditional (-tara)", "past"))),
        ("こい", Candidate("くる", Condition.VK, ("imperative",))),
        ("きたい", Candidate("くる", Condition.VK, ("desiderative",))),
        ("こられる", Candidate("くる", Condition.VK, ("passive/potential",))),
        ("これる", Candidate("くる", Condition.VK, ("potential",))),
        ("こさせる", Candidate("くる", Condition.VK, ("causative",))),
        ("こさす", Candidate("くる", Condition.VK, ("short causative",))),
        (
            "こさせられる",
            Candidate("くる", Condition.VK, ("passive/potential", "causative")),
        ),
        (
            "こさされる",
            Candidate("くる", Condition.VK, ("passive", "short causative")),
        ),
        # Chained & compound 来る / くる
        ("来ている", Candidate("来る", Condition.VK, ("continuous", "te-form"))),
        ("きている", Candidate("くる", Condition.VK, ("continuous", "te-form"))),
        ("来てる", Candidate("来る", Condition.VK, ("short continuous", "te-form"))),
        ("きてる", Candidate("くる", Condition.VK, ("short continuous", "te-form"))),
        (
            "来てしまう",
            Candidate("来る", Condition.VK, ("completion/regret", "te-form")),
        ),
        (
            "きちゃう",
            Candidate("くる", Condition.VK, ("short completion/regret", "te-form")),
        ),
        ("来なかった", Candidate("来る", Condition.VK, ("past", "negative"))),
        ("こなかった", Candidate("くる", Condition.VK, ("past", "negative"))),
        (
            "来られなかった",
            Candidate("来る", Condition.VK, ("past", "negative", "passive/potential")),
        ),
        (
            "こられなかった",
            Candidate("くる", Condition.VK, ("past", "negative", "passive/potential")),
        ),
        ("持ってきた", Candidate("持ってくる", Condition.VK, ("past",))),
        ("持って来た", Candidate("持って来る", Condition.VK, ("past",))),
        ("持ってこい", Candidate("持ってくる", Condition.VK, ("imperative",))),
        (
            "持ってこなかった",
            Candidate("持ってくる", Condition.VK, ("past", "negative")),
        ),
        (
            "持ってきてた",
            Candidate(
                "持ってくる", Condition.VK, ("past", "short continuous", "te-form")
            ),
        ),
    ],
)
def test_kuru_deinflection(surface: str, expected: Candidate) -> None:
    results = deinflect(surface)
    assert expected in results


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        # Regular i-adjectives
        ("高かった", Candidate("高い", Condition.ADJ_I, ("past",))),
        ("高くない", Candidate("高い", Condition.ADJ_I, ("negative",))),
        ("高くて", Candidate("高い", Condition.ADJ_I, ("te-form",))),
        ("高ければ", Candidate("高い", Condition.ADJ_I, ("conditional (-ba)",))),
        # Standalone いい (allow_empty_stem=True)
        ("よかった", Candidate("いい", Condition.ADJ_IX, ("past",))),
        ("よくない", Candidate("いい", Condition.ADJ_IX, ("negative",))),
        ("よくて", Candidate("いい", Condition.ADJ_IX, ("te-form",))),
        ("よければ", Candidate("いい", Condition.ADJ_IX, ("conditional (-ba)",))),
        # Compound いい
        ("かっこよかった", Candidate("かっこいい", Condition.ADJ_IX, ("past",))),
        ("かっこよくない", Candidate("かっこいい", Condition.ADJ_IX, ("negative",))),
        ("かっこよくて", Candidate("かっこいい", Condition.ADJ_IX, ("te-form",))),
        (
            "かっこよければ",
            Candidate("かっこいい", Condition.ADJ_IX, ("conditional (-ba)",)),
        ),
    ],
)
def test_adj_i_and_adj_ix_deinflection(
    surface: str,
    expected: Candidate,
) -> None:
    results = deinflect(surface)
    assert expected in results


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        (
            "食べたら",
            Candidate("食べる", Condition.V1, ("conditional (-tara)", "past")),
        ),
        ("見たら", Candidate("見る", Condition.V1, ("conditional (-tara)", "past"))),
        ("買ったら", Candidate("買う", Condition.V5U, ("conditional (-tara)", "past"))),
        ("待ったら", Candidate("待つ", Condition.V5T, ("conditional (-tara)", "past"))),
        (
            "走ったら",
            Candidate(
                "走る", Condition.V5R | Condition.V5ARU, ("conditional (-tara)", "past")
            ),
        ),
        ("読んだら", Candidate("読む", Condition.V5M, ("conditional (-tara)", "past"))),
        ("遊んだら", Candidate("遊ぶ", Condition.V5B, ("conditional (-tara)", "past"))),
        ("死んだら", Candidate("死ぬ", Condition.V5N, ("conditional (-tara)", "past"))),
        ("書いたら", Candidate("書く", Condition.V5K, ("conditional (-tara)", "past"))),
        (
            "行ったら",
            Candidate("行く", Condition.V5K_S, ("conditional (-tara)", "past")),
        ),
        ("泳いだら", Candidate("泳ぐ", Condition.V5G, ("conditional (-tara)", "past"))),
        ("話したら", Candidate("話す", Condition.V5S, ("conditional (-tara)", "past"))),
        (
            "高かったら",
            Candidate("高い", Condition.ADJ_I, ("conditional (-tara)", "past")),
        ),
        (
            "よかったら",
            Candidate("いい", Condition.ADJ_IX, ("conditional (-tara)", "past")),
        ),
        (
            "かっこよかったら",
            Candidate("かっこいい", Condition.ADJ_IX, ("conditional (-tara)", "past")),
        ),
    ],
)
def test_conditional_tara_deinflection(surface: str, expected: Candidate) -> None:
    results = deinflect(surface)
    assert expected in results


def test_tara_preserves_intermediate_past_candidate() -> None:
    results = deinflect("食べたら")
    assert Candidate("食べた", Condition.PAST, ("conditional (-tara)",)) in results
    assert Candidate("食べる", Condition.V1, ("conditional (-tara)", "past")) in results


def test_iku_uses_v5k_s_instead_of_v5k() -> None:
    iku_results = deinflect("行った")
    assert Candidate("行く", Condition.V5K_S, ("past",)) in iku_results
    assert Candidate("行く", Condition.V5K, ("past",)) not in iku_results

    iku_tara_results = deinflect("行ったら")
    assert (
        Candidate("行く", Condition.V5K_S, ("conditional (-tara)", "past"))
        in iku_tara_results
    )
    assert (
        Candidate("行く", Condition.V5K, ("conditional (-tara)", "past"))
        not in iku_tara_results
    )

    kaku_results = deinflect("書いた")
    assert Candidate("書く", Condition.V5K, ("past",)) in kaku_results
    assert Candidate("書く", Condition.V5K_S, ("past",)) not in kaku_results

    kaku_tara_results = deinflect("書いたら")
    assert (
        Candidate("書く", Condition.V5K, ("conditional (-tara)", "past"))
        in kaku_tara_results
    )
    assert (
        Candidate("書く", Condition.V5K_S, ("conditional (-tara)", "past"))
        not in kaku_tara_results
    )


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        ("食べなかった", Candidate("食べる", Condition.V1, ("past", "negative"))),
        ("食べなくて", Candidate("食べる", Condition.V1, ("te-form", "negative"))),
        (
            "食べなければ",
            Candidate("食べる", Condition.V1, ("conditional (-ba)", "negative")),
        ),
        (
            "食べなかったら",
            Candidate(
                "食べる", Condition.V1, ("conditional (-tara)", "past", "negative")
            ),
        ),
        ("買わなかった", Candidate("買う", Condition.V5U, ("past", "negative"))),
        ("買わなくて", Candidate("買う", Condition.V5U, ("te-form", "negative"))),
        (
            "飲まなければ",
            Candidate("飲む", Condition.V5M, ("conditional (-ba)", "negative")),
        ),
        (
            "飲まなかったら",
            Candidate(
                "飲む", Condition.V5M, ("conditional (-tara)", "past", "negative")
            ),
        ),
        (
            "行かなかった",
            Candidate("行く", Condition.V5K | Condition.V5K_S, ("past", "negative")),
        ),
        ("高くなかった", Candidate("高い", Condition.ADJ_I, ("past", "negative"))),
        ("高くなくて", Candidate("高い", Condition.ADJ_I, ("te-form", "negative"))),
        ("よくなかった", Candidate("いい", Condition.ADJ_IX, ("past", "negative"))),
        ("よくなくて", Candidate("いい", Condition.ADJ_IX, ("te-form", "negative"))),
        (
            "かっこよくなかった",
            Candidate("かっこいい", Condition.ADJ_IX, ("past", "negative")),
        ),
        # Desiderative chaining (2-step and 3-step)
        ("食べたかった", Candidate("食べる", Condition.V1, ("past", "desiderative"))),
        (
            "食べたくない",
            Candidate("食べる", Condition.V1, ("negative", "desiderative")),
        ),
        ("食べたくて", Candidate("食べる", Condition.V1, ("te-form", "desiderative"))),
        (
            "食べたくなかった",
            Candidate("食べる", Condition.V1, ("past", "negative", "desiderative")),
        ),
        (
            "食べたくなくて",
            Candidate("食べる", Condition.V1, ("te-form", "negative", "desiderative")),
        ),
        (
            "食べたくなければ",
            Candidate(
                "食べる",
                Condition.V1,
                ("conditional (-ba)", "negative", "desiderative"),
            ),
        ),
        (
            "食べたかったら",
            Candidate(
                "食べる", Condition.V1, ("conditional (-tara)", "past", "desiderative")
            ),
        ),
        ("買いたかった", Candidate("買う", Condition.V5U, ("past", "desiderative"))),
        (
            "買いたくない",
            Candidate("買う", Condition.V5U, ("negative", "desiderative")),
        ),
        ("買いたくて", Candidate("買う", Condition.V5U, ("te-form", "desiderative"))),
        (
            "買いたくなかった",
            Candidate("買う", Condition.V5U, ("past", "negative", "desiderative")),
        ),
        (
            "行きたくなかった",
            Candidate(
                "行く",
                Condition.V5K | Condition.V5K_S,
                ("past", "negative", "desiderative"),
            ),
        ),
    ],
)
def test_chained_deinflection(surface: str, expected: Candidate) -> None:
    results = deinflect(surface)
    assert expected in results


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        # Long and short causative-passive
        (
            "食べさせられる",
            Candidate("食べる", Condition.V1, ("passive/potential", "causative")),
        ),
        (
            "食べさされる",
            Candidate("食べる", Condition.V1, ("passive", "short causative")),
        ),
        (
            "飲ませられる",
            Candidate("飲む", Condition.V5M, ("passive/potential", "causative")),
        ),
        (
            "飲まされる",
            Candidate("飲む", Condition.V5M, ("passive", "short causative")),
        ),
        (
            "買わされる",
            Candidate("買う", Condition.V5U, ("passive", "short causative")),
        ),
        (
            "書かされる",
            Candidate(
                "書く", Condition.V5K | Condition.V5K_S, ("passive", "short causative")
            ),
        ),
        (
            "行かされる",
            Candidate(
                "行く", Condition.V5K | Condition.V5K_S, ("passive", "short causative")
            ),
        ),
        (
            "話させられる",
            Candidate("話す", Condition.V5S, ("passive/potential", "causative")),
        ),
        # Chaining on passive / potential / causative (verifies Condition.V1)
        (
            "食べられなかった",
            Candidate(
                "食べる", Condition.V1, ("past", "negative", "passive/potential")
            ),
        ),
        (
            "食べれなかった",
            Candidate("食べる", Condition.V1, ("past", "negative", "potential")),
        ),
        (
            "食べさせられませんでした",
            Candidate(
                "食べる",
                Condition.V1,
                ("polite negative past", "passive/potential", "causative"),
            ),
        ),
        (
            "飲まれなかった",
            Candidate("飲む", Condition.V5M, ("past", "negative", "passive")),
        ),
        (
            "飲めなかった",
            Candidate("飲む", Condition.V5M, ("past", "negative", "potential")),
        ),
        (
            "飲まされなかった",
            Candidate(
                "飲む",
                Condition.V5M,
                ("past", "negative", "passive", "short causative"),
            ),
        ),
        (
            "飲まされたら",
            Candidate(
                "飲む",
                Condition.V5M,
                ("conditional (-tara)", "past", "passive", "short causative"),
            ),
        ),
        (
            "飲まされれば",
            Candidate(
                "飲む",
                Condition.V5M,
                ("conditional (-ba)", "passive", "short causative"),
            ),
        ),
        (
            "飲まされなかったら",
            Candidate(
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
        ),
        (
            "飲ませられてた",
            Candidate(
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
        ),
        ("食べさせろ", Candidate("食べる", Condition.V1, ("imperative", "causative"))),
        ("飲ませろ", Candidate("飲む", Condition.V5M, ("imperative", "causative"))),
        (
            "食べさせよう",
            Candidate("食べる", Condition.V1, ("volitional", "causative")),
        ),
    ],
)
def test_voice_and_potential_chained_deinflection(
    surface: str,
    expected: Candidate,
) -> None:
    results = deinflect(surface)
    assert expected in results


def test_chained_negative_past_preserves_intermediate_candidate() -> None:
    results = deinflect("食べなかった")
    assert Candidate("食べない", Condition.ADJ_I, ("past",)) in results
    assert Candidate("食べる", Condition.V1, ("past", "negative")) in results


def test_chained_desiderative_preserves_intermediate_candidates() -> None:
    results = deinflect("食べたくなかった")
    assert Candidate("食べたくない", Condition.ADJ_I, ("past",)) in results
    assert Candidate("食べたい", Condition.ADJ_I, ("past", "negative")) in results
    assert (
        Candidate("食べる", Condition.V1, ("past", "negative", "desiderative"))
        in results
    )


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        # Ichidan
        ("食べている", Candidate("食べる", Condition.V1, ("continuous", "te-form"))),
        (
            "食べてる",
            Candidate("食べる", Condition.V1, ("short continuous", "te-form")),
        ),
        # Godan unvoiced (て)
        ("買っている", Candidate("買う", Condition.V5U, ("continuous", "te-form"))),
        ("買ってる", Candidate("買う", Condition.V5U, ("short continuous", "te-form"))),
        ("待っている", Candidate("待つ", Condition.V5T, ("continuous", "te-form"))),
        (
            "走ってる",
            Candidate(
                "走る", Condition.V5R | Condition.V5ARU, ("short continuous", "te-form")
            ),
        ),
        ("書いている", Candidate("書く", Condition.V5K, ("continuous", "te-form"))),
        ("書いてる", Candidate("書く", Condition.V5K, ("short continuous", "te-form"))),
        ("話している", Candidate("話す", Condition.V5S, ("continuous", "te-form"))),
        ("行っている", Candidate("行く", Condition.V5K_S, ("continuous", "te-form"))),
        (
            "行ってる",
            Candidate("行く", Condition.V5K_S, ("short continuous", "te-form")),
        ),
        # Godan voiced (で)
        ("読んでいる", Candidate("読む", Condition.V5M, ("continuous", "te-form"))),
        ("読んでる", Candidate("読む", Condition.V5M, ("short continuous", "te-form"))),
        ("遊んでいる", Candidate("遊ぶ", Condition.V5B, ("continuous", "te-form"))),
        ("死んでいる", Candidate("死ぬ", Condition.V5N, ("continuous", "te-form"))),
        ("泳いでいる", Candidate("泳ぐ", Condition.V5G, ("continuous", "te-form"))),
        ("泳いでる", Candidate("泳ぐ", Condition.V5G, ("short continuous", "te-form"))),
    ],
)
def test_continuous_forms(surface: str, expected: Candidate) -> None:
    results = deinflect(surface)
    assert expected in results


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        # Past & te-form
        (
            "食べていた",
            Candidate("食べる", Condition.V1, ("past", "continuous", "te-form")),
        ),
        (
            "食べてた",
            Candidate("食べる", Condition.V1, ("past", "short continuous", "te-form")),
        ),
        (
            "読んでいた",
            Candidate("読む", Condition.V5M, ("past", "continuous", "te-form")),
        ),
        (
            "読んでた",
            Candidate("読む", Condition.V5M, ("past", "short continuous", "te-form")),
        ),
        (
            "食べていて",
            Candidate("食べる", Condition.V1, ("te-form", "continuous", "te-form")),
        ),
        (
            "食べてて",
            Candidate(
                "食べる", Condition.V1, ("te-form", "short continuous", "te-form")
            ),
        ),
        # Negative & past negative (including contracted -てない)
        (
            "食べていない",
            Candidate("食べる", Condition.V1, ("negative", "continuous", "te-form")),
        ),
        (
            "食べてない",
            Candidate(
                "食べる", Condition.V1, ("negative", "short continuous", "te-form")
            ),
        ),
        (
            "食べていなかった",
            Candidate(
                "食べる", Condition.V1, ("past", "negative", "continuous", "te-form")
            ),
        ),
        (
            "食べてなかった",
            Candidate(
                "食べる",
                Condition.V1,
                ("past", "negative", "short continuous", "te-form"),
            ),
        ),
        (
            "飲んでいなかった",
            Candidate(
                "飲む", Condition.V5M, ("past", "negative", "continuous", "te-form")
            ),
        ),
        (
            "飲んでなかった",
            Candidate(
                "飲む",
                Condition.V5M,
                ("past", "negative", "short continuous", "te-form"),
            ),
        ),
        # Polite
        (
            "食べています",
            Candidate(
                "食べる", Condition.V1, ("polite present", "continuous", "te-form")
            ),
        ),
        (
            "食べてます",
            Candidate(
                "食べる",
                Condition.V1,
                ("polite present", "short continuous", "te-form"),
            ),
        ),
        (
            "食べていました",
            Candidate("食べる", Condition.V1, ("polite past", "continuous", "te-form")),
        ),
        (
            "食べてました",
            Candidate(
                "食べる", Condition.V1, ("polite past", "short continuous", "te-form")
            ),
        ),
        (
            "読んでいません",
            Candidate(
                "読む",
                Condition.V5M,
                ("polite negative present", "continuous", "te-form"),
            ),
        ),
        (
            "読んでいませんでした",
            Candidate(
                "読む",
                Condition.V5M,
                ("polite negative past", "continuous", "te-form"),
            ),
        ),
        # Imperative & conditional on continuous
        (
            "待ってろ",
            Candidate(
                "待つ", Condition.V5T, ("imperative", "short continuous", "te-form")
            ),
        ),
        (
            "飲んでいれば",
            Candidate(
                "飲む", Condition.V5M, ("conditional (-ba)", "continuous", "te-form")
            ),
        ),
        # Desiderative (4- and 5-step chains)
        (
            "食べていたい",
            Candidate(
                "食べる", Condition.V1, ("desiderative", "continuous", "te-form")
            ),
        ),
        (
            "食べていたくない",
            Candidate(
                "食べる",
                Condition.V1,
                ("negative", "desiderative", "continuous", "te-form"),
            ),
        ),
        (
            "食べていたくなかった",
            Candidate(
                "食べる",
                Condition.V1,
                ("past", "negative", "desiderative", "continuous", "te-form"),
            ),
        ),
    ],
)
def test_continuous_chained_conjugations(surface: str, expected: Candidate) -> None:
    results = deinflect(surface)
    assert expected in results


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        (
            "食べてしまう",
            Candidate("食べる", Condition.V1, ("completion/regret", "te-form")),
        ),
        (
            "食べてしまった",
            Candidate("食べる", Condition.V1, ("past", "completion/regret", "te-form")),
        ),
        (
            "食べてしまおう",
            Candidate(
                "食べる", Condition.V1, ("volitional", "completion/regret", "te-form")
            ),
        ),
        (
            "食べちゃう",
            Candidate("食べる", Condition.V1, ("short completion/regret", "te-form")),
        ),
        (
            "食べちゃった",
            Candidate(
                "食べる", Condition.V1, ("past", "short completion/regret", "te-form")
            ),
        ),
        (
            "食べちゃって",
            Candidate(
                "食べる",
                Condition.V1,
                ("te-form", "short completion/regret", "te-form"),
            ),
        ),
        (
            "食べちゃわない",
            Candidate(
                "食べる",
                Condition.V1,
                ("negative", "short completion/regret", "te-form"),
            ),
        ),
        (
            "食べちゃいます",
            Candidate(
                "食べる",
                Condition.V1,
                ("polite present", "short completion/regret", "te-form"),
            ),
        ),
        (
            "買っちゃった",
            Candidate(
                "買う", Condition.V5U, ("past", "short completion/regret", "te-form")
            ),
        ),
        (
            "行っちゃった",
            Candidate(
                "行く", Condition.V5K_S, ("past", "short completion/regret", "te-form")
            ),
        ),
        (
            "読んでしまう",
            Candidate("読む", Condition.V5M, ("completion/regret", "te-form")),
        ),
        (
            "読んじゃう",
            Candidate("読む", Condition.V5M, ("short completion/regret", "te-form")),
        ),
        (
            "読んじゃった",
            Candidate(
                "読む", Condition.V5M, ("past", "short completion/regret", "te-form")
            ),
        ),
        (
            "読んじゃわなかった",
            Candidate(
                "読む",
                Condition.V5M,
                ("past", "negative", "short completion/regret", "te-form"),
            ),
        ),
        (
            "泳いじゃった",
            Candidate(
                "泳ぐ", Condition.V5G, ("past", "short completion/regret", "te-form")
            ),
        ),
        # Nested TE_FORM auxiliaries: -ちゃう + -てる
        (
            "食べちゃってる",
            Candidate(
                "食べる",
                Condition.V1,
                ("short continuous", "te-form", "short completion/regret", "te-form"),
            ),
        ),
    ],
)
def test_shimau_and_chau_forms(surface: str, expected: Candidate) -> None:
    results = deinflect(surface)
    assert expected in results


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        ("食べておく", Candidate("食べる", Condition.V1, ("preparatory", "te-form"))),
        (
            "食べておいた",
            Candidate("食べる", Condition.V1, ("past", "preparatory", "te-form")),
        ),
        (
            "食べとく",
            Candidate("食べる", Condition.V1, ("short preparatory", "te-form")),
        ),
        (
            "食べとけ",
            Candidate(
                "食べる", Condition.V1, ("imperative", "short preparatory", "te-form")
            ),
        ),
        (
            "食べといた",
            Candidate("食べる", Condition.V1, ("past", "short preparatory", "te-form")),
        ),
        (
            "食べといて",
            Candidate(
                "食べる", Condition.V1, ("te-form", "short preparatory", "te-form")
            ),
        ),
        (
            "食べとかない",
            Candidate(
                "食べる", Condition.V1, ("negative", "short preparatory", "te-form")
            ),
        ),
        (
            "食べときます",
            Candidate(
                "食べる",
                Condition.V1,
                ("polite present", "short preparatory", "te-form"),
            ),
        ),
        (
            "買っとく",
            Candidate("買う", Condition.V5U, ("short preparatory", "te-form")),
        ),
        (
            "買っといた",
            Candidate("買う", Condition.V5U, ("past", "short preparatory", "te-form")),
        ),
        (
            "読んどく",
            Candidate("読む", Condition.V5M, ("short preparatory", "te-form")),
        ),
        (
            "読んどいた",
            Candidate("読む", Condition.V5M, ("past", "short preparatory", "te-form")),
        ),
        (
            "行っとく",
            Candidate("行く", Condition.V5K_S, ("short preparatory", "te-form")),
        ),
        (
            "行っといた",
            Candidate(
                "行く", Condition.V5K_S, ("past", "short preparatory", "te-form")
            ),
        ),
        (
            "泳いどいた",
            Candidate("泳ぐ", Condition.V5G, ("past", "short preparatory", "te-form")),
        ),
    ],
)
def test_oku_and_toku_forms(surface: str, expected: Candidate) -> None:
    results = deinflect(surface)
    assert expected in results


def test_te_form_auxiliary_preserves_intermediate_candidates() -> None:
    results = deinflect("食べていた")
    assert Candidate("食べている", Condition.V1, ("past",)) in results
    assert Candidate("食べて", Condition.TE_FORM, ("past", "continuous")) in results
    assert (
        Candidate("食べる", Condition.V1, ("past", "continuous", "te-form")) in results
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
        # V5S must not use short causative (-さす / -さされる)
        ("話さす", "話す", Condition.V5S),
        ("話さされる", "話す", Condition.V5S),
        # Irregular verbs must not accept regular godan patterns
        ("くらない", "くる", Condition.VK),
        ("くった", "くる", Condition.VK),
        ("くって", "くる", Condition.VK),
        ("さない", "する", Condition.VS_I),
        # V5R and V5ARU must stay isolated on polite and imperative forms
        ("走います", "走る", Condition.V5R),
        ("帰い", "帰る", Condition.V5R),
        ("くださります", "くださる", Condition.V5ARU),
        ("くだされ", "くださる", Condition.V5ARU),
    ],
)
def test_rule_isolation_and_exclusions(
    surface: str,
    forbidden_text: str,
    forbidden_condition: Condition,
) -> None:
    results = deinflect(surface)
    assert not any(
        c.text == forbidden_text and bool(c.conditions & forbidden_condition)
        for c in results
    )


def test_expected_grammatical_overlaps() -> None:
    # 待て: V5T imperative vs V1 te-form
    mate_results = deinflect("待て")
    assert Candidate("待つ", Condition.V5T, ("imperative",)) in mate_results
    assert Candidate("待る", Condition.V1, ("te-form",)) in mate_results

    # 食べられた: V1 passive/potential vs V5R|V5ARU passive
    taberareta_results = deinflect("食べられた")
    assert (
        Candidate("食べる", Condition.V1, ("past", "passive/potential"))
        in taberareta_results
    )
    assert (
        Candidate("食べる", Condition.V5R | Condition.V5ARU, ("past", "passive"))
        in taberareta_results
    )

    # 食べる: matches V5B potential (-べる -> -ぶ); dictionary lookup filters 食ぶ out
    taberu_results = deinflect("食べる")
    assert Candidate("食べる", Condition.NONE, ()) in taberu_results
    assert Candidate("食ぶ", Condition.V5B, ("potential",)) in taberu_results


def test_empty_input_returns_empty_tuple() -> None:
    assert deinflect("") == ()


@pytest.mark.parametrize("word", ["飲む", "見る", "猫"])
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
        forbidden = Candidate(
            rule.replacement_suffix,
            rule.conditions_out,
            (rule.name,),
        )
        assert forbidden not in results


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


def test_deinflect_handles_self_cycle(monkeypatch: pytest.MonkeyPatch) -> None:
    cyclic_rules = (Rule("self-loop", Condition.V1, Condition.V1, "る", "る"),)
    monkeypatch.setattr(deinflector, "RULES", cyclic_rules)

    results = deinflect("食べる")
    assert results == (
        Candidate("食べる", Condition.NONE, ()),
        Candidate("食べる", Condition.V1, ("self-loop",)),
    )


def test_deinflect_handles_multi_step_cycle(monkeypatch: pytest.MonkeyPatch) -> None:
    cyclic_rules = (
        Rule("ta-to-ru", Condition.V1, Condition.V1, "た", "る"),
        Rule("ru-to-ta", Condition.V1, Condition.V1, "る", "た"),
    )
    monkeypatch.setattr(deinflector, "RULES", cyclic_rules)

    results = deinflect("食べた")
    assert results == (
        Candidate("食べた", Condition.NONE, ()),
        Candidate("食べる", Condition.V1, ("ta-to-ru",)),
        Candidate("食べた", Condition.V1, ("ta-to-ru", "ru-to-ta")),
    )


def test_deinflect_deduplicates_diamond_and_keeps_shortest_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Longer path rules are placed first to verify BFS depth beats rule order
    diamond_rules = (
        Rule("step-1", Condition.V1, Condition.V1, "x", "y"),
        Rule("step-2", Condition.V1, Condition.V1, "y", "z"),
        Rule("direct", Condition.V1, Condition.V1, "x", "z"),
    )
    monkeypatch.setattr(deinflector, "RULES", diamond_rules)

    results = deinflect("ax")
    assert Candidate("az", Condition.V1, ("direct",)) in results
    assert Candidate("az", Condition.V1, ("step-1", "step-2")) not in results


def test_deinflect_preserves_same_text_with_different_conditions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ambiguous_rules = (
        Rule("as-v1", Condition.NONE, Condition.V1, "た", "る"),
        Rule("as-v5r", Condition.NONE, Condition.V5R, "た", "る"),
    )
    monkeypatch.setattr(deinflector, "RULES", ambiguous_rules)

    results = deinflect("見た")
    assert Candidate("見る", Condition.V1, ("as-v1",)) in results
    assert Candidate("見る", Condition.V5R, ("as-v5r",)) in results


def test_rules_invariants() -> None:
    lexical = (
        Condition.V1
        | Condition.V5
        | Condition.VK
        | Condition.VS_I
        | Condition.ADJ_I
        | Condition.ADJ_IX
    )
    internal = Condition.TE_FORM | Condition.PAST
    assert (internal & lexical) == Condition.NONE

    assert len(RULES) > 0
    assert len(RULES) == len(set(RULES))
    for rule in RULES:
        assert rule.name != ""
        assert rule.match_suffix != ""
        assert rule.conditions_out != Condition.NONE
        if rule.allow_empty_stem:
            assert rule.replacement_suffix != ""
        assert len(rule.replacement_suffix) <= len(rule.match_suffix)
