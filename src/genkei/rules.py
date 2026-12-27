from dataclasses import dataclass
from enum import Flag, auto
from typing import Literal, NamedTuple


class Condition(Flag):
    NONE = 0
    ADJ_I = auto()
    ADJ_IX = auto()
    COP = auto()
    V1 = auto()
    V1_S = auto()
    V5ARU = auto()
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
    VK = auto()
    VS = auto()
    VS_I = auto()
    # Internal states
    TE_FORM = auto()
    PAST = auto()
    # Composite masks
    V5 = V5ARU | V5B | V5G | V5K | V5M | V5N | V5R | V5S | V5T | V5U | V5K_S


INTERNAL_CONDITIONS: Condition = Condition.TE_FORM | Condition.PAST


@dataclass(frozen=True, slots=True)
class Rule:
    name: str
    conditions_in: Condition
    conditions_out: Condition
    match_suffix: str
    replacement_suffix: str
    allow_empty_stem: bool = False


ICHIDAN_RULES: tuple[Rule, ...] = (
    Rule("past", Condition.PAST, Condition.V1 | Condition.V1_S, "た", "る"),
    Rule("te-form", Condition.TE_FORM, Condition.V1 | Condition.V1_S, "て", "る"),
    Rule("negative", Condition.ADJ_I, Condition.V1 | Condition.V1_S, "ない", "る"),
    Rule(
        "polite present",
        Condition.NONE,
        Condition.V1 | Condition.V1_S,
        "ます",
        "る",
    ),
    Rule(
        "polite past",
        Condition.NONE,
        Condition.V1 | Condition.V1_S,
        "ました",
        "る",
    ),
    Rule(
        "polite negative present",
        Condition.NONE,
        Condition.V1 | Condition.V1_S,
        "ません",
        "る",
    ),
    Rule(
        "polite negative past",
        Condition.NONE,
        Condition.V1 | Condition.V1_S,
        "ませんでした",
        "る",
    ),
    Rule(
        "polite volitional",
        Condition.NONE,
        Condition.V1 | Condition.V1_S,
        "ましょう",
        "る",
    ),
    Rule("volitional", Condition.NONE, Condition.V1 | Condition.V1_S, "よう", "る"),
    Rule(
        "conditional (-ba)",
        Condition.NONE,
        Condition.V1 | Condition.V1_S,
        "れば",
        "る",
    ),
    Rule("imperative", Condition.NONE, Condition.V1, "ろ", "る"),
    Rule("imperative", Condition.NONE, Condition.V1, "よ", "る"),
    Rule(
        "desiderative",
        Condition.ADJ_I,
        Condition.V1 | Condition.V1_S,
        "たい",
        "る",
    ),
    Rule(
        "passive/potential",
        Condition.V1,
        Condition.V1 | Condition.V1_S,
        "られる",
        "る",
    ),
    Rule("potential", Condition.V1, Condition.V1 | Condition.V1_S, "れる", "る"),
    Rule("causative", Condition.V1, Condition.V1 | Condition.V1_S, "させる", "る"),
    Rule(
        "short causative",
        Condition.V5S,
        Condition.V1 | Condition.V1_S,
        "さす",
        "る",
    ),
)

V1_S_RULES: tuple[Rule, ...] = (
    Rule(
        "imperative",
        Condition.NONE,
        Condition.V1_S,
        "くれ",
        "くれる",
        allow_empty_stem=True,
    ),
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
        Condition.V5R | Condition.V5ARU,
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
    Rule("past", Condition.PAST, Condition.V5R | Condition.V5ARU, "った", "る"),
    Rule("past", Condition.PAST, Condition.V5M, "んだ", "む"),
    Rule("past", Condition.PAST, Condition.V5B, "んだ", "ぶ"),
    Rule("past", Condition.PAST, Condition.V5N, "んだ", "ぬ"),
    Rule("past", Condition.PAST, Condition.V5K, "いた", "く"),
    Rule("past", Condition.PAST, Condition.V5G, "いだ", "ぐ"),
    Rule("past", Condition.PAST, Condition.V5S, "した", "す"),
    Rule("past", Condition.PAST, Condition.V5K_S, "った", "く"),
    Rule("te-form", Condition.TE_FORM, Condition.V5U, "って", "う"),
    Rule("te-form", Condition.TE_FORM, Condition.V5T, "って", "つ"),
    Rule("te-form", Condition.TE_FORM, Condition.V5R | Condition.V5ARU, "って", "る"),
    Rule("te-form", Condition.TE_FORM, Condition.V5M, "んで", "む"),
    Rule("te-form", Condition.TE_FORM, Condition.V5B, "んで", "ぶ"),
    Rule("te-form", Condition.TE_FORM, Condition.V5N, "んで", "ぬ"),
    Rule("te-form", Condition.TE_FORM, Condition.V5K, "いて", "く"),
    Rule("te-form", Condition.TE_FORM, Condition.V5G, "いで", "ぐ"),
    Rule("te-form", Condition.TE_FORM, Condition.V5S, "して", "す"),
    Rule("te-form", Condition.TE_FORM, Condition.V5K_S, "って", "く"),
    # Regular vowel-stem conjugations
    *_godan_rules("negative", Condition.ADJ_I, "あ", "ない"),
    *_godan_rules(
        "polite present", Condition.NONE, "い", "ます", exclude=Condition.V5ARU
    ),
    *_godan_rules(
        "polite past", Condition.NONE, "い", "ました", exclude=Condition.V5ARU
    ),
    *_godan_rules(
        "polite negative present",
        Condition.NONE,
        "い",
        "ません",
        exclude=Condition.V5ARU,
    ),
    *_godan_rules(
        "polite negative past",
        Condition.NONE,
        "い",
        "ませんでした",
        exclude=Condition.V5ARU,
    ),
    *_godan_rules(
        "polite volitional", Condition.NONE, "い", "ましょう", exclude=Condition.V5ARU
    ),
    *_godan_rules("volitional", Condition.NONE, "お", "う"),
    *_godan_rules("conditional (-ba)", Condition.NONE, "え", "ば"),
    *_godan_rules("imperative", Condition.NONE, "え", exclude=Condition.V5ARU),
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

V5ARU_RULES: tuple[Rule, ...] = (
    Rule("polite present", Condition.NONE, Condition.V5ARU, "います", "る"),
    Rule("polite past", Condition.NONE, Condition.V5ARU, "いました", "る"),
    Rule("polite negative present", Condition.NONE, Condition.V5ARU, "いません", "る"),
    Rule(
        "polite negative past",
        Condition.NONE,
        Condition.V5ARU,
        "いませんでした",
        "る",
    ),
    Rule("polite volitional", Condition.NONE, Condition.V5ARU, "いましょう", "る"),
    Rule("imperative", Condition.NONE, Condition.V5ARU, "い", "る"),
)

SURU_RULES: tuple[Rule, ...] = (
    Rule("past", Condition.PAST, Condition.VS_I, "した", "する", allow_empty_stem=True),
    Rule(
        "te-form",
        Condition.TE_FORM,
        Condition.VS_I,
        "して",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "negative",
        Condition.ADJ_I,
        Condition.VS_I,
        "しない",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "polite present",
        Condition.NONE,
        Condition.VS_I,
        "します",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "polite past",
        Condition.NONE,
        Condition.VS_I,
        "しました",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "polite negative present",
        Condition.NONE,
        Condition.VS_I,
        "しません",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "polite negative past",
        Condition.NONE,
        Condition.VS_I,
        "しませんでした",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "polite volitional",
        Condition.NONE,
        Condition.VS_I,
        "しましょう",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "volitional",
        Condition.NONE,
        Condition.VS_I,
        "しよう",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "conditional (-ba)",
        Condition.NONE,
        Condition.VS_I,
        "すれば",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "imperative",
        Condition.NONE,
        Condition.VS_I,
        "しろ",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "imperative",
        Condition.NONE,
        Condition.VS_I,
        "せよ",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "desiderative",
        Condition.ADJ_I,
        Condition.VS_I,
        "したい",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "passive",
        Condition.V1,
        Condition.VS_I,
        "される",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "causative",
        Condition.V1,
        Condition.VS_I,
        "させる",
        "する",
        allow_empty_stem=True,
    ),
    Rule(
        "short causative",
        Condition.V5S,
        Condition.VS_I,
        "さす",
        "する",
        allow_empty_stem=True,
    ),
    # Compound noun + する (vs); non-empty stem prevents bare する -> ""
    Rule("suru-verb", Condition.VS_I, Condition.VS, "する", ""),
)


def _kuru_rules(ki: str, ko: str, ku: str, dictionary: str) -> tuple[Rule, ...]:
    return (
        Rule(
            "past",
            Condition.PAST,
            Condition.VK,
            f"{ki}た",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "te-form",
            Condition.TE_FORM,
            Condition.VK,
            f"{ki}て",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "negative",
            Condition.ADJ_I,
            Condition.VK,
            f"{ko}ない",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "polite present",
            Condition.NONE,
            Condition.VK,
            f"{ki}ます",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "polite past",
            Condition.NONE,
            Condition.VK,
            f"{ki}ました",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "polite negative present",
            Condition.NONE,
            Condition.VK,
            f"{ki}ません",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "polite negative past",
            Condition.NONE,
            Condition.VK,
            f"{ki}ませんでした",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "polite volitional",
            Condition.NONE,
            Condition.VK,
            f"{ki}ましょう",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "volitional",
            Condition.NONE,
            Condition.VK,
            f"{ko}よう",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "conditional (-ba)",
            Condition.NONE,
            Condition.VK,
            f"{ku}れば",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "imperative",
            Condition.NONE,
            Condition.VK,
            f"{ko}い",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "desiderative",
            Condition.ADJ_I,
            Condition.VK,
            f"{ki}たい",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "passive/potential",
            Condition.V1,
            Condition.VK,
            f"{ko}られる",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "potential",
            Condition.V1,
            Condition.VK,
            f"{ko}れる",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "causative",
            Condition.V1,
            Condition.VK,
            f"{ko}させる",
            dictionary,
            allow_empty_stem=True,
        ),
        Rule(
            "short causative",
            Condition.V5S,
            Condition.VK,
            f"{ko}さす",
            dictionary,
            allow_empty_stem=True,
        ),
    )


KURU_RULES: tuple[Rule, ...] = (
    *_kuru_rules("来", "来", "来", "来る"),
    *_kuru_rules("き", "こ", "く", "くる"),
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

COPULA_RULES: tuple[Rule, ...] = (
    Rule("past", Condition.PAST, Condition.COP, "だった", "だ", allow_empty_stem=True),
    Rule(
        "negative",
        Condition.ADJ_I,
        Condition.COP,
        "じゃない",
        "だ",
        allow_empty_stem=True,
    ),
    Rule(
        "negative",
        Condition.ADJ_I,
        Condition.COP,
        "ではない",
        "だ",
        allow_empty_stem=True,
    ),
    Rule(
        "conditional",
        Condition.NONE,
        Condition.COP,
        "なら",
        "だ",
        allow_empty_stem=True,
    ),
    Rule(
        "conditional (-ba)",
        Condition.NONE,
        Condition.COP,
        "ならば",
        "だ",
        allow_empty_stem=True,
    ),
    Rule(
        "presumptive",
        Condition.NONE,
        Condition.COP,
        "だろう",
        "だ",
        allow_empty_stem=True,
    ),
    Rule(
        "past",
        Condition.PAST,
        Condition.COP,
        "でした",
        "です",
        allow_empty_stem=True,
    ),
    Rule(
        "presumptive",
        Condition.NONE,
        Condition.COP,
        "でしょう",
        "です",
        allow_empty_stem=True,
    ),
)

RULES: tuple[Rule, ...] = (
    ICHIDAN_RULES
    + V1_S_RULES
    + GODAN_RULES
    + V5ARU_RULES
    + SURU_RULES
    + KURU_RULES
    + ADJ_I_RULES
    + COPULA_RULES
    + AUXILIARY_RULES
)
