# genkei (原形)

A Japanese morphological deinflector and lexical scanner in pure Python, backed by JMdict.

Given an inflected Japanese word or an unsegmented sentence, `genkei` reverses chained conjugation rules via breadth-first search (BFS) with bitmask part-of-speech constraints to recover dictionary forms (*genkei*), and tokenizes continuous text into candidate dictionary matches.

> **Status:** Work in progress — currently setting up core infrastructure.

## Highlights

- **Deinflection engine:** Graph-based BFS over `___` declarative morphological rules with `enum.Flag` part-of-speech bitmasks to prune invalid derivations.
- **Lexical scanner:** Longest-match greedy scanner over unsegmented Japanese text, backed by an interchangeable `dict` or prefix-trie lookup index.
- **Zero runtime dependencies:** Pure Python 3.13 standard library, strictly typed (`mypy --strict`), linted with `ruff`, and verified with `___` automated tests in CI.

## Usage

*(CLI examples will be added upon completion of Milestones 1–3.)*

```bash
# Look up an inflected form
uv run genkei lookup 食べさせられなかった

# Scan an unsegmented sentence
uv run genkei scan "昨日は早く寝なければならなかった"
```

## Architecture

```text
src/genkei/
├── dictionary.py   # JMdict parser and lookup index
├── rules.py        # Declarative deinflection table and POS bitmask flags
├── deinflector.py  # Domain-agnostic BFS deinflection engine
├── trie.py         # Prefix trie for character-by-character prefix lookup
├── scanner.py      # Longest-match lexical scanner
└── cli.py          # Command-line interface
```

## Benchmarks

*(Measured on JMdict with `___` entries on Python 3.13 — numbers to be populated in Milestone 4.)*

| Operation | `dict` | Prefix Trie |
| :--- | :---: | :---: |
| Single lookup (median) | `___ µs` | `___ µs` |
| Sentence scan (100 chars) | `___ ms` | `___ ms` |


## Development

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
uv run pytest
```

### Dictionary Data

JMdict is not bundled in this repository. Download instructions and the loader script will be documented in Milestone 1.

## Acknowledgements

- Architecture inspired by [Yomitan](https://github.com/yomidevs/yomitan); deinflection rules and implementation written from scratch.
- Dictionary data sourced from [JMdict](https://www.edrdg.org/jmdict/j_jmdict.html) by the Electronic Dictionary Research and Development Group (EDRDG), used under CC BY-SA 4.0.

## License

Code released under the [MIT License](LICENSE).
