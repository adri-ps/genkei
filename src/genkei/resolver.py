from dataclasses import dataclass

from genkei.deinflector import deinflect
from genkei.dictionary import Dictionary, Entry
from genkei.pos import pos_to_condition
from genkei.rules import INTERNAL_CONDITIONS, Condition


@dataclass(frozen=True, slots=True)
class ResolvedMatch:
    entry: Entry
    applied_rules: tuple[str, ...]


def resolve(term: str, dictionary: Dictionary) -> tuple[ResolvedMatch, ...]:
    """Deinflect *term* and return dictionary-validated matches.

    Ordering follows ``deinflect()`` BFS order (exact matches first, then
    increasing ``len(applied_rules)``, then rule order) and JMdict entry order
    within each candidate. Duplicate entries (by ``entry.id``) are collapsed,
    keeping the first (shortest) derivation.

    Pure internal-state candidates (``INTERNAL_CONDITIONS`` only) are skipped
    before ``dictionary.lookup`` as an optimization to avoid futile probes; no
    JMdict POS tag maps to an internal flag, so the POS mask check would also
    reject them.
    """
    resolved: list[ResolvedMatch] = []
    seen_ids: set[str] = set()

    for candidate in deinflect(term):
        is_surface = (
            not candidate.applied_rules and candidate.conditions == Condition.NONE
        )
        lexical_conditions = candidate.conditions & ~INTERNAL_CONDITIONS

        # Optimization: skip pure internal states to avoid a guaranteed-miss lookup.
        if not is_surface and not lexical_conditions:
            continue

        for entry in dictionary.lookup(candidate.text):
            if entry.id in seen_ids:
                continue
            if is_surface or (pos_to_condition(entry.pos) & lexical_conditions):
                resolved.append(ResolvedMatch(entry, candidate.applied_rules))
                seen_ids.add(entry.id)

    return tuple(resolved)
