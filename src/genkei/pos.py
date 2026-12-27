from collections.abc import Iterable, Mapping
from types import MappingProxyType

from genkei.rules import Condition

# Bucket 1: JMdict POS tags mapped to deinflector conditions.
# - "v1-s" maps to Condition.V1_S alone (not V1 | V1_S) so V1-only imperatives
#   (ろ/よ) do not validate 呉れる; the 15 shared ichidan rules already emit V1 | V1_S.
# - "v5r-i" (ある), "v5u-s" (問う), and "vs-s" (関する, 愛する) alias to V5R,
#   V5U, and VS_I for their shared regular forms; only class-specific irregulars
#   (ある negative ない as a separate lemma, 問うた/問うて, 愛さない) are unmodeled.
POS_TO_CONDITION: Mapping[str, Condition] = MappingProxyType(
    {
        "adj-i": Condition.ADJ_I,
        "adj-ix": Condition.ADJ_IX,
        "cop": Condition.COP,
        "v1": Condition.V1,
        "v1-s": Condition.V1_S,
        "v5aru": Condition.V5ARU,
        "v5b": Condition.V5B,
        "v5g": Condition.V5G,
        "v5k": Condition.V5K,
        "v5k-s": Condition.V5K_S,
        "v5m": Condition.V5M,
        "v5n": Condition.V5N,
        "v5r": Condition.V5R,
        "v5r-i": Condition.V5R,
        "v5s": Condition.V5S,
        "v5t": Condition.V5T,
        "v5u": Condition.V5U,
        "vk": Condition.VK,
        "vs": Condition.VS,
        "vs-i": Condition.VS_I,
        "vs-s": Condition.VS_I,
        "v5u-s": Condition.V5U,
    }
)

# Bucket 2: Inflecting (or archaic/auxiliary) JMdict POS tags
# intentionally unmodeled in v0.1.0.
UNMODELED_INFLECTING_POS: frozenset[str] = frozenset(
    {
        "adj-ku",
        "adj-nari",
        "adj-shiku",
        "aux-adj",
        "aux-v",
        "v-unspec",
        "v2a-s",
        "v2b-k",
        "v2d-s",
        "v2g-k",
        "v2g-s",
        "v2h-k",
        "v2h-s",
        "v2k-k",
        "v2k-s",
        "v2m-s",
        "v2n-s",
        "v2r-k",
        "v2r-s",
        "v2s-s",
        "v2t-k",
        "v2t-s",
        "v2w-s",
        "v2y-k",
        "v2y-s",
        "v2z-s",
        "v4b",
        "v4g",
        "v4h",
        "v4k",
        "v4m",
        "v4r",
        "v4s",
        "v4t",
        "vn",
        "vr",
        "vs-c",
        "vz",
    }
)

# Bucket 3: Non-inflecting (or structural) JMdict POS tags.
NON_INFLECTING_POS: frozenset[str] = frozenset(
    {
        "adj-f",
        "adj-na",
        "adj-no",
        "adj-pn",
        "adj-t",
        "adv",
        "adv-to",
        "aux",
        "conj",
        "ctr",
        "exp",
        "int",
        "n",
        "n-pref",
        "n-suf",
        "num",
        "pn",
        "pref",
        "prt",
        "suf",
        "unc",
        "vi",
        "vt",
    }
)

KNOWN_POS_TAGS: frozenset[str] = (
    frozenset(POS_TO_CONDITION) | UNMODELED_INFLECTING_POS | NON_INFLECTING_POS
)


def pos_to_condition(pos_tags: Iterable[str]) -> Condition:
    """Convert JMdict POS codes into a combined ``Condition`` bitmask.

    Unknown-tag policy: tags absent from ``POS_TO_CONDITION`` — including
    unmodeled inflecting tags, non-inflecting tags, and any unknown tags from
    future JMdict releases — contribute ``Condition.NONE`` rather than raising.
    This keeps runtime lookups resilient to dictionary updates, while the slow
    audit test strictly verifies that every tag in ``data/JMdict_e`` is
    classified in ``KNOWN_POS_TAGS``.
    """
    mask = Condition.NONE
    for tag in pos_tags:
        mask |= POS_TO_CONDITION.get(tag, Condition.NONE)
    return mask
