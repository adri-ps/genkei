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
    # Internal states
    TE_FORM = auto()
    # Composite masks
    V5 = V5B | V5G | V5K | V5M | V5N | V5R | V5S | V5T | V5U | V5K_S


@dataclass(frozen=True, slots=True)
class Rule:
    name: str
    conditions_in: Condition
    conditions_out: Condition
    match_suffix: str
    replacement_suffix: str
    allow_empty_stem: bool = False


ICHIDAN_RULES: tuple[Rule, ...] = (
    Rule("past", Condition.NONE, Condition.V1, "た", "る"),
    Rule("te-form", Condition.TE_FORM, Condition.V1, "て", "る"),
    Rule("negative", Condition.ADJ_I, Condition.V1, "ない", "る"),
    Rule("polite present", Condition.NONE, Condition.V1, "ます", "る"),
    Rule("polite past", Condition.NONE, Condition.V1, "ました", "る"),
    Rule("polite negative present", Condition.NONE, Condition.V1, "ません", "る"),
    Rule("polite negative past", Condition.NONE, Condition.V1, "ませんでした", "る"),
    Rule("polite volitional", Condition.NONE, Condition.V1, "ましょう", "る"),
    Rule("desiderative", Condition.ADJ_I, Condition.V1, "たい", "る"),
)

AUXILIARY_RULES: tuple[Rule, ...] = (
    Rule("continuous", Condition.V1, Condition.TE_FORM, "ている", "て"),
    Rule("continuous", Condition.V1, Condition.TE_FORM, "でいる", "で"),
    Rule("short continuous", Condition.V1, Condition.TE_FORM, "てる", "て"),
    Rule("short continuous", Condition.V1, Condition.TE_FORM, "でる", "で"),
    Rule("completion/regret", Condition.V5U, Condition.TE_FORM, "てしまう", "て"),
    Rule("completion/regret", Condition.V5U, Condition.TE_FORM, "でしまう", "で"),
    Rule("short completion/regret", Condition.V5U, Condition.TE_FORM, "ちゃう", "て"),
    Rule("short completion/regret", Condition.V5U, Condition.TE_FORM, "じゃう", "で"),
    Rule("preparatory", Condition.V5K, Condition.TE_FORM, "ておく", "て"),
    Rule("preparatory", Condition.V5K, Condition.TE_FORM, "でおく", "で"),
    Rule("short preparatory", Condition.V5K, Condition.TE_FORM, "とく", "て"),
    Rule("short preparatory", Condition.V5K, Condition.TE_FORM, "どく", "で"),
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
    Rule("te-form", Condition.TE_FORM, Condition.V5U, "って", "う"),
    Rule("te-form", Condition.TE_FORM, Condition.V5T, "って", "つ"),
    Rule("te-form", Condition.TE_FORM, Condition.V5R, "って", "る"),
    Rule("te-form", Condition.TE_FORM, Condition.V5M, "んで", "む"),
    Rule("te-form", Condition.TE_FORM, Condition.V5B, "んで", "ぶ"),
    Rule("te-form", Condition.TE_FORM, Condition.V5N, "んで", "ぬ"),
    Rule("te-form", Condition.TE_FORM, Condition.V5K, "いて", "く"),
    Rule("te-form", Condition.TE_FORM, Condition.V5G, "いで", "ぐ"),
    Rule("te-form", Condition.TE_FORM, Condition.V5S, "して", "す"),
    Rule("negative", Condition.ADJ_I, Condition.V5U, "わない", "う"),
    Rule("negative", Condition.ADJ_I, Condition.V5T, "たない", "つ"),
    Rule("negative", Condition.ADJ_I, Condition.V5R, "らない", "る"),
    Rule("negative", Condition.ADJ_I, Condition.V5M, "まない", "む"),
    Rule("negative", Condition.ADJ_I, Condition.V5B, "ばない", "ぶ"),
    Rule("negative", Condition.ADJ_I, Condition.V5N, "なない", "ぬ"),
    Rule("negative", Condition.ADJ_I, Condition.V5K | Condition.V5K_S, "かない", "く"),
    Rule("negative", Condition.ADJ_I, Condition.V5G, "がない", "ぐ"),
    Rule("negative", Condition.ADJ_I, Condition.V5S, "さない", "す"),
    Rule("polite present", Condition.NONE, Condition.V5U, "います", "う"),
    Rule("polite present", Condition.NONE, Condition.V5T, "ちます", "つ"),
    Rule("polite present", Condition.NONE, Condition.V5R, "ります", "る"),
    Rule("polite present", Condition.NONE, Condition.V5M, "みます", "む"),
    Rule("polite present", Condition.NONE, Condition.V5B, "びます", "ぶ"),
    Rule("polite present", Condition.NONE, Condition.V5N, "にます", "ぬ"),
    Rule(
        "polite present",
        Condition.NONE,
        Condition.V5K | Condition.V5K_S,
        "きます",
        "く",
    ),
    Rule("polite present", Condition.NONE, Condition.V5G, "ぎます", "ぐ"),
    Rule("polite present", Condition.NONE, Condition.V5S, "します", "す"),
    Rule("polite past", Condition.NONE, Condition.V5U, "いました", "う"),
    Rule("polite past", Condition.NONE, Condition.V5T, "ちました", "つ"),
    Rule("polite past", Condition.NONE, Condition.V5R, "りました", "る"),
    Rule("polite past", Condition.NONE, Condition.V5M, "みました", "む"),
    Rule("polite past", Condition.NONE, Condition.V5B, "びました", "ぶ"),
    Rule("polite past", Condition.NONE, Condition.V5N, "にました", "ぬ"),
    Rule(
        "polite past", Condition.NONE, Condition.V5K | Condition.V5K_S, "きました", "く"
    ),
    Rule("polite past", Condition.NONE, Condition.V5G, "ぎました", "ぐ"),
    Rule("polite past", Condition.NONE, Condition.V5S, "しました", "す"),
    Rule("polite negative present", Condition.NONE, Condition.V5U, "いません", "う"),
    Rule("polite negative present", Condition.NONE, Condition.V5T, "ちません", "つ"),
    Rule("polite negative present", Condition.NONE, Condition.V5R, "りません", "る"),
    Rule("polite negative present", Condition.NONE, Condition.V5M, "みません", "む"),
    Rule("polite negative present", Condition.NONE, Condition.V5B, "びません", "ぶ"),
    Rule("polite negative present", Condition.NONE, Condition.V5N, "にません", "ぬ"),
    Rule(
        "polite negative present",
        Condition.NONE,
        Condition.V5K | Condition.V5K_S,
        "きません",
        "く",
    ),
    Rule("polite negative present", Condition.NONE, Condition.V5G, "ぎません", "ぐ"),
    Rule("polite negative present", Condition.NONE, Condition.V5S, "しません", "す"),
    Rule("polite negative past", Condition.NONE, Condition.V5U, "いませんでした", "う"),
    Rule("polite negative past", Condition.NONE, Condition.V5T, "ちませんでした", "つ"),
    Rule("polite negative past", Condition.NONE, Condition.V5R, "りませんでした", "る"),
    Rule("polite negative past", Condition.NONE, Condition.V5M, "みませんでした", "む"),
    Rule("polite negative past", Condition.NONE, Condition.V5B, "びませんでした", "ぶ"),
    Rule("polite negative past", Condition.NONE, Condition.V5N, "にませんでした", "ぬ"),
    Rule(
        "polite negative past",
        Condition.NONE,
        Condition.V5K | Condition.V5K_S,
        "きませんでした",
        "く",
    ),
    Rule("polite negative past", Condition.NONE, Condition.V5G, "ぎませんでした", "ぐ"),
    Rule("polite negative past", Condition.NONE, Condition.V5S, "しませんでした", "す"),
    Rule("polite volitional", Condition.NONE, Condition.V5U, "いましょう", "う"),
    Rule("polite volitional", Condition.NONE, Condition.V5T, "ちましょう", "つ"),
    Rule("polite volitional", Condition.NONE, Condition.V5R, "りましょう", "る"),
    Rule("polite volitional", Condition.NONE, Condition.V5M, "みましょう", "む"),
    Rule("polite volitional", Condition.NONE, Condition.V5B, "びましょう", "ぶ"),
    Rule("polite volitional", Condition.NONE, Condition.V5N, "にましょう", "ぬ"),
    Rule(
        "polite volitional",
        Condition.NONE,
        Condition.V5K | Condition.V5K_S,
        "きましょう",
        "く",
    ),
    Rule("polite volitional", Condition.NONE, Condition.V5G, "ぎましょう", "ぐ"),
    Rule("polite volitional", Condition.NONE, Condition.V5S, "しましょう", "す"),
    Rule("desiderative", Condition.ADJ_I, Condition.V5U, "いたい", "う"),
    Rule("desiderative", Condition.ADJ_I, Condition.V5T, "ちたい", "つ"),
    Rule("desiderative", Condition.ADJ_I, Condition.V5R, "りたい", "る"),
    Rule("desiderative", Condition.ADJ_I, Condition.V5M, "みたい", "む"),
    Rule("desiderative", Condition.ADJ_I, Condition.V5B, "びたい", "ぶ"),
    Rule("desiderative", Condition.ADJ_I, Condition.V5N, "にたい", "ぬ"),
    Rule(
        "desiderative", Condition.ADJ_I, Condition.V5K | Condition.V5K_S, "きたい", "く"
    ),
    Rule("desiderative", Condition.ADJ_I, Condition.V5G, "ぎたい", "ぐ"),
    Rule("desiderative", Condition.ADJ_I, Condition.V5S, "したい", "す"),
    Rule("past", Condition.NONE, Condition.V5K_S, "った", "く"),
    Rule("te-form", Condition.TE_FORM, Condition.V5K_S, "って", "く"),
)

ADJ_I_RULES: tuple[Rule, ...] = (
    # i-adjectives (also covers -ない / -たい stems)
    Rule("past", Condition.NONE, Condition.ADJ_I, "かった", "い"),
    Rule("negative", Condition.ADJ_I, Condition.ADJ_I, "くない", "い"),
    Rule("te-form", Condition.NONE, Condition.ADJ_I, "くて", "い"),
    Rule(
        "past",
        Condition.NONE,
        Condition.ADJ_IX,
        "よかった",
        "いい",
        allow_empty_stem=True,
    ),
    Rule(
        "negative",
        Condition.ADJ_I,
        Condition.ADJ_IX,
        "よくない",
        "いい",
        allow_empty_stem=True,
    ),
    Rule(
        "te-form",
        Condition.NONE,
        Condition.ADJ_IX,
        "よくて",
        "いい",
        allow_empty_stem=True,
    ),
)

RULES: tuple[Rule, ...] = ICHIDAN_RULES + GODAN_RULES + ADJ_I_RULES + AUXILIARY_RULES
