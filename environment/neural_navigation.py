"""Opt-in neural readout experiment for the bounded grid environment.

The four interleaved PFC assembly groups are an experimental assignment, not a
claim that the underlying region has learned directional meaning. The existing
field supplies sensory evidence; firing rates, not field weights, select moves.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

from environment.action_space import ActionType
from environment.policy_matrix import sample_action


class ExperimentalNeuralNavigation:
    ACTIONS = (ActionType.MOVE_NORTH, ActionType.MOVE_SOUTH, ActionType.MOVE_EAST, ActionType.MOVE_WEST)

    def __init__(self, *, sensory_gain: float = 0.4, readout_gain: float = 32.0):
        self.sensory_gain = float(sensory_gain)
        self.readout_gain = float(readout_gain)
        if not math.isfinite(self.sensory_gain) or not 0 <= self.sensory_gain <= 1:
            raise ValueError("sensory gain must be finite and between zero and one")
        if not math.isfinite(self.readout_gain) or not 0 < self.readout_gain <= 1000:
            raise ValueError("readout gain must be finite and between zero and 1000")
        self.last_decision: dict | None = None
        self._pending = None

    def prepare(self, runtime) -> None:
        if self._pending is not None:
            raise RuntimeError("previous neural decision has not been selected")
        policy = getattr(runtime, "policy_bias", None)
        if not isinstance(policy, Mapping):
            raise ValueError("field policy is required as sensory input")
        engage = float(policy.get(ActionType.ENGAGE, 0.0))
        if not math.isfinite(engage) or engage not in (0.0, 1.0):
            raise ValueError("target engagement must be an explicit reflex")
        step = getattr(runtime, "step_count", None)
        if not isinstance(step, int):
            raise ValueError("runtime must expose its step count")
        if engage == 1.0:
            self._pending = (runtime, step, None)
            return

        try:
            cells = runtime.region_states["pfc"]["populations"]["L5_POLICY_A"]
        except (AttributeError, KeyError, TypeError) as exc:
            raise ValueError("PFC policy population is unavailable") from exc
        if len(cells) < len(self.ACTIONS):
            raise ValueError("PFC policy population needs at least four assemblies")
        weights = []
        for action in self.ACTIONS:
            value = float(policy.get(action, 0.0))
            if not math.isfinite(value) or value < 0:
                raise ValueError("field weights must be finite and nonnegative")
            weights.append(value)
        total = math.fsum(weights)
        if total <= 0:
            raise ValueError("field policy contains no directional evidence")
        for index in range(len(cells)):
            runtime.inject_stimulus("pfc", "L5_POLICY_A", index, magnitude=self.sensory_gain * weights[index % 4] / total)
        self._pending = (runtime, step, len(cells))

    def select(self, runtime, *, rng) -> ActionType:
        if self._pending is None or self._pending[0] is not runtime:
            raise RuntimeError("prepare this runtime before selecting an action")
        _, previous_step, cell_count = self._pending
        if runtime.step_count != previous_step + 1:
            raise RuntimeError("exactly one runtime step is required before selection")
        if cell_count is None:
            self._pending = None
            self.last_decision = {"mode": "target_engage_reflex", "selected_action": ActionType.ENGAGE.value}
            return ActionType.ENGAGE

        cells = runtime.region_states["pfc"]["populations"]["L5_POLICY_A"]
        if len(cells) != cell_count:
            raise RuntimeError("PFC population changed during the decision")
        rates = [float(cell.output()) for cell in cells]
        if any(not math.isfinite(rate) or rate < 0 for rate in rates):
            raise ValueError("PFC firing rates must be finite and nonnegative")
        scores = [math.fsum(rates[index::4]) / len(rates[index::4]) for index in range(4)]
        maximum = max(scores)
        exponentials = [math.exp(max(-700.0, self.readout_gain * (score - maximum))) for score in scores]
        total = math.fsum(exponentials)
        weights = {action: value / total for action, value in zip(self.ACTIONS, exponentials)}
        selected = sample_action(weights, rng=rng)
        self._pending = None
        self.last_decision = {
            "mode": "neural_movement",
            "selected_action": selected.value,
            "population": "pfc/L5_POLICY_A",
            "scores": {action.value: score for action, score in zip(self.ACTIONS, scores)},
            "probabilities": {action.value: weights[action] for action in self.ACTIONS},
        }
        return selected
