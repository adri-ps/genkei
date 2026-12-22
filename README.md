# genkei (原形)

A Japanese morphological deinflector and lexical scanner in pure Python, backed by JMdict.

Given an inflected Japanese word or an unsegmented sentence, `genkei` reverses chained conjugation rules via breadth-first search (BFS) with bitmask part-of-speech constraints to recover dictionary forms (*genkei*), and segments continuous text into candidate dictionary matches.

> **Status:** Milestone 1 complete (streaming JMdict parser, NFKC-normalized lookup index, and `genkei lookup` CLI). Milestone 2 (deinflection engine) is next.

## Highlights

- **Streaming JMdict parser:** Constant-memory XML ingestion via `xml.etree.ElementTree.iterparse`, with DTD entity resolution via `xml.parsers.expat` so `Entry.pos` preserves canonical short JMdict codes (e.g. `v1`, `v5r`, `adj-i`).
- **NFKC-normalized index:** Native `dict`-backed lookup index normalizing Unicode forms (NFD dakuten, half-width katakana, full-width ASCII) at both index and query time.
- **Zero runtime dependencies:** Pure Python 3.13 standard library, strictly typed (`mypy --strict`), linted with `ruff`, and verified with `pytest` in CI.
- **Planned (Milestones 2–3):** Declarative BFS deinflection engine with `enum.Flag` POS bitmasks, followed by longest-match greedy scanning and a heuristic mini-Viterbi lattice segmenter.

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

*(Inflected-form lookup and `genkei scan` for unsegmented sentences will be added in Milestones 2–3.)*

## Architecture

```text
src/genkei/
├── dictionary.py   # Streaming JMdict XML parser, DTD code map, and NFKC index
├── cli.py          # Command-line interface
├── rules.py        # (Planned — M2) Declarative deinflection rules & POS bitmasks
├── deinflector.py  # (Planned — M2) Graph-based BFS deinflection engine
└── scanner.py      # (Planned — M3) Greedy baseline & heuristic mini-Viterbi segmenter
```

## Scope & Known Limitations

`Entry` intentionally keeps only the JMdict fields needed for exact lookup and morphological analysis, favoring a compact, immutable model over full dictionary fidelity:

- **Flattened senses:** Glosses and POS codes are merged at the entry level rather than grouped per `<sense>`. Lookup and deinflection remain simple, at the cost of dense single-line `gloss:` output in the CLI for polysemous words (e.g., `掛ける`). Grouping per sense later will need to account for JMdict's `<pos>` inheritance rule (a sense without `<pos>` inherits from the preceding one).
- **No reading–kanji restrictions:** `re_restr` and `re_nokanji` links are dropped, so the CLI header lists all kanji and readings together without specifying which pairings are valid (e.g., `ＣＤプレーヤー` / `シーディープレーヤー`). Direct lookups on either form still resolve to the right entry.
- **Unmarked search-only forms (`sK`):** Search-only kanji variants are indexed so non-standard spellings remain searchable, though the CLI currently displays them alongside regular spellings without distinguishing them.
- **Priority tags deferred to M3:** `ke_pri` and `re_pri` markers are not yet extracted, so lookups return entries in dictionary order. Extracting them is planned for Milestone 3 to rank homophones (e.g., `こう`) and score paths in the mini-Viterbi segmenter.
- **Strict NFKC-only lookup normalization:** Indexed forms and queries are normalized with Unicode NFKC only (unifying full-width/half-width forms, decomposed marks, and compatibility characters). Lookups remain exact otherwise — no katakana/hiragana folding, Latin case folding, or whitespace trimming is performed.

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
