from functools import reduce
from operator import or_
from pathlib import Path

import pytest

from genkei.dictionary import parse_jmdict
from genkei.pos import (
    KNOWN_POS_TAGS,
    NON_INFLECTING_POS,
    POS_TO_CONDITION,
    UNMODELED_INFLECTING_POS,
    pos_to_condition,
)
from genkei.rules import INTERNAL_CONDITIONS, Condition

JMDICT_PATH = Path("data/JMdict_e")


def test_pos_buckets_are_pairwise_disjoint() -> None:
    mapped = frozenset(POS_TO_CONDITION)
    assert mapped.isdisjoint(UNMODELED_INFLECTING_POS)
    assert mapped.isdisjoint(NON_INFLECTING_POS)
    assert UNMODELED_INFLECTING_POS.isdisjoint(NON_INFLECTING_POS)
    assert KNOWN_POS_TAGS == (mapped | UNMODELED_INFLECTING_POS | NON_INFLECTING_POS)


def test_mapped_conditions_are_valid_and_cover_all_lexical_flags() -> None:
    for tag, cond in POS_TO_CONDITION.items():
        assert cond != Condition.NONE, f"{tag} must not map to Condition.NONE"
        assert not (cond & INTERNAL_CONDITIONS), (
            f"{tag} must not map to an internal condition"
        )

    mapped_union = reduce(or_, POS_TO_CONDITION.values(), Condition.NONE)
    assert mapped_union == ~INTERNAL_CONDITIONS


def test_v1_s_is_isolated_from_v1() -> None:
    assert POS_TO_CONDITION["v1-s"] == Condition.V1_S
    assert not (POS_TO_CONDITION["v1-s"] & Condition.V1)


@pytest.mark.parametrize(
    ("pos_tags", "expected"),
    [
        ((), Condition.NONE),
        (("n",), Condition.NONE),
        (("v1",), Condition.V1),
        (("v1", "vt"), Condition.V1),
        (("n", "vs"), Condition.VS),
        (("v1", "v5r"), Condition.V1 | Condition.V5R),
        (("v5r-i",), Condition.V5R),
        (("v1-s",), Condition.V1_S),
        (("cop",), Condition.COP),
        # Unmodeled inflecting tags map to NONE
        (("vs-s",), Condition.NONE),
        (("v5u-s",), Condition.NONE),
        # Unknown / future JMdict tags contribute Condition.NONE (tolerant policy)
        (("future-pos-tag",), Condition.NONE),
        (("v1", "future-pos-tag"), Condition.V1),
    ],
)
def test_pos_to_condition(pos_tags: tuple[str, ...], expected: Condition) -> None:
    assert pos_to_condition(pos_tags) == expected


@pytest.mark.slow
@pytest.mark.skipif(not JMDICT_PATH.exists(), reason="data/JMdict_e not available")
def test_jmdict_pos_audit() -> None:
    observed_pos: set[str] = set()
    unmapped_cop = 0

    for entry in parse_jmdict(JMDICT_PATH):
        observed_pos.update(entry.pos)
        if "cop" in entry.pos and pos_to_condition(entry.pos) == Condition.NONE:
            unmapped_cop += 1

    uncategorized = observed_pos - KNOWN_POS_TAGS
    assert not uncategorized, f"Uncategorized JMdict POS tags: {sorted(uncategorized)}"

    stale = KNOWN_POS_TAGS - observed_pos
    assert not stale, (
        f"POS tags in KNOWN_POS_TAGS absent from JMdict_e: \
        {sorted(stale)}"
    )
    assert unmapped_cop == 0
