from dataclasses import dataclass
from enum import Flag, auto
from typing import Literal, NamedTuple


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
    PAST = auto()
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
    Rule("past", Condition.PAST, Condition.V1, "た", "る"),
    Rule("te-form", Condition.TE_FORM, Condition.V1, "て", "る"),
    Rule("negative", Condition.ADJ_I, Condition.V1, "ない", "る"),
    Rule("polite present", Condition.NONE, Condition.V1, "ます", "る"),
    Rule("polite past", Condition.NONE, Condition.V1, "ました", "る"),
    Rule("polite negative present", Condition.NONE, Condition.V1, "ません", "る"),
    Rule("polite negative past", Condition.NONE, Condition.V1, "ませんでした", "る"),
    Rule("polite volitional", Condition.NONE, Condition.V1, "ましょう", "る"),
    Rule("volitional", Condition.NONE, Condition.V1, "よう", "る"),
    Rule("conditional (-ba)", Condition.NONE, Condition.V1, "れば", "る"),
    Rule("imperative", Condition.NONE, Condition.V1, "ろ", "る"),
    Rule("imperative", Condition.NONE, Condition.V1, "よ", "る"),
    Rule("desiderative", Condition.ADJ_I, Condition.V1, "たい", "る"),
    Rule("passive/potential", Condition.V1, Condition.V1, "られる", "る"),
    Rule("potential", Condition.V1, Condition.V1, "れる", "る"),
    Rule("causative", Condition.V1, Condition.V1, "させる", "る"),
    Rule("short causative", Condition.V5S, Condition.V1, "さす", "る"),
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
    Rule("conditional (-tara)", Condition.NONE, Condition.PAST, "たら", "た"),
    Rule("conditional (-tara)", Condition.NONE, Condition.PAST, "だら", "だ"),
)

type _GodanVowel = Literal["あ", "い", "う", "え", "お"]


class _GodanClass(NamedTuple):
    ending: str
    condition: Condition
    stems: dict[_GodanVowel, str]


_GODAN_CLASSES: tuple[_GodanClass, ...] = (
    _GodanClass(
        "う",
        Condition.V5U,
        {"あ": "わ", "い": "い", "う": "う", "え": "え", "お": "お"},
    ),
    _GodanClass(
        "つ",
        Condition.V5T,
        {"あ": "た", "い": "ち", "う": "つ", "え": "て", "お": "と"},
    ),
    _GodanClass(
        "る",
        Condition.V5R,
        {"あ": "ら", "い": "り", "う": "る", "え": "れ", "お": "ろ"},
    ),
    _GodanClass(
        "む",
        Condition.V5M,
        {"あ": "ま", "い": "み", "う": "む", "え": "め", "お": "も"},
    ),
    _GodanClass(
        "ぶ",
        Condition.V5B,
        {"あ": "ば", "い": "び", "う": "ぶ", "え": "べ", "お": "ぼ"},
    ),
    _GodanClass(
        "ぬ",
        Condition.V5N,
        {"あ": "な", "い": "に", "う": "ぬ", "え": "ね", "お": "の"},
    ),
    _GodanClass(
        "く",
        Condition.V5K | Condition.V5K_S,
        {"あ": "か", "い": "き", "う": "く", "え": "け", "お": "こ"},
    ),
    _GodanClass(
        "ぐ",
        Condition.V5G,
        {"あ": "が", "い": "ぎ", "う": "ぐ", "え": "げ", "お": "ご"},
    ),
    _GodanClass(
        "す",
        Condition.V5S,
        {"あ": "さ", "い": "し", "う": "す", "え": "せ", "お": "そ"},
    ),
)


def _godan_rules(
    name: str,
    conditions_in: Condition,
    vowel: _GodanVowel,
    suffix: str = "",
    exclude: Condition = Condition.NONE,
) -> tuple[Rule, ...]:
    return tuple(
        Rule(
            name=name,
            conditions_in=conditions_in,
            conditions_out=remaining,
            match_suffix=f"{row.stems[vowel]}{suffix}",
            replacement_suffix=row.ending,
        )
        for row in _GODAN_CLASSES
        if (remaining := row.condition & ~exclude)
    )


GODAN_RULES: tuple[Rule, ...] = (
    Rule("past", Condition.PAST, Condition.V5U, "った", "う"),
    Rule("past", Condition.PAST, Condition.V5T, "った", "つ"),
    Rule("past", Condition.PAST, Condition.V5R, "った", "る"),
    Rule("past", Condition.PAST, Condition.V5M, "んだ", "む"),
    Rule("past", Condition.PAST, Condition.V5B, "んだ", "ぶ"),
    Rule("past", Condition.PAST, Condition.V5N, "んだ", "ぬ"),
    Rule("past", Condition.PAST, Condition.V5K, "いた", "く"),
    Rule("past", Condition.PAST, Condition.V5G, "いだ", "ぐ"),
    Rule("past", Condition.PAST, Condition.V5S, "した", "す"),
    Rule("past", Condition.PAST, Condition.V5K_S, "った", "く"),
    Rule("te-form", Condition.TE_FORM, Condition.V5U, "って", "う"),
    Rule("te-form", Condition.TE_FORM, Condition.V5T, "って", "つ"),
    Rule("te-form", Condition.TE_FORM, Condition.V5R, "って", "る"),
    Rule("te-form", Condition.TE_FORM, Condition.V5M, "んで", "む"),
    Rule("te-form", Condition.TE_FORM, Condition.V5B, "んで", "ぶ"),
    Rule("te-form", Condition.TE_FORM, Condition.V5N, "んで", "ぬ"),
    Rule("te-form", Condition.TE_FORM, Condition.V5K, "いて", "く"),
    Rule("te-form", Condition.TE_FORM, Condition.V5G, "いで", "ぐ"),
    Rule("te-form", Condition.TE_FORM, Condition.V5S, "して", "す"),
    Rule("te-form", Condition.TE_FORM, Condition.V5K_S, "って", "く"),
    # Regular vowel-stem conjugations
    *_godan_rules("negative", Condition.ADJ_I, "あ", "ない"),
    *_godan_rules("polite present", Condition.NONE, "い", "ます"),
    *_godan_rules("polite past", Condition.NONE, "い", "ました"),
    *_godan_rules("polite negative present", Condition.NONE, "い", "ません"),
    *_godan_rules("polite negative past", Condition.NONE, "い", "ませんでした"),
    *_godan_rules("polite volitional", Condition.NONE, "い", "ましょう"),
    *_godan_rules("volitional", Condition.NONE, "お", "う"),
    *_godan_rules("conditional (-ba)", Condition.NONE, "え", "ば"),
    *_godan_rules("imperative", Condition.NONE, "え"),
    *_godan_rules("desiderative", Condition.ADJ_I, "い", "たい"),
    *_godan_rules("passive", Condition.V1, "あ", "れる"),
    *_godan_rules("potential", Condition.V1, "え", "る"),
    *_godan_rules("causative", Condition.V1, "あ", "せる"),
    *_godan_rules(
        "short causative",
        Condition.V5S,
        "あ",
        "す",
        exclude=Condition.V5S,
    ),
)

ADJ_I_RULES: tuple[Rule, ...] = (
    # i-adjectives (also covers -ない / -たい stems)
    Rule("past", Condition.PAST, Condition.ADJ_I, "かった", "い"),
    Rule("negative", Condition.ADJ_I, Condition.ADJ_I, "くない", "い"),
    Rule("te-form", Condition.NONE, Condition.ADJ_I, "くて", "い"),
    Rule("conditional (-ba)", Condition.NONE, Condition.ADJ_I, "ければ", "い"),
    Rule(
        "past",
        Condition.PAST,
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
    Rule(
        "conditional (-ba)",
        Condition.NONE,
        Condition.ADJ_IX,
        "よければ",
        "いい",
        allow_empty_stem=True,
    ),
)

RULES: tuple[Rule, ...] = ICHIDAN_RULES + GODAN_RULES + ADJ_I_RULES + AUXILIARY_RULES
