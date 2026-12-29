"""Unit tests for the greedy longest-match scanner (deterministic fixtures)."""

import string
import unicodedata
from dataclasses import FrozenInstanceError

import pytest

from genkei._normalize import normalize
from genkei.dictionary import Dictionary, Entry
from genkei.resolver import resolve
from genkei.scanner import DEFAULT_MAX_WINDOW, Token, scan

_MERGEABLE_CATEGORIES: frozenset[str] = frozenset({"L", "M", "N"})


def _is_atomic_alnum(ch: str) -> bool:
    return ch.isascii() and ch.isalnum()


def _is_non_atomic_mergeable(ch: str) -> bool:
    return not _is_atomic_alnum(ch) and unicodedata.category(ch)[0] in (
        _MERGEABLE_CATEGORIES
    )


def _make_entry(
    entry_id: str,
    *,
    kanji: tuple[str, ...] = (),
    readings: tuple[str, ...],
    pos: tuple[str, ...],
    glosses: tuple[str, ...],
) -> Entry:
    return Entry(
        id=entry_id,
        kanji=kanji,
        readings=readings,
        pos=pos,
        glosses=glosses,
    )


def assert_scan_invariants(
    text: str,
    tokens: tuple[Token, ...],
    *,
    max_window: int = DEFAULT_MAX_WINDOW,
) -> None:
    """Verify all structural invariants guaranteed by ``scan()``."""
    normalized = normalize(text)
    if not normalized:
        assert tokens == ()
        return

    assert tokens[0].start == 0
    assert tokens[-1].end == len(normalized)
    assert "".join(token.surface for token in tokens) == normalized

    for token in tokens:
        assert 0 <= token.start < token.end <= len(normalized)
        assert normalized[token.start : token.end] == token.surface
        if token.matches:
            assert len(token.surface) <= max_window
        elif len(token.surface) > 1:
            assert all(_is_atomic_alnum(ch) for ch in token.surface) or all(
                _is_non_atomic_mergeable(ch) for ch in token.surface
            )

    for prev, curr in zip(tokens, tokens[1:], strict=False):
        assert prev.end == curr.start
        assert not (
            _is_atomic_alnum(prev.surface[-1]) and _is_atomic_alnum(curr.surface[0])
        )
        if not prev.matches and not curr.matches:
            assert not (
                _is_non_atomic_mergeable(prev.surface[-1])
                and _is_non_atomic_mergeable(curr.surface[0])
            )


@pytest.fixture
def scanner_dict() -> Dictionary:
    """Small, deterministic dictionary without JMdict's stray 1-char entries."""
    entries = (
        _make_entry(
            "1", kanji=("猫",), readings=("ねこ",), pos=("n",), glosses=("cat",)
        ),
        _make_entry("2", readings=("が",), pos=("prt",), glosses=("subject marker",)),
        _make_entry("3", readings=("を",), pos=("prt",), glosses=("object marker",)),
        _make_entry(
            "4",
            kanji=("食べる",),
            readings=("たべる",),
            pos=("v1",),
            glosses=("to eat",),
        ),
        _make_entry(
            "5", kanji=("日本",), readings=("にほん",), pos=("n",), glosses=("Japan",)
        ),
        _make_entry(
            "6",
            kanji=("日本語",),
            readings=("にほんご",),
            pos=("n",),
            glosses=("Japanese language",),
        ),
        _make_entry(
            "7",
            kanji=("勉強",),
            readings=("べんきょう",),
            pos=("n", "vs"),
            glosses=("study",),
        ),
        _make_entry(
            "8", kanji=("為る",), readings=("する",), pos=("vs-i",), glosses=("to do",)
        ),
        _make_entry(
            "9", kanji=("板",), readings=("いた",), pos=("n",), glosses=("board",)
        ),
        _make_entry(
            "10", kanji=("居る",), readings=("いる",), pos=("v1",), glosses=("to be",)
        ),
        _make_entry(
            "11", kanji=("蛙",), readings=("かえる",), pos=("n",), glosses=("frog",)
        ),
        _make_entry(
            "12",
            kanji=("変える",),
            readings=("かえる",),
            pos=("v1",),
            glosses=("to change",),
        ),
        _make_entry(
            "13",
            readings=("あいうえお",),
            pos=("n",),
            glosses=("five-char test word",),
        ),
        _make_entry("14", readings=("あい",), pos=("n",), glosses=("two-char prefix",)),
        _make_entry("15", readings=("ビール",), pos=("n",), glosses=("beer",)),
        _make_entry("16", readings=("ヘクタール",), pos=("n",), glosses=("hectare",)),
    )
    return Dictionary(entries)


@pytest.fixture
def alnum_dict() -> Dictionary:
    """Dictionary with all 62 1-char ASCII keys plus Japanese/alnum trap entries."""
    one_char_entries = tuple(
        _make_entry(
            str(entry_id),
            readings=(ch,),
            pos=("n",),
            glosses=(f"ASCII {ch}",),
        )
        for entry_id, ch in enumerate(string.ascii_letters + string.digits, start=100)
    )
    domain_entries = (
        _make_entry("1", readings=("で",), pos=("prt",), glosses=("in; by",)),
        _make_entry("2", readings=("を",), pos=("prt",), glosses=("object marker",)),
        _make_entry(
            "3", kanji=("時間",), readings=("じかん",), pos=("n",), glosses=("hour",)
        ),
        _make_entry(
            "4",
            kanji=("3時",),
            readings=("さんじ",),
            pos=("n",),
            glosses=("three o'clock",),
        ),
        _make_entry(
            "5", kanji=("間",), readings=("あいだ",), pos=("n",), glosses=("interval",)
        ),
        _make_entry(
            "6", kanji=("年",), readings=("ねん",), pos=("n",), glosses=("year",)
        ),
        _make_entry("7", readings=("20",), pos=("n",), glosses=("twenty",)),
        _make_entry("8", readings=("26",), pos=("n",), glosses=("twenty-six",)),
        _make_entry("9", readings=("CD",), pos=("n",), glosses=("compact disc",)),
        _make_entry("10", readings=("3D",), pos=("n",), glosses=("three-dimensional",)),
        _make_entry("11", readings=("ビタミン",), pos=("n",), glosses=("vitamin",)),
        _make_entry(
            "12",
            kanji=("ビタミンC",),
            readings=("ビタミンシー",),
            pos=("n",),
            glosses=("vitamin C",),
        ),
        _make_entry(
            "13", kanji=("第",), readings=("だい",), pos=("pref",), glosses=("ordinal",)
        ),
        _make_entry(
            "14", kanji=("第2",), readings=("だいに",), pos=("n",), glosses=("second",)
        ),
        _make_entry(
            "15", kanji=("回",), readings=("かい",), pos=("n",), glosses=("time",)
        ),
        _make_entry("16", readings=("Tシャツ",), pos=("n",), glosses=("T-shirt",)),
        _make_entry("17", readings=("シャツ",), pos=("n",), glosses=("shirt",)),
        _make_entry("18", readings=("Eメール",), pos=("n",), glosses=("email",)),
        _make_entry("19", readings=("メール",), pos=("n",), glosses=("mail",)),
        _make_entry("20", readings=("CD-ROM",), pos=("n",), glosses=("CD-ROM",)),
        _make_entry("21", readings=("ROM",), pos=("n",), glosses=("ROM",)),
        _make_entry(
            "22",
            kanji=("1人",),
            readings=("ひとり",),
            pos=("n",),
            glosses=("one person",),
        ),
        _make_entry(
            "23", kanji=("人",), readings=("ひと",), pos=("n",), glosses=("person",)
        ),
        _make_entry("24", readings=("Q&A",), pos=("n",), glosses=("Q&A",)),
    )
    return Dictionary(domain_entries + one_char_entries)


class TestValidationAndModel:
    @pytest.mark.parametrize("bad_window", [0, -1, -20])
    def test_non_positive_max_window_raises(
        self, scanner_dict: Dictionary, bad_window: int
    ) -> None:
        with pytest.raises(ValueError, match="max_window"):
            scan("猫", scanner_dict, max_window=bad_window)

    def test_empty_string_returns_empty_tuple(self, scanner_dict: Dictionary) -> None:
        tokens = scan("", scanner_dict)
        assert tokens == ()
        assert_scan_invariants("", tokens)

    def test_whitespace_and_control_only_preserved_individually(
        self, scanner_dict: Dictionary
    ) -> None:
        text = "   \n"
        tokens = scan(text, scanner_dict)
        assert_scan_invariants(text, tokens)
        assert [t.surface for t in tokens] == [" ", " ", " ", "\n"]
        assert all(t.matches == () for t in tokens)

    def test_token_is_immutable(self, scanner_dict: Dictionary) -> None:
        token = scan("猫", scanner_dict)[0]
        with pytest.raises(FrozenInstanceError):
            token.surface = "犬"  # type: ignore[misc]


class TestGreedyLongestMatchAndOrdering:
    def test_basic_mixed_sentence(self, scanner_dict: Dictionary) -> None:
        text = "猫が食べた"
        tokens = scan(text, scanner_dict)
        assert_scan_invariants(text, tokens)
        assert [(t.surface, t.start, t.end) for t in tokens] == [
            ("猫", 0, 1),
            ("が", 1, 2),
            ("食べた", 2, 5),
        ]
        assert [m.entry.id for m in tokens[2].matches] == ["4"]

    def test_longer_literal_beats_shorter_prefix(
        self, scanner_dict: Dictionary
    ) -> None:
        tokens = scan("日本語", scanner_dict)
        assert_scan_invariants("日本語", tokens)
        assert [t.surface for t in tokens] == ["日本語"]
        assert [m.entry.id for m in tokens[0].matches] == ["6"]

    def test_longer_inflected_beats_shorter_literal(
        self, scanner_dict: Dictionary
    ) -> None:
        # Both "勉強" and "した" resolve individually, but "勉強した" must win.
        tokens = scan("勉強した", scanner_dict)
        assert_scan_invariants("勉強した", tokens)
        assert [t.surface for t in tokens] == ["勉強した"]
        assert [m.entry.id for m in tokens[0].matches] == ["7"]

    def test_ambiguity_preserves_resolve_bfs_order(
        self, scanner_dict: Dictionary
    ) -> None:
        # "いた": exact literal "板" (id=9) must precede inflected "居る" (id=10).
        tokens_ita = scan("いた", scanner_dict)
        assert_scan_invariants("いた", tokens_ita)
        assert tokens_ita[0].matches == resolve("いた", scanner_dict)
        assert [m.entry.id for m in tokens_ita[0].matches] == ["9", "10"]

        # "かえる": preserves dictionary order across exact homophones.
        tokens_kaeru = scan("かえる", scanner_dict)
        assert_scan_invariants("かえる", tokens_kaeru)
        assert tokens_kaeru[0].matches == resolve("かえる", scanner_dict)
        assert [m.entry.id for m in tokens_kaeru[0].matches] == ["11", "12"]


class TestMaxWindowBoundaries:
    def test_exact_max_window_match(self, scanner_dict: Dictionary) -> None:
        tokens = scan("あいうえお", scanner_dict, max_window=5)
        assert_scan_invariants("あいうえお", tokens, max_window=5)
        assert [t.surface for t in tokens] == ["あいうえお"]
        assert [m.entry.id for m in tokens[0].matches] == ["13"]

    def test_word_longer_than_max_window_falls_back(
        self, scanner_dict: Dictionary
    ) -> None:
        tokens = scan("あいうえお", scanner_dict, max_window=4)
        assert_scan_invariants("あいうえお", tokens, max_window=4)
        assert [(t.surface, t.start, t.end, bool(t.matches)) for t in tokens] == [
            ("あい", 0, 2, True),
            ("うえお", 2, 5, False),
        ]

    def test_text_shorter_than_max_window(self, scanner_dict: Dictionary) -> None:
        tokens = scan("猫", scanner_dict, max_window=DEFAULT_MAX_WINDOW)
        assert_scan_invariants("猫", tokens, max_window=DEFAULT_MAX_WINDOW)
        assert [(t.surface, t.start, t.end) for t in tokens] == [("猫", 0, 1)]

    def test_max_window_one(self, scanner_dict: Dictionary) -> None:
        text = "猫が日本"
        tokens = scan(text, scanner_dict, max_window=1)
        assert_scan_invariants(text, tokens, max_window=1)
        assert [(t.surface, bool(t.matches)) for t in tokens] == [
            ("猫", True),
            ("が", True),
            ("日本", False),
        ]


class TestUnknownFallbackAndUnicodeCategories:
    def test_unknown_flushes_before_match(self, scanner_dict: Dictionary) -> None:
        text = "未知語食べた"
        tokens = scan(text, scanner_dict)
        assert_scan_invariants(text, tokens)
        assert [(t.surface, t.start, t.end, bool(t.matches)) for t in tokens] == [
            ("未知語", 0, 3, False),
            ("食べた", 3, 6, True),
        ]

    def test_unknown_flushes_before_special(self, scanner_dict: Dictionary) -> None:
        text = "未知語。"
        tokens = scan(text, scanner_dict)
        assert_scan_invariants(text, tokens)
        assert [(t.surface, t.start, t.end, bool(t.matches)) for t in tokens] == [
            ("未知語", 0, 3, False),
            ("。", 3, 4, False),
        ]

    def test_unknown_flushes_at_end_of_input(self, scanner_dict: Dictionary) -> None:
        text = "食べた未知語"
        tokens = scan(text, scanner_dict)
        assert_scan_invariants(text, tokens)
        assert [(t.surface, t.start, t.end, bool(t.matches)) for t in tokens] == [
            ("食べた", 0, 3, True),
            ("未知語", 3, 6, False),
        ]

    def test_merged_unknown_run_can_exceed_max_window(
        self, scanner_dict: Dictionary
    ) -> None:
        text = "アドリアーン"
        tokens = scan(text, scanner_dict, max_window=3)
        assert_scan_invariants(text, tokens, max_window=3)
        assert tokens == (Token(0, 6, "アドリアーン", ()),)

    @pytest.mark.parametrize(
        ("text", "expected_surfaces"),
        [
            ("未知。語", ["未知", "。", "語"]),
            ("Adrian。Bob", ["Adrian", "。", "Bob"]),
            ("¥1000", ["¥", "1000"]),
            ("a+b", ["a", "+", "b"]),
            ("未知 語", ["未知", " ", "語"]),
            ("foo\tbar\nbaz", ["foo", "\t", "bar", "\n", "baz"]),
            ("未知😀語", ["未知", "😀", "語"]),
        ],
    )
    def test_special_categories_separate_unknowns(
        self,
        scanner_dict: Dictionary,
        text: str,
        expected_surfaces: list[str],
    ) -> None:
        tokens = scan(text, scanner_dict)
        assert_scan_invariants(text, tokens)
        assert [t.surface for t in tokens] == expected_surfaces
        assert all(t.matches == () for t in tokens)

    def test_consecutive_specials_are_not_merged(
        self, scanner_dict: Dictionary
    ) -> None:
        text = "。」\n  "
        tokens = scan(text, scanner_dict)
        assert_scan_invariants(text, tokens)
        assert [t.surface for t in tokens] == ["。", "」", "\n", " ", " "]
        assert all(t.matches == () for t in tokens)

    @pytest.mark.parametrize("text", ["アドリアーン", "未知々"])
    def test_modifier_letters_merge_with_unknowns(
        self, scanner_dict: Dictionary, text: str
    ) -> None:
        tokens = scan(text, scanner_dict)
        assert_scan_invariants(text, tokens)
        assert [t.surface for t in tokens] == [text]
        assert tokens[0].matches == ()

    def test_non_ascii_number_merges_with_unknowns(
        self, scanner_dict: Dictionary
    ) -> None:
        # U+3007 (〇) is category Nl and stays non-ASCII after NFKC.
        text = "未知〇語"
        tokens = scan(text, scanner_dict)
        assert_scan_invariants(text, tokens)
        assert [t.surface for t in tokens] == [text]
        assert tokens[0].matches == ()

    def test_combining_mark_surviving_nfkc_merges(
        self, scanner_dict: Dictionary
    ) -> None:
        # U+0301 has no precomposed form with '未', so it stays category Mn after NFKC.
        text = "未\u0301知"
        tokens = scan(text, scanner_dict)
        assert_scan_invariants(text, tokens)
        assert [t.surface for t in tokens] == [text]
        assert tokens[0].matches == ()


class TestAsciiAlphanumericBoundaries:
    def test_python3_de_stays_atomic_despite_one_char_keys(
        self, alnum_dict: Dictionary
    ) -> None:
        text = "Python3で"
        tokens = scan(text, alnum_dict)
        assert_scan_invariants(text, tokens)
        assert [(t.surface, t.start, t.end, bool(t.matches)) for t in tokens] == [
            ("Python3", 0, 7, False),
            ("で", 7, 8, True),
        ]

    def test_three_jikan_follows_greedy_longest_match(
        self, alnum_dict: Dictionary
    ) -> None:
        # Standard greedy trade-off (like 今日本 -> 今日|本): "3時" is a valid
        # key and ends outside the ASCII run, so it beats "3" | "時間".
        text = "3時間"
        tokens = scan(text, alnum_dict)
        assert_scan_invariants(text, tokens)
        assert [(t.surface, t.start, t.end, bool(t.matches)) for t in tokens] == [
            ("3時", 0, 2, True),
            ("間", 2, 3, True),
        ]

    def test_digits_run_not_shredded_by_sub_numbers(
        self, alnum_dict: Dictionary
    ) -> None:
        # "20" and "26" are both in alnum_dict, but "2026" must not split internally.
        text = "2026年"
        tokens = scan(text, alnum_dict)
        assert_scan_invariants(text, tokens)
        assert [(t.surface, t.start, t.end, bool(t.matches)) for t in tokens] == [
            ("2026", 0, 4, False),
            ("年", 4, 5, True),
        ]

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("Tシャツを", [("Tシャツ", True), ("を", True)]),
            ("Ｔシャツを", [("Tシャツ", True), ("を", True)]),
            ("Eメールで", [("Eメール", True), ("で", True)]),
            ("CD-ROMを", [("CD-ROM", True), ("を", True)]),
            ("1人", [("1人", True)]),
            ("Q&A", [("Q&A", True)]),
        ],
    )
    def test_mixed_ascii_prefixed_entries_stay_matchable(
        self,
        alnum_dict: Dictionary,
        raw: str,
        expected: list[tuple[str, bool]],
    ) -> None:
        tokens = scan(raw, alnum_dict)
        assert_scan_invariants(raw, tokens)
        assert [(t.surface, bool(t.matches)) for t in tokens] == expected

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("CDを", [("CD", True), ("を", True)]),
            ("ＣＤを", [("CD", True), ("を", True)]),
            ("3D", [("3D", True)]),
            ("Ｐｙｔｈｏｎ３で", [("Python3", False), ("で", True)]),
        ],
    )
    def test_whole_atomic_matches_and_fullwidth_nfkc(
        self,
        alnum_dict: Dictionary,
        raw: str,
        expected: list[tuple[str, bool]],
    ) -> None:
        tokens = scan(raw, alnum_dict)
        assert_scan_invariants(raw, tokens)
        assert [(t.surface, bool(t.matches)) for t in tokens] == expected

    def test_atomic_run_respects_max_window_without_splitting(
        self, alnum_dict: Dictionary
    ) -> None:
        matched = scan("CD", alnum_dict, max_window=2)
        assert_scan_invariants("CD", matched, max_window=2)
        assert [(t.surface, bool(t.matches)) for t in matched] == [("CD", True)]

        unmatched = scan("CD", alnum_dict, max_window=1)
        assert_scan_invariants("CD", unmatched, max_window=1)
        assert unmatched == (Token(0, 2, "CD", ()),)

    def test_japanese_match_cannot_cut_inside_atomic_run(
        self, alnum_dict: Dictionary
    ) -> None:
        # "ビタミンC" is in alnum_dict, so without the boundary guard it would
        # steal 'C' from "CD".
        tokens_cd = scan("ビタミンCD", alnum_dict)
        assert_scan_invariants("ビタミンCD", tokens_cd)
        assert [(t.surface, bool(t.matches)) for t in tokens_cd] == [
            ("ビタミン", True),
            ("CD", True),
        ]

        # When 'C' ends the atomic run, "ビタミンC" still matches intact.
        tokens_c = scan("ビタミンCを", alnum_dict)
        assert_scan_invariants("ビタミンCを", tokens_c)
        assert [(t.surface, bool(t.matches)) for t in tokens_c] == [
            ("ビタミンC", True),
            ("を", True),
        ]

        # Same boundary guard for prefix + multi-digit number ("第2" vs "第2026回").
        tokens_num = scan("第2026回", alnum_dict)
        assert_scan_invariants("第2026回", tokens_num)
        assert [(t.surface, bool(t.matches)) for t in tokens_num] == [
            ("第", True),
            ("2026", False),
            ("回", True),
        ]

    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("未知語Python3", [("未知語", False), ("Python3", False)]),
            ("未知語CD", [("未知語", False), ("CD", True)]),
            ("Python3未知語", [("Python3", False), ("未知語", False)]),
        ],
    )
    def test_non_ascii_unknown_flushes_across_atomic_boundary(
        self,
        alnum_dict: Dictionary,
        text: str,
        expected: list[tuple[str, bool]],
    ) -> None:
        tokens = scan(text, alnum_dict)
        assert_scan_invariants(text, tokens)
        assert [(t.surface, bool(t.matches)) for t in tokens] == expected


class TestNfkcLengthChanges:
    def test_nfd_contraction_offsets_track_normalized_text(
        self, scanner_dict: Dictionary
    ) -> None:
        raw = "たへ\u3099た。"  # 5 codepoints raw -> 4 after NFKC ("たべた。")
        tokens = scan(raw, scanner_dict)
        assert_scan_invariants(raw, tokens)
        assert [(t.surface, t.start, t.end) for t in tokens] == [
            ("たべた", 0, 3),
            ("。", 3, 4),
        ]
        assert [m.entry.id for m in tokens[0].matches] == ["4"]

    def test_halfwidth_katakana_contraction(self, scanner_dict: Dictionary) -> None:
        raw = "ﾋﾞｰﾙを"  # 5 codepoints raw -> 4 after NFKC ("ビールを")
        tokens = scan(raw, scanner_dict)
        assert_scan_invariants(raw, tokens)
        assert [(t.surface, t.start, t.end) for t in tokens] == [
            ("ビール", 0, 3),
            ("を", 3, 4),
        ]
        assert [m.entry.id for m in tokens[0].matches] == ["15"]

    def test_compatibility_expansion_and_max_window(
        self, scanner_dict: Dictionary
    ) -> None:
        raw = "㌶"  # 1 codepoint raw -> 5 after NFKC ("ヘクタール")

        matched = scan(raw, scanner_dict, max_window=5)
        assert_scan_invariants(raw, matched, max_window=5)
        assert [(t.surface, t.start, t.end) for t in matched] == [("ヘクタール", 0, 5)]
        assert [m.entry.id for m in matched[0].matches] == ["16"]

        unmatched = scan(raw, scanner_dict, max_window=4)
        assert_scan_invariants(raw, unmatched, max_window=4)
        assert unmatched == (Token(0, 5, "ヘクタール", ()),)


@pytest.mark.parametrize("max_window", [1, 3, DEFAULT_MAX_WINDOW])
@pytest.mark.parametrize(
    "text",
    [
        "",
        "   \t\n",
        "。」！？",
        "猫が日本語を勉強した。",
        "Adrianがﾋﾞｰﾙをたへ\u3099た。¥1000😀Bob",
        "㌶アドリアーン未知々未知〇語未\u0301知",
        "未知語Python3でビタミンCD。3時間第2026回",
        "TシャツとCD-ROMで1人Q&A",
    ],
)
def test_invariants_across_tricky_inputs(
    scanner_dict: Dictionary, alnum_dict: Dictionary, text: str, max_window: int
) -> None:
    for dictionary in (scanner_dict, alnum_dict):
        tokens = scan(text, dictionary, max_window=max_window)
        assert_scan_invariants(text, tokens, max_window=max_window)
