from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Iterable, List

from learning.region import LearningEngine, LearningStore
from knowledge import PredictionEngine, SemanticKnowledgeStore
from knowledge.semantic_record import SemanticKnowledgeRecord
from memory.persistent import MemoryRecord, MemoryStore
from memory.relationships import RelationshipStore
from memory.working_memory import WorkingMemoryContextBuilder
from orchestration.attention import AttentionService
from orchestration.cycle.cycle_result import CognitiveCycleResult, CycleStageRecord
from orchestration.loop.cognitive_loop import CognitiveLoop
from orchestration.reflection import ReflectionEngine


@dataclass(frozen=True)
class CycleContext:
    """A caller-scoped retrieval result. Empty sets are deliberate, never a global fallback."""

    experiences: tuple[MemoryRecord, ...] = ()
    concepts: tuple[SemanticKnowledgeRecord, ...] = ()
    trace: dict = field(default_factory=dict)


class CognitiveCycle:
    """
    First explicit Delta cognitive cycle.

    Current implemented stages:
    - observe
    - interpret/reason through the orchestration loop
    - store raw experience
    - record placeholders for relationship, consolidation, goals, attention,
      action, and reflection

    This creates a persistent organism-level loop without claiming that the
    later cognitive regions are complete.
    """

    def __init__(
        self,
        *,
        loop: CognitiveLoop,
        memory_store: MemoryStore,
        relationship_store: RelationshipStore | None = None,
        learning_store: LearningStore | None = None,
        semantic_store: SemanticKnowledgeStore | None = None,
        prediction_engine: PredictionEngine | None = None,
        attention_service: AttentionService | None = None,
        reflection_engine: ReflectionEngine | None = None,
        learning_engine: LearningEngine | None = None,
        working_memory_builder: WorkingMemoryContextBuilder | None = None,
    ) -> None:
        self._loop = loop
        self._memory_store = memory_store
        self._relationship_store = relationship_store
        self._learning_store = learning_store
        self._semantic_store = semantic_store
        self._prediction_engine = prediction_engine
        self._attention = attention_service or AttentionService()
        self._reflection = reflection_engine or ReflectionEngine()
        self._learning = learning_engine or LearningEngine()
        self._working_memory = working_memory_builder or WorkingMemoryContextBuilder()

    def run(
        self, prompt: str, *, tags: Iterable[str] = (), observation_source: str = "operator",
        context: CycleContext | None = None,
    ) -> CognitiveCycleResult:
        normalized_prompt = str(prompt).strip()
        if not normalized_prompt:
            raise ValueError("cycle prompt cannot be empty")

        cycle_id = str(uuid.uuid4())
        stages: List[CycleStageRecord] = []
        memory_ids: List[str] = []
        relationship_ids: List[str] = []
        learning_ids: List[str] = []

        stages.append(
            CycleStageRecord(
                stage="observe",
                summary="Captured cycle text input.",
                metadata={"input_length": len(normalized_prompt), "source": observation_source},
            )
        )

        # The current input is working context, not a prior repeated experience.
        recalled = (self._memory_store.recall(normalized_prompt, limit=8)
                    if context is None else context.experiences)
        scoped = {"context_trace": context.trace} if context is not None else {}
        observation = self._memory_store.add(
            text=normalized_prompt,
            kind="observation",
            source=observation_source,
            layer="experience",
            tags=("cycle", "observation", *tuple(tags)),
            metadata={"cycle_id": cycle_id, **scoped},
        )
        memory_ids.append(observation.memory_id)

        attended = self._attention.rank_memory(
            current_task=normalized_prompt,
            memories=recalled,
            limit=5,
        )
        stages.append(
            CycleStageRecord(
                stage="attend",
                summary="Ranked recalled memories for current task relevance.",
                metadata={
                    "candidate_count": len(recalled),
                    "attended_count": len(attended),
                    **scoped,
                    "top_items": [
                        {
                            "item_id": item.item_id,
                            "score": item.score,
                            "source": item.source,
                        }
                        for item in attended
                    ],
                },
            )
        )

        attended_context = [
            {
                "memory_id": item.item_id,
                "source": item.source,
                "text": item.text,
                "score": item.score,
                "factors": dict(item.factors),
                "metadata": dict(item.metadata),
            }
            for item in attended
        ]

        semantic_context = context.concepts if context is not None else (
            self._semantic_store.find_related(normalized_prompt)
            if self._semantic_store is not None
            else []
        )
        semantic_ids = {record.concept_id for record in semantic_context}
        prediction_context = []
        if self._prediction_engine is not None:
            prediction_context = [
                prediction
                for prediction in self._prediction_engine.latest()
                if prediction.status == "open"
                and (
                    (not semantic_ids and context is None)
                    or prediction.source_concept_id in semantic_ids
                )
            ][:5]

        working_memory = self._working_memory.build(
            cycle_id=cycle_id,
            observation=normalized_prompt,
            attended_context=attended_context,
            semantic_knowledge=semantic_context,
            predictions=prediction_context,
            observation_source=observation_source,
        )
        stages.append(
            CycleStageRecord(
                stage="working_memory",
                summary="Assembled per-cycle working memory context.",
                metadata=working_memory.summary(),
            )
        )

        result = self._loop.run(
            {
                "question": normalized_prompt,
                "cycle_id": cycle_id,
                "attended_context": attended_context,
                "working_memory": working_memory.as_advisory_payload(),
                **scoped,
            }
        )
        execution = result["result"]
        task_type = result["task_type"]

        stages.append(
            CycleStageRecord(
                stage="interpret_reason",
                summary="Ran prompt through orchestration with attended context as advisory metadata.",
                metadata={
                    "task_type": task_type.value,
                    "route_type": execution.route_type,
                    "success": execution.success,
                    "confidence": execution.confidence,
                    "attended_context_count": len(attended_context),
                    "working_memory_item_count": len(working_memory.items),
                },
            )
        )

        if execution.success or context is not None:
            output_record = self._memory_store.add(
                text=str(execution.output),
                kind="orchestration_output" if execution.success else "orchestration_failure",
                source=f"delta:{execution.route_type}",
                layer="experience",
                confidence=float(execution.confidence) if execution.success else 0.0,
                tags=("cycle", "output" if execution.success else "failure", execution.route_type, *tuple(tags)),
                metadata={
                    "cycle_id": cycle_id,
                    "prompt_memory_id": observation.memory_id,
                    "prompt": normalized_prompt,
                    **scoped,
                    "artifacts": dict(execution.artifacts),
                },
            )
            memory_ids.append(output_record.memory_id)

            if execution.success and self._relationship_store is not None:
                relationship = self._relationship_store.add(
                    source_id=observation.memory_id,
                    target_id=output_record.memory_id,
                    relationship_type="temporal_sequence",
                    confidence=float(execution.confidence),
                    evidence="Cycle output followed cycle observation.",
                    metadata={"cycle_id": cycle_id},
                )
                relationship_ids.append(relationship.relationship_id)

        stages.extend(
            [
                CycleStageRecord(
                    stage="form_relationships",
                    summary="Recorded direct temporal relationship for this cycle.",
                    metadata={
                        "relationship_count": len(relationship_ids),
                        "relationship_ids": list(relationship_ids),
                    },
                ),
                CycleStageRecord(
                    stage="plan",
                    summary="Deferred: proposal planning is performed by the runtime agency stage.",
                    metadata={"status": "pending"},
                ),
                CycleStageRecord(
                    stage="act",
                    summary="Current action is limited to returning the orchestration result.",
                    metadata={"status": "bounded"},
                ),
                CycleStageRecord(
                    stage="evaluate",
                    summary="Evaluated execution success and confidence.",
                    metadata={
                        "success": bool(execution.success),
                        "confidence": float(execution.confidence),
                    },
                ),
            ]
        )

        reflection = self._reflection.reflect(
            prompt=normalized_prompt,
            output=str(execution.output),
            success=bool(execution.success),
            attended_items=attended,
            memory_ids=memory_ids,
            working_memory_summary=working_memory.summary(),
        )
        stages.append(
            CycleStageRecord(
                stage="reflect",
                summary="Generated structured reflection for this cycle.",
                metadata={
                    "learned": reflection.learned,
                    "repeated": reflection.repeated,
                    "surprises": reflection.surprises,
                    "conflicts": reflection.conflicts,
                    "consolidation_candidates": reflection.consolidation_candidates,
                    "reflection_metadata": reflection.metadata,
                },
            )
        )

        learning_record = self._learning.learn(
            cycle_id=cycle_id,
            prompt=normalized_prompt,
            output=str(execution.output),
            success=bool(execution.success),
            attended_items=attended,
            reflection=reflection,
        )
        if self._learning_store is not None:
            self._learning_store.add(learning_record)
        learning_ids.append(learning_record.learning_id)
        stages.append(
            CycleStageRecord(
                stage="learn",
                summary="Generated structured non-authoritative learning output.",
                metadata={
                    "learning_id": learning_record.learning_id,
                    "semantic_candidate_count": len(
                        learning_record.semantic_candidates
                    ),
                    "confidence_update_count": len(
                        learning_record.confidence_updates
                    ),
                    "question_count": len(learning_record.questions),
                    "goal_candidate_count": len(learning_record.goal_candidates),
                    "stored": self._learning_store is not None,
                },
            )
        )
        stages.extend(
            [
                CycleStageRecord(
                    stage="consolidate_knowledge",
                    summary="Deferred: semantic consolidation is performed by the bounded runtime.",
                    metadata={
                        "status": "pending",
                        "learning_id": learning_record.learning_id,
                    },
                ),
                CycleStageRecord(
                    stage="update_goals",
                    summary="Deferred: automatic goal revision is not implemented.",
                    metadata={
                        "status": "pending",
                        "goal_candidate_count": len(learning_record.goal_candidates),
                    },
                ),
            ]
        )

        return CognitiveCycleResult(
            cycle_id=cycle_id,
            prompt=normalized_prompt,
            output=execution.output,
            route_type=execution.route_type,
            success=bool(execution.success),
            confidence=float(execution.confidence),
            memory_ids=memory_ids,
            relationship_ids=relationship_ids,
            learning_ids=learning_ids,
            stages=stages,
        )
