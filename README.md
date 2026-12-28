# genkei (原形)

A rule-based Japanese deinflector and lexical scanner in pure Python, backed by JMdict.

Given an inflected Japanese word or an unsegmented sentence, `genkei` reverses chained conjugation rules via breadth-first search (BFS) with bitmask part-of-speech constraints to recover dictionary forms (*genkei*), and segments continuous text into candidate dictionary matches.

> **Status:** Milestones 1 and 2 complete (streaming JMdict parser, NFKC-normalized lookup index, BFS deinflection engine, audited JMdict POS-to-`Condition` map, dictionary-validated resolver, and exact + inflected `genkei lookup` CLI). Milestone 3 (longest-match greedy scanner) up next for `v0.1.0`.

## Highlights

- **Streaming JMdict parser:** Constant-memory XML ingestion via `xml.etree.ElementTree.iterparse`, with DTD entity resolution via `xml.parsers.expat` so `Entry.pos` preserves canonical short JMdict codes (e.g. `v1`, `v5r`, `adj-i`).
- **NFKC-normalized index:** Native `dict`-backed lookup index normalizing Unicode forms (NFD dakuten, half-width katakana, full-width ASCII) at both index and query time.
- **Rule-driven BFS deinflection engine & dictionary-validated resolver:** Declarative breadth-first search over `(text, Condition)` states with `enum.Flag` POS bitmasks, internal chaining states (`TE_FORM`, `PAST`), table-generated godan rules, an entry-only expansion invariant guaranteeing finite termination, an audited three-bucket JMdict POS-to-`Condition` map, and a `resolve()` layer validating candidates against JMdict with deterministic BFS ordering and `entry.id` deduplication. Covers ichidan (`v1`, `v1-s`), godan (including `v5k-s`, `v5aru`, and regular forms of `v5r-i`/`v5u-s`), *i*-adjectives (`adj-i`, `adj-ix`), core irregulars (`する`, `来る`/`くる`, regular forms of `vs-s`), `vs` noun compounds (`勉強した` → `勉強`), copula (`だ`/`です`), voice/potential (including short causative-passive), volitional, imperative, conditionals (`-ば`, `-たら`), and continuous/completion/preparatory auxiliaries.
- **Zero runtime dependencies:** Pure Python 3.13 standard library, strictly typed (`mypy --strict`), linted with `ruff`, and verified with `pytest` in CI.
- **Planned (Milestone 3 / v0.1.0):** Longest-match greedy scanner for unsegmented sentences (minimum-cost path DAG segmenter deferred to `v0.2`).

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

### Python API (resolver & deinflector)

Resolve an inflected term against JMdict, or inspect raw deinflection candidates directly:

```python
from pathlib import Path

from genkei.dictionary import Dictionary
from genkei.resolver import resolve

dictionary = Dictionary.from_jmdict(Path("data/JMdict_e"))
for match in resolve("食べさせられなかった", dictionary):
    print(match.entry.kanji, match.applied_rules)
```

```python
from genkei.deinflector import deinflect

for candidate in deinflect("飲まされなかったら"):
    print(candidate.text, candidate.conditions)
```

*(`genkei scan` for unsegmented sentences is planned for Milestone 3.)*

## Architecture

```text
src/genkei/
├── _normalize.py   # Shared Unicode NFKC normalization policy
├── dictionary.py   # Streaming JMdict XML parser, DTD code map, and NFKC index
├── rules.py        # Declarative deinflection rules, godan table generator, and POS bitmasks
├── pos.py          # JMdict POS-to-Condition mapping and three-bucket tag taxonomy
├── deinflector.py  # Rule-driven BFS deinflection engine over (text, Condition) states
├── resolver.py     # Dictionary-validated candidate resolution, BFS ordering, and deduplication
├── cli.py          # Command-line interface
└── scanner.py      # (Planned — M3) Longest-match greedy scanner (DAG segmenter in v0.2)
```

## Scope & Known Limitations

### Dictionary & Index (M1)

`Entry` intentionally keeps only the JMdict fields needed for exact lookup and deinflection, favoring a compact, immutable model over full dictionary fidelity:

- **Flattened senses:** Glosses and POS codes are merged at the entry level rather than grouped per `<sense>`. Lookup and deinflection remain simple, at the cost of dense single-line `gloss:` output in the CLI for polysemous words (e.g., `掛ける`). Grouping per sense later will need to account for JMdict's `<pos>` inheritance rule (a sense without `<pos>` inherits from the preceding one).
- **No reading–kanji restrictions:** `re_restr` and `re_nokanji` links are dropped, so the CLI header lists all kanji and readings together without specifying which pairings are valid (e.g., `ＣＤプレーヤー` / `シーディープレーヤー`). Direct lookups on either form still resolve to the right entry.
- **Unmarked search-only forms (`sK`):** Search-only kanji variants are indexed so non-standard spellings remain searchable, though the CLI currently displays them alongside regular spellings without distinguishing them.
- **Priority tags deferred to `v0.2`:** `ke_pri` and `re_pri` markers are not yet extracted, so lookups return entries in dictionary order. Extracting them is deferred to `v0.2` to rank homophones (e.g., `こう`) and weight edges in the minimum-cost DAG segmenter.
- **Strict NFKC-only lookup normalization:** Indexed forms and queries in `Dictionary.lookup` are normalized with Unicode NFKC only (unifying full-width/half-width forms, decomposed marks, and compatibility characters). Lookups remain exact otherwise — no katakana/hiragana folding, Latin case folding, or whitespace trimming is performed.

### Deinflection & Resolution (M2)

The deinflector and resolver share the same NFKC-only normalization policy as `Dictionary.lookup` (via `_normalize.py`) and target modern standard conjugations:

- **Resolver ordering & deduplication (`resolver.py`):** `resolve()` accepts exact surface matches without POS filtering (preserving nouns, particles, `adj-na`, and unmodeled verb classes) and validates deinflected candidates via `pos_to_condition(entry.pos) & lexical_conditions`. Pure internal states (`TE_FORM`, `PAST`) are skipped before `dictionary.lookup` as an optimization to avoid futile probes (no JMdict POS tag maps to internal flags, so the bitmask check would reject them regardless). Results follow `deinflect()` BFS order (exact matches first, then increasing `len(applied_rules)`, then rule order, and JMdict entry order within ties — e.g., `しました` ranks `為る` ahead of `揣摩`), with duplicate entries collapsed by `entry.id` keeping the shortest derivation. Within the same chain depth, frequency ranking (`ke_pri`/`re_pri`) is deferred to `v0.2`. Standalone `deinflect()` remains available to inspect unvalidated candidates directly.
- **POS mapping coverage & unknown-tag policy (`pos.py`):** All 83 POS tags in `JMdict_e` (`2026-12-20`) are partitioned into 22 mapped tags (`POS_TO_CONDITION`), 38 unmodeled inflecting tags (`UNMODELED_INFLECTING_POS`), and 23 non-inflecting tags (`NON_INFLECTING_POS`). At runtime, unmapped or future JMdict tags contribute `Condition.NONE` rather than raising; the `@pytest.mark.slow` audit strictly flags uncategorized tags. Against `JMdict_e` (`2026-12-20`), **388** entries carry an unmodeled inflecting tag with an empty mask (`vz`: 92, `aux-v`: 50, `vs-c`: 36, `v4r`: 29, `adj-nari`: 26, `adj-ku`: 21, and other archaic classes); for the tracked non-verbal/auxiliary tags, `cop` has **0** unmapped entries, `aux-v` has **50**, and `adj-na` (non-inflecting) has **5,322**.
- **Unconstrained `V1` stacking accepted in `v0.1.0`:** Voice and auxiliary rules that both require and emit `V1` (passive/potential, causative, `ている`/`てる`) are not stratified into base vs. derived layers. As a result, ungrammatical stacked chains (e.g., `食べられられる` → `食べる`) and secondary false analyses on valid inputs (e.g., `売れさせる` also resolving to `売る`) are accepted rather than rejected.
- **Colloquial contractions deferred:** Fused *te*-form auxiliaries (`てる`/`でる`, `ちゃう`/`じゃう`, `とく`/`どく`) are supported, while standalone colloquial contractions (`-なきゃ`/`-なくちゃ`, `-りゃ`, negative `-ん`, `-ちまう`) are currently out of scope.
- **Unmodeled inflections & classes:** `v5r-i` (`ある`), `v5u-s` (`問う`), and `vs-s` (`関する`, `愛する`) alias to `V5R`, `V5U`, and `VS_I` for their shared regular forms; only their class-specific irregular forms (`ある` negative `ない` as a conjugated form, `問う` *u-onbin* `問うた`/`問うて`, `愛する` *godan*-style `愛さない`) remain unmodeled. As an accepted trade-off, these aliases also accept ungrammatical regularized forms (`あらない` → `ある`, `問った` → `問う`, `愛しない` → `愛する`). Still unmodeled: standalone *masu*-stem (`連用形`), `-ずる` (`vz`), `vs-c`, archaic verb/adjective classes (`v2*`, `v4*`, `adj-ku`/`adj-shiku`/`adj-nari`), `-たり`/`-だり`, adverbial `-く`, negative `-ず`, and *masu*-stem compounds (`-なさい`, `-すぎる`, `-そう`, `-ながら`). Multi-word constructions without phonetic fusion (`食べてみる`, `食べないで`, `高いです`, `じゃありません`) are left to the scanner.
- **Entry-only expansion invariant:** Any length-expanding rule (`len(replacement_suffix) > len(match_suffix)`, currently only `くれ` → `くれる` for `v1-s`) must have `conditions_in == Condition.NONE`. Because every rule outputs a non-empty `conditions_out` (no rule returns to `Condition.NONE`), an expanding rule can fire at most once per path (at depth 0). That bounds candidate length to `len(input) + max_delta` and combines with the BFS `visited` set to guarantee finite termination.

## Benchmarks

Measured locally against `data/JMdict_e` (219,537 entries; JMdict creation date `2026-12-20`, SHA-256 prefix `273edc271b0d`) for a single cold CLI lookup (`genkei lookup 食べる`), including process startup, XML parsing, and index construction. This serves as the baseline for future optimizations.

| Milestone | Backend | Cold lookup time | Peak RSS | Notes |
| --- | --- | --- | --- | --- |
| **M1 (baseline)** | Streaming `ElementTree` XML → in-memory `dict` | ~3.95 s | ~268 MB | Reparses `JMdict_e` XML on every CLI invocation |

## Development

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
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
