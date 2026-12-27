import unicodedata


def normalize(text: str) -> str:
    """Normalize text with Unicode NFKC for consistent lookup and deinflection."""
    return unicodedata.normalize("NFKC", text)
