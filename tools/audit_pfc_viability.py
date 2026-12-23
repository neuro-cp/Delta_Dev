"""Read-only, bounded audit of PFC construction and neural signal flow."""

from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import json
import math
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.runtime import BrainRuntime
from tools.benchmark_neural_navigation import load_brain


def summarize_pfc(runtime):
    region = runtime.region_states["pfc"]
    output = {}
    for name, cells in region["populations"].items():
        declared = region["def"]["populations"][name]
        output[name] = {
            "assemblies": len(cells),
            "declared_neuron_type": declared.get("neuron_type"),
            "actual_signs": dict(Counter(str(p.sign) for p in cells)),
            "tau_values": dict(Counter(str(round(p.tau, 8)) for p in cells)),
            "structurally_modified": sum(hasattr(p, "_structural_gain") for p in cells),
            "tagged_subpopulations": sum(p.subpopulation is not None for p in cells),
        }
    return output


def summarize_routes(runtime):
    counts = Counter()
    pfc_routes = []
    unresolved_sources = []
    for region_key, region in runtime.region_states.items():
        pops = region["populations"]
        for output in region["def"].get("outputs", []):
            counts["declared_outputs"] += 1
            source = output.get("source_population")
            target = output.get("target") or output.get("region") or output.get("target_region") or ""
            target_key = runtime._resolve_region_key(target)
            source_exists = not source or any(str(k).lower() == str(source).lower() for k in pops)
            target_exists = bool(target_key and runtime.region_states.get(target_key, {}).get("populations"))
            if source:
                counts["outputs_with_source_population"] += 1
                if not source_exists:
                    unresolved_sources.append({"region": region_key, "source_population": source})
            if not target_exists:
                counts["outputs_without_populated_target_region"] += 1
            if region_key == "pfc":
                pfc_routes.append({"source_population": source, "source_exists": source_exists,
                                   "target": target, "resolved_target": target_key,
                                   "target_has_populations": target_exists})
    return {"counts": dict(counts), "pfc_outputs": pfc_routes, "unresolved_source_populations": unresolved_sources}


def run_condition(brain, *, seed, steps, mode, connectivity_mode):
    random.seed(seed)
    runtime = BrainRuntime(deepcopy(brain), dt=0.01, connectivity_mode=connectivity_mode)
    if mode == "no_propagation":
        runtime._propagate_connectivity = lambda relief: None
        runtime.enable_local_pfc = False
    pfc = runtime.region_states["pfc"]["populations"]
    md = runtime.region_states["md"]["populations"]
    policy = pfc["L5_POLICY_A"]
    pfc_trace, md_trace, all_trace = [], [], []
    post_step_pfc_inputs, pending_counts = [], []
    max_abs_activity = 0.0
    peak_clamped = 0
    nonfinite_samples = 0
    for _ in range(steps):
        if mode == "pfc_direction":
            for index in range(0, len(policy), 4):
                runtime.inject_stimulus("PFC", "L5_POLICY_A", index, 0.4)
        if mode == "pfc_output_source":
            runtime.inject_stimulus("PFC", "L6_PYRAMIDAL", magnitude=0.4)
        if mode == "md_stimulation":
            runtime.inject_stimulus("MD", magnitude=0.8)
        runtime.step()
        pfc_trace.append([cell.output() for cells in pfc.values() for cell in cells])
        md_trace.append([cell.output() for cells in md.values() for cell in cells])
        all_trace.append([cell.output() for cell in runtime._all_pops])
        post_step_pfc_inputs.append(sum(abs(cell.input) for cells in pfc.values() for cell in cells))
        pending_counts.append(len(runtime._pending_connectivity))
        nonfinite_samples += sum(not math.isfinite(cell.activity) or not math.isfinite(cell.output()) for cell in runtime._all_pops)
        max_abs_activity = max(max_abs_activity, max((abs(cell.activity) for cell in runtime._all_pops if math.isfinite(cell.activity)), default=0.0))
        peak_clamped = max(peak_clamped, sum(cell.activity <= cell.clamp_min or cell.activity >= cell.clamp_max for cell in runtime._all_pops))
    groups = [sum(cell.output() for cell in policy[i::4]) / len(policy[i::4]) for i in range(4)]
    return {
        "pfc_trace": pfc_trace, "md_trace": md_trace, "all_trace": all_trace,
        "post_step_pfc_inputs": post_step_pfc_inputs, "policy_group_final_means": groups,
        "pending_counts": pending_counts,
        "health": {"max_abs_activity": max_abs_activity, "peak_clamped_assemblies": peak_clamped,
                   "nonfinite_assembly_step_samples": nonfinite_samples},
        "pfc_structure": summarize_pfc(runtime),
        "routes": summarize_routes(runtime),
        "total_assemblies": len(runtime._all_pops),
    }


def max_difference(left, right, key):
    if len(left[key]) != len(right[key]) or any(len(a) != len(b) for a, b in zip(left[key], right[key])):
        raise ValueError("trace dimensions differ")
    return max((abs(a - b) for lrow, rrow in zip(left[key], right[key]) for a, b in zip(lrow, rrow)), default=0.0)


def audit(brain, *, seed=13, steps=30, connectivity_mode="legacy"):
    if not 1 <= steps <= 100:
        raise ValueError("steps must be between 1 and 100")
    previous = random.getstate()
    try:
        baseline = run_condition(brain, seed=seed, steps=steps, mode="baseline", connectivity_mode=connectivity_mode)
        disconnected = run_condition(brain, seed=seed, steps=steps, mode="no_propagation", connectivity_mode=connectivity_mode)
        md_stim = run_condition(brain, seed=seed, steps=steps, mode="md_stimulation", connectivity_mode=connectivity_mode)
        pfc_stim = run_condition(brain, seed=seed, steps=steps, mode="pfc_direction", connectivity_mode=connectivity_mode)
        pfc_l6 = run_condition(brain, seed=seed, steps=steps, mode="pfc_output_source", connectivity_mode=connectivity_mode)
    finally:
        random.setstate(previous)
    return {
        "scope": "fresh in-memory runtimes, matched random seed; no learning or persistent writes",
        "seed": seed, "steps_per_condition": steps, "connectivity_mode": connectivity_mode,
        "total_assemblies": baseline["total_assemblies"],
        "health_by_condition": {"baseline": baseline["health"], "no_propagation": disconnected["health"],
                                "md_stimulation": md_stim["health"], "pfc_direction": pfc_stim["health"],
                                "pfc_output_source": pfc_l6["health"]},
        "pfc_structure": baseline["pfc_structure"],
        "routes": baseline["routes"],
        "propagation_ablation": {
            "max_output_difference_any_assembly_any_step": max_difference(baseline, disconnected, "all_trace"),
            "baseline_max_pfc_post_step_absolute_input_sum": max(baseline["post_step_pfc_inputs"]),
            "ablated_max_pfc_post_step_absolute_input_sum": max(disconnected["post_step_pfc_inputs"]),
            "max_pending_target_assemblies": max(baseline["pending_counts"]),
        },
        "md_stimulation": {
            "max_md_output_difference": max_difference(baseline, md_stim, "md_trace"),
            "max_pfc_output_difference": max_difference(baseline, md_stim, "pfc_trace"),
        },
        "direct_pfc_stimulation": {
            "max_pfc_output_difference": max_difference(baseline, pfc_stim, "pfc_trace"),
            "max_md_output_difference": max_difference(baseline, pfc_stim, "md_trace"),
            "baseline_policy_group_final_means": baseline["policy_group_final_means"],
            "stimulated_policy_group_final_means": pfc_stim["policy_group_final_means"],
        },
        "pfc_l6_stimulation": {"max_md_output_difference": max_difference(baseline, pfc_l6, "md_trace")},
    }


def channel_trial(brain, *, seed, steps, condition, dt=0.25):
    """Stream rates and choices without retaining a whole-brain trace."""
    if condition not in {"rest", "A", "B", "equal", "uncoupled", "reversal", "no_brake"}:
        raise ValueError("unknown condition")
    if not 12 <= steps <= 500 or not 0 < dt <= 1:
        raise ValueError("use 12 to 500 steps and 0 < dt <= 1")
    previous = random.getstate()
    try:
        random.seed(seed)
        runtime = BrainRuntime(deepcopy(brain), dt=dt, connectivity_mode="coupled")
        runtime.enable_local_pfc = condition != "uncoupled"
        pfc = runtime.region_states["pfc"]["populations"]
        relay = runtime.region_states["md"]["populations"]["RELAY_CELLS"]
        if condition == "no_brake":
            for cell in pfc["INTERNEURONS"]:
                cell.gain = 0.0
        peak_clamped = peak_gain = peak_md = 0
        samples = []
        commitments = []
        for i in range(steps):
            if condition == "reversal":
                stimulus = "A" if i < steps // 2 else "B"
            elif i >= 2 * steps // 3 or condition == "rest":
                stimulus = ""
            elif condition == "equal":
                stimulus = "AB"
            else:
                stimulus = "B" if condition == "B" else "A"
            for key in stimulus:
                runtime.inject_stimulus("PFC", "L5_POLICY_" + key, magnitude=0.4)
            runtime.step()
            decision = runtime.get_decision_state()
            if decision and decision["step"] == runtime.step_count:
                commitments.append({"winner": decision["winner"], "step": decision["step"]})
            if not all(math.isfinite(c.activity) and math.isfinite(c.output()) for c in runtime._all_pops):
                raise ArithmeticError("non-finite physiology")
            peak_clamped = max(peak_clamped, sum(c.activity >= c.clamp_max for c in runtime._all_pops))
            peak_gain = max(peak_gain, runtime.context.stats()["max_gain"])
            md = sum(c.output() for c in relay) / len(relay)
            peak_md = max(peak_md, md)
            if i+1 in {steps // 2, 2 * steps // 3, steps}:
                dom = runtime._last_striatum_snapshot["dominance"]
                samples.append({"step": i+1, "md": round(md, 7),
                    "A_minus_B": round(dom["L5_POLICY_A"] - dom["L5_POLICY_B"], 5),
                    "rates": {k: round(sum(c.output() for c in pfc[k]) / len(pfc[k]), 5)
                              for k in ("L5_POLICY_A", "L5_POLICY_B", "INTERNEURONS")}})
        return {"seed": seed, "condition": condition, "dt": dt, "steps": steps,
                "decision": runtime.get_decision_state(), "commitments": commitments, "samples": samples,
                "peak_md": round(peak_md, 7), "peak_context_bias": round(peak_gain, 5),
                "peak_at_upper_clamp": peak_clamped, "assemblies": len(runtime._all_pops)}
    finally:
        random.setstate(previous)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=13)
    parser.add_argument("--steps", type=int, default=30)
    parser.add_argument("--connectivity-mode", choices=("legacy", "delayed", "targeted", "coupled"), default="legacy")
    parser.add_argument("--channels", action="store_true", help="run the coupled action-channel ablations")
    args = parser.parse_args()
    if args.channels:
        brain = load_brain()
        for condition in ("rest", "A", "B", "equal", "uncoupled", "reversal", "no_brake"):
            print(json.dumps(channel_trial(brain, seed=args.seed, steps=args.steps, condition=condition)), flush=True)
        return
    print(json.dumps(audit(load_brain(), seed=args.seed, steps=args.steps, connectivity_mode=args.connectivity_mode), indent=2))


if __name__ == "__main__":
    main()
