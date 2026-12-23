from concurrent.futures import ThreadPoolExecutor
import json

import pytest

from orchestration.runtime.assistant import DeltaAssistant


def seed(app):
    for entity in ("Atlas", "Boreal"):
        app.teach(entity + " / class", "North")
        app.teach(entity + " / depot", "Gate 1")
    app.teach("Coda / class", "North")


def test_blind_idle_lesson_prediction_and_later_outcome(tmp_path):
    app = DeltaAssistant(tmp_path)
    seed(app)
    app.idle.fetch = lambda _: pytest.fail("private experiment reached the network")
    assert app.idle.tick() == "foreground"
    assert app.idle.tick(idle_seconds=0) == "local_prediction"
    restored = DeltaAssistant(tmp_path)
    assert restored.idle.tick(idle_seconds=0) == "disabled_or_exhausted"
    assert restored.ask("Coda depot?")["route"] == "knowledge_gap"
    state = restored.state()["research"]
    assert "Gate 1" not in json.dumps(state["experiments"])
    assert state["questions"][0]["title"] == "Coda / depot"
    assert state["questions"][0]["kind"] == "prediction"
    assert len(restored.notes.current()) == 5
    assert state["experiments"]["metrics"]["open"] == 1
    lesson = restored.teach("Coda / depot", "gate 1")
    app = DeltaAssistant(tmp_path)
    engine = app.patterns.engine
    pred, = engine.latest()
    assert pred.status == "supported" and pred.confidence == .5
    assert len(pred.metadata["source_versions"]) == 5
    assert len(engine.all()) == 2
    outcome, = [e for e in app.experiences.all() if e.kind == "prediction_outcome"]
    assert outcome.memory_id in pred.supporting_observations
    assert outcome.metadata["evidence_ids"] == lesson["evidence"]
    assert engine.quality_metrics()["accuracy"] == 1
    app.teach("Dune / class", "North")
    assert app.idle.tick(idle_seconds=0) == "local_prediction"
    assert engine.latest()[-1].confidence == pytest.approx(2/3)


def test_failed_forecast_prevents_peer_amplification_and_lowers_future_confidence(tmp_path):
    app = DeltaAssistant(tmp_path)
    seed(app)
    app.teach("Dune / class", "North")
    for _ in range(2):
        assert app.idle.tick(idle_seconds=0) == "local_prediction"
    lesson = app.teach("Coda / depot", "Gate 2")
    assert app.ask("Coda depot?")["answer"].endswith("Gate 2")
    assert sorted(p.status for p in app.patterns.engine.latest()) == ["expired", "failed"]
    assert app.idle.tick(idle_seconds=0) == "disabled_or_exhausted"
    app.teach("Coda / depot", "Gate 1", replaces=lesson["id"])
    assert app.idle.tick(idle_seconds=0) == "local_prediction"
    assert app.patterns.engine.latest()[-1].confidence == pytest.approx(1/3)
    assert app.patterns.engine.quality_metrics()["failed"] == 1
    assert len([e for e in app.experiences.all() if e.kind == "prediction_outcome"]) == 1


def test_changed_premise_is_not_a_failed_prediction(tmp_path):
    app = DeltaAssistant(tmp_path)
    seed(app)
    app.idle.tick(idle_seconds=0)
    source = next(n for n in app.notes.current() if n.concept == "Atlas / class")
    app.teach(source.concept, "West", replaces=source.concept_id)
    app.teach("Coda / depot", "Gate 2")
    prediction, = app.patterns.engine.latest()
    assert prediction.status == "expired"
    assert app.patterns.engine.quality_metrics()["evaluated"] == 0


def test_distinct_entities_and_actual_attribute_agreement_required(tmp_path):
    app = DeltaAssistant(tmp_path)
    app.teach("Atlas / class", "North")
    old = app.teach("Atlas / depot", "Gate 2")
    app.teach("Atlas / depot", "Gate 1", replaces=old["id"])
    app.teach("Coda / class", "North")
    app.teach("Boreal / class", "South")
    app.teach("Boreal / depot", "Gate 1")
    app.idle.tick(idle_seconds=0)
    assert not app.patterns.engine.all()


def test_pending_budget_deduplication_and_concurrent_idle_passes(tmp_path):
    app = DeltaAssistant(tmp_path)
    seed(app)
    for i in range(20):
        app.teach(f"Site{i} / class", "North")
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda _: app.idle.tick(idle_seconds=0), range(8)))
    for _ in range(12):
        app.idle.tick(idle_seconds=0)
    records = app.patterns.engine.all()
    assert len({r.metadata["target"] for r in records}) == len(records) == app.patterns.MAX_OPEN
