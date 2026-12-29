import io
import os
import sys
from pathlib import Path

import pytest

from genkei.cli import (
    MAX_ALIGN_WIDTH,
    format_entry,
    format_match,
    format_scan,
    format_token,
    main,
)
from genkei.dictionary import Entry
from genkei.resolver import ResolvedMatch
from genkei.scanner import Token


class _BrokenPipeStream:
    def write(self, _text: str) -> int:
        raise BrokenPipeError

    def flush(self) -> None:
        raise BrokenPipeError

    def fileno(self) -> int:
        raise io.UnsupportedOperation


def _make_token(
    surface: str,
    matches: tuple[ResolvedMatch, ...] = (),
) -> Token:
    return Token(start=0, end=len(surface), surface=surface, matches=matches)


def _sample_eat_entry() -> Entry:
    return Entry(
        id="1358280",
        kanji=("食べる",),
        readings=("たべる",),
        pos=("v1", "vt"),
        glosses=("to eat", "to live on", "to subsist on"),
    )


def test_format_entry_with_kanji_and_multiple_pos() -> None:
    entry = Entry(
        id="1358280",
        kanji=("食べる",),
        readings=("たべる",),
        pos=("v1", "vt"),
        glosses=("to eat", "to live on"),
    )

    assert format_entry(entry) == "\n".join(
        [
            "食べる [たべる]",
            "  pos: v1; vt",
            "  gloss: to eat; to live on",
        ]
    )


def test_format_entry_kana_only() -> None:
    entry = Entry(
        id="1157170",
        kanji=(),
        readings=("する",),
        pos=("vs-i",),
        glosses=("to do",),
    )

    assert format_entry(entry) == "\n".join(
        [
            "する",
            "  pos: vs-i",
            "  gloss: to do",
        ]
    )


def test_cli_lookup_prints_matching_entry(
    sample_xml_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["lookup", "食べる", "--dict", str(sample_xml_path)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "食べる [たべる]" in captured.out
    assert "v1" in captured.out
    assert "vt" in captured.out
    assert "to eat" in captured.out
    assert captured.err == ""


def test_cli_lookup_kana_only_entry(
    sample_xml_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["lookup", "する", "--dict", str(sample_xml_path)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.out.startswith("する\n")


def test_cli_lookup_prints_multiple_entries_separated_by_blank_line(
    sample_xml_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["lookup", "きる", "--dict", str(sample_xml_path)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    blocks = captured.out.rstrip("\n").split("\n\n")
    assert len(blocks) == 2
    assert blocks[0].startswith("着る [きる]\n")
    assert blocks[1].startswith("切る [きる]\n")


@pytest.mark.parametrize("term", ["存在しない", ""])
def test_cli_lookup_missing_term_returns_1(
    sample_xml_path: Path,
    capsys: pytest.CaptureFixture[str],
    term: str,
) -> None:
    exit_code = main(["lookup", term, "--dict", str(sample_xml_path)])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.out == ""
    assert "No entries found" in captured.err


def test_cli_lookup_missing_term_escapes_control_chars_in_stderr(
    sample_xml_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["lookup", "\x1b[31m", "--dict", str(sample_xml_path)])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.out == ""
    assert "\x1b" not in captured.err
    assert r"\x1b[31m" in captured.err


def test_cli_lookup_missing_dict_returns_2(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    missing = tmp_path / "missing.xml"
    exit_code = main(["lookup", "食べる", "--dict", str(missing)])
    captured = capsys.readouterr()

    assert exit_code == 2
    assert captured.out == ""
    assert "not found" in captured.err


def test_cli_lookup_invalid_dict_returns_2(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    invalid = tmp_path / "not_xml.gz"
    invalid.write_bytes(b"\x1f\x8bnot valid xml")

    exit_code = main(["lookup", "食べる", "--dict", str(invalid)])
    captured = capsys.readouterr()

    assert exit_code == 2
    assert captured.out == ""
    assert "failed to load dictionary" in captured.err


def test_cli_lookup_unreadable_dict_directory_returns_2(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["lookup", "食べる", "--dict", str(tmp_path)])
    captured = capsys.readouterr()

    assert exit_code == 2
    assert captured.out == ""
    assert "failed to load dictionary" in captured.err


@pytest.mark.parametrize(
    "argv",
    [
        pytest.param([], id="no-subcommand"),
        pytest.param(["lookup"], id="missing-term"),
        pytest.param(["lookup", "食べる", "--unknown"], id="lookup-unknown-flag"),
        pytest.param(["scan"], id="missing-text"),
        pytest.param(["scan", "食べる", "--unknown"], id="scan-unknown-flag"),
    ],
)
def test_cli_usage_errors_exit_with_code_2(
    capsys: pytest.CaptureFixture[str],
    argv: list[str],
) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(argv)
    captured = capsys.readouterr()

    assert exc_info.value.code == 2
    assert captured.out == ""
    assert captured.err != ""


def test_format_match_exact_omits_inflection_line() -> None:
    entry = Entry(
        id="1358280",
        kanji=("食べる",),
        readings=("たべる",),
        pos=("v1", "vt"),
        glosses=("to eat", "to live on"),
    )

    assert format_match(ResolvedMatch(entry=entry, applied_rules=())) == format_entry(
        entry
    )


def test_format_match_reverses_applied_rules_for_display() -> None:
    entry = Entry(
        id="1358280",
        kanji=("食べる",),
        readings=("たべる",),
        pos=("v1", "vt"),
        glosses=("to eat",),
    )
    match = ResolvedMatch(
        entry=entry,
        applied_rules=("past", "negative", "passive/potential", "causative"),
    )

    assert format_match(match) == "\n".join(
        [
            "食べる [たべる]",
            "  pos: v1; vt",
            "  gloss: to eat",
            "  inflection: causative -> passive/potential -> negative -> past",
        ]
    )


def test_cli_lookup_inflected_term(
    sample_xml_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["lookup", "食べさせられなかった", "--dict", str(sample_xml_path)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    assert "食べる [たべる]" in captured.out
    assert (
        "  inflection: causative -> passive/potential -> negative -> past"
        in captured.out
    )


@pytest.mark.parametrize("surface", [" ", "\t", "\n", "\u3000"])
def test_format_token_omits_whitespace_without_matches(surface: str) -> None:
    assert format_token(_make_token(surface)) is None


@pytest.mark.parametrize("surface", ["。", "、", "「", "!"])
def test_format_token_marks_punctuation(surface: str) -> None:
    assert format_token(_make_token(surface)) == f"{surface}  [punct]"


@pytest.mark.parametrize("surface", ["¥", "+", "😀"])
def test_format_token_marks_symbols(surface: str) -> None:
    assert format_token(_make_token(surface)) == f"{surface}  [symbol]"


@pytest.mark.parametrize(
    ("surface", "expected"),
    [
        ("\x1b", r"\x1b"),
        ("\x00", r"\x00"),
        ("\x07", r"\x07"),
        ("\u200b", r"\u200b"),
        ("\ufeff", r"\ufeff"),
        ("\u200d", r"\u200d"),
        ("\U000e0001", r"\U000e0001"),
    ],
)
def test_format_token_escapes_control_and_format_chars(
    surface: str,
    expected: str,
) -> None:
    assert format_token(_make_token(surface)) == f"{expected}  [control]"


@pytest.mark.parametrize("surface", ["Adrian", "Python3", "120000", "アドリアン"])
def test_format_token_marks_unknown_words(surface: str) -> None:
    assert format_token(_make_token(surface)) == f"{surface}  [unknown]"


def test_format_token_compact_truncates_glosses_and_reverses_rules() -> None:
    match = ResolvedMatch(
        entry=_sample_eat_entry(),
        applied_rules=("past", "polite"),
    )
    token = _make_token("食べました", (match,))

    assert (
        format_token(token)
        == "食べました  -> 食べる [たべる] (v1; vt) [polite -> past]: "
        + "to eat; to live on ..."
    )


def test_format_token_verbose_single_match_shows_all_glosses() -> None:
    match = ResolvedMatch(
        entry=_sample_eat_entry(),
        applied_rules=("past",),
    )
    token = _make_token("食べた", (match,))

    assert (
        format_token(token, verbose=True)
        == "食べた  -> 食べる [たべる] (v1; vt) [past]: "
        + "to eat; to live on; to subsist on"
    )


def test_format_token_multiple_matches_compact_and_verbose() -> None:
    wear = ResolvedMatch(
        entry=Entry(
            id="1432920",
            kanji=("着る",),
            readings=("きる",),
            pos=("v1", "vt"),
            glosses=("to wear", "to put on", "to bear"),
        ),
        applied_rules=(),
    )
    cut = ResolvedMatch(
        entry=Entry(
            id="1383680",
            kanji=("切る",),
            readings=("きる",),
            pos=("v5r", "vt"),
            glosses=("to cut",),
        ),
        applied_rules=(),
    )
    token = _make_token("きる", (wear, cut))

    assert (
        format_token(token)
        == "きる  -> 着る [きる] (v1; vt): to wear; to put on ... (+1 more)"
    )
    assert format_token(token, verbose=True) == "\n".join(
        [
            "きる",
            "  着る [きる] (v1; vt): to wear; to put on; to bear",
            "  切る [きる] (v5r; vt): to cut",
        ]
    )


def test_format_scan_empty_or_whitespace_only_returns_empty_string() -> None:
    assert format_scan(()) == ""
    assert format_scan((_make_token(" "), _make_token("\n"))) == ""


def test_format_scan_aligns_columns_by_visual_width_and_skips_spaces() -> None:
    ga_match = ResolvedMatch(
        entry=Entry(
            id="2028930",
            kanji=(),
            readings=("が",),
            pos=("prt",),
            glosses=("indicates sentence subject",),
        ),
        applied_rules=(),
    )
    eat_match = ResolvedMatch(
        entry=Entry(
            id="1358280",
            kanji=("食べる",),
            readings=("たべる",),
            pos=("v1", "vt"),
            glosses=("to eat",),
        ),
        applied_rules=("past",),
    )
    tokens = (
        _make_token("Adrian"),
        _make_token(" "),
        _make_token("が", (ga_match,)),
        _make_token("食べた", (eat_match,)),
        _make_token("。"),
    )

    assert format_scan(tokens) == "\n".join(
        [
            "Adrian  [unknown]",
            "が      -> が (prt): indicates sentence subject",
            "食べた  -> 食べる [たべる] (v1; vt) [past]: to eat",
            "。      [punct]",
        ]
    )


def test_format_scan_ignores_combining_marks_in_column_width() -> None:
    tokens = (
        _make_token("e\u0301"),
        _make_token("ab"),
    )

    assert format_scan(tokens) == "\n".join(
        [
            "e\u0301   [unknown]",
            "ab  [unknown]",
        ]
    )


def test_format_scan_caps_alignment_width_for_long_tokens() -> None:
    long_run = "a" * (MAX_ALIGN_WIDTH + 40)
    eat_match = ResolvedMatch(
        entry=Entry(
            id="1358280",
            kanji=("食べる",),
            readings=("たべる",),
            pos=("v1", "vt"),
            glosses=("to eat",),
        ),
        applied_rules=("past",),
    )
    tokens = (
        _make_token(long_run),
        _make_token("食べた", (eat_match,)),
        _make_token("。"),
    )

    assert format_scan(tokens) == "\n".join(
        [
            f"{long_run}  [unknown]",
            "食べた  -> 食べる [たべる] (v1; vt) [past]: to eat",
            "。      [punct]",
        ]
    )


def test_format_scan_all_tokens_exceeding_max_align_width() -> None:
    first = "a" * (MAX_ALIGN_WIDTH + 5)
    second = "b" * (MAX_ALIGN_WIDTH + 10)

    assert format_scan((_make_token(first), _make_token(second))) == "\n".join(
        [
            f"{first}  [unknown]",
            f"{second}  [unknown]",
        ]
    )


def test_cli_scan_compact_mixed_text(
    sample_xml_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["scan", "Adrian きる 食べた。", "--dict", str(sample_xml_path)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    lines = captured.out.splitlines()
    assert len(lines) == 4
    assert lines[0] == "Adrian  [unknown]"
    assert lines[1].startswith("きる    -> 着る [きる]")
    assert "(+1 more)" in lines[1]
    assert lines[2].startswith("食べた  -> 食べる [たべる]")
    assert "[past]" in lines[2]
    assert lines[3] == "。      [punct]"


def test_cli_scan_escapes_control_and_format_characters(
    sample_xml_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["scan", "食べる\x1b[31m\u200b", "--dict", str(sample_xml_path)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    assert "\x1b" not in captured.out
    assert "\u200b" not in captured.out
    lines = captured.out.splitlines()
    assert lines[0].startswith("食べる  -> 食べる [たべる]")
    assert lines[1] == r"\x1b    [control]"
    assert lines[2] == "[       [punct]"
    assert lines[3] == "31m     [unknown]"
    assert lines[4] == r"\u200b  [control]"


def test_cli_scan_verbose_expands_candidates(
    sample_xml_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["scan", "きる 食べた", "-v", "--dict", str(sample_xml_path)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    assert "(+1 more)" not in captured.out
    assert "きる\n  着る [きる]" in captured.out
    assert "\n  切る [きる]" in captured.out
    assert "食べた  -> 食べる [たべる]" in captured.out


@pytest.mark.parametrize("text", ["", "   \n\t"])
def test_cli_scan_empty_or_whitespace_returns_0(
    sample_xml_path: Path,
    capsys: pytest.CaptureFixture[str],
    text: str,
) -> None:
    exit_code = main(["scan", text, "--dict", str(sample_xml_path)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.out == ""
    assert captured.err == ""


def test_cli_scan_all_unknown_returns_0(
    sample_xml_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["scan", "Python3", "--dict", str(sample_xml_path)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.out == "Python3  [unknown]\n"
    assert captured.err == ""


def test_cli_scan_missing_dict_returns_2(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    missing = tmp_path / "missing.xml"
    exit_code = main(["scan", "食べる", "--dict", str(missing)])
    captured = capsys.readouterr()

    assert exit_code == 2
    assert captured.out == ""
    assert "not found" in captured.err


def test_cli_scan_invalid_dict_returns_2(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    invalid = tmp_path / "not_xml.gz"
    invalid.write_bytes(b"\x1f\x8bnot valid xml")

    exit_code = main(["scan", "食べる", "--dict", str(invalid)])
    captured = capsys.readouterr()

    assert exit_code == 2
    assert captured.out == ""
    assert "failed to load dictionary" in captured.err


@pytest.mark.parametrize(
    "argv",
    [
        pytest.param(["lookup", "食べる"], id="lookup"),
        pytest.param(["scan", "食べる"], id="scan"),
    ],
)
def test_cli_broken_pipe_without_fileno_returns_1(
    sample_xml_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    argv: list[str],
) -> None:
    with monkeypatch.context() as mp:
        mp.setattr(sys, "stdout", _BrokenPipeStream())
        exit_code = main([*argv, "--dict", str(sample_xml_path)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.err == ""


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX pipe EPIPE semantics")
def test_cli_scan_broken_pipe_redirects_fd_to_devnull(
    sample_xml_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    read_fd, write_fd = os.pipe()
    os.close(read_fd)

    with os.fdopen(write_fd, "w", encoding="utf-8") as broken_stdout:
        with monkeypatch.context() as mp:
            mp.setattr(sys, "stdout", broken_stdout)
            exit_code = main(
                ["scan", "きる 食べた", "-v", "--dict", str(sample_xml_path)]
            )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.err == ""
