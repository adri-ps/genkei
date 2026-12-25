# genkei (原形)

A Japanese morphological deinflector and lexical scanner in pure Python, backed by JMdict.

Given an inflected Japanese word or an unsegmented sentence, `genkei` reverses chained conjugation rules via breadth-first search (BFS) with bitmask part-of-speech constraints to recover dictionary forms (*genkei*), and segments continuous text into candidate dictionary matches.

> **Status:** Milestones 1–2 complete (streaming JMdict parser, NFKC-normalized lookup index, `genkei lookup` CLI, and BFS deinflection engine). Milestone 3 (dictionary-validated deinflected lookup, greedy scanner, and heuristic mini-Viterbi segmenter) is next.

## Highlights

- **Streaming JMdict parser:** Constant-memory XML ingestion via `xml.etree.ElementTree.iterparse`, with DTD entity resolution via `xml.parsers.expat` so `Entry.pos` preserves canonical short JMdict codes (e.g. `v1`, `v5r`, `adj-i`).
- **NFKC-normalized index:** Native `dict`-backed lookup index normalizing Unicode forms (NFD dakuten, half-width katakana, full-width ASCII) at both index and query time.
- **Declarative BFS deinflection engine:** Language-agnostic breadth-first search over `(text, Condition)` states with `enum.Flag` POS bitmasks, internal chaining states (`TE_FORM`, `PAST`), table-generated godan rules, and a non-expanding length invariant guaranteeing finite termination. Covers ichidan, godan (including `v5k-s` and `v5aru`), *i*-adjectives (`adj-i`, `adj-ix`), core irregulars (`する`, `来る`/`くる`), voice/potential (including short causative-passive), volitional, imperative, conditionals (`-ば`, `-たら`), and continuous/completion/preparatory auxiliaries.
- **Zero runtime dependencies:** Pure Python 3.13 standard library, strictly typed (`mypy --strict`), linted with `ruff`, and verified with `pytest` in CI.
- **Planned (Milestone 3):** Dictionary-validated deinflected lookup, longest-match greedy scanning, heuristic mini-Viterbi lattice segmentation, and startup/storage optimization.

## Setup & Dictionary Data

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

JMdict is not bundled in this repository. Download the English-only edition (`JMdict_e.gz`) from [EDRDG](https://www.edrdg.org/jmdict/j_jmdict.html) and decompress it to `data/JMdict_e`:

```bash
uv sync
mkdir -p data
curl -fL [http://ftp.edrdg.org/pub/Nihongo/JMdict_e.gz](http://ftp.edrdg.org/pub/Nihongo/JMdict_e.gz) -o data/JMdict_e.gz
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

*(Dictionary-validated inflected lookup and `genkei scan` for unsegmented sentences will be wired into the CLI in Milestone 3.)*

## Architecture

```text
src/genkei/
├── dictionary.py   # Streaming JMdict XML parser, DTD code map, and NFKC index
├── rules.py        # Declarative deinflection rules, godan table generator, and POS bitmasks
├── deinflector.py  # Language-agnostic BFS deinflection engine over (text, Condition) states
├── cli.py          # Command-line interface
└── scanner.py      # (Planned — M3) Greedy baseline & heuristic mini-Viterbi segmenter
```

## Scope & Known Limitations

### Dictionary & Index (M1)

`Entry` intentionally keeps only the JMdict fields needed for exact lookup and morphological analysis, favoring a compact, immutable model over full dictionary fidelity:

- **Flattened senses:** Glosses and POS codes are merged at the entry level rather than grouped per `<sense>`. Lookup and deinflection remain simple, at the cost of dense single-line `gloss:` output in the CLI for polysemous words (e.g., `掛ける`). Grouping per sense later will need to account for JMdict's `<pos>` inheritance rule (a sense without `<pos>` inherits from the preceding one).
- **No reading–kanji restrictions:** `re_restr` and `re_nokanji` links are dropped, so the CLI header lists all kanji and readings together without specifying which pairings are valid (e.g., `ＣＤプレーヤー` / `シーディープレーヤー`). Direct lookups on either form still resolve to the right entry.
- **Unmarked search-only forms (`sK`):** Search-only kanji variants are indexed so non-standard spellings remain searchable, though the CLI currently displays them alongside regular spellings without distinguishing them.
- **Priority tags deferred to M3:** `ke_pri` and `re_pri` markers are not yet extracted, so lookups return entries in dictionary order. Extracting them is planned for Milestone 3 to rank homophones (e.g., `こう`) and score paths in the mini-Viterbi segmenter.
- **Strict NFKC-only lookup normalization:** Indexed forms and queries are normalized with Unicode NFKC only (unifying full-width/half-width forms, decomposed marks, and compatibility characters). Lookups remain exact otherwise — no katakana/hiragana folding, Latin case folding, or whitespace trimming is performed.

### Deinflection Engine (M2)

The deinflector targets modern standard conjugations and keeps the rule set strictly decoupled from dictionary storage:

- **Unvalidated candidates (filtering deferred to M3):** `deinflect()` operates purely on surface strings and `Condition` bitmasks without querying JMdict. Expected grammatical overlaps (e.g., `待て` yielding both `待つ` (`V5T`) and `待る` (`V1`), or `食べる` matching `食ぶ` (`V5B` potential)) and internal states (`TE_FORM`, `PAST`) are preserved for the lookup layer to filter via bitwise `&` against real dictionary entries.
- **Colloquial contractions deferred:** Fused *te*-form auxiliaries (`てる`/`でる`, `ちゃう`/`じゃう`, `とく`/`どく`) are supported, while standalone colloquial contractions (`-なきゃ`/`-なくちゃ`, `-りゃ`, negative `-ん`, `-ちまう`) are out of scope for M2.
- **Out-of-scope inflections & literary classes:** Literary `-する` (`vs-s`, e.g., `愛する` → `愛さない`), `-ずる` (`vz`, e.g., `信ずる`), `v5r-i` (`ある` → `ない`), `-たり`/`-だり`, adverbial `-く`, negative `-ず`, and *masu*-stem compounds (`-なさい`, `-すぎる`, `-そう`, `-ながら`) are not currently modeled. Multi-word constructions without phonetic fusion (`食べてみる`, `食べないで`, `高いです`) are intentionally left to the scanner rather than folded into deinflection rules.
- **Non-expanding rule invariant:** Every rule in `RULES` satisfies `len(replacement_suffix) <= len(match_suffix)`, which combines with the BFS `visited` set to guarantee a finite state space and unconditional termination. Adding length-expanding contractions later (e.g., `-ん` → `-ない`) will require introducing an explicit depth or length bound.

## Benchmarks

Measured locally against the full `JMdict_e` XML (~214k entries) for a single cold CLI lookup (`genkei lookup 食べる`), including process startup, XML parsing, and index construction. This serves as the baseline for future startup and indexing optimizations.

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

- Architecture inspired by [Yomitan](https://github.com/yomidevs/yomitan); deinflection rules and implementation written from scratch.
- Dictionary data sourced from [JMdict](https://www.edrdg.org/jmdict/j_jmdict.html) by the Electronic Dictionary Research and Development Group (EDRDG), used under CC BY-SA 4.0.

## License

Code released under the [MIT License](LICENSE).
