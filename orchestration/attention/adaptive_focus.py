"""Feedback trains retrieval salience, never the truth of a memory."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import asdict, dataclass
from typing import Iterable

from engine.pfc_attention import FocusDecision, compete
from knowledge.operator_memory import address, normalized, split_key
from knowledge.semantic_record import SemanticKnowledgeRecord
from memory.persistent import MemoryRecord, MemoryStore
from memory.replay_recall.recall_query import RecallQuery
from memory.replay_recall.replay_recall_pipeline import RecallEntry, ReplayRecallPipeline


_STOP = frozenset("""
a an and are as at be can could do does for from give how i in is it its me my of on or
our please recall remind remember show tell that the this to was we what when where which
who with would you your about did know saved have has should need again
""".split())


def cues(text: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(x for x in re.findall(r"[^\W_]+", text.casefold())
                               if x not in _STOP and len(x) <= 64))[:64]


@dataclass(frozen=True)
class Selection:
    ranked: list[SemanticKnowledgeRecord]
    decision: FocusDecision | None
    lexical: dict[str, float]
    learned: dict[str, float]
    withheld: tuple[str, ...] = ()
    support: dict[str, list[str]] | None = None

    @property
    def winner(self) -> SemanticKnowledgeRecord | None:
        if self.decision and self.decision.winner:
            return next(r for r in self.ranked if r.concept_id == self.decision.winner)
        return None

    def trace(self) -> dict:
        return {"candidates": [r.concept_id for r in self.ranked],
                "lexical": self.lexical, "learned": self.learned, "withheld": list(self.withheld),
                "support": self.support or {}, "circuit": asdict(self.decision) if self.decision else None}


class Weights(dict):
    """Sparse connection values and explicit operator boundaries share a revision."""

    def __init__(self, values=(), boundaries=(), bindings=(), patterns=()):
        super().__init__(values)
        self.boundaries = list(boundaries)
        self.bindings = list(bindings)
        self.patterns = list(patterns)

    def copy(self):
        return Weights(self, self.boundaries, self.bindings, self.patterns)


class MemoryMap:
    """Derived address and sparse cue index, built from current versions only."""

    def __init__(self, records):
        self.current = {}
        self.keys = {}
        self.subjects = {}
        self.relations = {}
        self.by_title = {}
        self.by_cue = {}
        self.registry = {}
        for record in records:
            key = address(record)
            if key in self.current:
                raise ValueError("Conflicting current versions for the same memory.")
            self.current[key] = record
            self.by_title[normalized(record.concept)] = key
            words = set(cues(record.concept))
            self.keys[key] = words
            subject, relation = split_key(record.concept)
            if relation:
                self.subjects[key] = frozenset(cues(subject))
                self.relations[key] = frozenset(cues(relation))
            self.registry[key] = RecallEntry(key, {"cues": words})
            for token in words:
                self.by_cue.setdefault(token, set()).add(key)

    def matched_subjects(self, query):
        matches = {s for s in self.subjects.values() if s and s <= query}
        return {s for s in matches if not any(s < other for other in matches)}

    def explicit_address(self, question):
        text = normalized(question.strip(" ?.!"))
        if text in self.by_title:
            return self.by_title[text]
        # Preserve role order for structured keys even when the subject and
        # relation have identical token sets in another record.
        stripped = re.sub(r"^(?:(?:what|who|where) is|show me|tell me about) (?:the )?", "", text)
        if stripped in self.by_title:
            return self.by_title[stripped]
        relation, sep, subject = stripped.partition(" of ")
        if sep and " of " not in subject:
            return self.by_title.get(f"{subject} / {relation}")
        return None

    def _role_drive(self, query, weights, subjects):
        """Generalize a predicate only after independent subjects agree.

        A local correction takes precedence over transfer. Conflicting evidence
        blocks further transfer; no values are copied from the demonstrations.
        """
        if len(subjects) != 1:
            return {}
        subject, = subjects
        words = query - subject
        matches = [(key, required, source, gain) for key, required, source, gain
                   in getattr(weights, "bindings", ()) if key in self.relations and required <= words]
        if not matches:
            return {}
        longest = max(len(item[1]) for item in matches)
        matches = [m for m in matches if len(m[1]) == longest]
        direct = [m for m in matches if self.subjects[m[0]] == subject]
        evidence = direct or matches
        roles = {self.relations[m[0]] for m in evidence}
        if len(roles) != 1 or len({m[1] for m in evidence}) != 1:
            return {}
        if not direct and len({self.subjects[m[0]] for m in matches}) < 2:
            return {}
        role, = roles
        return {key: (min(m[3] for m in evidence), [m[2] for m in evidence])
                for key in self.relations if self.subjects[key] == subject and self.relations[key] == role}

    def activate(self, query, weights, question):
        exact = self.explicit_address(question)
        if exact is not None:
            yield 1.0, 0.0, self.current[exact], []
            return
        addresses = set()
        for token in query:
            addresses.update(self.by_cue.get(token, ()))
        fanout = Counter()
        for (token, key), value in weights.items():
            if key in self.current and value > 0:
                if token in query:
                    addresses.add(key)
                fanout[token] += 1
        subjects = self.matched_subjects(query)
        roles = self._role_drive(query, weights, subjects)
        patterns = {}
        for key, tokens, source in getattr(weights, "patterns", ()):
            patterns.setdefault(key, []).append((tokens, source))
        registry = [self.registry[key] for key in sorted(addresses)]
        suggestions = ReplayRecallPipeline().run(registry, RecallQuery(set(), False, frozenset(query)))
        pressures = {s.semantic_id: s.pressure for s in suggestions}
        # An entity definition cannot fill an unknown role. For nested keys
        # prefer a complete, more specific address over its proper subset.
        definitions = {key for key in addresses if key not in self.subjects
                       and self.keys[key] in subjects and self.keys[key] < query}
        addresses -= definitions
        literal = {key for key in addresses if self.keys[key] and self.keys[key] <= query}
        literal = {key for key in literal if not any(self.keys[key] < self.keys[other] for other in literal)}
        for key in sorted(addresses):
            if literal and key not in literal:
                continue
            relevance = pressures.get(key, 0.0)
            if key in self.subjects:
                if subjects and self.subjects[key] not in subjects:
                    continue
                if self.subjects[key] not in subjects or not self.relations[key] or not self.relations[key] <= query:
                    relevance = 0.0
            if literal:
                if relevance:
                    yield relevance, 0.0, self.current[key], []
                continue
            if key in roles:
                gain, support = roles[key]
                yield relevance, gain, self.current[key], support
                continue
            support = []
            if key in patterns:
                # A single training phrase does not identify which of its
                # words is distinctive. Require the phrase until contrastive
                # examples distinguish the shared cues from the unique ones.
                for tokens, source in patterns[key]:
                    unique = {t for t in tokens if fanout[t] == 1}
                    if tokens <= query or (unique and unique <= query):
                        support.append(source)
                if not support:
                    continue
            changes = [weights.get((token, key), 0.0) / max(1, fanout[token]) for token in sorted(query)]
            gain = max(-1.0, min(1.0, math.fsum(changes)))
            if relevance >= 0.56 or gain >= 0.16 or self.keys[key] <= query:
                yield relevance, gain, self.current[key], support


def select_memory(question: str, records: Iterable[SemanticKnowledgeRecord],
                  weights: Weights, *, mode: str = "neural") -> Selection:
    """Use only the question and current keys. Values and test labels are not inputs."""
    query = set(cues(question))
    candidates = []
    index = records if isinstance(records, MemoryMap) else MemoryMap(records)
    support = {}
    withheld = [key for key, required in getattr(weights, "boundaries", ())
                if required <= query and key in index.current]
    for relevance, gain, record, sources in index.activate(query, weights, question):
        if address(record) in withheld:
            continue
        drive = min(1.0, max(0.0, 0.72 * relevance + gain))
        if drive >= 0.16:
            candidates.append((drive, relevance, gain, record))
            if sources:
                support[record.concept_id] = sources
    candidates.sort(key=lambda x: (-x[0], x[3].concept.casefold()))
    candidates = candidates[:16]
    if not candidates:
        return Selection([], None, {}, {}, tuple(withheld))
    drives = {r.concept_id: d for d, _, _, r in candidates}
    if mode == "neural":
        decision = compete({r.concept_id: 0.72 * relevance for _, relevance, _, r in candidates},
                           learned={r.concept_id: gain for _, _, gain, r in candidates})
    elif mode == "linear":
        # Matched non-neural ablation: same input and weights, no recurrence.
        top = next(iter(drives))
        margin = max(drives.values()) - (list(drives.values()) + [0])[1]
        decision = FocusDecision(top if margin > 1e-9 else None, 0, drives, {}, margin, 0, 0)
    else:
        raise ValueError("unknown attention mode")
    ranked = sorted((item[3] for item in candidates),
                    key=lambda r: -decision.dominance[r.concept_id])
    return Selection(ranked, decision,
                     {r.concept_id: score for _, score, _, r in candidates},
                     {r.concept_id: gain for _, _, gain, r in candidates}, tuple(withheld),
                     {k: v for k, v in support.items() if k in drives})


class AdaptiveFocus:
    """Rebuild sparse synapses from append-only, operator-attributed decisions."""

    MAX_EXAMPLES = 128

    def __init__(self, journal: MemoryStore):
        self.journal = journal

    def state(self):
        active = {}
        for event in self.journal.all():
            if event.source != "operator":
                continue
            if event.kind in ("focus_feedback", "focus_boundary") and event.metadata["accepted"]:
                active[event.memory_id] = event
            elif event.kind == "focus_rollback":
                active.pop(event.metadata["target"], None)
        weights = Weights()
        for event in active.values():
            if event.kind == "focus_boundary":
                weights.boundaries.append((event.metadata["target"], frozenset(event.metadata["required"])))
                continue
            source = event.metadata["observation_id"]
            if event.metadata.get("role_cues"):
                weights.bindings.append((event.metadata["target"], frozenset(event.metadata["role_cues"]),
                                         source, event.metadata["strength"]))
            if event.metadata.get("pattern"):
                weights.patterns.append((event.metadata["target"], frozenset(event.metadata["pattern"]), source))
            for token, key, value in event.metadata["changes"]:
                if not math.isfinite(value) or abs(value) > 1:
                    raise ValueError("invalid attention weight")
                weights[token, key] = value
        return weights, list(active.values())

    def withhold(self, question, note, *, observation_id, reason):
        required = sorted(cues(question))
        if not required or not reason.strip() or len(reason) > 240:
            raise ValueError("Give a short reason for withholding this memory here.")
        weights, history = self.state()
        if (address(note), frozenset(required)) in weights.boundaries:
            raise ValueError("This context is already excluded.")
        if len(history) >= self.MAX_EXAMPLES:
            raise ValueError("Review the current updates before adding more.")
        return self.journal.add(kind="focus_boundary", text=question, metadata={
            "target": address(note), "version": note.concept_id, "observation_id": observation_id,
            "accepted": True, "required": required, "reason": reason.strip(),
            "policy": "operator_context_v1"})

    def rollback(self, expected: str) -> MemoryRecord:
        _, history = self.state()
        if not history or expected != history[-1].memory_id:
            raise ValueError("Only the most recent active update can be undone. Refresh first.")
        return self.journal.add(kind="focus_rollback", text="Undo last attention change",
                                metadata={"target": expected})

    def adapt(self, question: str, target: str, records: list[SemanticKnowledgeRecord],
              *, observation_id: str, check: str = "") -> MemoryRecord:
        """Try bounded alternatives in private copies. Replay old labels before committing."""
        current = {r.concept_id: r for r in records}
        if target not in current or not cues(question):
            raise ValueError("Choose a current memory and a question with meaningful words.")
        if check and (not cues(check) or set(cues(check)) == set(cues(question))):
            raise ValueError("Use a different question for the transfer check.")
        index = MemoryMap(records)
        version = target
        target = address(current[target])
        weights, history = self.state()
        if any(e.metadata["observation_id"] == observation_id for e in self.journal.all()
               if e.kind == "focus_feedback"):
            raise ValueError("This turn already has feedback.")
        probes = [(text, e.metadata["target"]) for e in history
                  if e.kind == "focus_feedback" and e.metadata["target"] in index.current
                  for text in (e.text, e.metadata.get("check")) if text]
        if len(history) >= self.MAX_EXAMPLES:
            raise ValueError("Replay budget full. Review existing attention updates first.")
        def predict(text: str, candidate: Weights):
            result = select_memory(text, index, candidate)
            return address(result.winner) if result.winner else None

        before = predict(question, weights)
        retained = [(text, key) for text, key in probes if predict(text, weights) == key]
        # Avoid boosting a shared project name across every query when a
        # distinctive cue exists. The operator label is never appended to text.
        tokens = cues(question)
        known = {cue for rec in records for cue in cues(rec.concept)}
        features = [cue for cue in tokens if cue not in known] or list(tokens)
        role_cues = []
        if target in index.subjects and index.matched_subjects(set(tokens)) == {index.subjects[target]}:
            role_cues = sorted(set(tokens) - index.subjects[target])
        trials = []
        accepted = False
        changes = []
        strength = 0.0
        reason = "already_selected" if before == target else "no_safe_improvement"
        if before != target:
            for step in (0.45, 0.65, 0.85):
                candidate = weights.copy()
                if role_cues:
                    candidate.bindings.append((target, frozenset(role_cues), observation_id, step))
                else:
                    candidate.patterns.append((target, frozenset(features), observation_id))
                    for cue in features:
                        for key, direction in ((target, 1), (before, -0.5)):
                            if key and (direction > 0 or weights.get((cue, key), 0) > 0):
                                candidate[cue, key] = max(-1.0, min(1.0, weights.get((cue, key), 0) +
                                                                  step * direction / math.sqrt(len(features))))
                hit = predict(question, candidate) == target
                lost = sum(predict(text, candidate) != key for text, key in retained) if hit else None
                trials.append({"step": step, "correct": hit, "regressions": lost})
                if hit and lost == 0:
                    # The optional independent check gates this candidate once.
                    # Do not search for another step size using its outcome.
                    if check and predict(check, candidate) != target:
                        reason = "transfer_failed"
                        break
                    changes = [[cue, key, value] for (cue, key), value in candidate.items()
                               if weights.get((cue, key)) != value]
                    strength = step
                    accepted, reason = True, "corrected_without_replay_loss"
                    break
        return self.journal.add(kind="focus_feedback", text=question, metadata={
            "observation_id": observation_id, "target": target, "version": version, "prior": before,
            "accepted": accepted, "reason": reason, "changes": changes, "trials": trials,
            "role_cues": role_cues, "pattern": [] if role_cues else features, "strength": strength,
            "replayed": len(retained), "check": check, "policy": "pfc_focus_v2",
        })
