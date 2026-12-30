# Benchmarks & Profiling

Reproducible benchmark harness and `cProfile` runner for `genkei` against a local `data/JMdict_e` file.

## Usage

```bash
# Run timed benchmarks (cold load, deinflect, resolve, scan)
uv run python benchmarks/bench.py

# Run cProfile on all workloads (or: load, deinflect, resolve, scan)
uv run python benchmarks/bench.py --profile
uv run python benchmarks/bench.py --profile scan --top 25
```

## Pre-Measurement Hypotheses (M4)

Written prior to running `benchmarks/bench.py` (committed alongside the initial harness):

1. **Cold load (`Dictionary.from_jmdict`):** Dominated by reading and parsing the full `JMdict_e` XML stream (`iterparse` + constructing ~220k `Entry` objects and index dicts), rather than any single Python helper.
   - *To check in `cProfile`:* Share of `cumtime` in XML parsing/iteration vs. `unicodedata.normalize` and index insertion.
2. **Deinflection (`deinflect`):** Informed by an earlier M2 review profile showing `Flag.__and__` at ~79%, expected to remain dominated by evaluating `Condition` (`enum.Flag`) bitmask checks inside the BFS rule-matching loop.
   - *To check in `cProfile`:* `tottime` and call counts of `Flag` bitwise operations (`__and__`, `__bool__`) vs. suffix matching (`str.endswith`) and string slicing/concatenation.
3. **Scanning (`scan`):** Dominated by the fan-out of `resolve()` calls across the greedy longest-match window (up to `DEFAULT_MAX_WINDOW = 20` probes per offset), multiplying calls to `deinflect()` and `pos_to_condition()` even on unmatched substrings.
   - *To check in `cProfile`:* Fraction of `scan()`'s `cumtime` spent in `deinflect()` vs. `dictionary.lookup()` and `pos_to_condition()`, plus total `resolve()` calls per scanned character.

## Measurements & Profiling Findings (M4)

### Test Environment

- **Runtime:** Python 3.13.2 (CPython), Linux (`x86_64`, 24 CPUs)
- **Dataset:** `data/JMdict_e` — 219,537 entries, 60.5 MiB, created `2026-12-20`, `sha256: 273edc271b0d`
- **Variance note:** Warm latencies report the median of round means (and `min–max` across 7 rounds) rather than per-call tail latency; repeated runs vary by ~1–2%.

### Hypothesis Evaluation (`cProfile`)

1. **Cold load (`Dictionary.from_jmdict`) — Confirmed.**
   - Wall clock: **3.9 s**, Peak RSS: **~272–273 MiB**.
   - Under `cProfile` (9.21 s instrumented), time is spread across XML streaming (`ElementTree.iterator` 4.20 s, `XMLParser.feed` 1.23 s) and `_parse_jmdict_entry` (3.03 s, including `Element.findall` / `ElementPath` at 1.59 s). No single Python helper dominates. Cold-start latency per CLI invocation remains a known `v0.1.0` limitation; SQLite persistence is deferred to `v0.2`.
2. **Deinflection (`deinflect`) — Confirmed (more extreme than expected).**
   - 10,000 calls triggered **119.1M function calls** (16.77 s instrumented).
   - **82.8%** (13.89 s) went strictly to `enum.Flag.__and__` (11.53M calls, cascading into 34.6M `_get_value` and 34.6M `isinstance` calls) and `enum.Flag.__bool__` (11.53M calls), compared to **1.2%** (0.20 s) in `str.endswith` (3.12M calls). Two issues compounded: `Condition` bitwise checks ran *before* `str.endswith()`, and every BFS state scanned the entire `RULES` table linearly.
3. **Scanning (`scan`) — Partially confirmed, partially refuted.**
   - *Confirmed:* `resolve()` fan-out is real (14,650 calls across 4,375 chars, ~3.35 calls/char) and accounts for **99.7%** of `scan()`'s `cumtime`.
   - *Refuted:* `pos_to_condition()` (0.25% of `resolve()`) and `dictionary.lookup()` (0.34% of `scan()`) are not bottlenecks. **98.0%** of `scan()` and **98.6%** of `resolve()` were spent inside `deinflect()`.

### Optimization & Ablation (`src/genkei/deinflector.py`)

Because `deinflect()` accounted for virtually all hot-path runtime, we evaluated three targeted variants in `src/genkei/deinflector.py`. The shipped optimization preserves exact output and BFS ordering on `RULES` and all valid custom tables (verified via differential tests against a linear reference oracle in `tests/test_deinflector.py`), with one stricter validation rule: custom tables containing an empty `match_suffix` now raise `ValueError` instead of being accepted.

**Reproducibility:** The **Shipped** row is reproducible directly with `uv run python benchmarks/bench.py` on `HEAD`. The **Baseline (M3)** row is reproducible by checking out commit `227780d` (the benchmark harness against the pre-optimization engine) and running the same command. The two middle rows were exploratory prototypes measured during M4 and are not committed to the repository.

Speedup factors below are averages **on this 20-query mix / 12-sentence corpus**; per-input gains vary substantially (smaller on uninflected words where few rules trigger, larger on multi-step conjugations).

| Variant | `deinflect()` round mean (20-query mix) | `resolve()` round mean (20-query mix) | `scan()` round mean (12-sentence corpus) | `cProfile scan` calls (`Flag.__and__` / `endswith`) |
|---|---:|---:|---:|---:|
| **Baseline (M3, `227780d`)** | 314 µs/call (3,180/s) | 321 µs/lookup (3,110/s) | 3.28 ms/sent (4,450 chars/s) | 36.45M (3.21M / 3.78M) |
| **Short-circuit `if` only** *(uncommitted prototype)* | 24.8 µs/call (~13×) | 28.8 µs/lookup (~11×) | 0.45 ms/sent (32,200 chars/s, ~7.2×) | 7.68M (33.8k / 6.82M) |
| **Compiled `NamedTuple` + `int` masks + last-char index** *(uncommitted prototype)* | 10.0 µs/call (~31×) | 14.4 µs/lookup (~22×) | 0.18 ms/sent (81,600 chars/s, ~18×) | 0.97M (28.0k / 0.23M) |
| **Shipped: last-char index + short-circuit `if`** | **6.5 µs/call (~49×)** *(min–max 6.4–6.6 µs; 154,600/s)* | **10.6 µs/lookup (~30×)** *(min–max 10.6–10.7 µs; 94,200/s)* | **0.14 ms/sent (~24×)** *(min–max 0.14–0.15 ms; 105,100 chars/s)* | **1.27M (33.8k / 0.39M)** |

*(Cold load remained unchanged across all variants at ~3.9–4.1 s and ~272–273 MiB peak RSS; exact latest run on `HEAD`: 3.92 s, 272.4 MiB.)*

#### Key Takeaways

- **Both changes multiply:** Reordering the `if` so `str.endswith()` short-circuits `Condition` checks delivered **~13×** on `deinflect()` (**~7.2×** on `scan()`), cutting `Flag.__and__` calls in `scan()` from 3.21M to 33.8k (of which 28.0k live in `resolver.py` and only 5,750 remain in `deinflect()`). Grouping `RULES` by `match_suffix[-1]` multiplied that by another **~3.8×** (`deinflect`) / **~3.3×** (`scan`) by cutting `str.endswith()` calls by **94.3%** (6.82M → 388k).
- **Simpler beat over-engineered:** The heavier `NamedTuple` + raw `int` bitmask variant looked slightly faster under `cProfile` (0.203 s vs. 0.231 s) purely due to per-call profiler overhead on extra `str.endswith()` calls, but was **~29–55% slower in real wall-clock time** because unpacking an 8-field tuple per rule added Python loop overhead even on rejected rules. The shipped version adds ~10 lines of indexing code, keeps full `Condition` typing, and clears **100k chars/s** in `scan()`.
- **Dropped experiments (`IntFlag` & pre-ablation speedup predictions):** We did not record per-variant speedup predictions before running the ablation, and we skipped a standalone `enum.IntFlag` benchmark because short-circuiting `str.endswith()` + last-character indexing already reduced `Flag.__and__` inside `deinflect()` to 5,750 calls and the raw-`int` mask prototype showed bitmask operations were no longer the bottleneck.
