# genkei (原形)

A rule-based Japanese deinflector and lexical scanner in pure Python, backed by JMdict.

Given an inflected Japanese word or an unsegmented sentence, `genkei` reverses chained conjugation rules via breadth-first search (BFS) with bitmask part-of-speech constraints to recover dictionary forms (*genkei*), and segments continuous text into candidate dictionary matches.

> **Status:** Milestones 1–4 complete (streaming JMdict parser, NFKC-normalized lookup index, indexed BFS deinflection engine, audited JMdict POS-to-`Condition` map, dictionary-validated resolver, unweighted longest-match greedy scanner, `genkei lookup` / `genkei scan` CLI, and reproducible `cProfile`-driven benchmarks). Milestone 5 (release polish for `v0.1.0`) up next.

## Highlights

- **Streaming JMdict parser:** Constant-memory XML ingestion via `xml.etree.ElementTree.iterparse`, with DTD entity resolution via `xml.parsers.expat` so `Entry.pos` preserves canonical short JMdict codes (e.g. `v1`, `v5r`, `adj-i`).
- **NFKC-normalized index:** Native `dict`-backed lookup index normalizing Unicode forms (NFD dakuten, half-width katakana, full-width ASCII) at both index and query time.
- **Rule-driven BFS deinflection engine & dictionary-validated resolver:** Declarative breadth-first search over `(text, Condition)` states with `enum.Flag` POS bitmasks, internal chaining states (`TE_FORM`, `PAST`), table-generated godan rules, an entry-only expansion invariant guaranteeing finite termination, an audited three-bucket JMdict POS-to-`Condition` map, and a `resolve()` layer validating candidates against JMdict with deterministic BFS ordering and `entry.id` deduplication. Covers ichidan (`v1`, `v1-s`), godan (including `v5k-s`, `v5aru`, and regular forms of `v5r-i`/`v5u-s`), *i*-adjectives (`adj-i`, `adj-ix`), core irregulars (`する`, `来る`/`くる`, regular forms of `vs-s`), `vs` noun compounds (`勉強した` → `勉強`), copula (`だ`/`です`), voice/potential (including short causative-passive), volitional, imperative, conditionals (`-ば`, `-たら`), and continuous/completion/preparatory auxiliaries.
- **Longest-match greedy scanner (`v0.1.0` baseline):** Segments unsegmented Japanese text on top of `resolve()` with compact and `-v`/`--verbose` CLI output, Unicode visual-width column alignment, escaped control/format characters, and explicit `[punct]` / `[symbol]` / `[control]` / `[unknown]` token classification (weighted DAG/Viterbi segmentation and frequency ranking deferred to `v0.2`).
- **Zero runtime dependencies:** Pure Python 3.13 standard library, strictly typed (`mypy --strict`), linted with `ruff`, and verified with `pytest` in CI.

## Setup & Dictionary Data

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

JMdict is not bundled in this repository. Download the English-only edition (`JMdict_e.gz`) from [EDRDG](https://www.edrdg.org/jmdict/j_jmdict.html) and decompress it to `data/JMdict_e`:

```bash
uv sync
mkdir -p data
curl -fL http://ftp.edrdg.org/pub/Nihongo/JMdict_e.gz -o data/JMdict_e.gz
gunzip data/JMdict_e.gz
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

### Python API (resolver, deinflector & scanner)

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

```text
src/genkei/
├── _normalize.py   # Shared Unicode NFKC normalization policy
├── dictionary.py   # Streaming JMdict XML parser, DTD code map, and NFKC index
├── rules.py        # Declarative deinflection rules, godan table generator, and POS bitmasks
├── pos.py          # JMdict POS-to-Condition mapping and three-bucket tag taxonomy
├── deinflector.py  # Rule-driven BFS deinflection engine over (text, Condition) states
├── resolver.py     # Dictionary-validated candidate resolution, BFS ordering, and deduplication
├── scanner.py      # Unweighted longest-match greedy scanner (DAG segmenter in v0.2)
└── cli.py          # Command-line interface (lookup and scan subcommands)
```

## Scope & Known Limitations

### Dictionary & Index (M1)

`Entry` intentionally keeps only the JMdict fields needed for exact lookup and deinflection, favoring a compact, immutable model over full dictionary fidelity:

- **Flattened senses:** Glosses and POS codes are merged at the entry level rather than grouped per `<sense>`. Lookup and deinflection remain simple, at the cost of dense single-line `gloss:` output in the CLI for polysemous words (e.g., `掛ける`). Grouping per sense later will need to account for JMdict's `<pos>` inheritance rule (a sense without `<pos>` inherits from the preceding one).
- **No reading–kanji restrictions:** `re_restr` and `re_nokanji` links are dropped, so the CLI header lists all kanji and readings together without specifying which pairings are valid (e.g., `ＣＤプレーヤー` / `シーディープレーヤー`). Direct lookups on either form still resolve to the right entry.
- **Unmarked search-only forms (`sK`):** Search-only kanji variants are indexed so non-standard spellings remain searchable, though the CLI currently displays them alongside regular spellings without distinguishing them.
- **Priority tags deferred to `v0.2`:** `ke_pri` and `re_pri` markers are not yet extracted, so lookups return entries in dictionary order. Extracting them is deferred to `v0.2` to rank homophones (e.g., `こう`) and weight edges in the minimum-cost DAG segmenter.
- **Strict NFKC-only lookup normalization:** Indexed forms and queries in `Dictionary.lookup` are normalized with Unicode NFKC only (unifying full-width/half-width forms, decomposed marks, and compatibility characters). Lookups remain exact otherwise — no katakana/hiragana folding, Latin case folding, or whitespace trimming is performed.
- **Cold-start XML parsing latency:** `Dictionary.from_jmdict` reparses the ~60 MiB `JMdict_e` XML on every CLI invocation (~3.9–4.1 s, ~272 MiB peak RSS). Warm in-process lookups and scans are sub-millisecond; pre-indexed SQLite persistence to eliminate CLI cold-start cost is deferred to `v0.2`.

### Deinflection & Resolution (M2)

The deinflector and resolver share the same NFKC-only normalization policy as `Dictionary.lookup` (via `_normalize.py`) and target modern standard conjugations:

- **Resolver ordering & deduplication (`resolver.py`):** `resolve()` accepts exact surface matches without POS filtering (preserving nouns, particles, `adj-na`, and unmodeled verb classes) and validates deinflected candidates via `pos_to_condition(entry.pos) & lexical_conditions`. Pure internal states (`TE_FORM`, `PAST`) are skipped before `dictionary.lookup` as an optimization to avoid futile probes (no JMdict POS tag maps to internal flags, so the bitmask check would reject them regardless). Results follow `deinflect()` BFS order (exact matches first, then increasing `len(applied_rules)`, then rule order, and JMdict entry order within ties — e.g., `しました` ranks `為る` ahead of `揣摩`), with duplicate entries collapsed by `entry.id` keeping the shortest derivation. Within the same chain depth, frequency ranking (`ke_pri`/`re_pri`) is deferred to `v0.2`. Standalone `deinflect()` remains available to inspect unvalidated candidates directly.
- **POS mapping coverage & unknown-tag policy (`pos.py`):** All 83 POS tags in `JMdict_e` (`2026-12-20`) are partitioned into 22 mapped tags (`POS_TO_CONDITION`), 38 unmodeled inflecting tags (`UNMODELED_INFLECTING_POS`), and 23 non-inflecting tags (`NON_INFLECTING_POS`). At runtime, unmapped or future JMdict tags contribute `Condition.NONE` rather than raising; the `@pytest.mark.slow` audit strictly flags uncategorized tags. Against `JMdict_e` (`2026-12-20`), **388** entries carry an unmodeled inflecting tag with an empty mask (`vz`: 92, `aux-v`: 50, `vs-c`: 36, `v4r`: 29, `adj-nari`: 26, `adj-ku`: 21, and other archaic classes); for the tracked non-verbal/auxiliary tags, `cop` has **0** unmapped entries, `aux-v` has **50**, and `adj-na` (non-inflecting) has **5,322**.
- **Unconstrained `V1` stacking accepted in `v0.1.0`:** Voice and auxiliary rules that both require and emit `V1` (passive/potential, causative, `ている`/`てる`) are not stratified into base vs. derived layers. As a result, ungrammatical stacked chains (e.g., `食べられられる` → `食べる`) and secondary false analyses on valid inputs (e.g., `売れさせる` also resolving to `売る`) are accepted rather than rejected.
- **Colloquial contractions deferred:** Fused *te*-form auxiliaries (`てる`/`でる`, `ちゃう`/`じゃう`, `とく`/`どく`) are supported, while standalone colloquial contractions (`-なきゃ`/`-なくちゃ`, `-りゃ`, negative `-ん`, `-ちまう`) are currently out of scope.
- **Unmodeled inflections & classes:** `v5r-i` (`ある`), `v5u-s` (`問う`), and `vs-s` (`関する`, `愛する`) alias to `V5R`, `V5U`, and `VS_I` for their shared regular forms; only their class-specific irregular forms (`ある` negative `ない` as a conjugated form, `問う` *u-onbin* `問うた`/`問うて`, `愛する` *godan*-style `愛さない`) remain unmodeled. As an accepted trade-off, these aliases also accept ungrammatical regularized forms (`あらない` → `ある`, `問った` → `問う`, `愛しない` → `愛する`). Still unmodeled: standalone *masu*-stem (`連用形`), `-ずる` (`vz`), `vs-c`, archaic verb/adjective classes (`v2*`, `v4*`, `adj-ku`/`adj-shiku`/`adj-nari`), `-たり`/`-だり`, adverbial `-く`, negative `-ず`, and *masu*-stem compounds (`-なさい`, `-すぎる`, `-そう`, `-ながら`). Multi-word constructions without phonetic fusion (`食べてみる`, `食べないで`, `高いです`, `じゃありません`) are left to the scanner.
- **Entry-only expansion invariant:** Any length-expanding rule (`len(replacement_suffix) > len(match_suffix)`, currently only `くれ` → `くれる` for `v1-s`) must have `conditions_in == Condition.NONE`. Because every rule outputs a non-empty `conditions_out` (no rule returns to `Condition.NONE`), an expanding rule can fire at most once per path (at depth 0). That bounds candidate length to `len(input) + max_delta` and combines with the BFS `visited` set to guarantee finite termination.

### Scanner (M3)

`genkei lookup` (deinflection + POS-validated resolution) is the core of `v0.1.0`. `genkei scan` is an **unweighted greedy longest-match baseline** built on top of `resolve()`, without candidate frequency ranking or lattice/Viterbi cost scoring:

- **Reproducible golden suite (`tests/test_scanner_golden.py`):** Run `uv run pytest tests/test_scanner_golden.py` against `data/JMdict_e` (`2026-12-20`). Of the 20 hand-written golden sentences, **15 pass** (including lexicalized JMdict expressions such as `に関して`, `1人で`, and `そこに`) and **5 are tracked as `xfail(strict=True)`**. This is a targeted regression suite — not a general accuracy benchmark — and intentionally under-represents kana-heavy `particle + kana` text, where unweighted greedy matching frequently merges particles with the start of the following word. The 5 tracked failures illustrate its concrete failure modes:
  - **Particle + kana absorption:** `本があったので` → `本 | があ | っ | たの | で` (`v5r_i_and_neg_past`).
  - **Kanji compound ambiguity:** `今日本に住んでいます` → `今日 | 本に | 住んでいます` (`greedy_kyou_hon`).
  - **Unmodeled bare *masu*-stem:** `寿司を食べに行く` → `寿司 | を | 食 | べに | 行く` (`greedy_bare_masu_stem`).
  - **Number + counter split:** `会議は3時間続いた` → `会議 | は | 3時 | 間 | 続いた` (`greedy_sanji_kan`).
  - **Out-of-vocabulary katakana names:** `アドリアン` → `アド | リア | ン` (`greedy_katakana_name`).
- **Unranked top candidate in compact mode:** Because `ke_pri` / `re_pri` priority tags are deferred to `v0.2`, compact CLI output shows the first candidate in dictionary order (e.g., `荷` ahead of the particle `に`, with remaining candidates behind `(+N more)` unless `-v` / `--verbose` is passed).
- **CLI display policy:** Unmatched whitespace tokens are omitted; unmatched Unicode punctuation (`P`) is labeled `[punct]`, symbols (`S`, including currency and emoji) are labeled `[symbol]`, control and format characters (`C`) are escaped (`\x..` / `\u....` / `\U........`) and labeled `[control]`, and remaining unmatched spans (Latin text, digits, out-of-vocabulary words) are labeled `[unknown]`. Column alignment caps at visual width `20` (`MAX_ALIGN_WIDTH`) so long unmatched runs do not push subsequent arrows off-screen.
- **Planned for `v0.2`:** Priority-based candidate ranking and weighted DAG/Viterbi segmentation to resolve kana-boundary and compound-boundary ambiguity.

## Benchmarks

Measured locally with `uv run python benchmarks/bench.py` on Python 3.13.2 (CPython, Linux `x86_64`) against `data/JMdict_e` (219,537 entries, 60.5 MiB, created `2026-12-20`, `sha256: 273edc271b0d`). Warm numbers are medians of round means across 7 rounds (~1–2% run-to-run variation) **on the harness's 20-query mix and 12-sentence corpus**.

| Workload | M3 baseline (`227780d`) | M4 optimized | Speedup (on this mix) |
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

Run the fast unit and fixture test suite (does not require `data/JMdict_e`):

```bash
uv run pytest -m "not slow"
```

Run the full test suite, including integration tests against the local `data/JMdict_e` file (automatically skipped when the file is absent):

```bash
uv run pytest
```

## Acknowledgements

- Architecture inspired by [Yomitan](https://github.com/yomidevs/yomitan) (independent implementation; no GPL-3.0 code or rule tables copied).
- Dictionary data sourced from [JMdict](https://www.edrdg.org/jmdict/j_jmdict.html) by the Electronic Dictionary Research and Development Group (EDRDG), used under CC BY-SA 4.0.

## License

Code released under the [MIT License](LICENSE).
