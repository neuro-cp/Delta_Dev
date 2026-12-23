"""Induce bounded numerical tool compositions from demonstrations, never code."""

from __future__ import annotations

import itertools
import math
import operator
import re
from dataclasses import dataclass
from uuid import uuid4

from learning.region import LearningRecord, LearningStore
from memory.persistent import MemoryStore


TOOLS = {"add": operator.add, "subtract": operator.sub, "multiply": operator.mul,
         "divide": operator.truediv, "min": min, "max": max}
INPUTS = ("x", "y", "2")
NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)"
CALL = re.compile(rf"(.+?)\s*:?\s+({NUMBER})\s*,\s*({NUMBER})\s*\??")
PROBES = ((2, 3), (5, -4), (-7, 2), (0, 1), (0.75, 0.25), (3, 0), (-2, -5))


def _measure(value) -> float:
    if type(value) not in (float, int) or not math.isfinite(value) or abs(value) > 1e12:
        raise ValueError("Use finite numbers up to one trillion.")
    return float(value)


def evaluate(program, x: float, y: float) -> float | None:
    """Apply at most two allowlisted operations to scalars in isolated registers."""
    if not 1 <= len(program) <= 2:
        raise ValueError("Invalid skill size.")
    registers = {"x": _measure(x), "y": _measure(y), "2": 2.0}
    for name, left, right in program:
        if name not in TOOLS or left not in registers or right not in registers:
            raise ValueError("Unknown operation or input.")
        try:
            registers["result"] = _measure(TOOLS[name](registers[left], registers[right]))
        except (ValueError, ZeroDivisionError):
            return None
    return registers["result"]


def describe(program) -> str:
    text = ""
    for name, left, right in program:
        text = f"{name}({text if left == 'result' else left}, {text if right == 'result' else right})"
    return text


def _plans(length):
    for op, left, right in itertools.product(TOOLS, INPUTS, INPUTS):
        first = (op, left, right)
        if length == 1:
            yield (first,)
        else:
            for second, other in itertools.product(TOOLS, (*INPUTS, "result")):
                yield first, (second, "result", other)
                if second in ("subtract", "divide") and other != "result":
                    yield first, (second, other, "result")


def _matches(program, example):
    x, y, expected = example
    predicted = evaluate(program, x, y)
    return predicted is not None and math.isclose(predicted, expected, rel_tol=1e-9, abs_tol=1e-10)


@dataclass(frozen=True)
class Experiment:
    outcome: str
    tried: int
    alternatives: int
    program: tuple = ()
    prediction: float | None = None


def discover(training, check) -> Experiment:
    """Choose the shortest unambiguous behavior before opening the one-shot check."""
    tested = 0
    for length in (1, 2):
        matches = {}
        for program in _plans(length):
            tested += 1
            if all(_matches(program, row) for row in training):
                signature = tuple(evaluate(program, *pair) for pair in PROBES)
                matches.setdefault(signature, program)
        if not matches:
            continue
        if len(matches) > 1:
            return Experiment("ambiguous", tested, len(matches))
        program = next(iter(matches.values()))
        prediction = evaluate(program, *check[:2])
        status = "accepted" if _matches(program, check) else "check_failed"
        return Experiment(status, tested, 1, program, prediction)
    return Experiment("no_match", tested, 0)


class SkillLibrary:
    """Only operator demonstrations can start experiments. A failed trial is never active."""

    def __init__(self, events: MemoryStore, learning: LearningStore):
        self.events, self.learning = events, learning

    def active(self):
        skills = {}
        for event in self.events.all():
            if event.kind == "skill_trial" and event.metadata["outcome"] == "accepted":
                skills[event.memory_id] = event
            elif event.kind == "skill_retired" and event.source == "operator":
                skills.pop(event.metadata["target"], None)
        return skills

    def retire(self, target):
        if target not in self.active():
            raise ValueError("This skill is no longer active.")
        self.events.add(kind="skill_retired", text="Operator disabled skill", metadata={"target": target})

    def teach(self, name, examples, check):
        name = " ".join(name.split())
        if not 2 <= len(name) <= 64 or not re.fullmatch(r"[^\W\d_][\w -]*", name):
            raise ValueError("Choose a short name beginning with a letter.")
        if any(e.text.casefold() == name.casefold() for e in self.active().values()):
            raise ValueError("Disable the previous skill before replacing it.")
        if not isinstance(examples, list) or not 3 <= len(examples) <= 12:
            raise ValueError("Provide 3 to 12 examples and a separate check.")
        rows = [*examples, check]
        if not all(isinstance(row, list) and len(row) == 3 for row in rows):
            raise ValueError("Each row needs two inputs and a result.")
        rows = [tuple(map(_measure, row)) for row in rows]
        if len({row[:2] for row in rows}) != len(rows):
            raise ValueError("Every input pair must be different, including the check.")
        evidence = self.events.add(kind="skill_demonstration", text=name,
                                   metadata={"training": rows[:-1], "check": rows[-1]})
        trial = discover(rows[:-1], rows[-1])
        details = {"outcome": trial.outcome, "tried": trial.tried,
                   "alternatives": trial.alternatives, "program": trial.program,
                   "formula": describe(trial.program), "prediction": trial.prediction,
                   "evidence": evidence.memory_id}
        proposal = self.learning.add(LearningRecord(
            learning_id=str(uuid4()), created_at=evidence.created_at, cycle_id=evidence.memory_id,
            metadata={"kind": "tool_composition", **details}))
        event = self.events.add(kind="skill_trial", source="delta:bounded_evaluator", text=name,
                                metadata={**details, "proposal": proposal.learning_id})
        return {"id": event.memory_id, **details}
