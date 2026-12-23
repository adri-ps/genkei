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
    V5K_S = auto()
    V5M = auto()
    V5N = auto()
    V5R = auto()
    V5S = auto()
    V5T = auto()
    V5U = auto()
    # Composite masks
    V5 = V5B | V5G | V5K | V5M | V5N | V5R | V5S | V5T | V5U | V5K_S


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

GODAN_RULES: tuple[Rule, ...] = (
    Rule("past", Condition.NONE, Condition.V5U, "った", "う"),
    Rule("past", Condition.NONE, Condition.V5T, "った", "つ"),
    Rule("past", Condition.NONE, Condition.V5R, "った", "る"),
    Rule("past", Condition.NONE, Condition.V5M, "んだ", "む"),
    Rule("past", Condition.NONE, Condition.V5B, "んだ", "ぶ"),
    Rule("past", Condition.NONE, Condition.V5N, "んだ", "ぬ"),
    Rule("past", Condition.NONE, Condition.V5K, "いた", "く"),
    Rule("past", Condition.NONE, Condition.V5G, "いだ", "ぐ"),
    Rule("past", Condition.NONE, Condition.V5S, "した", "す"),
    Rule("te-form", Condition.NONE, Condition.V5U, "って", "う"),
    Rule("te-form", Condition.NONE, Condition.V5T, "って", "つ"),
    Rule("te-form", Condition.NONE, Condition.V5R, "って", "る"),
    Rule("te-form", Condition.NONE, Condition.V5M, "んで", "む"),
    Rule("te-form", Condition.NONE, Condition.V5B, "んで", "ぶ"),
    Rule("te-form", Condition.NONE, Condition.V5N, "んで", "ぬ"),
    Rule("te-form", Condition.NONE, Condition.V5K, "いて", "く"),
    Rule("te-form", Condition.NONE, Condition.V5G, "いで", "ぐ"),
    Rule("te-form", Condition.NONE, Condition.V5S, "して", "す"),
    Rule("past", Condition.NONE, Condition.V5K_S, "った", "く"),
    Rule("te-form", Condition.NONE, Condition.V5K_S, "って", "く"),
)

ADJ_I_RULES: tuple[Rule, ...] = (
    # i-adjectives (also covers -ない / -たい stems)
    Rule("past", Condition.NONE, Condition.ADJ_I, "かった", "い"),
)

RULES: tuple[Rule, ...] = ICHIDAN_RULES + GODAN_RULES + ADJ_I_RULES
