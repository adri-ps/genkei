"""Golden regression tests for scan() against real JMdict_e.

Expectations are written by hand before running scan() against JMdict_e, then
audited and pinned with rationale for any greedy or v0.1.0 limitations.
"""

from dataclasses import dataclass

import pytest

from genkei._normalize import normalize
from genkei.dictionary import Dictionary
from genkei.scanner import DEFAULT_MAX_WINDOW, Token, scan

pytestmark = pytest.mark.slow


@dataclass(frozen=True, slots=True)
class GoldenCase:
    """A hand-written golden segmentation expectation."""

    case_id: str
    category: str
    text: str
    expected_surfaces: tuple[str, ...]
    expected_lemmas: tuple[tuple[int, str], ...] = ()
    expected_unknowns: tuple[int, ...] = ()
    note: str = ""


def _is_atomic_alnum(ch: str) -> bool:
    return ch.isascii() and ch.isalnum()


def _assert_partition_invariants(text: str, tokens: tuple[Token, ...]) -> None:
    """Verify structural partition and ASCII boundary invariants."""
    normalized = normalize(text)
    assert tokens
    assert tokens[0].start == 0
    assert tokens[-1].end == len(normalized)
    assert "".join(token.surface for token in tokens) == normalized

    for token in tokens:
        assert 0 <= token.start < token.end <= len(normalized)
        assert normalized[token.start : token.end] == token.surface
        if token.matches:
            assert len(token.surface) <= DEFAULT_MAX_WINDOW

    for prev, curr in zip(tokens, tokens[1:], strict=False):
        assert prev.end == curr.start
        assert not (
            _is_atomic_alnum(prev.surface[-1]) and _is_atomic_alnum(curr.surface[0])
        )


def _has_lemma(token: Token, lemma: str) -> bool:
    target = normalize(lemma)
    return any(
        any(normalize(k) == target for k in match.entry.kanji)
        or any(normalize(r) == target for r in match.entry.readings)
        for match in token.matches
    )


GOLDEN_CASES: tuple[GoldenCase, ...] = (
    # --- Everyday sentences & core inflections ---
    GoldenCase(
        case_id="everyday_basic",
        category="everyday",
        text="昨日、友達と美味しいラーメンを食べました。",
        expected_surfaces=(
            "昨日",
            "、",
            "友達",
            "と",
            "美味しい",
            "ラーメン",
            "を",
            "食べました",
            "。",
        ),
        expected_lemmas=((7, "食べる"),),
        expected_unknowns=(1, 8),
    ),
    GoldenCase(
        case_id="deep_chain_v1",
        category="everyday",
        text="野菜を食べさせられなかった。",
        expected_surfaces=("野菜", "を", "食べさせられなかった", "。"),
        expected_lemmas=((2, "食べる"),),
        expected_unknowns=(3,),
        note="4-step v1 chain: causative -> passive -> negative -> past.",
    ),
    GoldenCase(
        case_id="must_do_chain",
        category="everyday",
        text="昨日は早く寝なければならなかった。",
        expected_surfaces=(
            "昨日",
            "は",
            "早く",
            "寝なければ",
            "ならなかった",
            "。",
        ),
        expected_lemmas=((2, "早く"), (3, "寝る"), (4, "なる")),
        expected_unknowns=(5,),
        note=(
            "v0.1.0 has no adj-i adverbial (-く -> -い) rule; "
            "早く matches literal adv entry."
        ),
    ),
    GoldenCase(
        case_id="godan_and_ii_past",
        category="everyday",
        text="天気がよかったので、公園を歩いて帰った。",
        expected_surfaces=(
            "天気",
            "が",
            "よかった",
            "ので",
            "、",
            "公園",
            "を",
            "歩いて",
            "帰った",
            "。",
        ),
        expected_lemmas=((2, "良い"), (7, "歩く"), (8, "帰る")),
        expected_unknowns=(4, 9),
    ),
    GoldenCase(
        case_id="vs_s_and_vs_compound",
        category="everyday",
        text="問題に関して、詳しく調査しました。",
        expected_surfaces=(
            "問題",
            "に関して",
            "、",
            "詳しく",
            "調査しました",
            "。",
        ),
        expected_lemmas=((1, "に関して"), (3, "詳しく"), (4, "調査")),
        expected_unknowns=(2, 5),
        note=(
            "JMdict lexicalizes に関して and 詳しく; "
            "調査しました still beats literal 調査."
        ),
    ),
    # --- Special verb classes & non-inflecting POS ---
    GoldenCase(
        case_id="v5r_i_and_neg_past",
        category="verb_classes",
        text="そこに古い本があったので、昨日読まなかった。",
        expected_surfaces=(
            "そこに",
            "古い",
            "本",
            "があ",
            "っ",
            "たの",
            "で",
            "、",
            "昨日",
            "読まなかった",
            "。",
        ),
        expected_lemmas=((9, "読む"),),
        expected_unknowns=(7, 10),
        note=(
            "Real JMdict greedy cascade: lexicalized そこに matches, then "
            "onomatopoeia があ steals あ from あった and derails が|あった|ので "
            "into があ|っ|たの|で (motivated for v0.2 DAG)."
        ),
    ),
    GoldenCase(
        case_id="vk_and_v1_s",
        category="verb_classes",
        text="友達が来なかったので、本をくれなかった。",
        expected_surfaces=(
            "友達",
            "が",
            "来なかった",
            "ので",
            "、",
            "本",
            "を",
            "くれなかった",
            "。",
        ),
        expected_lemmas=((2, "来る"), (7, "くれる")),
        expected_unknowns=(4, 8),
    ),
    GoldenCase(
        case_id="v5u_s_and_adj_na",
        category="verb_classes",
        text="理由は問わないが、静かな場所が好きだ。",
        expected_surfaces=(
            "理由",
            "は",
            "問わない",
            "が",
            "、",
            "静か",
            "な",
            "場所",
            "が",
            "好き",
            "だ",
            "。",
        ),
        expected_lemmas=((2, "問う"), (5, "静か"), (9, "好き")),
        expected_unknowns=(4, 11),
    ),
    # --- Known greedy longest-match & v0.1.0 limitations ---
    GoldenCase(
        case_id="greedy_kyou_hon",
        category="greedy_limitations",
        text="今日本に住んでいます。",
        expected_surfaces=("今日", "本に", "住んでいます", "。"),
        expected_lemmas=((2, "住む"),),
        expected_unknowns=(3,),
        note="Known v0.1.0 greedy failure: 今日 steals 日 from 日本.",
    ),
    GoldenCase(
        case_id="greedy_bare_masu_stem",
        category="greedy_limitations",
        text="寿司を食べに行く。",
        expected_surfaces=("寿司", "を", "食", "べに", "行く", "。"),
        expected_lemmas=((3, "紅"), (4, "行く")),
        expected_unknowns=(5,),
        note="Known v0.1.0 limitation: no bare masu-stem rule, so べに (紅) wins.",
    ),
    GoldenCase(
        case_id="greedy_sanji_kan",
        category="greedy_limitations",
        text="会議は3時間続いた。",
        expected_surfaces=("会議", "は", "3時", "間", "続いた", "。"),
        expected_lemmas=((2, "3時"), (4, "続く")),
        expected_unknowns=(5,),
        note="Accepted greedy trade-off under weak ASCII boundary rule.",
    ),
    GoldenCase(
        case_id="greedy_katakana_name",
        category="greedy_limitations",
        text="アドリアンは東京へ行った。",
        expected_surfaces=("アド", "リア", "ン", "は", "東京", "へ", "行った", "。"),
        expected_lemmas=((6, "行く"),),
        expected_unknowns=(7,),
        note="Known greedy limitation: JMdict short katakana entries split loan names.",
    ),
    # --- ASCII alphanumeric boundaries & mixed compounds ---
    GoldenCase(
        case_id="ascii_unknown_code",
        category="ascii_boundaries",
        text="Python3で新しいツールを作った。",
        expected_surfaces=(
            "Python3",
            "で",
            "新しい",
            "ツール",
            "を",
            "作った",
            "。",
        ),
        expected_lemmas=((5, "作る"),),
        expected_unknowns=(0, 6),
    ),
    GoldenCase(
        case_id="ascii_mixed_prefixed",
        category="ascii_boundaries",
        text="白いTシャツとCD-ROMを買った。",
        expected_surfaces=("白い", "Tシャツ", "と", "CD-ROM", "を", "買った", "。"),
        expected_lemmas=((1, "Tシャツ"), (3, "CD-ROM"), (5, "買う")),
        expected_unknowns=(6,),
    ),
    GoldenCase(
        case_id="ascii_date_and_counter",
        category="ascii_boundaries",
        text="2026年12月29日に1人で出かけた。",
        expected_surfaces=(
            "2026",
            "年",
            "12月",
            "29日",
            "に",
            "1人で",
            "出かけた",
            "。",
        ),
        expected_lemmas=((5, "1人で"), (6, "出かける")),
        expected_unknowns=(0, 7),
        note=("JMdict lexicalizes 1人で (一人で), so greedy matches it over 1人 | で."),
    ),
    GoldenCase(
        case_id="ascii_mid_run_guard",
        category="ascii_boundaries",
        text="第2026回大会でビタミンCDとビタミンCを配った。",
        expected_surfaces=(
            "第",
            "2026",
            "回",
            "大会",
            "で",
            "ビタミン",
            "CD",
            "と",
            "ビタミンC",
            "を",
            "配った",
            "。",
        ),
        expected_lemmas=((6, "CD"), (8, "ビタミンC"), (10, "配る")),
        expected_unknowns=(1, 11),
    ),
    # --- NFKC normalization, whitespace, punctuation & unknowns ---
    GoldenCase(
        case_id="nfkc_full_and_half",
        category="nfkc_and_specials",
        text="Ｐｙｔｈｏｎ３でﾋﾞｰﾙとＴシャツを検索した。",
        expected_surfaces=(
            "Python3",
            "で",
            "ビール",
            "と",
            "Tシャツ",
            "を",
            "検索した",
            "。",
        ),
        expected_lemmas=((2, "ビール"), (4, "Tシャツ"), (6, "検索")),
        expected_unknowns=(0, 7),
    ),
    GoldenCase(
        case_id="nfkc_nfd_and_compat",
        category="nfkc_and_specials",
        text="たへ\u3099た後、10㌶の土地を見た。",
        expected_surfaces=(
            "たべた",
            "後",
            "、",
            "10",
            "ヘクタール",
            "の",
            "土地",
            "を",
            "見た",
            "。",
        ),
        expected_lemmas=((0, "食べる"), (4, "ヘクタール"), (8, "見る")),
        expected_unknowns=(2, 9),
    ),
    GoldenCase(
        case_id="quotes_and_whitespace",
        category="nfkc_and_specials",
        text="「おはよう！」\n  彼は笑って言った。",
        expected_surfaces=(
            "「",
            "おはよう",
            "!",
            "」",
            "\n",
            " ",
            " ",
            "彼",
            "は",
            "笑って",
            "言った",
            "。",
        ),
        expected_lemmas=((9, "笑う"), (10, "言う")),
        expected_unknowns=(0, 2, 3, 4, 5, 6, 11),
        note=(
            "NFKC maps full-width ！ to ASCII !; "
            "all punctuation and whitespace stay individual."
        ),
    ),
    GoldenCase(
        case_id="alnum_and_currency",
        category="nfkc_and_specials",
        text="iPhone15の価格は¥120000だった。",
        expected_surfaces=(
            "iPhone15",
            "の",
            "価格",
            "は",
            "¥",
            "120000",
            "だった",
            "。",
        ),
        expected_lemmas=((6, "だ"),),
        expected_unknowns=(0, 4, 5, 7),
    ),
)


def test_golden_suite_has_twenty_unique_cases() -> None:
    assert len(GOLDEN_CASES) == 20
    assert len({case.case_id for case in GOLDEN_CASES}) == 20


@pytest.mark.parametrize("case", GOLDEN_CASES, ids=lambda case: case.case_id)
def test_golden_sentence(jmdict_dictionary: Dictionary, case: GoldenCase) -> None:
    tokens = scan(case.text, jmdict_dictionary)
    _assert_partition_invariants(case.text, tokens)

    assert tuple(token.surface for token in tokens) == case.expected_surfaces

    for idx, lemma in case.expected_lemmas:
        token = tokens[idx]
        assert token.matches, (
            f"{case.case_id}: expected matched token at [{idx}] ({token.surface!r})"
        )
        assert _has_lemma(token, lemma), (
            f"{case.case_id}: expected lemma {lemma!r} for {token.surface!r}"
        )

    for idx in case.expected_unknowns:
        token = tokens[idx]
        assert token.matches == (), (
            f"{case.case_id}: expected unknown token at [{idx}] ({token.surface!r})"
        )
