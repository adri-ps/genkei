from collections import deque
from dataclasses import dataclass

from genkei._normalize import normalize
from genkei.rules import RULES, Condition, Rule


@dataclass(frozen=True, slots=True)
class Candidate:
    text: str
    conditions: Condition
    applied_rules: tuple[str, ...]


def deinflect(
    text: str,
    *,
    rules: tuple[Rule, ...] = RULES,
) -> tuple[Candidate, ...]:
    """Generate deinflection candidates for *text* via BFS over *rules*.

    Input is normalized via ``genkei._normalize.normalize`` (NFKC) before
    matching, so ``results[0].text`` is the normalized form of *text*.
    Any custom ``rules`` table must already have NFKC-normalized suffixes.

    Results are returned in BFS order: the normalized input first
    (``len(applied_rules) == 0``), followed by candidates in non-decreasing
    order of ``len(applied_rules)``.
    """
    text = normalize(text)
    if not text:
        return ()
    initial = Candidate(text, Condition.NONE, ())
    visited: set[tuple[str, Condition]] = {(initial.text, initial.conditions)}
    queue: deque[Candidate] = deque([initial])
    results: list[Candidate] = [initial]

    while queue:
        current = queue.popleft()
        for rule in rules:
            if (
                (
                    current.conditions == Condition.NONE
                    or rule.conditions_in & current.conditions
                )
                and current.text.endswith(rule.match_suffix)
                and (
                    rule.allow_empty_stem or len(current.text) > len(rule.match_suffix)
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
