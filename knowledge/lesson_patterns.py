"""Local-only experiments over explicit lessons. A forecast is never a note."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from datetime import datetime, timezone
from uuid import uuid4

from knowledge.operator_memory import normalized, split_key
from knowledge.prediction_engine import PredictionEngine
from knowledge.prediction_record import PredictionRecord
from memory.persistent import MemoryStore


def _candidates(notes):
    """Infer one missing field from agreeing peers with the same attribute.

    Count subjects, not revisions. Bound work on dense records and abstain
    if two different explanations disagree about a target.
    """
    rows = defaultdict(dict)
    for note in notes:
        subject, relation = split_key(note.concept)
        if relation:
            rows[normalized(subject)][normalized(relation)] = note
    if len(rows) > 512 or any(len(fields) > 16 for fields in rows.values()):
        return
    rules = defaultdict(lambda: defaultdict(list))
    for fields in rows.values():
        for key, condition in fields.items():
            for field, result in fields.items():
                if key != field:
                    rules[key, normalized(condition.definition)][field].append((condition, result))
    for fields in rows.values():
        possibilities = defaultdict(list)
        for key, subject in fields.items():
            value = normalized(subject.definition)
            for field, pairs in rules[key, value].items():
                if field in fields or len(pairs) < 2:
                    continue
                outcomes = {normalized(result.definition) for _, result in pairs}
                label, _ = split_key(subject.concept)
                _, relation = split_key(pairs[0][1].concept)
                target = f"{label} / {relation}"
                if len(outcomes) != 1 or len(target) > 100:
                    possibilities[target].append(None)
                    continue
                sources = [subject] + [record for pair in pairs for record in pair]
                possibilities[target].append((pairs[0][1].definition, sources, [key, value, field]))
        for target, choices in possibilities.items():
            if None in choices or len({normalized(x[0]) for x in choices}) != 1:
                continue
            expected, sources, rule = max(choices, key=lambda x: len(x[1]))
            yield target, expected, sources, rule


class LessonPatterns:
    """One falsifiable prediction per idle pass, validated by a later operator lesson."""

    MAX_OPEN = 8
    MAX_DAILY = 16

    def __init__(self, engine: PredictionEngine, experiences: MemoryStore):
        self.engine = engine
        self.experiences = experiences

    def reconcile(self, notes):
        records = [p for p in self.engine.latest() if p.status == "open"]
        if not records:
            return
        current = {n.concept_id for n in notes}
        by_title = {normalized(n.concept): n for n in notes}
        # Replay logged outcomes first in case a previous validation was interrupted.
        events = self.experiences.all()
        outcomes = [e for e in events if e.kind == "prediction_outcome"]
        order = {e.memory_id: i for i, e in enumerate(events)}
        issues = {e.memory_id: e.metadata["prediction_id"] for e in events
                  if e.kind == "prediction_issued" and e.source == "delta:curiosity"}
        processed = {e.metadata["prediction_id"] for e in outcomes}
        possible = {normalized(title): normalized(value) for title, value, _, _ in _candidates(notes)}
        expired = []
        for p in records:
            if p.prediction_id in processed:
                continue
            note = by_title.get(normalized(p.metadata["target"]))
            if not set(p.metadata["source_versions"]) <= current:
                expired.append(replace(p, status="expired", metadata={
                    **p.metadata, "expiry": "superseded premise"}))
                continue
            if not note:
                if possible.get(normalized(p.metadata["target"])) != normalized(p.expectation):
                    expired.append(replace(p, status="expired", metadata={
                        **p.metadata, "expiry": "peer agreement no longer holds"}))
                continue
            evidence = note.supporting_evidence
            if not evidence or set(evidence).intersection(p.metadata["source_evidence_ids"]):
                continue
            # A coarse wall clock can stamp consecutive records identically.
            # Prove order in the same journal, never by equality of timestamps.
            marker = p.metadata.get("issued_event")
            if (issues.get(marker) != p.prediction_id or
                    not all(order.get(e, -1) > order[marker] for e in evidence)):
                continue
            if datetime.now(timezone.utc).isoformat() <= p.created_at:
                # Keep it open for the next idle pass. The engine requires
                # an outcome timestamp strictly later than the prediction.
                continue
            outcome = "supported" if normalized(note.definition) == normalized(p.expectation) else "failed"
            outcomes.append(self.experiences.add(kind="prediction_outcome", source="tool:lesson_comparison",
                text=f"Later operator lesson {outcome} the forecast for {note.concept}.",
                metadata={"prediction_id": p.prediction_id, "outcome": outcome,
                          "validation_source": "later_operator_lesson", "lesson_id": note.concept_id,
                          "evidence_ids": evidence}))
        self.engine.add_all(expired)
        self.engine.validate_against_observations(outcomes)

    def experiment(self, notes):
        self.reconcile(notes)
        records = self.engine.latest()
        now = datetime.now(timezone.utc)
        pending = {normalized(p.metadata["target"]) for p in records if p.status == "open"}
        if len(pending) >= self.MAX_OPEN or sum(p.created_at[:10] == now.date().isoformat()
                                               for p in records) >= self.MAX_DAILY:
            return None
        history = defaultdict(list)
        for p in records:
            if self.engine.is_evaluated(p):
                history[tuple(p.metadata["rule"])].append(p.status)
        best = None
        for title, expected, sources, rule in _candidates(notes):
            if normalized(title) in pending:
                continue
            prior = history[tuple(rule)]
            # Independent of the number of times the same lesson was recalled.
            reliability = (1 + prior.count("supported")) / (2 + len(prior))
            score = (reliability, len(sources), normalized(title))
            if best is None or score > best[0]:
                best = score, title, expected, sources, rule
        if not best:
            return None
        score, title, expected, sources, rule = best
        prediction_id = str(uuid4())
        marker = self.experiences.add(kind="prediction_issued", source="delta:curiosity",
            text=f"What is {title}?", metadata={"prediction_id": prediction_id})
        prediction = PredictionRecord(
            prediction_id=prediction_id, created_at=marker.created_at,
            source_concept_id=sources[0].concept_id, expectation=expected, confidence=score[0],
            metadata={"policy": "peer_agreement_v1", "rule": rule, "target": title,
                      "issued_event": marker.memory_id,
                      "peer_count": (len(sources)-1)//2,
                      "source_versions": [note.concept_id for note in sources],
                      "source_evidence_ids": [item for note in sources for item in note.supporting_evidence]})
        self.engine.add_all([prediction])
        return prediction

    def summary(self):
        latest = self.engine.latest()
        # Blind the pending answers so the question cannot prime its own test.
        return {"metrics": self.engine.quality_metrics(),
                "open": [{"id": p.prediction_id, "title": p.metadata["target"],
                          "peers": p.metadata["peer_count"], "versions": p.metadata["source_versions"]}
                         for p in latest if p.status == "open"],
                "recent": [{"title": p.metadata["target"], "status": p.status,
                            "expected": p.expectation, "confidence": p.confidence}
                           for p in latest if self.engine.is_evaluated(p)][-5:]}
