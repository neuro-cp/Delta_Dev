"""Timed, disposable, model-free continuity and growth experiment."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory
import time
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orchestration.runtime.assistant import DeltaAssistant


def fingerprint():
    return {name: sha256((ROOT / name).read_bytes()).hexdigest()[:16] for name in (
        "orchestration/runtime/assistant.py", "engine/pfc_attention.py",
        "orchestration/attention/adaptive_focus.py", "knowledge/operator_memory.py",
        "learning/region/tool_induction.py")}


def run(seconds, ticks):
    if not 0 <= seconds <= 7200 or not 12 <= ticks <= 1000:
        raise ValueError("Use 12 to 1000 ticks over at most two hours.")
    baseline = fingerprint()
    print(json.dumps({"sources": baseline}), flush=True)
    with TemporaryDirectory(prefix="delta-soak-") as directory:
        root = Path(directory)
        app = DeltaAssistant(root)
        notes = [app.teach(f"Project {i} / depot", f"Gate {i}") for i in range(6)]
        for i, note in enumerate(notes):
            query = app.ask(f"Transport{i}")
            app.feedback(query["turn"], note["id"])
        app.train("midpoint", [[2, 6, 4], [3, 9, 6], [7, 5, 6]], [11, 3, 7])
        thread = ""
        results = Counter()
        times = []
        tracemalloc.start()
        started = time.monotonic()
        for tick in range(ticks):
            due = started + tick * seconds / (ticks - 1)
            time.sleep(max(0.0, due - time.monotonic()))
            tick_start = time.monotonic()
            if tick and tick % 10 == 0:
                app = DeltaAssistant(root)
                results["instance_reloads"] += 1
            if tick and tick % 15 == 0:
                i = (tick // 15 - 1) % len(notes)
                notes[i] = app.teach(notes[i]["key"], f"Gate {tick}", replaces=notes[i]["id"])
                results["revisions"] += 1
            note = notes[tick % len(notes)]
            family = tick % 5
            q, expected = (
                (f"Which Transport{tick % 6}?", note["key"] + ": " + note["value"]),
                (f"midpoint {tick}, {tick+2}", f"midpoint: {tick+1}"),
                ("What is " + note["key"] + "?", note["key"] + ": " + note["value"]),
                (f"Project {tick+1000} depot?", None),
                (f"What is {tick} + 4?", str(tick+4)),
            )[family]
            reply = app.ask(q, thread=thread)
            thread = reply["thread"]
            passed = reply["answer"] == expected if expected else reply["route"] == "knowledge_gap"
            results["correct" if passed else "incorrect"] += 1
            results[reply["route"]] += 1
            times.append((time.monotonic() - tick_start) * 1000)
            if tick % 10 == 0 or tick + 1 == ticks:
                state = app.state(thread)
                current, peak = tracemalloc.get_traced_memory()
                print(json.dumps({"ticks": tick+1, "seconds": round(time.monotonic()-started, 2),
                    "results": dict(results), "turns": len(state["turns"]), "notes": len(state["notes"]),
                    "weights": len(app.focus.state()[0]), "skills": len(state["skills"]),
                    "stored_bytes": sum(p.stat().st_size for p in root.glob("*.jsonl")),
                    "python_traced_bytes": current, "peak_traced_bytes": peak,
                    "median_ms": round(median(times), 2), "max_ms": round(max(times), 2)}), flush=True)
        tracemalloc.stop()
        print(json.dumps({"files_changed_during_run": [k for k, v in fingerprint().items()
                                                      if baseline[k] != v]}), flush=True)
        return 1 if results["incorrect"] else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--ticks", type=int, default=20)
    args = parser.parse_args()
    raise SystemExit(run(args.seconds, args.ticks))
