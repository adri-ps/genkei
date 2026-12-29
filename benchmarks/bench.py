"""Reproducible benchmarks and cProfile runner for genkei."""

from __future__ import annotations

import argparse
import cProfile
import gc
import hashlib
import io
import os
import platform
import pstats
import re
import resource
import statistics
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from genkei.deinflector import deinflect
from genkei.dictionary import Dictionary
from genkei.resolver import resolve
from genkei.scanner import scan

DEFAULT_DICT_PATH = Path("data/JMdict_e")

# Balanced mix: exact kanji/kana, inflected forms across classes/depths, and misses.
LOOKUP_QUERIES: tuple[str, ...] = (
    "食べる",
    "日本",
    "に",
    "する",
    "大きい",
    "食べた",
    "食べなかった",
    "食べさせられなかった",
    "飲まされなかったら",
    "住んでいる",
    "勉強しています",
    "書かされた",
    "大きくなかった",
    "静かだった",
    "行っちゃう",
    "来ていた",
    "愛している",
    "アドリアン",
    "存在しない言葉",
    "hello",
)

# Self-contained Japanese corpus mixing kanji-anchored, particle+kana, and OOV text.
SCAN_CORPUS: tuple[str, ...] = (
    "日本に住んでいる。",
    "昨日、友達と美味しいラーメンを食べました。",
    "毎日日本語を勉強しています。",
    "食べさせられなかった理由を説明した。",
    "彼女は静かに本を読んでいた。",
    "明日は雨が降るかもしれません。",
    "この映画は思ったより面白くなかった。",
    "会議は3時間続いた。",
    "今日本に住んでいます。",
    "そこに古い本があったので、読んでみた。",
    "猫はとても可愛かった。",
    "アドリアンは東京へ行きました。",
)

_CREATED_RE = re.compile(rb"JMdict created:\s*(\d{4}-\d{2}-\d{2})")


@dataclass(frozen=True, slots=True)
class BenchConfig:
    dict_path: Path
    rounds: int
    profile_target: str | None
    top: int


@dataclass(frozen=True, slots=True)
class DictMetadata:
    path: Path
    size_bytes: int
    sha256_prefix: str
    created_date: str
    entry_count: int


def _peak_rss_mib() -> float:
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        return rss / (1024.0 * 1024.0)
    return rss / 1024.0


def _read_dict_metadata(path: Path) -> DictMetadata:
    hasher = hashlib.sha256()
    created_date = "unknown"
    entry_count = 0
    header_checked = False
    tail = b""

    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            hasher.update(chunk)
            if not header_checked:
                match = _CREATED_RE.search(chunk)
                if match is not None:
                    created_date = match.group(1).decode("ascii")
                header_checked = True
            window = tail + chunk
            entry_count += window.count(b"<entry>")
            tail = window[-6:]

    return DictMetadata(
        path=path,
        size_bytes=path.stat().st_size,
        sha256_prefix=hasher.hexdigest()[:12],
        created_date=created_date,
        entry_count=entry_count,
    )


def _percentile(values: Sequence[float], fraction: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    idx = round((len(ordered) - 1) * fraction)
    idx = max(0, min(len(ordered) - 1, idx))
    return ordered[idx]


def _time_rounds(
    fn: Callable[[], None],
    *,
    rounds: int,
    warmup: int = 1,
) -> list[float]:
    for _ in range(warmup):
        fn()
    gc.collect()

    samples: list[float] = []
    for _ in range(rounds):
        start = time.perf_counter()
        fn()
        samples.append(time.perf_counter() - start)
    return samples


def _print_environment(meta: DictMetadata) -> None:
    print("=== Environment & Dictionary ===")
    print(
        f"Python:      {platform.python_version()} ({platform.python_implementation()})"
    )
    print(f"Platform:    {platform.platform()}")
    print(f"CPU count:   {os.cpu_count() or 'unknown'}")
    print(f"Dictionary:  {meta.path}")
    print(
        f"JMdict data: {meta.entry_count:,} entries, "
        f"{meta.size_bytes / (1024 * 1024):.1f} MiB, "
        f"created {meta.created_date}, sha256 {meta.sha256_prefix}"
    )


def _print_profile(label: str, fn: Callable[[], None], top: int) -> None:
    profiler = cProfile.Profile()
    profiler.enable()
    fn()
    profiler.disable()

    for heading, key in (
        ("tottime", pstats.SortKey.TIME),
        ("cumtime", pstats.SortKey.CUMULATIVE),
    ):
        print(f"\n=== cProfile: {label} (top {top} by {heading}) ===")
        buf = io.StringIO()
        pstats.Stats(profiler, stream=buf).sort_stats(key).print_stats(top)
        print(buf.getvalue().rstrip())


def _run_benchmarks(config: BenchConfig) -> None:
    # Measure cold load first so RSS and OS page-cache effects stay clean.
    t0 = time.perf_counter()
    dictionary = Dictionary.from_jmdict(config.dict_path)
    load_seconds = time.perf_counter() - t0
    load_rss_mib = _peak_rss_mib()

    meta = _read_dict_metadata(config.dict_path)
    _print_environment(meta)

    print("\n=== Cold Load (Dictionary.from_jmdict) ===")
    print(f"Elapsed:     {load_seconds:.3f} s")
    print(f"Peak RSS:    {load_rss_mib:.1f} MiB")

    deinflect_reps = 200
    deinflect_calls_per_round = len(LOOKUP_QUERIES) * deinflect_reps

    def _deinflect_round() -> None:
        for _ in range(deinflect_reps):
            for query in LOOKUP_QUERIES:
                deinflect(query)

    deinflect_samples = _time_rounds(_deinflect_round, rounds=config.rounds)
    deinflect_med = statistics.median(deinflect_samples)
    deinflect_p95 = _percentile(deinflect_samples, 0.95)
    deinflect_us = (deinflect_med / deinflect_calls_per_round) * 1_000_000
    deinflect_p95_us = (deinflect_p95 / deinflect_calls_per_round) * 1_000_000
    deinflect_rate = deinflect_calls_per_round / deinflect_med

    print(
        f"\n=== Warm deinflect() "
        f"({len(LOOKUP_QUERIES)} queries x {deinflect_reps} reps, "
        f"{config.rounds} rounds) ==="
    )
    print(
        f"Median:      {deinflect_us:.2f} us/call (p95: {deinflect_p95_us:.2f} us/call)"
    )
    print(f"Throughput:  {deinflect_rate:,.0f} calls/s")

    resolve_reps = 100
    resolve_calls_per_round = len(LOOKUP_QUERIES) * resolve_reps

    def _resolve_round() -> None:
        for _ in range(resolve_reps):
            for query in LOOKUP_QUERIES:
                resolve(query, dictionary)

    resolve_samples = _time_rounds(_resolve_round, rounds=config.rounds)
    resolve_med = statistics.median(resolve_samples)
    resolve_p95 = _percentile(resolve_samples, 0.95)
    resolve_us = (resolve_med / resolve_calls_per_round) * 1_000_000
    resolve_p95_us = (resolve_p95 / resolve_calls_per_round) * 1_000_000
    resolve_rate = resolve_calls_per_round / resolve_med

    print(
        f"\n=== Warm resolve() "
        f"({len(LOOKUP_QUERIES)} queries x {resolve_reps} reps, "
        f"{config.rounds} rounds) ==="
    )
    print(
        f"Median:      {resolve_us:.2f} us/lookup (p95: {resolve_p95_us:.2f} us/lookup)"
    )
    print(f"Throughput:  {resolve_rate:,.0f} lookups/s")

    scan_reps = 5
    corpus_chars = sum(len(sentence) for sentence in SCAN_CORPUS)
    sentences_per_round = len(SCAN_CORPUS) * scan_reps
    chars_per_round = corpus_chars * scan_reps

    def _scan_round() -> None:
        for _ in range(scan_reps):
            for sentence in SCAN_CORPUS:
                scan(sentence, dictionary)

    scan_samples = _time_rounds(_scan_round, rounds=config.rounds)
    scan_med = statistics.median(scan_samples)
    scan_p95 = _percentile(scan_samples, 0.95)
    scan_ms_sentence = (scan_med / sentences_per_round) * 1_000
    scan_p95_ms_sentence = (scan_p95 / sentences_per_round) * 1_000
    scan_chars_per_s = chars_per_round / scan_med

    print(
        f"\n=== Warm scan() "
        f"({len(SCAN_CORPUS)} sentences / {corpus_chars} chars x {scan_reps} reps, "
        f"{config.rounds} rounds) ==="
    )
    print(
        f"Median:      {scan_ms_sentence:.2f} ms/sentence "
        f"(p95: {scan_p95_ms_sentence:.2f} ms/sentence)"
    )
    print(f"Throughput:  {scan_chars_per_s:,.0f} chars/s")
    print(f"Final RSS:   {_peak_rss_mib():.1f} MiB")


def _run_profiles(config: BenchConfig) -> None:
    target = config.profile_target
    meta = _read_dict_metadata(config.dict_path)
    _print_environment(meta)
    print("\nNote: timings below include cProfile instrumentation overhead.")

    dictionary: Dictionary | None = None

    if target in {"all", "load"}:

        def _load_job() -> None:
            nonlocal dictionary
            dictionary = Dictionary.from_jmdict(config.dict_path)

        _print_profile("Dictionary.from_jmdict", _load_job, config.top)

    if target in {"all", "deinflect"}:
        deinflect_passes = 500
        total_calls = len(LOOKUP_QUERIES) * deinflect_passes

        def _deinflect_job() -> None:
            for _ in range(deinflect_passes):
                for query in LOOKUP_QUERIES:
                    deinflect(query)

        _print_profile(f"deinflect ({total_calls:,} calls)", _deinflect_job, config.top)

    if target in {"all", "resolve", "scan"} and dictionary is None:
        dictionary = Dictionary.from_jmdict(config.dict_path)

    if target in {"all", "resolve"} and dictionary is not None:
        loaded_dict = dictionary
        resolve_passes = 250
        total_calls = len(LOOKUP_QUERIES) * resolve_passes

        def _resolve_job() -> None:
            for _ in range(resolve_passes):
                for query in LOOKUP_QUERIES:
                    resolve(query, loaded_dict)

        _print_profile(f"resolve ({total_calls:,} calls)", _resolve_job, config.top)

    if target in {"all", "scan"} and dictionary is not None:
        loaded_dict = dictionary
        scan_passes = 25
        total_chars = sum(len(s) for s in SCAN_CORPUS) * scan_passes

        def _scan_job() -> None:
            for _ in range(scan_passes):
                for sentence in SCAN_CORPUS:
                    scan(sentence, loaded_dict)

        _print_profile(
            f"scan ({scan_passes} passes, {total_chars:,} chars)",
            _scan_job,
            config.top,
        )


def _parse_args(argv: Sequence[str] | None = None) -> BenchConfig:
    parser = argparse.ArgumentParser(
        description="Run reproducible genkei benchmarks or cProfile analyses."
    )
    parser.add_argument(
        "-d",
        "--dict",
        type=Path,
        default=DEFAULT_DICT_PATH,
        help=f"Path to decompressed JMdict XML (default: {DEFAULT_DICT_PATH}).",
    )
    parser.add_argument(
        "-r",
        "--rounds",
        type=int,
        default=7,
        help="Number of timed rounds per warm benchmark (default: 7).",
    )
    parser.add_argument(
        "--profile",
        nargs="?",
        const="all",
        choices=("all", "load", "deinflect", "resolve", "scan"),
        default=None,
        help="Run cProfile on the selected workload instead of timed benchmarks.",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=20,
        help="Number of rows to print per cProfile table (default: 20).",
    )
    ns = parser.parse_args(argv)
    if ns.rounds < 1:
        parser.error("--rounds must be >= 1")
    if ns.top < 1:
        parser.error("--top must be >= 1")
    return BenchConfig(
        dict_path=Path(ns.dict),
        rounds=int(ns.rounds),
        profile_target=str(ns.profile) if ns.profile is not None else None,
        top=int(ns.top),
    )


def main(argv: Sequence[str] | None = None) -> int:
    config = _parse_args(argv)
    if not config.dict_path.is_file():
        print(
            f"error: dictionary file not found: {config.dict_path}",
            file=sys.stderr,
        )
        return 2

    if config.profile_target is not None:
        _run_profiles(config)
    else:
        _run_benchmarks(config)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
