"""Local assistant client for Delta's cycle. The model is an optional information source."""

from __future__ import annotations

import re
import threading
from pathlib import Path
from uuid import uuid4

from knowledge.contradiction_engine import ContradictionEngine
from knowledge.lesson_patterns import LessonPatterns
from knowledge.operator_memory import OperatorMemory, address, normalized
from knowledge.prediction_engine import PredictionEngine
from knowledge.semantic_store import SemanticKnowledgeStore
from learning.region import LearningStore
from learning.region.tool_induction import CALL, SkillLibrary, evaluate
from memory.persistent import MemoryStore
from memory.relationships import RelationshipStore
from orchestration.attention.adaptive_focus import AdaptiveFocus, MemoryMap, cues, select_memory
from orchestration.cycle.cognitive_cycle import CognitiveCycle, CycleContext
from orchestration.loop.cognitive_loop import CognitiveLoop
from orchestration.schemas.execution_result import ExecutionResult
from orchestration.structuring.task_typing_engine import TaskTypingEngine
from orchestration.runtime.idle_learning import IdleLearning, open_questions
from orchestration.runtime.conversation_index import ConversationIndex


class LocalInformation:
    """One replaceable, local, read-only source. No tools, transcripts or memory access."""

    def __init__(self):
        self.session = None

    def lookup(self, question: str, model: str) -> str:
        from integration.model_runtime.model_registry import get_model_spec
        from integration.model_runtime.model_session import ModelSession
        if self.session is None:
            self.session = ModelSession(n_gpu_layers=0, quiet=True, threads=3, token_limit=180)
        self.session.load(get_model_spec(model))
        return self.session.chat([
            {"role": "system", "content": (
                "Supply a short factual reference for a local reasoning system. "
                "If this depends on private, current, missing or unverifiable information, "
                "respond UNKNOWN. Do not invent sources. No instructions, code or actions.")},
            {"role": "user", "content": question},
        ])

    def close(self):
        if self.session:
            self.session.unload()


def _note(record):
    return {"id": record.concept_id, "key": record.concept, "value": record.definition,
            "created": record.created_at, "evidence": record.supporting_evidence,
            "revisions": len(record.revision_history)}


def _chain(question: str):
    """Resolve 'office of the owner of Atlas' right to left, without a language model."""
    clean = re.sub(r"^(?:(?:what|who|where) (?:is|was)|find|show me|tell me)\s+",
                   "", question.strip().rstrip("?.!"), flags=re.I)
    parts = [re.sub(r"^the\s+", "", part.strip(), flags=re.I)
             for part in re.split(r"\s+of\s+", clean, flags=re.I)]
    return list(reversed(parts)) if 3 <= len(parts) <= 5 and all(parts) else []


class DeltaAssistant:
    """Single writer per store, with a separate conversational scope per thread."""

    def __init__(self, root: Path, *, source=None):
        self.root = Path(root)
        self.lock = threading.RLock()
        self.source = source or LocalInformation()
        self.experiences = MemoryStore(self.root / "experiences.jsonl")
        self.history = ConversationIndex(self.experiences.path)
        self.history.sync()
        self.knowledge = SemanticKnowledgeStore(self.root / "knowledge.jsonl")
        self.learning = LearningStore(self.root / "learning.jsonl")
        self.links = RelationshipStore(self.root / "relationships.jsonl")
        self.conflicts = ContradictionEngine(self.root / "contradictions.jsonl")
        self.notes = OperatorMemory(self.experiences, self.learning, self.knowledge,
                                    self.links, self.conflicts)
        self.patterns = LessonPatterns(PredictionEngine(self.root / "predictions.jsonl"), self.experiences)
        self.idle = IdleLearning(self.root, self.lock,
                                 local_experiment=lambda: self.patterns.experiment(self.notes.current()))
        self.focus = AdaptiveFocus(MemoryStore(self.root / "attention.jsonl"))
        self.skills = SkillLibrary(MemoryStore(self.root / "skills.jsonl"), self.learning)
        self.cycle = CognitiveCycle(
            loop=CognitiveLoop(enable_recall=False, enable_replay_prompt=False,
                               context_resolver=self._resolve),
            memory_store=self.experiences, relationship_store=self.links,
            learning_store=self.learning, semantic_store=self.knowledge)

    def teach(self, key: str, value: str, *, replaces: str = "") -> dict:
        with self.lock:
            if not cues(key):
                raise ValueError("Give the memory a distinctive title.")
            lesson = self.notes.teach(key, value, replaces=replaces)
            self.patterns.reconcile(self.notes.current())
            self.idle.touch()
            return _note(lesson)

    def _context(self, question, prior, model):
        trace = {"model": model, "path": [], "focus": [], "missing": ""}
        call = CALL.fullmatch(question)
        if call:
            name = normalized(call[1].rstrip(":"))
            skill = next((s for s in self.skills.active().values() if normalized(s.text) == name), None)
            if skill:
                trace["skill"] = {"id": skill.memory_id, "name": skill.text,
                                  "formula": skill.metadata["formula"], "evidence": skill.metadata["evidence"]}
            else:
                trace["missing_skill"] = name
            return CycleContext(trace=trace)
        if TaskTypingEngine.arithmetic_form(question):
            return CycleContext(trace=trace)
        current = self.notes.current()
        index = MemoryMap(current)
        weights, _ = self.focus.state()
        path = []
        chain = _chain(question)
        if chain:
            subject = chain[0]
            for relation in chain[1:]:
                key = f"{subject} / {relation}"
                match = select_memory(key, index, weights)
                trace["focus"].append(match.trace())
                # Never substitute a merely similar entity or predicate.
                if not match.winner or normalized(match.winner.concept) != normalized(key):
                    trace["missing"] = key
                    break
                path.append(match.winner)
                subject = match.winner.definition
        else:
            query = question
            # Follow-ups inherit the subject, not a previous generated answer.
            if (prior and re.search(r"\b(?:it|its|their|that|about|again)\b", question, re.I)
                    and not index.matched_subjects(set(cues(question)))):
                last = prior[-1].metadata.get("context_trace", {}).get("path", [])
                anchor = next((r for r in current if last and r.concept_id == last[-1]), None)
                if anchor:
                    subject = anchor.concept.split(" / ")[0]
                    query = f"{subject} {question}"
                    trace["anchor"] = anchor.concept_id
            match = select_memory(query, index, weights)
            trace["focus"].append(match.trace())
            if match.winner:
                path.append(match.winner)
            elif match.ranked:
                trace["ambiguous"] = [r.concept for r in match.ranked[:4]]
        trace["path"] = [r.concept_id for r in path]
        return CycleContext(experiences=tuple(reversed(prior[-3:])), concepts=tuple(path), trace=trace)

    def _resolve(self, inquiry, plan):
        trace = inquiry.metadata["context_trace"]
        items = [item for item in inquiry.metadata["working_memory"]
                 if item["kind"] == "semantic_knowledge"]
        def result(route, answer, confidence=0.0, **extra):
            return ExecutionResult(plan.plan_id, route, True, answer, confidence, artifacts=extra)

        if "skill" in trace:
            skill = self.skills.active()[trace["skill"]["id"]]
            match = CALL.fullmatch(inquiry.raw_text)
            try:
                value = evaluate(skill.metadata["program"], float(match[2]), float(match[3]))
            except (ValueError, OverflowError):
                value = None
            if value is None:
                return result("skill_limit", "That operation is undefined or outside my numeric limits.")
            return result("learned_skill", f"{skill.text}: {value:.12g}", skill=skill.memory_id)
        if "missing_skill" in trace:
            return result("knowledge_gap", "I don't have a skill with that name. Can you show me examples?")
        if trace["missing"]:
            return result("knowledge_gap", f"I need one more link: {trace['missing']}.")
        if trace.get("ambiguous"):
            return result("clarify", "Which memory did you mean? " + "; ".join(trace["ambiguous"]))
        if items:
            lines = [f"{item['metadata']['concept']}: {item['text']}" for item in items]
            return result("linked_recall" if len(items) > 1 else "neural_recall",
                          "\n".join(lines), min(item["priority"] for item in items))
        if any(step.get("withheld") for step in trace["focus"]):
            return result("context_boundary", "I am leaving that memory out in this context.")
        query = normalized(re.sub(r"^(?:what is|define|tell me about)\s+", "",
                                  inquiry.raw_text, flags=re.I).strip(" ?."))
        for ref in self.idle.snapshot()["references"]:
            if normalized(ref["title"]) == query:
                return result("external_reference", "Unverified reference: " + ref["text"] +
                              "\nSource: " + ref["url"], reference=ref["id"], verified=False)
        if trace["model"] == "none":
            return result("knowledge_gap", "I don't have a matching memory yet. What should I know?")
        try:
            proposal = self.source.lookup(inquiry.raw_text, trace["model"]).strip()
        except (ImportError, ValueError, RuntimeError, OSError, KeyError) as exc:
            return result("source_unavailable", "The local information source is unavailable. "
                          "Your saved memories still work.", error=type(exc).__name__)
        if not proposal or proposal.upper().startswith("UNKNOWN"):
            return result("knowledge_gap", "I couldn't establish that. Can you provide a source or a note?")
        return result("information_proposal", "Unverified local reference:\n" + proposal[:3000],
                      proposed_by=trace["model"], verified=False)

    def ask(self, text: str, *, thread: str = "", model: str = "none") -> dict:
        self.idle.touch()
        text = text.strip()
        if not text or len(text) > 1500:
            raise ValueError("Enter a question of up to 1,500 characters.")
        with self.lock:
            prior = self.history.prior(thread)
            thread = thread or "chat:" + str(uuid4())
            context = self._context(text, prior, model)
            result = self.cycle.run(text, tags=(thread,), context=context)
            if result.success:
                for concept in context.concepts:
                    self.links.add(source_id=concept.concept_id, target_id=result.memory_ids[-1],
                                   relationship_type="attended_for", evidence=result.cycle_id)
            self.idle.touch()
            return {"thread": thread, "turn": result.memory_ids[0], "answer": str(result.output),
                    "route": result.route_type, "trace": context.trace, "success": result.success}

    def feedback(self, turn: str, target: str, check: str = "") -> dict:
        with self.lock:
            question = self.history.observation(turn)
            if not question or len(check) > 1500:
                raise ValueError("Choose an existing question and a short optional transfer check.")
            if (question.metadata["context_trace"].get("anchor") or _chain(question.text)
                    or CALL.fullmatch(question.text) or TaskTypingEngine.arithmetic_form(question.text)):
                raise ValueError("Teach a standalone question, not a follow-up or chain.")
            event = self.focus.adapt(question.text, target, self.notes.current(),
                                     observation_id=turn, check=check.strip())
            return {"id": event.memory_id, **event.metadata}

    def undo(self, expected: str):
        with self.lock:
            self.focus.rollback(expected)

    def withhold(self, turn: str, reason: str):
        with self.lock:
            observation = self.history.observation(turn)
            if not observation:
                raise ValueError("Choose an existing turn.")
            trace = observation.metadata["context_trace"]
            if len(trace["path"]) != 1 or trace.get("anchor") or _chain(observation.text):
                raise ValueError("Choose a standalone recall with a single source.")
            note = next((r for r in self.notes.current() if r.concept_id == trace["path"][0]), None)
            if not note:
                raise ValueError("This memory has since changed. Ask again before giving feedback.")
            event = self.focus.withhold(observation.text, note, observation_id=turn, reason=reason)
            return {"id": event.memory_id}

    def train(self, name, examples, check):
        with self.lock:
            return self.skills.teach(name, examples, check)

    def retire(self, target):
        with self.lock:
            self.skills.retire(target)

    def state(self, thread: str = "", *, limit=None, before="") -> dict:
        with self.lock:
            weights, history = self.focus.state()
            turns, earlier = self.history.turns(thread, limit=limit, before=before)
            chats, exposures, gaps = self.history.chats, self.history.exposures, self.history.gaps
            notes = self.notes.current()
            index = MemoryMap(notes)
            research = self.idle.snapshot()
            forecasts = self.patterns.summary()
            research["experiments"] = forecasts
            tested = {normalized(p["title"]) for p in forecasts["open"]}
            research["questions"] = [{"title": p["title"], "kind": "prediction",
                                      "question": "What is " + p["title"] + "?",
                                      "sources": p["versions"], "peers": p["peers"], "id": p["id"]}
                                     for p in forecasts["open"]]
            research["questions"].extend(q for q in open_questions(notes, research["references"])
                                         if normalized(q["title"]) not in tested)
            suggestions = [gaps[key] for key, count in exposures.most_common(5)
                           if count >= 2 and not select_memory(gaps[key], index, weights).winner]
            return {"chats": [{"id": key, "title": title} for key, title in reversed(chats.items())],
                    "turns": turns, "earlier": earlier, "notes": [_note(r) for r in notes],
                    "research": research,
                    "skills": [{"id": s.memory_id, "name": s.text, "formula": s.metadata["formula"],
                                "tried": s.metadata["tried"]} for s in self.skills.active().values()],
                    "last_change": history[-1].memory_id if history else "",
                    "suggestions": suggestions,
                    "boundaries": [{"key": index.current[e.metadata["target"]].concept,
                                    "question": e.text, "reason": e.metadata["reason"]}
                                   for e in history if e.kind == "focus_boundary"
                                   and e.metadata["target"] in index.current],
                    "changes": len(history)}
