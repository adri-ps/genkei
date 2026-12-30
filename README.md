# genkei (原形)

A rule-based Japanese deinflector and lexical scanner in pure Python, backed by JMdict.

Given an inflected Japanese word or an unsegmented sentence, `genkei` reverses chained conjugation rules via breadth-first search (BFS) with bitmask part-of-speech constraints to recover dictionary forms (*genkei*), and segments continuous text into candidate dictionary matches.

## Highlights

- **Deinflection with POS validation:** Reverses chained Japanese verb and adjective conjugations across 248 declarative rules, validates candidates against JMdict part-of-speech tags, and returns deduplicated entries in deterministic BFS order.
- **Unweighted greedy scanner (`v0.1.0` baseline):** Segments unsegmented Japanese text into dictionary-backed tokens with compact and `-v`/`--verbose` CLI output, Unicode visual-width alignment, and explicit `[punct]`/`[symbol]`/`[control]`/`[unknown]` labels.
- **Streaming JMdict XML parser:** Parses raw `JMdict_e` XML incrementally with `xml.etree.ElementTree.iterparse` (releasing each `<entry>` after extraction) and resolves DTD entities via Expat so entries retain canonical short POS codes (`v1`, `v5r`, `adj-i`).
- **Shared Unicode NFKC normalization:** Applies one normalization policy across indexing, deinflection, and scanning (unifying NFD dakuten, half-width katakana, and full-width ASCII).
- **Zero runtime dependencies:** Pure Python 3.13 standard library, packaged with PEP 561 `py.typed`, checked with `mypy --strict` and `ruff`, and verified by 903 passing tests (plus 6 tracked `xfail` cases) across unit, fixture, and `JMdict_e` integration suites.

## What This Is Not

- **Not a statistical morphological analyzer** like [MeCab](https://taku910.github.io/mecab/) or [Sudachi](https://github.com/WorksApplications/Sudachi): `genkei` uses no trained corpus model, CRF transition costs, or double-array trie.
- **Not a full-featured browser reader** like [Yomitan](https://github.com/yomidevs/yomitan): `genkei` is an independent, minimal library and CLI inspired by Yomitan's prefix-and-deinflect design, without IndexedDB storage, pitch accent, or frequency dictionaries.
- **Not a production segmenter for kana-heavy prose** like [ichiran](https://github.com/tshatrov/ichiran): in `v0.1.0`, `genkei lookup` is the core feature, while `genkei scan` is an unweighted longest-match baseline to beat with weighted DAG/DP segmentation and priority ranking in `v0.2`.

## Setup & Dictionary Data

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

JMdict is not bundled in this repository. Download the English-only edition (`JMdict_e.gz`) from [EDRDG](https://www.edrdg.org/jmdict/j_jmdict.html) and decompress it to `data/JMdict_e`:

```bash
uv sync
mkdir -p data && curl -fL http://ftp.edrdg.org/pub/Nihongo/JMdict_e.gz -o data/JMdict_e.gz && gunzip data/JMdict_e.gz
uv run genkei lookup 食べさせられなかった
```

`data/JMdict_e` is the default path used by the CLI and real-file integration tests (and is gitignored).

## Usage

### CLI (exact & inflected lookup)

Look up an exact or inflected Japanese term (kanji or kana) in JMdict:

```bash
uv run genkei lookup 食べる
```

```text
食べる, 喰べる [たべる]
  pos: v1; vt
  gloss: to eat; to live on (e.g. a salary); to live off; to subsist on
```

Inflected forms display the conjugation chain from dictionary form to surface form:

```bash
uv run genkei lookup 食べさせられなかった
```

```text
食べる, 喰べる [たべる]
  pos: v1; vt
  gloss: to eat; to live on (e.g. a salary); to live off; to subsist on
  inflection: causative -> passive/potential -> negative -> past
```

To point to a dictionary in a different location, pass `-d` / `--dict`:

```bash
uv run genkei lookup たべる --dict /path/to/JMdict_e
```

### CLI (scanning unsegmented text)

Scan an unsegmented Japanese sentence into dictionary-backed tokens:

```bash
uv run genkei scan 日本に住んでいる
```

```text
日本        -> 日本 [にほん, にっぽん] (n): Japan
に          -> 荷 [に] (n): load; baggage ... (+7 more)
住んでいる  -> 住む [すむ] (v5m; vi) [te-form -> continuous]: to live (of humans); to reside ...
```

By default, `scan` shows one compact line per token (top candidate, truncated glosses, and `(+N more)` for additional matches), omits whitespace-only gaps, and classifies unmatched tokens as `[punct]`, `[symbol]`, `[control]` (escaped), or `[unknown]`. Pass `-v` / `--verbose` to expand all candidate matches and full glosses, and `-d` / `--dict` to specify a custom dictionary path:

```bash
uv run genkei scan "日本に住んでいる。" -v
```

### Exit codes

- **`genkei lookup`:** `0` when at least one entry matches; `1` when no entries are found (or if stdout is closed by a downstream pipe); `2` on dictionary load or CLI usage errors.
- **`genkei scan`:** `0` for any valid scan — including empty, whitespace-only, or all-unknown input — since `scan` acts as a tokenizer/filter; `1` if stdout is closed by a downstream pipe; `2` on dictionary load or CLI usage errors.

### Python API

Resolve an inflected term against JMdict, inspect raw deinflection candidates, or scan continuous text directly:

```python
from pathlib import Path

from genkei.dictionary import Dictionary
from genkei.resolver import resolve
from genkei.scanner import scan

dictionary = Dictionary.from_jmdict(Path("data/JMdict_e"))

for match in resolve("食べさせられなかった", dictionary):
    print(match.entry.kanji, match.applied_rules)

for token in scan("日本に住んでいる", dictionary):
    print(token.surface, len(token.matches))
```

```python
from genkei.deinflector import deinflect

for candidate in deinflect("飲まされなかったら"):
    print(candidate.text, candidate.conditions)
```

## Architecture

```mermaid
flowchart LR
    XML["JMdict_e XML"] --> DICT["dictionary.py<br/>Streaming parser + NFKC dict"]
    RULES["rules.py<br/>248 rules + Condition Flag"] --> DEINF["deinflector.py<br/>Last-char indexed BFS"]
    POS["pos.py<br/>JMdict POS -> Condition map"] --> RES
    DICT --> RES["resolver.py<br/>POS filter + BFS order + dedup"]
    DEINF --> RES
    RES --> SCAN["scanner.py<br/>Greedy longest-match (W=20)"]
    RES --> CLI["cli.py<br/>lookup & scan"]
    SCAN --> CLI
```

```text
src/genkei/
├── _normalize.py   # Shared Unicode NFKC normalization policy
├── dictionary.py   # Streaming JMdict XML parser, DTD code map, and NFKC index
├── rules.py        # 248 declarative deinflection rules, godan table generator, and POS bitmasks
├── pos.py          # JMdict POS-to-Condition mapping and three-bucket tag taxonomy
├── deinflector.py  # Rule-driven BFS deinflection engine over (text, Condition) states
├── resolver.py     # Dictionary-validated candidate resolution, BFS ordering, and deduplication
├── scanner.py      # Unweighted longest-match greedy scanner (weighted DAG/DP in v0.2)
├── cli.py          # Command-line interface (lookup and scan subcommands)
└── py.typed        # PEP 561 typed package marker
```

## Design Decisions & Trade-offs

| Decision | Alternative Not Taken | Rationale & Trade-off |
| --- | --- | --- |
| **Raw `JMdict_e` XML (`iterparse` + Expat DTD map)** | `jmdict-simplified` JSON | Zero external dependencies and keeps `<ke_pri>`/`<re_pri>` priority tags available in the source file for `v0.2` ranking and DAG weights (currently dropped at parse time). Trade-off: ~3.9 s cold parse per CLI run until SQLite persistence lands in `v0.2`. |
| **Flat `Entry` dataclass (`slots=True`)** | Per-`<sense>` nested objects | Only 5 of 219,537 `JMdict_e` entries map to more than one inflecting `Condition` bit under `pos.py`, so entry-level POS union keeps resolution simple and memory compact at the cost of flattened CLI glosses. |
| **Native `dict` index (`v0.1.0`)** | Pure-Python trie *(deferred, not built or benchmarked)* | Cut from `v0.1.0` scope to keep the first release focused: deinflection probes exact candidate keys, which fit CPython's `dict` directly. Prefix indexing remains open for `v0.2` alongside weighted DAG/DP segmentation. |
| **Last-character rule index + `str.endswith()` first** | Compiled `NamedTuple` + raw `int` masks | ~10 lines of strictly typed code delivered ~24–49× speedups. A `NamedTuple`+`int` prototype looked slightly faster under `cProfile` instrumentation but ran ~29–55% slower in real wall-clock time due to per-rule tuple unpacking. |
| **Entry-only expansion invariant** | Arbitrary BFS depth or length caps | Restricting length-expanding rules (`くれ` → `くれる`) to `conditions_in == Condition.NONE` (which no rule re-emits) bounds candidate length to `len(input) + max_delta`, while the BFS `visited` set prevents revisiting states, guaranteeing finite termination. |
| **Greedy longest-match (`DEFAULT_MAX_WINDOW = 20`)** | Jumping straight to weighted DAG/DP | Empirically, `W = 20` covers 99.92% of `JMdict_e` keys (`p99.9 = 20`) and leaves margin for deep verb chains (`p99.9 = 15` on inflecting keys). Shipping an unweighted baseline plus a pinned golden suite lets `v0.2` measure real segmentation gains. |

## Scope & Known Limitations

### Dictionary & Index

- **Compact entry model:** Glosses and POS codes are flattened to the entry level, `re_restr`/`re_nokanji` reading restrictions are dropped, and `sK` search-only kanji are indexed alongside regular spellings without visual markers.
- **No priority ranking yet:** `ke_pri`/`re_pri` tags are dropped during parsing, so homophones return in dictionary order (deferred to `v0.2`).
- **NFKC-only lookup:** Indexed keys and queries undergo Unicode NFKC normalization only — no kana folding, Latin case folding, or whitespace trimming.
- **Cold-start latency:** `Dictionary.from_jmdict` reparses the ~60 MiB XML on every CLI run (~3.9–4.1 s; ~272 MiB peak process RSS during load). Warm in-process lookups are sub-millisecond; SQLite persistence is planned for `v0.2`.

### Deinflection & Resolution

Covers modern standard conjugations across 248 rules: ichidan (`v1`, `v1-s`), godan (`v5*`, including `v5k-s`, `v5aru`, and regular forms of `v5r-i`/`v5u-s`), *i*-adjectives (`adj-i`, `adj-ix`), core irregulars (`する`, `来る`/`くる`, regular forms of `vs-s`), `vs` noun compounds (`勉強した` → `勉強`), copula (`だ`/`です`), voice/potential (including short causative-passive), volitional, imperative, conditionals (`-ば`, `-たら`), and fused *te*-form auxiliaries (`-ている`/`-てる`, `-てしまう`/`-ちゃう`, `-ておく`/`-とく`).

- **POS audit (`pos.py`):** All 83 `JMdict_e` (`2026-12-20`) POS tags are partitioned into 22 mapped, 38 unmodeled inflecting, and 23 non-inflecting tags. Unknown tags resolve to `Condition.NONE` at runtime (strictly flagged by the `@pytest.mark.slow` audit). Against `JMdict_e` (`2026-12-20`), **388** entries carry an unmodeled inflecting tag with an empty mask (chiefly `vz`: 92, `aux-v`: 50, `vs-c`: 36, `v4r`: 29, `adj-nari`: 26, `adj-ku`: 21).
- **Ordering & deduplication (`resolver.py`):** Exact surface matches bypass POS filtering; deinflected candidates are filtered by `pos_to_condition(entry.pos) & lexical_conditions` (skipping internal `TE_FORM`/`PAST` states before lookup). Results keep BFS order and collapse duplicate `entry.id` matches to the shortest derivation.
- **Unconstrained `V1` stacking:** Voice and auxiliary rules that both require and emit `V1` are not stratified, so ungrammatical chains (`食べられられる`) and secondary false analyses (`売れさせる` → `売る`) are accepted in `v0.1.0`.
- **Aliased irregulars & unmodeled forms:** Aliasing `v5r-i`, `v5u-s`, and `vs-s` to regular classes handles their regular inflections but omits class-specific irregulars (`ある` negative `ない`, `問うた`, `愛さない`) and accepts regularized forms (`あらない`). Standalone *masu*-stem (`連用形`), colloquial contractions (`-なきゃ`, `-りゃ`, `-ん`, `-ちまう`), `-ずる` (`vz`), `vs-c`, archaic classes (`v2*`, `v4*`, `adj-ku`/`adj-shiku`/`adj-nari`), `-たり`, adverbial `-く`, `-ず`, and *masu*-stem compounds (`-なさい`, `-すぎる`, `-そう`, `-ながら`) are out of scope; unfused multi-word constructions (`食べてみる`, `高いです`) are left to the scanner.

### Scanner

`genkei scan` is an **unweighted greedy longest-match baseline** on top of `resolve()`, without priority ranking or weighted DAG/DP scoring:

- **Golden regression suite (`tests/test_scanner_golden.py`):** Against `data/JMdict_e` (`2026-12-20`), **15 of 20** hand-written sentences pass and **5 are tracked as `xfail(strict=True)`**. This is a targeted regression suite — not a general accuracy benchmark — and under-represents kana-heavy `particle + kana` prose. The 5 tracked failures pin concrete greedy failure modes:
  - **Particle + kana absorption:** `本があったので` → `本 | があ | っ | たの | で`
  - **Kanji compound ambiguity:** `今日本に住んでいます` → `今日 | 本に | 住んでいます`
  - **Unmodeled bare *masu*-stem:** `寿司を食べに行く` → `寿司 | を | 食 | べに | 行く`
  - **Number + counter split:** `会議は3時間続いた` → `会議 | は | 3時 | 間 | 続いた`
  - **Out-of-vocabulary katakana names:** `アドリアン` → `アド | リア | ン`
- **NFKC offsets & display policy:** `Token.start`, `Token.end`, and `Token.surface` index into `normalize(text)` (not raw unnormalized text when NFKC changes length). Compact mode shows the first entry in dictionary order (e.g., `荷` before `に`) and caps column alignment at visual width `20` (`MAX_ALIGN_WIDTH`).

## Benchmarks

Measured locally with `uv run python benchmarks/bench.py` on Python 3.13.2 (CPython, Linux `x86_64`) against `data/JMdict_e` (219,537 entries, 60.5 MiB, created `2026-12-20`, `sha256: 273edc271b0d`). Warm numbers are medians of round means across 7 rounds (~1–2% run-to-run variation) **on the harness's 20-query mix and 12-sentence corpus**.

| Workload | Baseline (`227780d`) | Optimized (`v0.1.0`) | Speedup (on this mix) |
| --- | ---: | ---: | ---: |
| **Cold load (`Dictionary.from_jmdict`)** | 3.9 s · 273 MiB RSS | 3.9 s · 272 MiB RSS | — (XML-bound) |
| **Warm `deinflect()` (round mean)** | 314 µs/call (3,180/s) | **6.5 µs/call (154,600/s)** | **~49×** |
| **Warm `resolve()` (round mean)** | 321 µs/lookup (3,110/s) | **10.6 µs/lookup (94,200/s)** | **~30×** |
| **Warm `scan()` (round mean)** | 3.28 ms/sentence (4,450 chars/s) | **0.14 ms/sentence (105,100 chars/s)** | **~24×** |

Profiling with `cProfile` showed that `deinflect()` accounted for ~98% of warm `resolve()` and `scan()` time due to evaluating `enum.Flag` bitmasks before suffix matching across a linear scan of `RULES`. Grouping `RULES` by `match_suffix[-1]` and short-circuiting with `str.endswith()` first cut `scan()` function calls by 96.5% (36.45M → 1.27M). Output and BFS ordering remain identical on `RULES` and all valid custom tables (verified via differential testing against a linear reference oracle), with one stricter validation rule: custom tables containing an empty `match_suffix` now raise `ValueError`.

Cold load remains ~3.9–4.1 s per CLI invocation because `JMdict_e` XML is parsed on startup (SQLite persistence is planned for `v0.2`). See [`benchmarks/README.md`](benchmarks/README.md) for pre-measurement hypotheses, full `cProfile` findings, and the ablation study across all four tested variants.

## Development

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests benchmarks
```

Run the test suite (this is what runs in CI — slow `JMdict_e` integration tests skip automatically when `data/JMdict_e` is absent, running the **844** fast unit and fixture tests; with `data/JMdict_e` `2026-12-20` present, the full suite reports **903 passed, 6 tracked `xfail`**):

```bash
uv run pytest
```

To run only the fast suite locally when `data/JMdict_e` is present:

```bash
uv run pytest -m "not slow"
```

## Acknowledgements

- Architecture inspired by [Yomitan](https://github.com/yomidevs/yomitan) (independent Python implementation).
- Dictionary data sourced from [JMdict](https://www.edrdg.org/jmdict/j_jmdict.html) by the Electronic Dictionary Research and Development Group (EDRDG), used under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

## License

- **Code** (`src/`, `benchmarks/`, and test code): [MIT License](LICENSE).
- **Test fixture data** (`tests/fixtures/jmdict_sample.xml`, along with JMdict entry IDs and glosses referenced in fixture-based tests): adapted excerpt of [JMdict](https://www.edrdg.org/jmdict/j_jmdict.html) by EDRDG, licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
