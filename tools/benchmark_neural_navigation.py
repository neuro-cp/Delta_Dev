"""Bounded, in-memory comparison of the field and experimental neural policies."""

from __future__ import annotations

import argparse
from contextlib import redirect_stdout
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import io
import json
import math
from pathlib import Path
import random
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.loop.environment_runtime_loop import EnvironmentRuntimeLoop
from engine.runtime import BrainRuntime
from environment.action_space import ActionType
from environment.neural_navigation import ExperimentalNeuralNavigation
from environment.policy_matrix import sample_action
from environment.route_planning import PlannedNavigation
from environment.world_state import WorldState
from loader.loader import NeuralFrameworkLoader
from run_environment_loop import AGENT_START, GRID_MAX, HAZARDS, TARGETS


@dataclass(frozen=True)
class Course:
    name: str
    start: tuple[int, int]
    target: tuple[int, int]
    hazards: tuple[tuple[int, int], ...]


COURSES = {
    "original": Course("original", AGENT_START, TARGETS[0], tuple(HAZARDS)),
    "alternate": Course(
        "alternate", (1, 1), (11, 10),
        tuple([(5, y) for y in range(9) if y != 6] + [(x, 8) for x in range(6, 12) if x != 9]),
    ),
    "evaluation_vertical": Course(
        "evaluation_vertical", (1, 1), (11, 11),
        tuple([(4, y) for y in range(13) if y != 9] + [(8, y) for y in range(13) if y != 3]),
    ),
    "evaluation_horizontal": Course(
        "evaluation_horizontal", (1, 1), (11, 11),
        tuple([(x, 5) for x in range(13) if x != 9] + [(x, 9) for x in range(13) if x != 3]),
    ),
}


class _FixedDraw:
    def random(self) -> float:
        return 0.5


class UniformReadoutControl:
    """Apply the same neural input, but sample movement independently of firing."""

    def __init__(self):
        self.neural = ExperimentalNeuralNavigation()
        self.last_decision: dict | None = None

    def prepare(self, runtime) -> None:
        self.neural.prepare(runtime)

    def select(self, runtime, *, rng) -> ActionType:
        counterfactual = self.neural.select(runtime, rng=_FixedDraw())
        record = dict(self.neural.last_decision or {})
        if record.get("mode") == "target_engage_reflex":
            self.last_decision = record
            return counterfactual
        selected = sample_action({action: 0.25 for action in ExperimentalNeuralNavigation.ACTIONS}, rng=rng)
        self.last_decision = {
            **record, "mode": "uniform_control", "selected_action": selected.value,
            "neural_counterfactual": counterfactual.value,
        }
        return selected


class CardinalFieldControl:
    """Keep neural stimulation and action space, but choose directly from the field."""

    def __init__(self):
        self.neural = ExperimentalNeuralNavigation()
        self.weights = None
        self.last_decision: dict | None = None

    def prepare(self, runtime) -> None:
        self.neural.prepare(runtime)
        self.weights = {action: runtime.policy_bias.get(action, 0.0) for action in self.neural.ACTIONS}
        total = math.fsum(self.weights.values())
        if total > 0:
            self.weights = {action: weight / total for action, weight in self.weights.items()}

    def select(self, runtime, *, rng) -> ActionType:
        counterfactual = self.neural.select(runtime, rng=_FixedDraw())
        record = dict(self.neural.last_decision or {})
        if record.get("mode") == "target_engage_reflex":
            self.last_decision = record
            return counterfactual
        selected = sample_action(self.weights, rng=rng)
        self.last_decision = {
            **record, "mode": "field_cardinal_control", "selected_action": selected.value,
            "neural_counterfactual": counterfactual.value,
        }
        return selected


def load_brain() -> dict:
    loader = NeuralFrameworkLoader(ROOT)
    with redirect_stdout(io.StringIO()):
        loader.load_neuron_bases()
        loader.load_regions()
        loader.load_profiles()
        return loader.compile(expression_profile="human_default", state_profile="awake", compound_profile="experimental")


def stream_seed(seed: int, stream: str, scheme: str) -> int:
    if stream not in {"neural", "policy"}:
        raise ValueError("unknown random seed scheme or stream")
    if scheme == "shared-seed":
        return seed
    if scheme != "domain-separated":
        raise ValueError("unknown random seed scheme or stream")
    digest = hashlib.sha256(f"delta-navigation-v1:{stream}:{seed}".encode("ascii")).digest()
    return int.from_bytes(digest[:8], "big")


def plan_agreement(decisions: list[dict]) -> tuple[int, int]:
    moves = {action.value for action in ExperimentalNeuralNavigation.ACTIONS}
    planned = [entry for entry in decisions if entry.get("planned_action") in moves]
    return len(planned), sum(entry.get("selected_action") == entry["planned_action"] for entry in planned)


def run_trial(brain: dict, course: Course, *, mode: str, seed: int, resources: int, rng_scheme: str = "domain-separated", connectivity_mode: str = "legacy") -> dict:
    previous_random_state = random.getstate()
    try:
        return _run_trial(brain, course, mode=mode, seed=seed, resources=resources, rng_scheme=rng_scheme, connectivity_mode=connectivity_mode)
    finally:
        random.setstate(previous_random_state)


def _run_trial(brain: dict, course: Course, *, mode: str, seed: int, resources: int, rng_scheme: str, connectivity_mode: str) -> dict:
    if mode not in {"field", "field_cardinal", "neural", "uniform", "neural_unstimulated", "planned_direct", "planned_neural"} or resources < 1:
        raise ValueError("unknown controller mode or nonpositive resources")
    neural_seed = stream_seed(seed, "neural", rng_scheme)
    policy_seed = stream_seed(seed, "policy", rng_scheme)
    random.seed(neural_seed)
    runtime = BrainRuntime(deepcopy(brain), dt=0.01, connectivity_mode=connectivity_mode)
    controller = (ExperimentalNeuralNavigation() if mode == "neural" else
                  ExperimentalNeuralNavigation(sensory_gain=0.0) if mode == "neural_unstimulated" else
                  PlannedNavigation(grid_max=GRID_MAX, neural=mode == "planned_neural") if mode in {"planned_direct", "planned_neural"} else
                  CardinalFieldControl() if mode == "field_cardinal" else
                  UniformReadoutControl() if mode == "uniform" else None)
    loop = EnvironmentRuntimeLoop(runtime, grid_max=GRID_MAX, rng=random.Random(policy_seed), controller=controller)
    initial = WorldState(agent_position=course.start, resources=resources, targets=[course.target], hazards=list(course.hazards))
    started = time.perf_counter()
    history = loop.run_episode(initial)
    elapsed = time.perf_counter() - started
    previous = initial.agent_position
    collisions = 0
    action_steps = []
    displacements = {
        ActionType.MOVE_NORTH: (0, 1), ActionType.MOVE_SOUTH: (0, -1),
        ActionType.MOVE_EAST: (1, 0), ActionType.MOVE_WEST: (-1, 0),
    }
    for entry in history:
        action = entry["action"]
        action_steps.append(action.value)
        if action in displacements:
            dx, dy = displacements[action]
            proposed = (max(0, min(GRID_MAX, previous[0] + dx)), max(0, min(GRID_MAX, previous[1] + dy)))
            collisions += int(proposed in course.hazards)
        previous = entry["state"].agent_position
    final = history[-1]["state"] if history else initial
    decisions = [entry.get("neural_action", {}) for entry in loop.activity_writer.trace]
    neural_decisions = [entry.get("mode") for entry in decisions]
    neural_records = [entry.get("neural") or entry for entry in decisions]
    planned_moves, planned_agreements = plan_agreement(decisions)
    maxima = [max(entry["probabilities"].values()) for entry in neural_records if entry.get("probabilities")]
    spreads = [max(entry["scores"].values()) - min(entry["scores"].values()) for entry in neural_records if entry.get("scores")]
    return {
        "course": course.name, "mode": mode, "seed": seed, "rng_scheme": rng_scheme, "connectivity_mode": connectivity_mode,
        "neural_seed": neural_seed, "policy_seed": policy_seed,
        "success": not final.targets, "steps": len(history), "collisions": collisions,
        "remaining_resources": final.resources, "final_position": final.agent_position,
        "runtime_steps": runtime.step_count, "seconds": round(elapsed, 3),
        "neural_movement_decisions": neural_decisions.count("neural_movement"),
        "uniform_movement_decisions": neural_decisions.count("uniform_control"),
        "field_cardinal_decisions": neural_decisions.count("field_cardinal_control"),
        "planned_direct_decisions": neural_decisions.count("planned_direct"),
        "planned_neural_decisions": neural_decisions.count("planned_neural"),
        "planned_movement_decisions": planned_moves,
        "planned_movement_agreements": planned_agreements,
        "engage_reflexes": sum(entry.get("mode") == "target_engage_reflex" for entry in neural_records),
        "mean_max_neural_probability": round(sum(maxima) / len(maxima), 6) if maxima else None,
        "mean_neural_rate_spread": round(sum(spreads) / len(spreads), 8) if spreads else None,
        "action_digest": hashlib.sha256("\n".join(action_steps).encode("ascii")).hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=[0, 1])
    parser.add_argument("--courses", nargs="+", choices=tuple(COURSES), default=["original", "alternate"])
    parser.add_argument("--modes", nargs="+", choices=("field", "field_cardinal", "neural", "uniform", "neural_unstimulated", "planned_direct", "planned_neural"), default=["field", "neural", "uniform", "neural_unstimulated"])
    parser.add_argument("--resources", type=int, default=500)
    parser.add_argument("--rng-scheme", choices=("domain-separated", "shared-seed"), default="domain-separated")
    parser.add_argument("--connectivity-mode", choices=("legacy", "delayed", "targeted"), default="legacy")
    parser.add_argument("--progress", action="store_true", help="report completed trials to stderr")
    args = parser.parse_args()
    if args.resources < 1:
        parser.error("--resources must be positive")
    brain = load_brain()
    trials = []
    total_trials = len(args.courses) * len(args.seeds) * len(args.modes)
    for course in args.courses:
        for seed in args.seeds:
            for mode in args.modes:
                trial = run_trial(brain, COURSES[course], mode=mode, seed=seed, resources=args.resources, rng_scheme=args.rng_scheme, connectivity_mode=args.connectivity_mode)
                trials.append(trial)
                if args.progress:
                    print(f"{len(trials)}/{total_trials}: {course} seed={seed} mode={mode} "
                          f"success={trial['success']} steps={trial['steps']}", file=sys.stderr, flush=True)
    source_paths = (
        "tools/benchmark_neural_navigation.py", "environment/neural_navigation.py", "environment/route_planning.py",
        "environment/stimulus_encoder.py", "environment/policy_matrix.py",
        "environment/simulator.py", "engine/loop/environment_runtime_loop.py",
        "engine/runtime.py", "engine/population_model.py", "engine/competition.py",
        "config/global_dynamics.json", "config/assembly_control.json",
        "regions/inter_regional/pfc.json", "regions/assembly_differentiation/seed.py",
    )
    print(json.dumps({
        "scope": "cold in-memory simulations; no model training or persistent writes",
        "mapping": "field or full-grid route guidance stimulates PFC groups; neural modes sample firing; direct controls bypass readout; target engagement is a separate reflex",
        "randomness": "fresh runtime per trial; distinct neural and policy RNG instances; see rng_scheme and recorded seeds",
        "source_hashes_scope": "selected files hashed after trials; not a complete environment fingerprint or proof files stayed unchanged",
        "source_sha256": {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in source_paths},
        "trials": trials,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
