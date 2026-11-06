# Neural Origins And Barrier Course

Date: 2026-11-05. This is an engineering reconstruction of the code present in
the current mixed workspace, not a claim that all earlier project history has
been recovered. Preserve the existing tuned parameters and historical files.

## Ohana And Assembly Differentiation

`regions/assembly_differentiation/seed.py` hashes the exact phrase
`OHANA MEANS FAMILY!` with SHA-256 to derive reproducible 32- or 64-bit seeds.
Its warning says changing the phrase changes assembly characteristics. The
phrase and its hash logic were not changed.

The `PVNDifferentiationAdapter` uses this seed to choose two of five
paraventricular-nucleus assemblies. In the code inspected, the adapter is
explicitly invoked by PVN tests; it was not found in the normal `BrainRuntime`
construction path. Its default attenuation is 1.0, and the firing model clamps
structural gain to at least 0.7, so the name `muted` does not by itself prove a
fully silenced assembly. This is a code observation, not a new experiment on
the historical tuning.

The general assembly adapter passes a region seed derived from Python's
process-randomized `hash`, despite calling it stable. The region differentiation
functions inspected accept that argument but do not use it. Do not change this
seed or the tuning blindly; verify any future seeded consumer and compare
cross-process behavior first.

## Original Firing Model

`NeuralFrameworkLoader` loads neuron bases, region JSON, profiles and routing
configuration. `BrainRuntime` builds population assemblies, applies static
regional differentiation, processes queued stimuli, steps physiology, evaluates
competition and decision-latch thresholds, and propagates connectivity.

`PopulationModel` represents an assembly-level rate unit rather than an
individual spiking neuron. Its signed activity moves toward a drive composed of
baseline, tonic state, input, homeostasis, inhibition and optional noise; the
result is clamped, thresholded, scaled and capped to produce a firing-rate
proxy. The model itself declares no learning or persistent memory. The sampled
`human_default` / `awake` / `experimental` configuration compiled 54 region
entries and 8,559 population assemblies; some entries are empty base regions.
This count is not a count of individually simulated spiking neurons.

Competition and the decision latch are real dynamical mechanisms, not proof of
learning or of control over navigation. Competition trace output previously
overwrote a fixed CSV in another Desktop project on first use. Tracing is now
disabled by default and opt-in through `competition_trace_path`; a new trace
file must not already exist. No competition or latch tuning was changed.

### Configuration Mismatch

The current population builder copies region population fields over global
defaults, but it does not flatten the `dynamics` object nested inside the three
striatum population definitions. For D1, the configured baseline/tau/gain are
0.02/15/1.2; the constructed *pre-differentiation* values are
0.015/25/2.5 from global defaults. The population's `semantic_role` is also
declared under that name but the constructor reads `role`, leaving it unset.
The assembly adapter receives the concatenated populations and applies the
region's assembly limit to that combined list. In the inspected configuration,
all 50 D1 assemblies receive structural differentiation, while the following
50 D2 and 50 interneuron assemblies do not. Whether that asymmetry was intended
or became part of later tuning requires investigation.

An **in-memory only**, seeded comparison applied the nested striatum dynamics to
a copy of the compiled configuration. Both variants ran 50 cold steps, each
with `PFC=0.08` and `VTA=0.2` stimuli per step and random seed 42. Mean final
firing proxies for baseline vs nested-applied were: D1 0.00942008 vs 0.00914177;
D2 0.01296379 vs 0.01260289; interneurons 0.01298282 vs 0.03738917. Both had
`D2` as the competition winner and a decision state by the end. These are one
short characterization, not evidence that either configuration is better or
that the dynamics select course actions. No configuration files or tuning were
changed. Before changing construction, compare multiple seeds, baseline and
warm-state behavior, output stability, latch behavior, and downstream tasks.

## Barrier Course

The historical loop is `WorldState -> StimulusEncoder -> BrainRuntime.step ->
sample_action -> EnvironmentSimulator.step`. The encoder constructs a target
attraction / hazard repulsion / edge field, converts it to action weights, and
stores those weights as `runtime.policy_bias`. The loop samples that field.
No neural output is read by `select_action` in this path.

The original barrier script placed its target at `(12, 3)` while the simulator
clamped the world to 0..10; the policy also assigned `ENGAGE` probability zero.
The task could not finish. Grid bounds are now configurable, the barrier script
uses 0..12, and an adjacent target triggers the existing `ENGAGE` action. The
movement field and its tuned weights were not retuned. Invalid starting/target
locations are rejected, and probability sampling no longer selects zero-weight
actions on boundary draws. Importing the barrier script no longer creates an
episode directory. The default grid remains 0..10 for other callers.

Evidence from isolated, cold-start runs, with no episode files written:

- Ten seeded runs using the original field policy and a no-neuron runtime stub:
  8/10 reached and engaged the target; the two failures exhausted resources.
- One full run with the actual compiled runtime: 325 steps, target engaged,
  37 resources remaining, about 19 seconds. This was a cold start, not the
  original 10,000-step homeostasis procedure.
- With dedicated identically seeded policy RNGs, one real-runtime run and one
  no-neuron stub run produced exactly the same 271 actions and positions and
  both engaged the target. This is a controlled single-seed ablation, not a
  claim about every possible configuration. It supports the code-level finding
  that this particular policy does not consume neural firing outputs.

The encoder sends `PFC` and `VTA` stimuli to populated regions in the current
compiled configuration. `PFC_DIR_X`, `PFC_DIR_Y`, and `SAL` resolve to no region;
`AMYGDALA` resolves to an empty base region. These inputs therefore do not reach
assemblies in this configuration. `TRN` resolves to populated assemblies, but
the encoder's hazard-interrupt condition requires occupying a hazard cell,
whereas the simulator normally blocks entering one. No replacement mapping was
invented: mapping signals to assemblies and routing outputs to actions need an
explicit, measurable contract and careful ablations.

## Memory And Attention

No standalone implementation literally named `MemoryMatrix`, `memory_matrix`,
or a rote knowledge store was found in the searched current source, preserved
desktop-older sources, or earliest available Git snapshot. This does not prove
such a design never existed outside the searched material.

The older `memory/semantic` code provides passive, offline-derived records,
provenance and a read-only registry. `memory/episodic` records and replays
episode structure. `memory/working_memory` and `memory/attention` implement
separate transient buffers and advisory hooks. Newer `memory/persistent` and
`knowledge` modules use append-only JSONL records. They are distinct
implementations; functional equivalence to an earlier matrix has not been
established. The legacy attention field was found in tests and integration
fixtures, not verified as an active controller of the current barrier loop.

Two concrete timing defects were repaired: the old attention field now retains
original gains separately from its normalized view, so repeated ticks do not
reapply total age to already-decayed gains; the old working-memory item tracks
its last decay step so changing bias affects only elapsed time. These are
transient-memory corrections, not evidence of learned attention.

## Next Questions

1. Define a small, explicit mapping from observable environment features to
   real assemblies and from neural state or a decision latch to action choices.
2. Compare field-only, neural-only, and combined policies under fixed independent
   RNGs and held-out courses; report collisions, success, steps and ablations.
3. Trace exactly how older episodic/semantic artifacts could inform those
   decisions without bypassing provenance or the existing authority gates.
4. Check lifecycle and restart behavior of the neural runtime before claiming
   learning or cross-episode retention; avoid changing the Ohana seed or firing
   constants until controlled evidence justifies it.
