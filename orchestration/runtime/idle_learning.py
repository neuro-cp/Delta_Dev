"""Bounded curiosity over operator-approved public titles, never raw conversations."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from hashlib import sha256
import json
import re
from threading import Event, Lock, Thread
from time import monotonic
from urllib.parse import quote

from memory.persistent import MemoryStore
from knowledge.bootstrap import FOUNDATIONAL_CONCEPTS
from knowledge.operator_memory import normalized, split_key
from orchestration.runtime.curiosity_pressure import make_pressure, score_question_value
from orchestration.runtime import rc8_governed_external_retrieval as rc8


# A vocabulary, not assertions. Never derive network destinations, parameters
# or arbitrary follow-up strings from private notes or source instructions.
PUBLIC_VOCABULARY = frozenset(item.concept for item in FOUNDATIONAL_CONCEPTS) | frozenset("""
acceleration algebra algorithm angle area astronomy calculus chemistry computation
conservation correlation density distance energy entropy equation experiment force
frequency friction geometry gravity hypothesis inference information inertia intelligence
light logic mass mathematics measurement memory momentum motion observation optics
physics pressure probability reasoning relativity representation science sound space
speed statistics temperature theory uncertainty velocity volume wave
""".split())


def next_public_topic(references, covered):
    """One source-bound, one-hop extension per directly authorized public topic."""
    candidates = []
    for ref in references:
        if ref.get("parent") or ref["id"] in covered:
            continue
        words = re.findall(r"[a-z]+", ref["text"].casefold())
        for term in PUBLIC_VOCABULARY:
            count = words.count(term)
            if not count or term in covered:
                continue
            pressure = make_pressure(source_owner="public_reference", source_record_ids=[ref["id"]],
                thread_id=term, reason_code="unexplored_public_term",
                uncertainty=f"How does {term} relate to {ref['title']}?",
                expected_information_gain=min(3, count), urgency=1, operator_relevance=1)
            candidates.append({"title": public_title(term), "parent": ref["id"],
                               "question": pressure.uncertainty, "score": score_question_value(pressure)})
    return min(candidates, key=lambda c: (-c["score"], c["title"]), default=None)


def public_title(text):
    text = " ".join(text.split())
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 ()'-]{1,71}", text) or len(text.split()) > 7:
        raise ValueError("Choose a short public topic, not a URL, file, or private question.")
    return text[0].upper() + text[1:]


def public_summary(title):
    """Single public reference. RC8 enforces method, host, size, timeout and no redirects."""
    title = public_title(title)
    locator = "https://en.wikipedia.org/api/rest_v1/page/summary/" + quote(title.replace(" ", "_"), safe="")
    base = rc8.build_retrieval_policy()
    policy = replace(base,
        domain_policy=rc8.DomainPolicy(("en.wikipedia.org",), base.domain_policy.denylist, False),
        content_type_policy=rc8.ContentTypePolicy(("application/json",), base.content_type_policy.blocked_content_types),
        budget=replace(base.budget, max_requests=1, max_sources=1, max_bytes=32000, max_redirects=0))
    request = rc8.ExternalRetrievalRequest(rc8.stable_id(locator), locator, operator_approved=True,
                                           max_sources=1, purpose="public concept reference")
    result = rc8.execute_bounded_retrieval(request, policy=policy,
                                           json_text_fields=("type", "extract", "timestamp"),
                                           env={rc8.RC8_RETRIEVAL_ENABLED_ENV: "true"})
    if not result.bundle or not result.bundle.quality[0].usable:
        raise ValueError(result.failure_state or "No usable source")
    source = result.bundle.sources[0]
    data = json.loads(source.sanitized_text)
    if not isinstance(data, dict) or data.get("type") == "disambiguation":
        raise ValueError("Ambiguous reference")
    text = " ".join(str(data.get("extract", "")).split())
    if not text or rc8.detect_hostile_content(text):
        raise ValueError("Reference excluded")
    return {"title": title, "text": text[:1200], "source": source.source_id,
            "url": "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_"), safe=""),
            "digest": sha256(text.encode()).hexdigest(), "revision": str(data.get("timestamp", ""))[:40]}


def open_questions(notes, references):
    """Discover missing edges and missing definitions, without sending private text."""
    known = {normalized(n.concept) for n in notes}
    known.update(normalized(ref["title"]) for ref in references)
    grouped = {}
    for note in notes:
        subject, relation = split_key(note.concept)
        if relation:
            grouped.setdefault(subject, {})[relation] = note
    questions = {}
    for note in notes:
        subject, relation = split_key(note.concept)
        # Explicit links are strong signals. Short values are tentative
        # candidates only; a string does not by itself prove a fact.
        targets = re.findall(r"\[\[([^\[\]\n]{2,72})\]\]", note.definition)
        if relation and not targets and re.fullmatch(r"[^\W\d_][\w '-]{1,55}", note.definition):
            targets.append(note.definition)
        for target in targets:
            label = normalized(target)
            if label in known or label == normalized(subject):
                continue
            refs = questions.setdefault(label, {"title": target, "sources": [], "kind": "definition"})
            refs["sources"].append(note.concept_id)
    # Compare the schema of sibling entities instead of assuming missing
    # fields are false. Only infer a question when another field is shared.
    for subject, fields in grouped.items():
        for other, siblings in grouped.items():
            if subject == other or not fields.keys() & siblings.keys():
                continue
            for missing in siblings.keys() - fields.keys():
                title = subject + " / " + missing
                label = normalized(title)
                if label not in known:
                    questions.setdefault(label, {"title": title, "kind": "relationship",
                        "sources": [next(iter(fields.values())).concept_id, siblings[missing].concept_id]})
    ranked = []
    for key, item in questions.items():
        pressure = make_pressure(source_owner="operator_note", source_record_ids=item["sources"],
            thread_id=key, reason_code="missing_" + item["kind"],
            uncertainty="What is " + item["title"] + "?", expected_information_gain=min(3, len(item["sources"])),
            urgency=1, operator_relevance=2)
        ranked.append({**item, "id": pressure.pressure_id, "question": pressure.uncertainty,
                       "score": score_question_value(pressure)})
    return sorted(ranked, key=lambda item: (-item["score"], item["title"]))[:12]


class IdleLearning:
    """A source-bound agenda rebuilt from the journal. No code or action authority."""

    DAILY_LIMIT = 8
    def __init__(self, root, lock, *, fetch=public_summary, local_experiment=None):
        self.log = MemoryStore(root / "curiosity.jsonl")
        self.lock = lock
        self.fetch = fetch
        self.local_experiment = local_experiment
        self.inflight = Lock()
        self.halt = Event()
        self.last_use = monotonic()
        self.last_request = None
        self.thread = None

    def touch(self):
        self.last_use = monotonic()

    def set_enabled(self, enabled):
        if type(enabled) is not bool:
            raise ValueError("Expected an on/off choice.")
        with self.lock:
            if enabled != self.snapshot()["enabled"]:
                self.log.add(kind="research_setting", text="Idle public research", metadata={"enabled": enabled})

    def approve(self, title):
        title = public_title(title)
        with self.lock:
            if any(e.kind == "public_topic" and e.text.casefold() == title.casefold() for e in self.log.all()):
                return
            self.log.add(kind="public_topic", text=title)

    def snapshot(self):
        with self.lock:
            events = self.log.all()
        enabled, topics, attempts, references, failed = False, {}, {}, [], []
        parents = {}
        today = datetime.now(timezone.utc).date().isoformat()
        used = 0
        for event in events:
            if event.kind == "research_setting" and event.source == "operator":
                enabled = event.metadata["enabled"] is True
            if event.kind == "public_topic" and event.source == "operator":
                topics[event.memory_id] = event.text
            if event.kind == "follow_up" and event.source == "delta:curiosity":
                topics[event.memory_id] = event.text
                parents[event.memory_id] = event.metadata["parent"]
            if event.kind == "research_attempt":
                attempts[event.metadata["topic_id"]] = event
                used += int(event.created_at[:10] == today)
            if event.kind == "public_reference":
                references.append({"id": event.memory_id, "text": event.text,
                                   "retrieved": event.created_at, **event.metadata})
            if event.kind == "research_failure":
                failed.append(event.metadata)
        done = {r["topic_id"] for r in references}
        agenda = []
        for key, title in topics.items():
            if key in done:
                continue
            prior = attempts.get(key)
            pressure = make_pressure(source_owner="operator_public_topic",
                source_record_ids=[key], thread_id="idle", reason_code="missing_definition",
                uncertainty=f"What is {title}?", expected_information_gain=2, urgency=1,
                operator_relevance=3, proposed_bounded_next_action="one_public_summary")
            agenda.append({"id": key, "title": title, "question": pressure.uncertainty,
                           "parent": parents.get(key),
                           "score": score_question_value(pressure, duplicate_risk=int(bool(prior))),
                           "waiting": bool(prior and prior.created_at[:10] == today)})
        extension = next_public_topic(references, set(parents.values()) | {t.casefold() for t in topics.values()})
        return {"enabled": enabled, "pending": sorted(agenda, key=lambda x: -x["score"]),
                "extension": extension, "worker_stopped": self.halt.is_set(),
                "references": references, "failed": failed[-5:],
                "remaining": max(0, self.DAILY_LIMIT-used)}

    def tick(self, *, idle_seconds=60, request_interval=60):
        if not self.inflight.acquire(blocking=False):
            return "occupied"
        try:
            with self.lock:
                if self.halt.is_set() or monotonic() - self.last_use < idle_seconds:
                    return "foreground"
                local = self.local_experiment() if self.local_experiment else None
                state = self.snapshot()
                if not state["enabled"] or not state["remaining"]:
                    return "local_prediction" if local else "disabled_or_exhausted"
                if self.last_request is not None and monotonic() - self.last_request < request_interval:
                    return "throttled"
                topic = next((task for task in state["pending"] if not task["waiting"]), None)
                if not topic and state["extension"]:
                    topic = state["extension"]
                    proposal = self.log.add(kind="follow_up", source="delta:curiosity", text=topic["title"],
                                            metadata={"parent": topic["parent"], "question": topic["question"]})
                    topic["id"] = proposal.memory_id
                if not topic:
                    return "local_prediction" if local else "nothing_pending"
                self.log.add(kind="research_attempt", source="delta:curiosity", text=topic["question"],
                             metadata={"topic_id": topic["id"], "score": topic["score"]})
                self.last_request = monotonic()
            # Never hold the foreground lock during network I/O.
            try:
                result = self.fetch(topic["title"])
                text = result["text"]
                if not isinstance(text, str) or not text.strip() or rc8.detect_hostile_content(text):
                    raise ValueError("Unusable reference")
            except Exception as exc:
                with self.lock:
                    self.log.add(kind="research_failure", source="delta:curiosity", text=topic["title"],
                                 metadata={"topic_id": topic["id"], "title": topic["title"],
                                           "error": type(exc).__name__})
                return "failed"
            with self.lock:
                if self.halt.is_set() or not self.snapshot()["enabled"]:
                    return "cancelled"
                meta = {k: result[k] for k in ("title", "source", "url", "digest", "revision")}
                self.log.add(kind="public_reference", source="external:wikipedia", text=text,
                             metadata={**meta, "topic_id": topic["id"], "verified": False,
                                       "parent": topic["parent"], "question": topic["question"]})
            return "reference"
        finally:
            self.inflight.release()

    def start(self):
        if self.thread is not None:
            return
        def worker():
            while not self.halt.wait(15):
                try:
                    self.tick()
                except (OSError, ValueError, KeyError):
                    # Do not retry writes against a damaged journal.
                    self.halt.set()
        self.thread = Thread(target=worker, name="delta-idle", daemon=True)
        self.thread.start()

    def close(self):
        self.halt.set()
        if self.thread:
            self.thread.join(timeout=10)
