from collections import deque
from dataclasses import dataclass

from genkei._normalize import normalize
from genkei.rules import RULES, Condition, Rule


@dataclass(frozen=True, slots=True)
class Candidate:
    text: str
    conditions: Condition
    applied_rules: tuple[str, ...]


def _index_rules(rules: tuple[Rule, ...]) -> dict[str, tuple[Rule, ...]]:
    buckets: dict[str, list[Rule]] = {}
    for rule in rules:
        if not rule.match_suffix:
            raise ValueError(f"rule {rule.name!r} must have a non-empty match_suffix")
        buckets.setdefault(rule.match_suffix[-1], []).append(rule)
    return {ch: tuple(group) for ch, group in buckets.items()}


_CACHED_RULES = RULES
_DEFAULT_RULES_BY_LAST_CHAR = _index_rules(_CACHED_RULES)


def deinflect(
    text: str,
    *,
    rules: tuple[Rule, ...] = RULES,
) -> tuple[Candidate, ...]:
    """Generate deinflection candidates for *text* via BFS over *rules*.

    Input is normalized via ``genkei._normalize.normalize`` (NFKC) before
    matching, so ``results[0].text`` is the normalized form of *text*.
    Any custom ``rules`` table must already have NFKC-normalized, non-empty
    ``match_suffix`` values.

    Results are returned in BFS order: the normalized input first
    (``len(applied_rules) == 0``), followed by candidates in non-decreasing
    order of ``len(applied_rules)``.
    """
    text = normalize(text)
    if not text:
        return ()

    by_last_char = (
        _DEFAULT_RULES_BY_LAST_CHAR if rules is _CACHED_RULES else _index_rules(rules)
    )

    initial = Candidate(text, Condition.NONE, ())
    visited: set[tuple[str, Condition]] = {(initial.text, initial.conditions)}
    queue: deque[Candidate] = deque([initial])
    results: list[Candidate] = [initial]

    while queue:
        current = queue.popleft()
        if not current.text:
            continue

        for rule in by_last_char.get(current.text[-1], ()):
            if (
                current.text.endswith(rule.match_suffix)
                and (
                    rule.allow_empty_stem or len(current.text) > len(rule.match_suffix)
                )
                and (
                    current.conditions == Condition.NONE
                    or rule.conditions_in & current.conditions
                )
            ):
                replaced_text = (
                    current.text.removesuffix(rule.match_suffix)
                    + rule.replacement_suffix
                )
                state = (replaced_text, rule.conditions_out)
                if state in visited:
                    continue
                visited.add(state)
                candidate = Candidate(
                    replaced_text,
                    rule.conditions_out,
                    current.applied_rules + (rule.name,),
                )
                results.append(candidate)
                queue.append(candidate)

    return tuple(results)
