from pathlib import Path

import pytest

from genkei.cli import main

SAMPLE_XML = Path(__file__).parent / "fixtures" / "jmdict_sample.xml"


def test_cli_lookup_prints_matching_entry(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["lookup", "食べる", "--dict", str(SAMPLE_XML)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "食べる [たべる]" in captured.out
    assert "v1" in captured.out
    assert "to eat" in captured.out
    assert captured.err == ""


def test_cli_lookup_kana_only_entry(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["lookup", "する", "--dict", str(SAMPLE_XML)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.out.startswith("する\n")


def test_cli_lookup_missing_term_returns_1(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["lookup", "存在しない", "--dict", str(SAMPLE_XML)])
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
