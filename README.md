# genkei (原形)

A Japanese morphological deinflector and lexical scanner in pure Python, backed by JMdict.

Given an inflected Japanese word or an unsegmented sentence, `genkei` reverses chained conjugation rules via breadth-first search (BFS) with bitmask part-of-speech constraints to recover dictionary forms (*genkei*), and segments continuous text into candidate dictionary matches.

> **Status:** Milestone 1 complete (streaming JMdict parser, NFKC-normalized lookup index, and exact `genkei lookup` CLI). Milestone 2 in progress (BFS deinflection engine and rule table implemented; dictionary-validated lookup and CLI wiring remaining to complete M2).

## Highlights

- **Streaming JMdict parser:** Constant-memory XML ingestion via `xml.etree.ElementTree.iterparse`, with DTD entity resolution via `xml.parsers.expat` so `Entry.pos` preserves canonical short JMdict codes (e.g. `v1`, `v5r`, `adj-i`).
- **NFKC-normalized index:** Native `dict`-backed lookup index normalizing Unicode forms (NFD dakuten, half-width katakana, full-width ASCII) at both index and query time.
- **Rule-driven BFS deinflection engine:** Declarative breadth-first search over `(text, Condition)` states with `enum.Flag` POS bitmasks, internal chaining states (`TE_FORM`, `PAST`), table-generated godan rules, and an entry-only expansion invariant guaranteeing finite termination. Covers ichidan (`v1`, `v1-s`), godan (including `v5k-s` and `v5aru`), *i*-adjectives (`adj-i`, `adj-ix`), core irregulars (`する`, `来る`/`くる`), `vs` noun compounds (`勉強した` → `勉強`), copula (`だ`/`です`), voice/potential (including short causative-passive), volitional, imperative, conditionals (`-ば`, `-たら`), and continuous/completion/preparatory auxiliaries.
- **Zero runtime dependencies:** Pure Python 3.13 standard library, strictly typed (`mypy --strict`), linted with `ruff`, and verified with `pytest` in CI.
- **Planned (Milestone 3):** Longest-match greedy scanner and minimum-cost path DAG segmenter.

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

### CLI (exact lookup)

Look up an exact term (kanji or kana) in JMdict:

```bash
uv run genkei lookup 食べる
```

```text
食べる [たべる]
  pos: v1; vt
  gloss: to eat; to live on (e.g. a salary); to live off; to subsist on
```

To point to a dictionary in a different location, pass `-d` / `--dict`:

```bash
uv run genkei lookup たべる --dict /path/to/JMdict_e
```

### Python API (deinflection)

Run the standalone morphological deinflector to inspect candidate dictionary forms and required POS bitmasks:

```python
from genkei.deinflector import deinflect

for candidate in deinflect("飲まされなかったら"):
    print(candidate.text, candidate.conditions)
```

*(Dictionary-validated inflected lookup is being wired into `genkei lookup` to close Milestone 2; `genkei scan` for unsegmented sentences is planned for Milestone 3.)*

## Architecture

```text
src/genkei/
├── _normalize.py   # Shared Unicode NFKC normalization policy
├── dictionary.py   # Streaming JMdict XML parser, DTD code map, and NFKC index
├── rules.py        # Declarative deinflection rules, godan table generator, and POS bitmasks
├── pos.py          # JMdict POS-to-Condition mapping and three-bucket tag taxonomy
├── deinflector.py  # Rule-driven BFS deinflection engine over (text, Condition) states
├── cli.py          # Command-line interface
└── scanner.py      # (Planned — M3) Longest-match greedy scanner (DAG segmenter in v0.2)
```

## Scope & Known Limitations

### Dictionary & Index (M1)

`Entry` intentionally keeps only the JMdict fields needed for exact lookup and morphological analysis, favoring a compact, immutable model over full dictionary fidelity:

- **Flattened senses:** Glosses and POS codes are merged at the entry level rather than grouped per `<sense>`. Lookup and deinflection remain simple, at the cost of dense single-line `gloss:` output in the CLI for polysemous words (e.g., `掛ける`). Grouping per sense later will need to account for JMdict's `<pos>` inheritance rule (a sense without `<pos>` inherits from the preceding one).
- **No reading–kanji restrictions:** `re_restr` and `re_nokanji` links are dropped, so the CLI header lists all kanji and readings together without specifying which pairings are valid (e.g., `ＣＤプレーヤー` / `シーディープレーヤー`). Direct lookups on either form still resolve to the right entry.
- **Unmarked search-only forms (`sK`):** Search-only kanji variants are indexed so non-standard spellings remain searchable, though the CLI currently displays them alongside regular spellings without distinguishing them.
- **Priority tags deferred to M3:** `ke_pri` and `re_pri` markers are not yet extracted, so lookups return entries in dictionary order. Extracting them is planned for Milestone 3 to rank homophones (e.g., `こう`) and score paths in the minimum-cost DAG segmenter.
- **Strict NFKC-only lookup normalization:** Indexed forms and queries in `Dictionary.lookup` are normalized with Unicode NFKC only (unifying full-width/half-width forms, decomposed marks, and compatibility characters). Lookups remain exact otherwise — no katakana/hiragana folding, Latin case folding, or whitespace trimming is performed.

### Deinflection Engine (M2 — in progress)

The deinflector shares the same NFKC-only normalization policy as `Dictionary.lookup` (via `_normalize.py`), targets modern standard conjugations, and is currently being wired to the dictionary layer:

- **Unvalidated candidates (dictionary wiring in progress):** `deinflect()` currently operates on surface strings and `Condition` bitmasks without querying JMdict. Expected grammatical overlaps (e.g., `待て` yielding both `待つ` (`V5T`) and `待る` (`V1`), or `食べる` matching `食ぶ` (`V5B` potential)) and internal states (`TE_FORM`, `PAST`) are still returned directly until the dictionary-validation layer is wired in.
- - **Unconstrained `V1` stacking accepted in `v0.1.0`:** Voice and auxiliary rules that both require and emit `V1` (passive/potential, causative, `ている`/`てる`) are not stratified into base vs. derived layers. As a result, ungrammatical stacked chains (e.g., `食べられられる` → `食べる`) and secondary false analyses on valid inputs (e.g., `売れさせる` also resolving to `売る`) are accepted rather than rejected.
- **Colloquial contractions deferred:** Fused *te*-form auxiliaries (`てる`/`でる`, `ちゃう`/`じゃう`, `とく`/`どく`) are supported, while standalone colloquial contractions (`-なきゃ`/`-なくちゃ`, `-りゃ`, negative `-ん`, `-ちまう`) are currently out of scope.
- **Unmodeled inflections & classes:** Standalone *masu*-stem (`連用形`), `v5r-i` (`ある`), `vs-s` (`関する`, `愛する`), `-ずる` (`vz`), `-たり`/`-だり`, adverbial `-く`, negative `-ず`, and *masu*-stem compounds (`-なさい`, `-すぎる`, `-そう`, `-ながら`) are not yet modeled. Multi-word constructions without phonetic fusion (`食べてみる`, `食べないで`, `高いです`) are left to the scanner.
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
