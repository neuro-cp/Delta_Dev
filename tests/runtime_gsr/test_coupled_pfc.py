"""Isolated circuit tests. No configuration files, test coincidence or TCP."""

from engine.execution.execution_gate import ExecutionGate
from engine.execution.execution_state import ExecutionState
from engine.execution.execution_target import ExecutionTarget
from engine.runtime import BrainRuntime
from memory.replay_recall.replay_recall_pipeline import RecallEntry
from tools.benchmark_neural_navigation import load_brain


def test_coupled_latch_requires_concordant_sustained_output_and_can_reverse():
    runtime = BrainRuntime({}, connectivity_mode="coupled")

    def vote(winner, upstream=None):
        runtime.step_count += 1
        runtime._last_striatum_snapshot = {
            "winner": winner,
            "dominance": {k: 0.8 if k == winner else 0.2 for k in "AB"},
            "policy_evidence": {"leader": upstream or winner},
        }
        runtime._evaluate_decision_latch(.7)

    for key in "ABABABAB":
        vote(key)
    assert runtime.get_decision_state() is None
    for _ in range(5):
        vote("A", "B")
    assert runtime.get_decision_state() is None
    for _ in range(5):
        vote("A")
    first = runtime.get_decision_state()
    assert first["winner"] == runtime.pfc_adapter.active_channel() == "A"
    for _ in range(4):
        vote("B")
    assert runtime.get_decision_state() == first
    vote("B")
    assert first["winner"] == "A"
    assert runtime.get_decision_state()["winner"] == runtime.pfc_adapter.active_channel() == "B"


def test_coupling_preserves_biological_pathways_and_detects_projection_loss():
    rt = BrainRuntime(load_brain(), dt=.25, connectivity_mode="coupled")
    pops = rt.region_states["pfc"]["populations"]
    for cells in pops.values():
        assert all(hasattr(x, "_structural_gain") for x in cells)
    direct = rt.region_states["striatum"]["populations"]["D1_MSN"]
    assert {p.subpopulation for p in direct} == {"D1"}
    assert {p.policy_channel for p in direct} == {"L5_POLICY_A", "L5_POLICY_B"}
    for c in pops["L5_POLICY_A"]:
        c.firing_rate = 1.0
    assert rt._policy_evidence()["leader"] is None
    for c in pops["L5_PYRAMIDAL_B"][::2]:
        c.firing_rate = 1.0
    assert rt._policy_evidence()["leader"] == "L5_POLICY_A"
    rt._propagate_connectivity(0.5)
    inputs = rt._pending_connectivity
    assert inputs[id(direct[0])][1] > inputs[id(direct[1])][1]


def test_recall_context_requires_bound_active_permitted_signal():
    rt = BrainRuntime(load_brain(), dt=.25, connectivity_mode="coupled")
    rt.pfc_adapter.ingest_decision({"commit": True, "winner": "A", "confidence": 1.0})
    rt.bind_recall_entries([RecallEntry("lesson", {"regions": ["pfc"]})])
    cell = rt.region_states["pfc"]["populations"]["L5_POLICY_A"][0]
    cell.firing_rate = .3
    for allow in (set(), {ExecutionTarget.PFC_CONTEXT_GAIN}):
        rt.execution_state = ExecutionState(enabled=True, allowed_targets=allow)
        rt.execution_gate = ExecutionGate(rt.execution_state)
        for _ in range(4):
            rt._apply_pfc_context()
        bias = rt.context.get_bias(cell.assembly_id, domain="replay")
        if allow:
            assert 0 < bias <= .25
        else:
            assert bias == 0
    assert rt.context.get_gain("striatum:D1_MSN:0", domain="replay") == 1.0
