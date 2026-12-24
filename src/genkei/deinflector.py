from collections import deque
from dataclasses import dataclass

from genkei.rules import RULES, Condition


@dataclass(frozen=True, slots=True)
class Candidate:
    text: str
    conditions: Condition
    applied_rules: tuple[str, ...]


def deinflect(text: str) -> tuple[Candidate, ...]:
    if not text:
        return ()

    initial = Candidate(text, Condition.NONE, ())
    visited: set[tuple[str, Condition]] = {(initial.text, initial.conditions)}
    queue: deque[Candidate] = deque([initial])
    results: list[Candidate] = [initial]

    while queue:
        current = queue.popleft()
        for rule in RULES:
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
