# PFC Viability Assessment

## Scope

This assessment concerns the compiled `human_default` / `awake` /
`experimental` BrainRuntime, not biological validity or every Delta runtime.
The analysis uses matched-randomness, in-memory experiments, no model training,
and no persistent memory changes. Population outputs are firing-rate proxies,
not individual spiking neurons.

## Findings Before Correction

- The compiled runtime has 8,559 assemblies. PFC has six populations with
  200 assemblies each. PFC structural differentiation only reaches the first
  population, `L2_3_PYRAMIDAL`: its tau values are 15, 25 and 37.5. All 200
  `L5_POLICY_A` units retain tau 25, as do the other four populations. The
  differentiation adapter truncates the flattened region to 200 units.
- PFC `INTERNEURONS` are declared inhibitory, but their 200 instantiated
  `PopulationModel.sign` values are +1. The population type label is not read
  as a sign by the constructor. Sign affects a cell's input dynamics; it is not
  by itself a complete model of inhibitory synapses. The configured nested
  semantic subpopulations also are not instantiated as separate tags here.
- `BrainRuntime._propagate_connectivity` aggregates every population in a source
  region even when an output declares `source_population`. The code uses the
  `outputs` routes; declarative `inputs` do not independently create routes.
  This does not establish faithful layer-specific PFC-to-striatum or PFC-to-MD
  transmission.
- Runtime order clears inputs, steps populations, and only then applies declared
  connectivity. The following step clears those inputs before physiology uses
  them. In two 30-step matched-seed ablations, disabling propagation produced
  exactly zero output difference across all 8,559 assemblies at every sampled
  step. Nonetheless, nonzero PFC inputs were written after each step. This is
  evidence about this execution path, not proof that advisory context, special
  adapters, or all other inter-region mechanisms are absent.
- With matched random draws, directly stimulating MD changed MD activity but
  produced no PFC output change. Directly stimulating one PFC policy group
  changed that group but produced no MD output change in the 30-step run.
  Thus the PFC units respond to direct input, but the declared loop is not
  demonstrated in legacy mode.
- The prior navigation adapter's four-direction assignment is an external
  experimental convention. It is not evidence that PFC learned those meanings,
  nor that its decision latch participates in that navigation policy.

These findings point to an incomplete implementation of the intended regional
network, not a demonstration that the whole project or biological inspiration
is unworkable. They do mean it would be premature to fix the readout by merely
tuning gains or claim that the existing PFC is a viable executive network.

## Experimental Timing Correction

`BrainRuntime(..., connectivity_mode="delayed")` is opt-in. It accumulates
declared connectivity inputs at the end of a step and delivers them after the
input reset on the next step. Default `legacy` behavior is unchanged. In a
30-step seed-13 audit, propagation ablation changed output by up to 0.01847;
stimulating MD changed PFC output by up to 0.0001463; stimulating PFC changed
MD output by up to 0.000004204. These are small rate-proxy differences, not
evidence of cognition, correctness of routing, or long-run stability.

The delayed mode still aggregates all source populations, does not implement
the declared inhibitory microcircuit, and may activate feedback paths that were
not previously exerting physiological effects. It must not become the default
without bounded stability and behavioral comparisons. Other late writes, such
as competition's direct writes to transient `input`, are not corrected by this
connectivity-only option and need a separate analysis.

## Prospective Follow-Up

Before running, compare `planned_direct` and `planned_neural` on the previously
examined vertical and horizontal layouts, seeds 10/11, budget 150, domain-
separated RNGs, and opt-in delayed connectivity. Reuse the prior legacy results
as the reference, retain matched conditions, and report all outcomes. These
are exploratory layouts, not independent held-out validation. Also audit 100
steps of activity for nonfinite values and clamp saturation before recommending
any broader use.

The source-routing inventory found seven explicitly named output sources, all
present in their compiled source regions, and 11 of 77 declared outputs whose
target region had no populated runtime assemblies. Added separate opt-in
`connectivity_mode="targeted"`: it uses delayed delivery and honors an explicit
source population, skipping unresolved source names instead of broadcasting the
whole region. Outputs without a source population retain region averaging.
Before evaluating this mode, run the same 100-step seed-13 activity audit and
compare its signal paths with delayed region-average propagation. This is a
route-specific intervention, not a claim that the PFC microcircuit is complete.

## Follow-Up Results

- In four 100-step conditions with seed 13 and delayed connectivity, none of
  the 8,559 assemblies had nonfinite activity/output or reached an activity
  clamp; peak absolute activity was at most 0.861. This is not a long-run or
  multi-seed stability guarantee. The source-target queue covered at most 4,552
  distinct assemblies in those runs.
- Under delayed connectivity, direct planning succeeded 4/4 in 32 steps with no
  collisions on the previous two courses and seeds 10/11. Planned neural action
  failed 4/4 at the 150-resource limit (steps/collisions: 144/6, 145/5,
  125/25, 129/21). The timing fix enabled propagation but did not demonstrate
  improved navigation. Raw run output was terminal-only.
- In the targeted 100-step seed-13 audit, all four original conditions also had
  zero nonfinite samples and zero clamp hits. MD stimulation changed PFC output
  by at most 0.002117. Directly stimulating `L5_POLICY_A` changed its PFC output
  but changed MD output by exactly zero in that sample, unlike the region-average
  delayed mode. This is expected for a specified L6 output unless a functioning
  pathway connects policy activity to L6; it is not proof that such a path can
  never exist in other modes or time ranges.
- In a targeted 30-step intervention, directly stimulating `L6_PYRAMIDAL`
  changed MD output by at most 0.0001009. This confirms an observable effect
  through the specified route under the tested conditions, not the viability of
  the entire PFC executive circuit.

Do not promote either experimental connectivity mode by default yet. Evaluate
intra-PFC coupling and inhibitory semantics as separate, explicitly specified
interventions; compare targeted vs delayed vs legacy under longer stable runs,
independent seeds, and behavioral tasks. Audit the 11 unpopulated target routes
and the late competition input writes. Preserve tuned configs and the Ohana seed.

```powershell
.\.venv311\Scripts\python.exe -B tools\audit_pfc_viability.py --steps 30 --seed 13 --connectivity-mode legacy
.\.venv311\Scripts\python.exe -B tools\audit_pfc_viability.py --steps 30 --seed 13 --connectivity-mode delayed
```
