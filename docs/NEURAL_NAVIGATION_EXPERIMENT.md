# Experimental Neural Navigation

## Scope

This is a small, cold-start, in-memory experiment. It does not train weights,
create persistent knowledge, prove AGI, or replace the existing field policy.
No user memory or model files were modified. The default environment loop still
uses the original field policy; the adapter is opt-in.

`ExperimentalNeuralNavigation` assigns four interleaved groups in the existing
`pfc/L5_POLICY_A` population to north, south, east and west. This assignment is
an engineering hypothesis, not an established biological or learned meaning.
The existing hand-built attraction/repulsion field provides directional input
to these groups. After one `BrainRuntime` step, their mean firing-rate proxies
are converted to movement probabilities by a fixed softmax. When already next
to the target, the existing deterministic ENGAGE reflex is used instead.

The comparison uses a fresh 8,559-assembly runtime for each trial, `dt=0.01`,
500 resources, separate policy and neural random generator instances, and no
10,000-step homeostasis warm-up. The results below used the same integer seed
for both generators, so their initial sequences can be correlated. Separate
instances prevent shared-state consumption, not statistical dependence. Modes:

- `field`: the existing hand-built field directly selects actions.
- `neural`: the field stimulates PFC groups; their firing selects movements.
- `uniform`: the same PFC stimulation occurs, but its readout is ignored and
  movement is sampled uniformly from the four directions.
- `neural_unstimulated`: neural readout selects movements but the additional
  directional stimulation is zero. Ordinary runtime/encoder inputs and the
  target ENGAGE reflex remain present.

Field mode includes the existing small SCAN/WAIT probabilities; neural and
uniform modes choose among four movements plus the same target reflex. This is
an imperfect baseline comparison, not a controlled neuroscience study. The
second course was designed for this experiment and is not a preregistered
held-out benchmark. Three seeds or fewer cannot establish statistical reliability.

## Original Observations (Shared Seeds)

Numbers are `steps / hazard collisions`; `fail` means resources were exhausted.

| Course | Seed | Field | Neural | Uniform | Neural without directional stimulation |
| --- | ---: | --- | --- | --- | --- |
| Original barrier | 0 | 271 / 104 | 305 / 66 | fail, 476 / 24 | fail, 476 / 24 |
| Original barrier | 1 | 252 / 105 | 213 / 39 | fail, 484 / 16 | fail, 484 / 16 |
| Alternate | 0 | 48 / 4 | 166 / 9 | fail, 473 / 27 | fail, 473 / 27 |
| Alternate | 1 | 53 / 23 | 134 / 12 | fail, 475 / 25 | fail, 475 / 25 |
| Alternate | 2 | 54 / 10 | 164 / 2 | 184 / 7 | not run |

Field and stimulated-neural modes succeeded in all five sampled trials; uniform
succeeded in one of five; the unstimulated-neural control failed all four runs
performed. The neural policy took more steps than the field on all three
alternate-course trials. Hazard collision counts alone do not measure efficiency:
an agent can avoid hazards while failing to make progress.

For the two alternate-course seeds shared by the neural and unstimulated runs,
the mean maximum directional probability was approximately 0.31 with input and
0.25 without it. That is an average probability, not a measure of correctness.
The exact same seed can produce different trajectories because the controller
changes the action probabilities and therefore subsequent observations.

These observations support a limited claim: field-derived stimulation can
affect PFC firing and the experimental readout can influence simulated movement.
They do not show that Delta learned the course, discovered the field, improved
across episodes, uses its decision latch to choose directions, or outperforms the
existing hand-built controller. More seeds, courses, ablations and a genuinely
independent evaluation are needed.

## Domain-Separated Seed Follow-Up

The alternate course was also run with domain-separated seeds and the same
500-resource limit. Entries are steps / collisions; failure means exhaustion.

| Seed | Field | Neural | Uniform | Neural without directional stimulation |
| ---: | --- | --- | --- | --- |
| 0 | 36 / 0 | 81 / 6 | 82 / 7 | 82 / 7 |
| 1 | 52 / 11 | 109 / 5 | fail, 469 / 31 | fail, 470 / 30 |

All four controllers succeeded for seed 0, illustrating why individual success
is not evidence that the readout learned or outperformed chance. For seed 1,
field and stimulated neural succeeded while both controls exhausted resources.
The stimulated controller took more steps than the field on both seeds. These
two runs are exploratory and do not settle effectiveness or generalization.
The benchmark script received a small seed-validation edit during this run, so
its reported end-of-run hash is not a verified fingerprint of loaded code.

## Prospective Matched-Control Protocol

Before executing this follow-up, fix two new layouts (`evaluation_vertical`
and `evaluation_horizontal`), seeds 10 and 11, a 300-resource limit, and four
modes: `field_cardinal`, `neural`, `uniform`, and `neural_unstimulated`. The
layouts are new to the previous tuning runs, but were designed by the same
developer and are not independent external validation. The cardinal field
control receives the same PFC input and target reflex as the neural mode, then
samples the field's four normalized movement weights directly. Compare
successes, step counts and hazard collisions, including failures. Do not tune
the model or change these layouts after examining results and call them held out.
Use domain-separated seeds and report the per-trial outcomes, not only averages.
These four samples per mode are exploratory, not a statistical efficacy claim.

## Prospective Planning-Assisted Protocol

Before running: evaluate `planned_direct` and `planned_neural` on the two
previously failed `evaluation_vertical` and `evaluation_horizontal` layouts,
using seeds 10 and 11, 150 resources, domain-separated RNGs and a fresh real
runtime per trial. The planner receives the simulator's entire grid and target,
recomputes a bounded shortest route at each observation, and is not learned.
Both modes stimulate PFC with the next planned direction; direct mode acts on
the plan while neural mode samples the PFC readout. Both retain the deterministic
target ENGAGE reflex. Compare successes, collisions and elapsed steps rather
than claiming that shortest-path planning itself is neural intelligence. These
layouts were previously inspected and are not held-out tests for this planner.

For bridge diagnosis only, a separate 80-resource run on seed 10 for each
layout will count the fraction of neural movement selections equal to the
planner's current suggested direction. This is action agreement, not success,
calibration, learned competence, or an independent evaluation.

### Planning Results

With a 150-resource budget, `planned_direct` succeeded in all four runs in 32
steps with zero collisions; `planned_neural` failed all four:

| Course | Seed | Direct steps / collisions | Neural steps / collisions |
| --- | ---: | --- | --- |
| Vertical | 10 | 32 / 0 | fail, 145 / 5 |
| Vertical | 11 | 32 / 0 | fail, 145 / 5 |
| Horizontal | 10 | 32 / 0 | fail, 125 / 25 |
| Horizontal | 11 | 32 / 0 | fail, 130 / 20 |

The plan uses an omniscient simulator map, not perception or learned memory.
The direct mode is deterministic, so its repeated success with different seeds
is not independent evidence. The extra 80-resource neural diagnostic selected
the planned movement 20/80 times on vertical seed 10 and 16/69 on horizontal
seed 10. These are dependent decisions from two trajectories, not a statistical
estimate of a general success rate. The comparison uses the same planner and
neural stimulation but the direct mode bypasses the neural readout; the result
points to poor plan-to-neural-action transfer, not to a demonstrated benefit of
neural dynamics. No neural parameters were tuned during these tests.

The first run's benchmark script hash was
`7e4299a20145473b0e874bd54b8a4b14682b8b1a3fe088daaca934969212e98d`.
It was subsequently changed to count plan agreement and nested ENGAGE reflexes.
Raw JSON was emitted to the terminal, not retained as a separate artifact.

```powershell
.\.venv311\Scripts\python.exe -B tools\benchmark_neural_navigation.py --seeds 10 11 --courses evaluation_vertical evaluation_horizontal --modes planned_direct planned_neural --resources 150 --rng-scheme domain-separated --progress
```

### Results

All 16 trials exhausted their 300 resources without reaching the target.
Entries below are steps / hazard collisions; no entry is a success.

| Course | Seed | Matched field | Neural | Uniform | Unstimulated neural |
| --- | ---: | --- | --- | --- | --- |
| Vertical | 10 | 231 / 69 | 251 / 49 | 288 / 12 | 288 / 12 |
| Vertical | 11 | 227 / 73 | 261 / 39 | 285 / 15 | 285 / 15 |
| Horizontal | 10 | 226 / 75 | 256 / 44 | 289 / 11 | 289 / 11 |
| Horizontal | 11 | 217 / 83 | 256 / 44 | 288 / 12 | 288 / 12 |

The neural readout had fewer collisions than the matched field in each pair,
but all failed and remaining distance varied. Fewer collisions alone do not
establish superior navigation: uniform and unstimulated policies also collided
less while failing. The target can be engaged from an adjacent cell; a separate
breadth-first route replayed through the actual simulator completes each layout
in 32 steps including ENGAGE, leaving 268 of 300 resources. That route is an
omniscient test oracle, not a capability demonstrated by Delta. The experiment
does not establish whether a larger resource budget or a different seed would
succeed. It demonstrates that these policies can become trapped on layouts
requiring detours, not that the neural substrate independently plans a route.

The 16 episodes executed 4,225 runtime steps, with 592.633 seconds summed
episode time on this machine under varying load. The run emitted JSON to the
terminal; raw JSON was not retained as a separate artifact. The benchmark
script's end-of-run SHA-256 was
`ffb853b4123839ab860d7776e355ae3fa087bb62de5b283a2555ce47c3f117e8`;
the script was subsequently updated to add optional progress reporting. Selected
file hashes are not a complete environment fingerprint. A fresh session can
repeat the fixed protocol with:

```powershell
.\.venv311\Scripts\python.exe -B tools\benchmark_neural_navigation.py --seeds 10 11 --courses evaluation_vertical evaluation_horizontal --modes field_cardinal neural uniform neural_unstimulated --resources 300 --rng-scheme domain-separated --progress
```

## Reproduction

From the project root, run a bounded comparison without writing runtime data:

```powershell
.\.venv311\Scripts\python.exe -B tools\benchmark_neural_navigation.py --seeds 0 1 --courses original alternate --modes field neural uniform neural_unstimulated --rng-scheme shared-seed
```

The script prints JSON with trial outcomes, action digests, and hashes for a
selected subset of source/configuration files. Those hashes are not a complete
environment fingerprint. Runtime timings depend on machine load. The original
reported runs occurred before the source-hash output was added, so the printed
hashes from a rerun are not retroactive evidence for those runs.
Hashes are calculated after trials, not continuously during execution.
The default seed scheme is now `domain-separated`: neural and policy seeds are
derived from different SHA-256 prefixes and recorded in the JSON. This avoids
identical initial generator seeds but does not prove statistical independence.

## Legacy Latch Follow-Up

`tests/runtime_gsr/test_legacy_latch_characterization.py` supplies synthetic
alternating striatal winners while dominance separation and relief remain above
threshold. The existing latch commits after the configured number of steps,
even though the winner alternates, because the counter tracks threshold
satisfaction rather than winner identity. This is characterization of an
edge case, not proof that actual smoothed dynamics reach that sequence or that
the original tuning intended winner persistence. The behavior was not changed.
Before connecting the latch to navigation, instrument real trajectories and
decide explicitly whether sustained dominance means sustained winner identity;
compare any opt-in alternative against the original without changing defaults.
