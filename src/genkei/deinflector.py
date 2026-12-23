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
    candidate_queue: deque[Candidate] = deque()
    candidate_queue.append(Candidate(text, Condition.NONE, ()))
    result: list[Candidate] = []
    while candidate_queue:
        current = candidate_queue.popleft()
        result.append(current)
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
                new_rules = current.applied_rules + (rule.name,)
                candidate_queue.append(
                    Candidate(replaced_text, rule.conditions_out, new_rules)
                )
    return tuple(result)
