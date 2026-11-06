"""Characterize the legacy latch without changing its tuned behavior."""

from types import SimpleNamespace

from engine.runtime import BrainRuntime


def test_sustain_counter_currently_tracks_threshold_not_winner_identity():
    runtime = SimpleNamespace(
        _decision_fired=False,
        _decision_counter=0,
        _decision_sustain_required=5,
        _test_coincidence_enabled=False,
        DECISION_DOMINANCE_THRESHOLD=0.04,
        DECISION_RELIEF_THRESHOLD=0.47,
        enable_pfc_adapter=False,
        enable_decision_bias=False,
        time=0.0,
        step_count=0,
    )
    for step in range(5):
        winner = "D1" if step % 2 == 0 else "D2"
        runtime._last_striatum_snapshot = {
            "winner": winner,
            "dominance": {"D1": 0.8, "D2": 0.2} if winner == "D1" else {"D1": 0.2, "D2": 0.8},
        }
        runtime.step_count = step + 1
        BrainRuntime._evaluate_decision_latch(runtime, 0.6)

    assert runtime._decision_fired
    assert runtime._decision_state["winner"] == "D1"
