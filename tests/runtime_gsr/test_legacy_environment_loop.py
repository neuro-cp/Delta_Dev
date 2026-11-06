import random

import pytest

from engine.loop.environment_runtime_loop import EnvironmentRuntimeLoop
from environment.action_space import ActionType
from environment.simulator import EnvironmentSimulator
from environment.policy_matrix import sample_action
from environment.world_state import WorldState
from run_environment_loop import AGENT_START, GRID_MAX, HAZARDS, TARGETS


class StubRuntime:
    def __init__(self):
        self.stimuli = []
        self.region_states = {}

    def inject_stimulus(self, region, magnitude):
        self.stimuli.append((region, magnitude))

    def step(self):
        pass


def test_extended_grid_can_reach_barrier_course_target():
    simulator = EnvironmentSimulator(grid_max=12)
    state = WorldState(agent_position=(10, 3), resources=10, targets=[(12, 3)], hazards=[])
    state, _ = simulator.step(state, ActionType.MOVE_EAST)
    assert state.agent_position == (11, 3)
    state, _ = simulator.step(state, ActionType.ENGAGE)
    assert state.targets == []


def test_nearby_target_can_be_engaged_in_episode():
    loop = EnvironmentRuntimeLoop(StubRuntime())
    initial = WorldState(agent_position=(2, 2), resources=4, targets=[(3, 2)], hazards=[])
    history = loop.run_episode(initial)
    assert history[-1]["action"] == ActionType.ENGAGE
    assert history[-1]["state"].targets == []


def test_unreachable_configured_target_fails_before_starting_episode():
    loop = EnvironmentRuntimeLoop(StubRuntime())
    initial = WorldState(agent_position=(2, 2), resources=4, targets=[(12, 3)], hazards=[])
    with pytest.raises(ValueError, match="outside"):
        loop.run_episode(initial)
    assert initial.resources == 4


def test_navigation_action_does_not_currently_depend_on_neural_outputs():
    class OppositeActivity(StubRuntime):
        def step(self):
            self.output = -1000

    state = WorldState(agent_position=(2, 2), resources=4, targets=[(8, 8)], hazards=[(3, 2)])
    loops = [EnvironmentRuntimeLoop(StubRuntime(), rng=random.Random(17)),
             EnvironmentRuntimeLoop(OppositeActivity(), rng=random.Random(17))]
    actions = []
    for loop in loops:
        loop.encoder.encode(state, loop.runtime)
        loop.runtime.step()
        actions.append(loop.select_action())
    assert actions[0] == actions[1]


def test_original_barrier_layout_runs_with_controlled_random_seeds():
    hazards = HAZARDS.copy()
    previous_random_state = random.getstate()
    successes = 0
    steps = []
    try:
        for seed in range(10):
            random.seed(seed)
            loop = EnvironmentRuntimeLoop(StubRuntime(), grid_max=GRID_MAX)
            initial = WorldState(agent_position=AGENT_START, resources=500, targets=TARGETS.copy(), hazards=hazards)
            history = loop.run_episode(initial)
            assert all(0 <= x <= GRID_MAX and 0 <= y <= GRID_MAX for x, y in (item["state"].agent_position for item in history))
            successes += int(not history[-1]["state"].targets)
            steps.append(len(history))
    finally:
        random.setstate(previous_random_state)
    print(f"barrier field policy: {successes}/10 successes; steps={steps}")
    assert successes > 0


def test_policy_random_stream_is_independent_from_neural_randomness(monkeypatch):
    monkeypatch.setattr(random, "random", lambda: 0.3)
    class RandomUsingRuntime(StubRuntime):
        def step(self):
            for _ in range(10):
                random.random()

    initial = WorldState(agent_position=(2, 2), resources=30, targets=[(8, 8)], hazards=[(3, 2)])
    first = EnvironmentRuntimeLoop(StubRuntime(), rng=random.Random(5)).run_episode(initial)
    second = EnvironmentRuntimeLoop(RandomUsingRuntime(), rng=random.Random(5)).run_episode(initial)
    assert [item["action"] for item in first] == [item["action"] for item in second]
    assert [item["state"].agent_position for item in first] == [item["state"].agent_position for item in second]


def test_zero_random_draw_does_not_select_a_zero_probability_action():
    class ZeroRng:
        def random(self):
            return 0.0

    assert sample_action({ActionType.MOVE_NORTH: 0.0, ActionType.ENGAGE: 1.0}, rng=ZeroRng()) == ActionType.ENGAGE


def test_rounding_fallback_cannot_select_a_zero_probability_action():
    class HighRng:
        def random(self):
            return 0.9999999999999

    weights = {ActionType.MOVE_NORTH: 0.7, ActionType.MOVE_EAST: 0.299999999999,
               ActionType.ENGAGE: 0.0}
    assert sample_action(weights, rng=HighRng()) == ActionType.MOVE_EAST


@pytest.mark.parametrize("weights", [{}, {ActionType.ENGAGE: float("nan")},
                                     {ActionType.ENGAGE: -0.1, ActionType.WAIT: 1.1},
                                     {ActionType.ENGAGE: 0.2}])
def test_invalid_action_distributions_are_rejected(weights):
    with pytest.raises(ValueError):
        sample_action(weights, rng=random.Random(1))
