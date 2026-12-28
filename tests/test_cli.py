from pathlib import Path

import pytest

from genkei.cli import format_entry, format_match, main
from genkei.dictionary import Entry
from genkei.resolver import ResolvedMatch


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

    assert format_entry(entry) == (
        "\n".join(
            [
                "する",
                "  pos: vs-i",
                "  gloss: to do",
            ]
        )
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
        pytest.param(["lookup", "食べる", "--unknown"], id="unknown-flag"),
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
