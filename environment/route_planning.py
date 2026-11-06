"""Bounded route planning over the simulator's fully observed grid.

This is an experimental planning baseline, not learned spatial knowledge.
"""

from collections import deque
from dataclasses import dataclass

from environment.action_space import ActionType
from environment.neural_navigation import ExperimentalNeuralNavigation


MOVES = (
    (ActionType.MOVE_NORTH, (0, 1)),
    (ActionType.MOVE_SOUTH, (0, -1)),
    (ActionType.MOVE_EAST, (1, 0)),
    (ActionType.MOVE_WEST, (-1, 0)),
)


@dataclass(frozen=True)
class RouteResult:
    action: ActionType | None
    status: str
    remaining_steps: int | None
    expanded: int


def plan_next_action(state, *, grid_min: int, grid_max: int, max_expansions: int = 1024) -> RouteResult:
    """Find a shortest hazard-free route to engagement, or report bounded failure."""
    if (isinstance(grid_min, bool) or isinstance(grid_max, bool) or
            not isinstance(grid_min, int) or not isinstance(grid_max, int) or grid_min > grid_max or
            isinstance(max_expansions, bool) or not isinstance(max_expansions, int) or max_expansions < 1):
        raise ValueError("invalid planning bounds")
    if not state.targets:
        return RouteResult(None, "no_target", None, 0)
    start, target = state.agent_position, state.targets[0]
    for position in (start, target):
        if (len(position) != 2 or any(isinstance(v, bool) or not isinstance(v, int) or
                                     not grid_min <= v <= grid_max for v in position)):
            raise ValueError("agent or target is outside the configured grid")
    hazards = set(state.hazards)
    queue = deque([start])
    parents = {start: None}
    expanded = 0
    while queue:
        if expanded >= max_expansions:
            return RouteResult(None, "expansion_limit", None, expanded)
        position = queue.popleft()
        expanded += 1
        if abs(position[0] - target[0]) + abs(position[1] - target[1]) <= 1:
            path = []
            while parents[position] is not None:
                position, action = parents[position]
                path.append(action)
            path.reverse()
            return RouteResult(path[0] if path else ActionType.ENGAGE, "route", len(path) + 1, expanded)
        for action, (dx, dy) in MOVES:
            nxt = position[0] + dx, position[1] + dy
            if (grid_min <= nxt[0] <= grid_max and grid_min <= nxt[1] <= grid_max and
                    nxt not in hazards and nxt not in parents):
                parents[nxt] = (position, action)
                queue.append(nxt)
    return RouteResult(None, "unreachable", None, expanded)


class _FixedDraw:
    def random(self):
        return 0.5


class PlannedNavigation:
    """Replan from each observation; optionally use neural output for movement."""

    def __init__(self, *, grid_min: int = 0, grid_max: int = 10, max_expansions: int = 1024, neural: bool = False):
        self.grid_min, self.grid_max = grid_min, grid_max
        self.max_expansions = max_expansions
        self.use_neural = neural
        self.neural = ExperimentalNeuralNavigation()
        self.last_decision = None
        self._state = None
        self._pending = None

    def observe(self, state) -> None:
        self._state = state.clone()

    def prepare(self, runtime) -> None:
        if self._state is None or self._pending is not None:
            raise RuntimeError("a fresh observation and completed prior decision are required")
        result = plan_next_action(self._state, grid_min=self.grid_min, grid_max=self.grid_max,
                                  max_expansions=self.max_expansions)
        self._state = None
        previous_step = runtime.step_count
        if result.action is not None:
            previous_policy = runtime.policy_bias
            runtime.policy_bias = {action: float(action == result.action) for action in self.neural.ACTIONS}
            runtime.policy_bias[ActionType.ENGAGE] = float(result.action == ActionType.ENGAGE)
            try:
                self.neural.prepare(runtime)
            finally:
                runtime.policy_bias = previous_policy
        self._pending = (runtime, previous_step, result)

    def select(self, runtime, *, rng) -> ActionType:
        if self._pending is None or self._pending[0] is not runtime:
            raise RuntimeError("prepare this runtime before selecting an action")
        _, previous_step, result = self._pending
        if runtime.step_count != previous_step + 1:
            raise RuntimeError("exactly one runtime step is required before selection")
        if result.action is None:
            selected, neural_record = ActionType.WAIT, None
        else:
            neural_action = self.neural.select(runtime, rng=rng if self.use_neural else _FixedDraw())
            selected = neural_action if self.use_neural else result.action
            neural_record = self.neural.last_decision
        self.last_decision = {
            "mode": "planned_neural" if self.use_neural else "planned_direct",
            "selected_action": selected.value,
            "planned_action": result.action.value if result.action else None,
            "plan_status": result.status,
            "remaining_steps": result.remaining_steps,
            "expanded": result.expanded,
            "neural": neural_record,
        }
        self._pending = None
        return selected
