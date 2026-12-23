"""Explicit operator lessons, scoped separately from general world knowledge."""

from __future__ import annotations

from dataclasses import replace
from uuid import uuid4

from knowledge.contradiction_engine import ContradictionEngine
from knowledge.contradiction_record import ContradictionRecord
from knowledge.justification_engine import KnowledgeJustificationEngine
from knowledge.semantic_record import SemanticKnowledgeRecord
from knowledge.semantic_store import SemanticKnowledgeStore
from learning.region import LearningRecord, LearningStore, SemanticCandidate
from memory.persistent import MemoryStore
from memory.relationships import RelationshipStore


def normalized(text: str) -> str:
    return " ".join(text.casefold().split())


def address(record: SemanticKnowledgeRecord) -> str:
    """Stable identity of a single operator-defined slot, not of its value."""
    return record.metadata.get("address") or (record.revision_history or [record.concept_id])[0]


def split_key(key: str) -> tuple[str, str]:
    subject, sep, relation = key.partition(" / ")
    return (subject, relation) if sep else (key, "")


class OperatorMemory:
    """Only an explicit operator submission may supply a key and a replacement."""

    def __init__(self, experiences: MemoryStore, learning: LearningStore,
                 knowledge: SemanticKnowledgeStore, links: RelationshipStore,
                 conflicts: ContradictionEngine):
        self.experiences = experiences
        self.learning = learning
        self.knowledge = knowledge
        self.links = links
        self.conflicts = conflicts

    def current(self) -> list[SemanticKnowledgeRecord]:
        return [r for r in self.knowledge.latest() if r.metadata.get("scope") == "operator_note"]

    def teach(self, key: str, value: str, *, replaces: str = "") -> SemanticKnowledgeRecord:
        key, value = " ".join(key.split()), value.strip()
        if not key or not value or len(key) > 100 or len(value) > 1000:
            raise ValueError("Give the memory a short title and a note of up to 1,000 characters.")
        current = [r for r in self.current() if normalized(r.concept) == normalized(key)]
        if len(current) > 1:
            raise ValueError("Multiple active versions. Inspect the store before revising.")
        old = current[0] if current else None
        if replaces and (not old or old.concept_id != replaces):
            raise ValueError("This memory has changed. Reopen it before editing.")
        if old and old.definition == value:
            return old
        if old and not replaces:
            raise ValueError("This title already exists. Edit the current memory to replace it.")
        cycle_id = str(uuid4())
        evidence = self.experiences.add(
            kind="operator_lesson", text=value, source="operator",
            metadata={"cycle_id": cycle_id, "concept": key, "replaces": replaces})
        candidate = SemanticCandidate(
            text=value, evidence_memory_ids=[evidence.memory_id], confidence=0.0,
            rationale="Explicit operator note, not independently verified", kind="operator_note")
        proposal = self.learning.add(LearningRecord(
            learning_id=str(uuid4()), created_at=evidence.created_at, cycle_id=cycle_id,
            semantic_candidates=[candidate], metadata={"key": key, "replaces": replaces}))
        return self._consolidate(proposal, old)

    def _consolidate(self, proposal: LearningRecord, old: SemanticKnowledgeRecord | None):
        candidate = proposal.semantic_candidates[0]
        version = str(uuid4())
        subject, relation = split_key(proposal.metadata["key"])
        record = SemanticKnowledgeRecord(
            concept_id=version, created_at=proposal.created_at, updated_at=proposal.created_at,
            concept=proposal.metadata["key"], definition=candidate.text, confidence=0,
            supporting_evidence=candidate.evidence_memory_ids,
            creation_source=f"learning:{proposal.learning_id}",
            revision_history=[*old.revision_history, old.concept_id] if old else [],
            metadata={"scope": "operator_note", "cycle_id": proposal.cycle_id,
                      "address": address(old) if old else version, "subject": subject, "relation": relation,
                      "previous_concept_id": proposal.metadata["replaces"]})
        justification = KnowledgeJustificationEngine().derive(record)
        record = replace(record, confidence=justification.confidence,
                         metadata={**record.metadata, "justification": justification.to_metadata()})
        if old:
            # Persist the supersession and evidence together. The revision
            # history remains authoritative even if a secondary index is lost.
            conflict = ContradictionRecord(
                contradiction_id=str(uuid4()), created_at=proposal.created_at,
                claim_a_id=old.concept_id, claim_b_id=record.concept_id,
                reason="Operator replaced a value under the same key", severity=0.5,
                metadata={"cycle_id": proposal.cycle_id})
            record = replace(record, metadata={**record.metadata,
                                               "contradiction_id": conflict.contradiction_id})
        self.knowledge.add(record)
        self.links.add(source_id=candidate.evidence_memory_ids[0], target_id=record.concept_id,
                       relationship_type="supports", evidence=candidate.rationale)
        if old:
            self.conflicts.add_all([conflict])
            self.conflicts.resolve(conflict, resolution="operator_superseded",
                                   evidence_ids=candidate.evidence_memory_ids,
                                   rationale="Explicit edit of the displayed version")
            self.links.add(source_id=old.concept_id, target_id=record.concept_id,
                           relationship_type="superseded_by", evidence=proposal.learning_id)
        return record
