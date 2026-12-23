from dataclasses import dataclass
from typing import Iterable, List

from .recall_matcher import RecallMatcher
from .recall_weighting import RecallWeighting
from .recall_bias_suggestion import RecallBiasSuggestion
from .recall_query import RecallQuery


@dataclass(frozen=True)
class RecallEntry:
    semantic_id: str
    tags: dict
    recurrence_count: int = 1


class ReplayRecallPipeline:

    def run(self, registry: Iterable, query) -> List[RecallBiasSuggestion]:

        suggestions = []

        for semantic in registry:
            similarity = RecallMatcher.similarity(query, semantic)

            if similarity <= 0:
                continue

            pressure = RecallWeighting.weight(
                similarity=similarity,
                recurrence_count=semantic.recurrence_count,
            )

            suggestions.append(
                RecallBiasSuggestion(
                    semantic_id=semantic.semantic_id,
                    pressure=pressure,
                )
            )

        return sorted(
            suggestions,
            key=lambda s: s.pressure,
            reverse=True,
        )


def influence_packet(suggestions: Iterable[RecallBiasSuggestion]):
    from memory.recall_execution.recall_execution_adapter import RecallExecutionAdapter
    from memory.influence_mapping.influence_mapping_adapter import InfluenceMappingAdapter
    from memory.influence_arbitration.arbitration_engine import ArbitrationEngine

    influences = RecallExecutionAdapter().build_influences(suggestions)
    targets = InfluenceMappingAdapter().build_targets(influences)
    return ArbitrationEngine().build_packet(targets)
