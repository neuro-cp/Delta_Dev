"""Characterize current PFC behavior; update these checks if architecture changes."""

import random

import pytest

from engine.runtime import BrainRuntime
from tools.audit_pfc_viability import audit, max_difference
from tools.benchmark_neural_navigation import load_brain


def test_audit_compares_full_traces_and_preserves_random_state():
    before = random.getstate()
    result = audit(load_brain(), seed=13, steps=3)
    assert random.getstate() == before
    assert result["total_assemblies"] > 0
    assert result["propagation_ablation"]["max_output_difference_any_assembly_any_step"] == 0
    assert result["propagation_ablation"]["baseline_max_pfc_post_step_absolute_input_sum"] > 0
    assert result["propagation_ablation"]["ablated_max_pfc_post_step_absolute_input_sum"] == 0
    assert result["md_stimulation"]["max_md_output_difference"] > 0
    assert result["md_stimulation"]["max_pfc_output_difference"] == 0
    assert result["direct_pfc_stimulation"]["max_pfc_output_difference"] > 0
    assert result["direct_pfc_stimulation"]["max_md_output_difference"] == 0
    pfc = result["pfc_structure"]
    assert pfc["L2_3_PYRAMIDAL"]["structurally_modified"] == pfc["L2_3_PYRAMIDAL"]["assemblies"]
    assert pfc["L5_POLICY_A"]["structurally_modified"] == 0
    assert pfc["INTERNEURONS"]["actual_signs"] == {"1.0": pfc["INTERNEURONS"]["assemblies"]}


def test_audit_limits_resource_use():
    with pytest.raises(ValueError):
        audit({}, steps=101)


def test_opt_in_delayed_connectivity_carries_cross_region_signals():
    result = audit(load_brain(), seed=13, steps=12, connectivity_mode="delayed")
    assert result["propagation_ablation"]["max_pending_target_assemblies"] > 0
    assert result["propagation_ablation"]["max_output_difference_any_assembly_any_step"] > 0
    assert result["md_stimulation"]["max_pfc_output_difference"] > 0
    assert result["direct_pfc_stimulation"]["max_md_output_difference"] > 0


def test_targeted_pfc_output_tracks_the_named_source():
    result = audit(load_brain(), seed=13, steps=12, connectivity_mode="targeted")
    assert result["direct_pfc_stimulation"]["max_pfc_output_difference"] > 0
    assert result["direct_pfc_stimulation"]["max_md_output_difference"] == 0
    assert result["pfc_l6_stimulation"]["max_md_output_difference"] > 0


def test_max_difference_checks_all_steps_and_assemblies():
    left = {"trace": [[0.0, 1.0], [2.0, 3.0]]}
    right = {"trace": [[0.0, 1.0], [2.0, 5.0]]}
    assert max_difference(left, right, "trace") == 2.0
    with pytest.raises(ValueError, match="dimensions"):
        max_difference(left, {"trace": [[0.0]]}, "trace")


def test_delayed_connectivity_arrives_on_next_step_only():
    brain = {
        "global_dynamics": {"population_defaults": {"baseline": 0.1, "tau": 1.0, "noise_amplitude": 0.0}},
        "regions": {
            "md": {"region_id": "MD", "populations": {"RELAY": {"count": 50}},
                   "outputs": [{"target_region": "PFC", "target_population": "L5_POLICY_A", "strength": 1.0}]},
            "pfc": {"region_id": "PFC", "populations": {"L5_POLICY_A": {"count": 200}}},
        },
    }
    connected = BrainRuntime(brain, connectivity_mode="delayed")
    disconnected = BrainRuntime(brain, connectivity_mode="delayed")
    disconnected._propagate_connectivity = lambda relief: None
    for runtime in (connected, disconnected):
        runtime.enable_context = False
        runtime.step()
    left = connected.region_states["pfc"]["populations"]["L5_POLICY_A"][0]
    right = disconnected.region_states["pfc"]["populations"]["L5_POLICY_A"][0]
    assert left.output() == right.output()
    assert connected._pending_connectivity
    connected._propagate_connectivity = lambda relief: None
    connected.step()
    disconnected.step()
    assert left.output() > right.output()
    assert not connected._pending_connectivity


def test_unknown_connectivity_mode_is_rejected():
    with pytest.raises(ValueError, match="connectivity_mode"):
        BrainRuntime({}, connectivity_mode="unknown")


def test_targeted_mode_uses_declared_source_not_whole_region():
    brain = {"regions": {
        "pfc": {"region_id": "PFC", "populations": {"A": {"count": 200}, "B": {"count": 200}},
                "outputs": [{"source_population": "a", "target_region": "MD", "strength": 1.0}]},
        "md": {"region_id": "MD", "populations": {"RELAY": {"count": 50}}},
    }}
    for mode, expected in (("targeted", 1.0), ("delayed", 2.0)):
        runtime = BrainRuntime(brain, connectivity_mode=mode)
        for cell in runtime.region_states["pfc"]["populations"]["A"]:
            cell.firing_rate = 1.0
        for cell in runtime.region_states["pfc"]["populations"]["B"]:
            cell.firing_rate = 3.0
        runtime._propagate_connectivity(1.0)
        target = runtime.region_states["md"]["populations"]["RELAY"][0]
        assert runtime._pending_connectivity[id(target)][1] == pytest.approx(expected)


def test_targeted_mode_does_not_broadcast_an_unknown_source():
    brain = {"regions": {
        "pfc": {"region_id": "PFC", "populations": {"A": {"count": 200}},
                "outputs": [{"source_population": "MISSING", "target_region": "MD"}]},
        "md": {"region_id": "MD", "populations": {"RELAY": {"count": 50}}},
    }}
    runtime = BrainRuntime(brain, connectivity_mode="targeted")
    runtime._propagate_connectivity(1.0)
    assert not runtime._pending_connectivity
