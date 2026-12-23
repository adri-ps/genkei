from dataclasses import dataclass
from enum import Flag, auto


class Condition(Flag):
    NONE = 0
    ADJ_I = auto()
    ADJ_IX = auto()
    V1 = auto()
    V5B = auto()
    V5G = auto()
    V5K = auto()
    V5M = auto()
    V5N = auto()
    V5R = auto()
    V5S = auto()
    V5T = auto()
    V5U = auto()
    # Composite masks
    V5 = V5B | V5G | V5K | V5M | V5N | V5R | V5S | V5T | V5U


@dataclass(frozen=True, slots=True)
class Rule:
    name: str
    conditions_in: Condition
    conditions_out: Condition
    match_suffix: str
    replacement_suffix: str


ICHIDAN_RULES: tuple[Rule, ...] = (
    Rule("past", Condition.NONE, Condition.V1, "た", "る"),
    Rule("te-form", Condition.NONE, Condition.V1, "て", "る"),
    Rule("negative", Condition.ADJ_I, Condition.V1, "ない", "る"),
)

ADJ_I_RULES: tuple[Rule, ...] = (
    # i-adjectives (also covers -ない / -たい stems)
    Rule("past", Condition.NONE, Condition.ADJ_I, "かった", "い"),
)

RULES: tuple[Rule, ...] = ICHIDAN_RULES + ADJ_I_RULES
