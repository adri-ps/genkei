import subprocess
import sys
from pathlib import Path

BENCH_SCRIPT = Path(__file__).resolve().parent.parent / "benchmarks" / "bench.py"


def _run_bench(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(BENCH_SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_bench_timed_smoke(sample_xml_path: Path) -> None:
    result = _run_bench("-d", str(sample_xml_path), "-r", "1")
    assert result.returncode == 0, result.stderr
    assert "=== Cold Load (Dictionary.from_jmdict) ===" in result.stdout
    assert "=== Warm deinflect()" in result.stdout
    assert "=== Warm resolve()" in result.stdout
    assert "=== Warm scan()" in result.stdout
    assert "(min-max:" in result.stdout
    assert "p95" not in result.stdout


def test_bench_profile_smoke(sample_xml_path: Path) -> None:
    result = _run_bench("-d", str(sample_xml_path), "--profile", "load", "--top", "5")
    assert result.returncode == 0, result.stderr
    assert (
        "=== cProfile: Dictionary.from_jmdict (top 5 by tottime) ===" in result.stdout
    )
    assert (
        "=== cProfile: Dictionary.from_jmdict (top 5 by cumtime) ===" in result.stdout
    )


def test_bench_missing_dict_returns_exit_code_2(tmp_path: Path) -> None:
    missing = tmp_path / "missing_JMdict_e"
    result = _run_bench("-d", str(missing))
    assert result.returncode == 2
    assert "dictionary file not found" in result.stderr
