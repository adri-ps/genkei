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

Recorded before running `benchmarks/bench.py` or `cProfile`:

1. **Cold load (`Dictionary.from_jmdict`):** Dominated by reading and parsing the full `JMdict_e` XML stream (`iterparse` + constructing ~220k `Entry` objects and index dicts), rather than any single Python helper.
   - *To check in `cProfile`:* Share of `cumtime` in XML parsing/iteration vs. `unicodedata.normalize` and index insertion.
2. **Deinflection (`deinflect`):** Dominated by evaluating `Condition` (`enum.Flag`) bitmask checks inside the BFS rule-matching loop.
   - *To check in `cProfile`:* `tottime` and call counts of `Flag` bitwise operations (`__and__`, `__bool__`) vs. suffix matching (`str.endswith`) and string slicing/concatenation.
3. **Scanning (`scan`):** Dominated by the fan-out of `resolve()` calls across the greedy longest-match window (up to `MAX_WORD_LEN = 20` probes per offset), multiplying calls to `deinflect()` and `pos_to_condition()` even on unmatched substrings.
   - *To check in `cProfile`:* Fraction of `scan()`'s `cumtime` spent in `deinflect()` vs. `dictionary.lookup()` and `pos_to_condition()`, plus total `resolve()` calls per scanned character.
