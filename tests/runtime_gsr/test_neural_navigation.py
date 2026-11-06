import pytest

from environment.action_space import ActionType
from environment.neural_navigation import ExperimentalNeuralNavigation
from environment.world_state import WorldState
from environment.simulator import EnvironmentSimulator
from environment.route_planning import PlannedNavigation, plan_next_action
from engine.loop.environment_runtime_loop import EnvironmentRuntimeLoop
from tools.benchmark_neural_navigation import UniformReadoutControl
from tools import benchmark_neural_navigation as benchmark
import random
import json
import sys
from collections import deque


class FixedRng:
    def random(self):
        return 0.5


class Cell:
    def __init__(self, rate=0.0):
        self.rate = rate
        self.activity = 0.0

    def output(self):
        return self.rate


class Runtime:
    def __init__(self):
        self.region_states = {"pfc": {"populations": {"L5_POLICY_A": [Cell() for _ in range(8)]}}}
        self.step_count = 0
        self.stimuli = []
        self.policy_bias = {action: 0.25 for action in ExperimentalNeuralNavigation.ACTIONS}
        self.policy_bias[ActionType.ENGAGE] = 0.0

    def inject_stimulus(self, region, population=None, index=None, magnitude=0.0):
        self.stimuli.append((region, population, index, magnitude))

    def step(self):
        self.step_count += 1

    def snapshot_region_stats(self, region):
        return {}


def test_neural_readout_changes_movement_choice_for_same_input_and_rng():
    runtime = Runtime()
    controller = ExperimentalNeuralNavigation()
    controller.prepare(runtime)
    assert len(runtime.stimuli) == 8
    runtime.step()
    cells = runtime.region_states["pfc"]["populations"]["L5_POLICY_A"]
    for index in (0, 4):
        cells[index].rate = 1.0
    assert controller.select(runtime, rng=FixedRng()) == ActionType.MOVE_NORTH

    controller.prepare(runtime)
    runtime.step()
    for cell in cells:
        cell.rate = 0.0
    for index in (2, 6):
        cells[index].rate = 1.0
    assert controller.select(runtime, rng=FixedRng()) == ActionType.MOVE_EAST
    assert controller.last_decision["mode"] == "neural_movement"


def test_interleaved_assembly_stimulation_encodes_directional_evidence():
    runtime = Runtime()
    runtime.policy_bias.update({ActionType.MOVE_NORTH: 0.7, ActionType.MOVE_SOUTH: 0.1,
                                ActionType.MOVE_EAST: 0.1, ActionType.MOVE_WEST: 0.1})
    controller = ExperimentalNeuralNavigation(sensory_gain=0.4)
    controller.prepare(runtime)
    by_index = {index: magnitude for _, _, index, magnitude in runtime.stimuli}
    assert by_index[0] == pytest.approx(0.28)
    assert by_index[4] == pytest.approx(0.28)
    assert by_index[1] == pytest.approx(0.04)
    assert by_index[2] == pytest.approx(0.04)
    assert by_index[3] == pytest.approx(0.04)


def test_neural_selection_requires_a_new_runtime_step_and_finite_rates():
    runtime = Runtime()
    controller = ExperimentalNeuralNavigation()
    controller.prepare(runtime)
    with pytest.raises(RuntimeError, match="step"):
        controller.select(runtime, rng=FixedRng())
    runtime.step()
    runtime.region_states["pfc"]["populations"]["L5_POLICY_A"][0].rate = float("nan")
    with pytest.raises(ValueError, match="finite"):
        controller.select(runtime, rng=FixedRng())


def test_missing_neural_population_fails_closed():
    runtime = Runtime()
    runtime.region_states = {}
    with pytest.raises(ValueError, match="population"):
        ExperimentalNeuralNavigation().prepare(runtime)


def test_adjacent_target_keeps_explicit_engage_reflex():
    runtime = Runtime()
    runtime.policy_bias[ActionType.ENGAGE] = 1.0
    controller = ExperimentalNeuralNavigation()
    controller.prepare(runtime)
    runtime.step()
    assert controller.select(runtime, rng=FixedRng()) == ActionType.ENGAGE
    assert controller.last_decision["mode"] == "target_engage_reflex"
    assert runtime.stimuli == []


def test_opt_in_controller_participates_in_the_environment_loop():
    runtime = Runtime()
    controller = ExperimentalNeuralNavigation()
    cells = runtime.region_states["pfc"]["populations"]["L5_POLICY_A"]
    for index in (2, 6):
        cells[index].rate = 1.0
    loop = EnvironmentRuntimeLoop(runtime, rng=FixedRng(), controller=controller)
    state = WorldState(agent_position=(2, 2), resources=1, targets=[(8, 8)], hazards=[])

    history = loop.run_episode(state)

    assert history[0]["action"] == ActionType.MOVE_EAST
    assert history[0]["state"].agent_position == (3, 2)
    assert loop.activity_writer.trace[0]["neural_action"]["mode"] == "neural_movement"
    assert loop.activity_writer.trace[0]["neural_action"]["selected_action"] == "move_east"


def test_uniform_control_receives_neural_inputs_but_does_not_follow_readout():
    runtime = Runtime()
    controller = UniformReadoutControl()
    controller.prepare(runtime)
    assert len(runtime.stimuli) == 8
    runtime.step()
    cells = runtime.region_states["pfc"]["populations"]["L5_POLICY_A"]
    for index in (0, 4):
        cells[index].rate = 1.0

    assert controller.select(runtime, rng=FixedRng()) == ActionType.MOVE_EAST
    assert controller.last_decision["neural_counterfactual"] == "move_north"
    assert controller.last_decision["mode"] == "uniform_control"


def test_unstimulated_control_injects_no_directional_signal():
    runtime = Runtime()
    controller = ExperimentalNeuralNavigation(sensory_gain=0.0)
    controller.prepare(runtime)
    assert len(runtime.stimuli) == 8
    assert all(item[-1] == 0.0 for item in runtime.stimuli)


def test_benchmark_restores_caller_random_state_even_on_error(monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("simulated construction failure")

    monkeypatch.setattr(benchmark, "BrainRuntime", fail)
    before = random.getstate()
    with pytest.raises(RuntimeError, match="simulated"):
        benchmark.run_trial({}, benchmark.COURSES["original"], mode="neural", seed=7, resources=10)
    assert random.getstate() == before


def test_benchmark_seed_schemes_are_reproducible_and_separated():
    neural = benchmark.stream_seed(7, "neural", "domain-separated")
    policy = benchmark.stream_seed(7, "policy", "domain-separated")
    assert neural != policy
    assert neural == benchmark.stream_seed(7, "neural", "domain-separated")
    assert benchmark.stream_seed(7, "neural", "shared-seed") == 7
    assert benchmark.stream_seed(7, "policy", "shared-seed") == 7
    with pytest.raises(ValueError):
        benchmark.stream_seed(7, "neural", "unknown")


def test_cardinal_field_control_uses_normalized_field_not_neural_readout():
    runtime = Runtime()
    runtime.policy_bias.update({ActionType.MOVE_NORTH: 0.7, ActionType.MOVE_SOUTH: 0.09,
                                ActionType.MOVE_EAST: 0.09, ActionType.MOVE_WEST: 0.09,
                                ActionType.SCAN: 0.02, ActionType.WAIT: 0.01})
    controller = benchmark.CardinalFieldControl()
    controller.prepare(runtime)
    runtime.step()
    for index in (2, 6):
        runtime.region_states["pfc"]["populations"]["L5_POLICY_A"][index].rate = 1.0
    assert controller.select(runtime, rng=FixedRng()) == ActionType.MOVE_NORTH
    assert controller.last_decision["neural_counterfactual"] == "move_east"
    assert len(runtime.stimuli) == 8


@pytest.mark.parametrize("name", ["evaluation_vertical", "evaluation_horizontal"])
def test_evaluation_course_has_a_hazard_free_path(name):
    course = benchmark.COURSES[name]
    queue = deque([course.start])
    visited = {course.start}
    hazards = set(course.hazards)
    assert course.start not in hazards and course.target not in hazards
    while queue:
        x, y = queue.popleft()
        for position in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (all(0 <= value <= benchmark.GRID_MAX for value in position)
                    and position not in hazards and position not in visited):
                visited.add(position)
                queue.append(position)
    assert course.target in visited


@pytest.mark.parametrize("name", ["evaluation_vertical", "evaluation_horizontal"])
def test_evaluation_course_can_be_completed_within_experiment_budget(name):
    course = benchmark.COURSES[name]
    actions = {ActionType.MOVE_NORTH: (0, 1), ActionType.MOVE_SOUTH: (0, -1),
               ActionType.MOVE_EAST: (1, 0), ActionType.MOVE_WEST: (-1, 0)}
    queue = deque([(course.start, [])])
    visited = {course.start}
    route = None
    while queue:
        position, path = queue.popleft()
        if sum(abs(a - b) for a, b in zip(position, course.target)) <= 1:
            route = path
            break
        for action, (dx, dy) in actions.items():
            next_position = (position[0] + dx, position[1] + dy)
            if (all(0 <= value <= benchmark.GRID_MAX for value in next_position)
                    and next_position not in course.hazards and next_position not in visited):
                visited.add(next_position)
                queue.append((next_position, path + [action]))
    assert route is not None
    state = WorldState(agent_position=course.start, resources=300, targets=[course.target], hazards=list(course.hazards))
    simulator = EnvironmentSimulator(grid_max=benchmark.GRID_MAX)
    for action in [*route, ActionType.ENGAGE]:
        state, _ = simulator.step(state, action)
    assert not state.targets
    assert len(route) + 1 == 32
    assert state.resources == 268


def test_benchmark_progress_does_not_corrupt_json(monkeypatch, capsys):
    monkeypatch.setattr(benchmark, "load_brain", lambda: {})
    monkeypatch.setattr(benchmark, "run_trial", lambda *args, **kwargs: {"success": False, "steps": 3})
    monkeypatch.setattr(sys, "argv", ["benchmark", "--seeds", "10", "--courses", "evaluation_vertical",
                                    "--modes", "neural", "--progress"])
    assert benchmark.main() == 0
    output = capsys.readouterr()
    assert json.loads(output.out)["trials"] == [{"success": False, "steps": 3}]
    assert "1/1: evaluation_vertical seed=10 mode=neural" in output.err


@pytest.mark.parametrize("name", ["evaluation_vertical", "evaluation_horizontal"])
def test_planned_direct_navigation_solves_real_simulator_course(name):
    course = benchmark.COURSES[name]
    runtime = Runtime()
    controller = PlannedNavigation(grid_max=benchmark.GRID_MAX)
    loop = EnvironmentRuntimeLoop(runtime, grid_max=benchmark.GRID_MAX, controller=controller, rng=FixedRng())
    state = WorldState(agent_position=course.start, resources=300, targets=[course.target], hazards=list(course.hazards))
    history = loop.run_episode(state)
    assert len(history) == 32
    assert history[-1]["state"].targets == []
    assert history[-1]["state"].resources == 268
    assert loop.activity_writer.trace[-1]["neural_action"]["planned_action"] == "engage"


def test_planned_neural_readout_can_override_route_direction():
    runtime = Runtime()
    controller = PlannedNavigation(grid_max=10, neural=True)
    controller.observe(WorldState(agent_position=(1, 1), resources=10, targets=[(3, 1)], hazards=[]))
    old_policy = dict(runtime.policy_bias)
    controller.prepare(runtime)
    assert runtime.policy_bias == old_policy
    assert any(index == 2 and magnitude > 0 for _, _, index, magnitude in runtime.stimuli)
    runtime.step()
    for index in (0, 4):
        runtime.region_states["pfc"]["populations"]["L5_POLICY_A"][index].rate = 1.0
    assert controller.select(runtime, rng=FixedRng()) == ActionType.MOVE_NORTH
    assert controller.last_decision["planned_action"] == "move_east"


def test_route_planner_reports_unreachable_and_expansion_limit():
    trapped = WorldState(agent_position=(1, 1), resources=10, targets=[(4, 4)],
                         hazards=[(1, 0), (1, 2), (0, 1), (2, 1)])
    assert plan_next_action(trapped, grid_min=0, grid_max=5).status == "unreachable"
    open_grid = WorldState(agent_position=(1, 1), resources=10, targets=[(4, 4)], hazards=[])
    assert plan_next_action(open_grid, grid_min=0, grid_max=5, max_expansions=1).status == "expansion_limit"
    runtime = Runtime()
    controller = PlannedNavigation(grid_max=5)
    controller.observe(trapped)
    controller.prepare(runtime)
    runtime.step()
    assert controller.select(runtime, rng=FixedRng()) == ActionType.WAIT
    assert controller.last_decision["plan_status"] == "unreachable"


def test_route_planner_replans_when_observed_hazards_change():
    state = WorldState(agent_position=(1, 1), resources=20, targets=[(3, 1)], hazards=[])
    first = plan_next_action(state, grid_min=0, grid_max=5)
    assert first.action == ActionType.MOVE_EAST
    state.hazards.append((2, 1))
    second = plan_next_action(state, grid_min=0, grid_max=5)
    assert second.action != ActionType.MOVE_EAST
    assert second.status == "route"
    assert second.remaining_steps > first.remaining_steps


def test_plan_agreement_excludes_engagement_and_unavailable_routes():
    decisions = [
        {"planned_action": "move_east", "selected_action": "move_east"},
        {"planned_action": "move_north", "selected_action": "move_west"},
        {"planned_action": "engage", "selected_action": "engage"},
        {"planned_action": None, "selected_action": "wait"},
    ]
    assert benchmark.plan_agreement(decisions) == (2, 1)


def test_controller_observation_cannot_mutate_live_environment_state():
    class MutatingObserver(PlannedNavigation):
        def observe(self, state):
            state.hazards.clear()
            super().observe(state)

    runtime = Runtime()
    controller = MutatingObserver(grid_max=5)
    loop = EnvironmentRuntimeLoop(runtime, grid_max=5, controller=controller, rng=FixedRng())
    original = WorldState(agent_position=(1, 1), resources=1, targets=[(4, 4)], hazards=[(3, 3)])
    history = loop.run_episode(original)
    assert original.hazards == [(3, 3)]
    assert history[0]["state"].hazards == [(3, 3)]
