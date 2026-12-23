"""Reproducible offline evaluation. Never opens the live Delta assistant store."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestration.attention.adaptive_focus import select_memory
from orchestration.runtime.assistant import DeltaAssistant


def evaluate_roles(seed, count):
    """Question words are randomized. Training entities never enter the test set."""
    rng = random.Random(seed)
    entities = [f"site{i}" for i in rng.sample(range(1000000), count+3)]
    roles = ["owner", "office", "budget"]
    cues = [f"word{i}" for i in rng.sample(range(1000000), len(roles))]
    with TemporaryDirectory(prefix="delta-role-test-") as root:
        app = DeltaAssistant(Path(root))
        for entity in entities[::2]:
            app.teach(entity, "Entity definition, not a field value")
        keys = {(e, r): app.teach(f"{e} / {r}", f"value{rng.randrange(10**9)}")
                for e in entities for r in roles}
        metrics = {}
        for n in range(3):
            if n:
                e = entities[n-1]
                for cue, role in zip(cues, roles):
                    turn = app.ask(f"{cue} {e}?")
                    if not app.feedback(turn["turn"], keys[e, role]["id"])["accepted"]:
                        raise AssertionError("role correction rejected")
            app = DeltaAssistant(Path(root))
            scores = Counter()
            for e in entities[2:-1]:
                for cue, role in zip(cues, roles):
                    answer = app.ask(f"Please {cue} {e} now?")
                    scores["held_out"] += 1
                    scores["correct"] += int(answer["trace"]["path"] == [keys[e, role]["id"]])
                    scores["wrong_answer"] += int(bool(answer["trace"]["path"]) and
                                                  answer["trace"]["path"] != [keys[e, role]["id"]])
                    scores["literal"] += int(app.ask(f"{role} of {e}?")["trace"]["path"] == [keys[e, role]["id"]])
                    for q in (f"{cue} unknown{e}?", f"{cue} {e} or {entities[-1]}?", f"unknown {e}?"):
                        scores["negative"] += 1
                        scores["false_recall"] += int(bool(app.ask(q)["trace"]["path"]))
            metrics[f"entities_taught_{n}"] = dict(scores)
        return metrics


def evaluate(seed=13, count=12):
    if not 4 <= count <= 32:
        raise ValueError("Use between 4 and 32 examples.")
    rng = random.Random(seed)
    with TemporaryDirectory(prefix="delta-assessment-") as root:
        app = DeltaAssistant(Path(root))
        indices = list(range(count))
        rng.shuffle(indices)
        keys = [f"Station {i} / coordinator" for i in indices]
        notes = [app.teach(key, f"Person {rng.randrange(1000000)}") for key in keys]
        # The randomly assigned aliases are never in the keys or the definitions.
        labels = [f"beacon{rng.randrange(10**8)}" for _ in keys]
        accepted = 0
        started = perf_counter()
        for label, note in zip(labels, notes):
            turn = app.ask(f"Who manages {label}?")
            accepted += app.feedback(turn["turn"], note["id"])["accepted"]
        elapsed = perf_counter() - started
        app = DeltaAssistant(Path(root))
        weights, updates = app.focus.state()
        records = app.notes.current()
        probes = []
        for label, key, note in zip(labels, keys, notes):
            probes.extend([
                ("retention", f"Who manages {label}?", note["id"]),
                ("transfer", f"Please find {label} for tomorrow.", note["id"]),
                ("literal", f"What is the {key}?", note["id"]),
                ("unrelated", f"Who manages stranger{rng.randrange(10**8)}?", None),
                ("unknown_entity", f"Station {rng.randrange(100,10000)} coordinator?", None),
            ])
        probes.extend(("ambiguous", f"{labels[i]} or {labels[(i+1) % count]}?", None)
                      for i in indices)
        results = {}
        for label, mode, state in (("fixed_neural", "neural", {}),
                                   ("adaptive_linear", "linear", weights),
                                   ("adaptive_neural", "neural", weights)):
            stats = Counter()
            start = perf_counter()
            for family, question, expected in probes:
                choice = select_memory(question, records, state, mode=mode)
                selected = choice.winner.concept_id if choice.winner else None
                stats[family] += int(selected == expected)
                stats["false_recall"] += int(selected is not None and selected != expected)
                stats["missed"] += int(selected is None and expected is not None)
            results[label] = {**stats, "ms": round(1000 * (perf_counter() - start), 1)}
        skills = Counter()
        for name, f in [("mean", lambda x, y: (x + y) / 2),
                        ("range", lambda x, y: x - y),
                        ("ratio", lambda x, y: (x - y) / y),
                        ("twice", lambda x, y: 2 * x * y)]:
            rows = [[x, y, f(x, y)] for x, y in [(2, 6), (3, 9), (7, 5), (11, 3)]]
            trial = app.train(name, rows[:-1], rows[-1])
            skills["accepted"] += int(trial["outcome"] == "accepted")
            restored = DeltaAssistant(Path(root))
            for _ in range(5):
                x, y = rng.randrange(-30, 40), rng.randrange(2, 30)
                answer = restored.ask(f"{name} {x}, {y}")
                skills["new_inputs_correct"] += int(answer["answer"] == f"{name}: {f(x,y):.12g}")
        return {"seed": seed, "per_family": count, "accepted": accepted,
                "restored_updates": len(updates), "weights": len(weights),
                "train_seconds": round(elapsed, 3), "retrieval": results, "skills": dict(skills),
                "role_transfer": evaluate_roles(seed, count)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=13)
    parser.add_argument("--count", type=int, default=12)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.seed, args.count), indent=2))
