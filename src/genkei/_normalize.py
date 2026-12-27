import unicodedata


def normalize(text: str) -> str:
    """Normalize text with Unicode NFKC.

        Policy: NFKC only — converts full-width/half-width compatibility forms and
        composes decomposed kana (e.g. NFD combining dakuten). Does not fold
        katakana to hiragana, does not case-fold, and does not strip whitespace.
        """
    return unicodedata.normalize("NFKC", text)
