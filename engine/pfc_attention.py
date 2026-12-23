"""Deterministic, reduced PFC circuit for competition over memory channels.

Not a whole BrainRuntime step. The operator configuration supplies physiology;
this experiment assigns one policy assembly per candidate, a shared inhibitory
pool and sparse cue-to-policy synapses. Time here uses the same units as tau.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import isfinite
from pathlib import Path

from engine.competition import CompetitionKernel
from engine.population_model import PopulationModel
from engine.runtime import BrainRuntime
from loader.loader import NeuralFrameworkLoader


@lru_cache(maxsize=1)
def _parameters():
    loader = NeuralFrameworkLoader(Path(__file__).resolve().parents[1])
    loader.load_neuron_bases()
    loader.load_regions()
    loader.load_profiles()
    brain = loader.compile(expression_profile="human_default", state_profile="awake",
                           compound_profile="experimental")
    defaults = brain["global_dynamics"]["population_defaults"]
    regions = brain["regions"]
    # Matched deterministic replay is required when comparing candidate weights.
    params = {}
    for region, names in (("pfc", ("L2_3_PYRAMIDAL", "L5_POLICY_A", "INTERNEURONS")),
                          ("bla", ("PYRAMIDAL_CELLS",)),
                          ("striatum", ("D1_MSN", "D2_MSN")), ("gpi", ("GPi_OUTPUT",))):
        for name in names:
            pop = regions[region]["populations"][name]
            # Inhibitory projections subtract at their targets. Excitatory
            # input must not invert just because its recipient is inhibitory.
            params[name] = {**defaults, **pop, **pop.get("dynamics", {}),
                            "noise_amplitude": 0.0, "sign": 1.0}
    return params


def _cell(population: str, channel: str) -> PopulationModel:
    cell = PopulationModel.from_params(_parameters()[population],
                                       default_assembly_id=f"focus:{population}:{channel}")
    cell.subpopulation = channel
    return cell


@dataclass(frozen=True)
class FocusDecision:
    winner: str | None
    steps: int
    dominance: dict[str, float]
    rates: dict[str, float]
    margin: float
    sustained: int
    inhibition: float
    relief: float = 0.0
    salience: dict[str, float] | None = None
    go: float = 0.0
    hold: float = 0.0


def compete(drives: dict[str, float], *, steps: int = 48,
            lateral_gain: float = 0.55, learned: dict[str, float] | None = None,
            use_gate: bool = True) -> FocusDecision:
    """A weak or changing winner cannot commit. No test coincidence injection."""
    if not 1 <= len(drives) <= 32 or not 1 <= steps <= 64:
        raise ValueError("attention circuit budget exceeded")
    if not all(k and isfinite(v) and 0 <= v <= 1 for k, v in drives.items()):
        raise ValueError("expected nonempty channels and bounded sensory drive")
    if not 0 <= lateral_gain <= 1:
        raise ValueError("invalid lateral gain")
    learned = learned or {}
    if not all(k in drives and isfinite(v) and -1 <= v <= 1 for k, v in learned.items()):
        raise ValueError("invalid learned drive")
    sensory = [_cell("L2_3_PYRAMIDAL", key) for key in drives]
    policy = [_cell("L5_POLICY_A", key) for key in drives]
    pool = _cell("INTERNEURONS", "shared")
    salience = {key: _cell("PYRAMIDAL_CELLS", key) for key in drives if learned.get(key)}
    go = _cell("D1_MSN", "go")
    hold = _cell("D2_MSN", "hold")
    gate = _cell("GPi_OUTPUT", "gate")
    competition = CompetitionKernel(inhibition_strength=lateral_gain, dominance_tau=3.0)
    leader, sustained = None, 0
    # Do not clear policy inputs here: kernel inhibition is due NEXT step.
    for step in range(1, steps + 1):
        for cue, target in zip(sensory, policy):
            key = cue.subpopulation
            cue.input = drives[key]
            if key in salience:
                salience[key].input = abs(learned[key])
                salience[key].step(1.0)
                direction = 1 if learned[key] > 0 else -1
                cue.input += direction * 0.4 * salience[key].output()
            cue.step(1.0)
            target.input += cue.output()
            target.lateral_inhibition = 0.25 * pool.output()
            target.step(1.0)
        pool.input = sum(p.output() for p in policy) / len(policy)
        pool.step(1.0)
        competition.apply(policy, 1.0)
        dominance = competition.last_dominance_map
        top = competition.last_winner_channel
        first, second = (sorted(dominance.values(), reverse=True) + [0.0])[:2]
        # Compare the leading pair conditionally. A raw probability gap
        # shrinks just because unrelated candidates share the denominator.
        margin = (first - second) / max(first + second, 1e-9)
        rates = {cell.subpopulation: cell.output() for cell in policy}
        # Reduced direct/indirect balance. D2 is a net hold pathway here;
        # the full GPe/STN loop is not simulated by this readout.
        ordered = sorted(rates.values(), reverse=True)
        go.input = ordered[0]
        hold.input = ordered[1] if len(ordered) > 1 else 0.0
        go.step(1.0)
        hold.step(1.0)
        gate.input = 3.0 * (hold.output() - go.output())
        gate.step(1.0)
        relief = max(0.25, min(1.0, 1.0 - 0.6 * gate.output()))
        if not all(isfinite(rate) for rate in (*rates.values(), *dominance.values(), pool.output())):
            raise ArithmeticError("nonfinite attention circuit")
        released = not use_gate or relief >= BrainRuntime.DECISION_RELIEF_THRESHOLD
        if released and margin >= BrainRuntime.DECISION_DOMINANCE_THRESHOLD and rates[top] > 0:
            sustained = sustained + 1 if top == leader else 1
            leader = top
        else:
            leader, sustained = None, 0
        if sustained >= BrainRuntime.DECISION_SUSTAIN_STEPS:
            break
    winner = leader if sustained >= BrainRuntime.DECISION_SUSTAIN_STEPS else None
    return FocusDecision(winner, step, dominance, rates, margin, sustained, pool.output(),
                         relief, {k: p.output() for k, p in salience.items()}, go.output(), hold.output())
