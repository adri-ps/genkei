import pytest

from genkei.dictionary import Dictionary, Entry
from genkei.pos import POS_TO_CONDITION
from genkei.resolver import resolve


def _entry(
    entry_id: str,
    kanji: tuple[str, ...],
    readings: tuple[str, ...],
    pos: tuple[str, ...],
    gloss: str = "gloss",
) -> Entry:
    return Entry(
        id=entry_id,
        kanji=kanji,
        readings=readings,
        pos=pos,
        glosses=(gloss,),
    )


MAPPED_POS_CASES: tuple[tuple[str, Entry, str], ...] = (
    ("v1", _entry("v1", ("食べる",), ("たべる",), ("v1",)), "食べろ"),
    ("v1-s", _entry("v1-s", ("呉れる",), ("くれる",), ("v1-s",)), "くれ"),
    ("v5u", _entry("v5u", ("買う",), ("かう",), ("v5u",)), "買わない"),
    ("v5u-s", _entry("v5u-s", ("問う",), ("とう",), ("v5u-s",)), "問わない"),
    ("v5k", _entry("v5k", ("書く",), ("かく",), ("v5k",)), "書いた"),
    ("v5k-s", _entry("v5k-s", ("行く",), ("いく",), ("v5k-s",)), "行った"),
    ("v5g", _entry("v5g", ("泳ぐ",), ("およぐ",), ("v5g",)), "泳いだ"),
    ("v5s", _entry("v5s", ("話す",), ("はなす",), ("v5s",)), "話した"),
    ("v5t", _entry("v5t", ("待つ",), ("まつ",), ("v5t",)), "待った"),
    ("v5n", _entry("v5n", ("死ぬ",), ("しぬ",), ("v5n",)), "死んだ"),
    ("v5b", _entry("v5b", ("呼ぶ",), ("よぶ",), ("v5b",)), "呼んだ"),
    ("v5m", _entry("v5m", ("読む",), ("よむ",), ("v5m",)), "読んだ"),
    ("v5r", _entry("v5r", ("取る",), ("とる",), ("v5r",)), "取った"),
    ("v5r-i", _entry("v5r-i", ("有る",), ("ある",), ("v5r-i",)), "あった"),
    (
        "v5aru",
        _entry("v5aru", (), ("いらっしゃる",), ("v5aru",)),
        "いらっしゃいます",
    ),
    ("vk", _entry("vk", ("来る",), ("くる",), ("vk",)), "こない"),
    ("vs", _entry("vs", ("勉強",), ("べんきょう",), ("vs",)), "勉強した"),
    ("vs-i", _entry("vs-i", (), ("する",), ("vs-i",)), "した"),
    ("vs-s", _entry("vs-s", ("関する",), ("かんする",), ("vs-s",)), "関して"),
    ("adj-i", _entry("adj-i", ("高い",), ("たかい",), ("adj-i",)), "高かった"),
    ("adj-ix", _entry("adj-ix", (), ("いい",), ("adj-ix",)), "よかった"),
    ("cop", _entry("cop", (), ("だ",), ("cop",)), "だった"),
)

ALL_MAPPED_DICTIONARY = Dictionary(tuple(entry for _, entry, _ in MAPPED_POS_CASES))


def test_mapped_pos_cases_cover_every_pos_to_condition_tag() -> None:
    covered = frozenset(tag for tag, _, _ in MAPPED_POS_CASES)
    assert covered == frozenset(POS_TO_CONDITION)


@pytest.mark.parametrize(
    ("pos_tag", "inflected_term"),
    [(tag, term) for tag, _, term in MAPPED_POS_CASES],
    ids=[tag for tag, _, _ in MAPPED_POS_CASES],
)
def test_resolve_each_mapped_pos_tag(pos_tag: str, inflected_term: str) -> None:
    matches = resolve(inflected_term, ALL_MAPPED_DICTIONARY)

    assert {m.entry.id for m in matches} == {pos_tag}
    assert matches[0].applied_rules != ()


def test_resolve_deep_inflection_chain() -> None:
    dictionary = Dictionary(
        (_entry("1358280", ("食べる",), ("たべる",), ("v1", "vt")),)
    )

    matches = resolve("食べさせられなかった", dictionary)

    assert len(matches) == 1
    assert matches[0].entry.id == "1358280"
    assert matches[0].applied_rules == (
        "past",
        "negative",
        "passive/potential",
        "causative",
    )


def test_resolve_v1_and_v1_s_imperative_isolation() -> None:
    dictionary = Dictionary(
        (
            _entry("kure-n", ("暮れ",), ("くれ",), ("n",)),
            _entry("kureru-s", ("呉れる",), ("くれる",), ("v1-s",)),
            _entry("kureru-v1", ("暮れる",), ("くれる",), ("v1",)),
        )
    )

    kure = resolve("くれ", dictionary)
    assert [m.entry.id for m in kure] == ["kure-n", "kureru-s"]
    assert kure[0].applied_rules == ()
    assert kure[1].applied_rules == ("imperative",)

    kurero = resolve("くれろ", dictionary)
    assert [m.entry.id for m in kurero] == ["kureru-v1"]
    assert kurero[0].applied_rules == ("imperative",)

    kureta = resolve("くれた", dictionary)
    assert {m.entry.id for m in kureta} == {"kureru-s", "kureru-v1"}


def test_resolve_exact_non_inflecting_and_unmodeled_pos() -> None:
    dictionary = Dictionary(
        (
            _entry("neko", ("猫",), ("ねこ",), ("n",)),
            _entry("shizuka", ("静か",), ("しずか",), ("adj-na",)),
            _entry("shinzuru", ("信ずる",), ("しんずる",), ("vz",)),
        )
    )

    for term, expected_id in (
        ("猫", "neko"),
        ("静か", "shizuka"),
        ("信ずる", "shinzuru"),
    ):
        matches = resolve(term, dictionary)
        assert [m.entry.id for m in matches] == [expected_id]
        assert matches[0].applied_rules == ()

    assert resolve("信じた", dictionary) == ()


def test_resolve_never_leaks_internal_condition_states() -> None:
    dictionary = Dictionary(
        (
            _entry("taberu", ("食べる",), ("たべる",), ("v1",)),
            _entry("fake-te", ("食べて",), ("たべて",), ("v1",)),
            _entry("fake-past", ("食べた",), ("たべた",), ("v1",)),
        )
    )

    te_matches = resolve("食べている", dictionary)
    assert [m.entry.id for m in te_matches] == ["taberu"]

    past_matches = resolve("食べたら", dictionary)
    assert [m.entry.id for m in past_matches] == ["taberu"]


def test_resolve_orders_shorter_derivations_first() -> None:
    dictionary = Dictionary(
        (
            _entry("shima", ("揣摩",), ("しま",), ("n", "vs")),
            _entry("suru", ("為る",), ("する",), ("vs-i",)),
        )
    )

    matches = resolve("しました", dictionary)

    assert [m.entry.id for m in matches] == ["suru", "shima"]
    assert len(matches[0].applied_rules) < len(matches[1].applied_rules)


def test_resolve_deduplicates_exact_over_deinflected() -> None:
    dictionary = Dictionary((_entry("dup-exact", (), ("くれる", "くれ"), ("v1-s",)),))

    matches = resolve("くれ", dictionary)

    assert len(matches) == 1
    assert matches[0].entry.id == "dup-exact"
    assert matches[0].applied_rules == ()


def test_resolve_deduplicates_shorter_chain_over_longer_chain() -> None:
    dictionary = Dictionary(
        (_entry("dup-chain", (), ("くれる", "くる"), ("v1", "v5r")),)
    )

    matches = resolve("くれろ", dictionary)

    assert len(matches) == 1
    assert matches[0].entry.id == "dup-chain"
    assert matches[0].applied_rules == ("imperative",)


def test_resolve_nfkc_and_empty_or_missing() -> None:
    dictionary = Dictionary((_entry("taberu", ("食べる",), ("たべる",), ("v1",)),))

    # NFD decomposed 'べ' ('へ' + combining dakuten U+3099)
    matches = resolve("たへ\u3099た", dictionary)
    assert [m.entry.id for m in matches] == ["taberu"]

    assert resolve("", dictionary) == ()
    assert resolve("存在しない", dictionary) == ()


@pytest.mark.parametrize("blank", [" ", "   ", "\t\n", "\u3000"])
def test_resolve_whitespace_only_returns_empty(blank: str) -> None:
    dictionary = Dictionary((_entry("taberu", ("食べる",), ("たべる",), ("v1",)),))

    assert resolve(blank, dictionary) == ()


@pytest.mark.slow
def test_resolve_against_real_jmdict(jmdict_dictionary: Dictionary) -> None:
    deep = resolve("食べさせられなかった", jmdict_dictionary)
    assert len(deep) == 1
    assert deep[0].entry.id == "1358280"
    assert deep[0].applied_rules == (
        "past",
        "negative",
        "passive/potential",
        "causative",
    )

    shimashita = resolve("しました", jmdict_dictionary)
    assert shimashita[0].entry.id == "1157170"
    assert any("揣摩" in m.entry.kanji for m in shimashita[1:])

    kure = resolve("くれ", jmdict_dictionary)
    assert kure[0].applied_rules == ()
    kure_kanji = {k for m in kure for k in m.entry.kanji}
    assert "呉れる" in kure_kanji
    assert "暮れる" not in kure_kanji

    kurero = resolve("くれろ", jmdict_dictionary)
    kurero_kanji = {k for m in kurero for k in m.entry.kanji}
    assert "暮れる" in kurero_kanji
    assert "呉れる" not in kurero_kanji

    hanshite = resolve("反して", jmdict_dictionary)
    hanshite_kanji = {k for m in hanshite for k in m.entry.kanji}
    assert {"返す", "反する"} <= hanshite_kanji

    atta = resolve("あった", jmdict_dictionary)
    assert any("有る" in m.entry.kanji for m in atta)
