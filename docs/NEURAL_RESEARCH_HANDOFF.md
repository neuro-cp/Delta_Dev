# Delta Neural Research Handoff

## Purpose

The user wants a usable assistant that learns and adapts during operation, while
preserving the original brain-inspired neural system and integrating it with the
later symbolic architecture where evidence supports doing so. Persistent symbolic
memory is useful but is not equivalent to adaptive neural connection strengths.
Do not discard the original neural system because it is incomplete. Preserve the
Ohana seed, user memory, unrelated projects, and original model weights.

This publication is a selective snapshot of the recent neural and attention
work layered onto the newer `codex/delta-cognitive-core` history. The user's local
checkout contains additional uncommitted files and mixed versions not included in
this commit. Do not assume this branch is a complete copy of that checkout.

## Findings

- In the legacy neural runtime, declared inter-region inputs were written after
  physiology and cleared before the next step. Matched-seed experiments found
  no output difference when that propagation was disabled. This does not rule
  out other advisory or non-neural communication.
- Opt-in `connectivity_mode="delayed"` delivers those inputs one step later;
  `"targeted"` additionally respects declared source populations. Defaults
  remain legacy pending longer stability and behavioral validation.
- The PFC runtime has six populations of 200 assembly-level units. Structural
  differentiation reaches only the first population, and inhibitory-labeled
  cells have positive runtime input signs. Labels alone do not implement an
  inhibitory circuit. Region-level output averaging also differs from the
  source-specific routes in configuration.
- Source-specific short runs show MD stimulation affecting PFC, and direct PFC
  L6 stimulation affecting MD. Stimulating the separate policy group did not
  affect MD in the tested run. The PFC microcircuit and long-run behavior are
  not validated; do not assume biological fidelity or general intelligence.
- On two difficult grid layouts, the direct full-map planner succeeded in all
  four tested cases, while movement sampled through the current neural readout
  failed all four, both with legacy and experimental delayed connectivity. The
  planner uses privileged full-grid information and is not learned behavior.

Detailed experimental protocols, measurements and caveats are in
`docs/PFC_VIABILITY_ASSESSMENT.md`, `docs/NEURAL_NAVIGATION_EXPERIMENT.md`, and
`docs/NEURAL_ORIGINS_REVIEW.md`. The latest local selected regression run passed
361 tests, but that run was on the mixed local workspace, not a clean checkout
of this publication.

## Next Work

1. Deliver a usable model-backed assistant with persistent cross-session context.
2. Implement and evaluate real online adaptation, not just recording memories:
   compare independently verified learning and retention with non-adaptive baselines.
3. Analyze PFC internal connectivity, inhibitory behavior and the competition
   kernel's late transient writes. Test neural adaptation with isolated state,
   clear controls and independent evaluation; avoid silently retuning defaults.
4. Keep code and weight changes reversible and bounded; do not modify the user's
   original model weights or saved memory as part of an experiment.

The existing formal Codex goal was usage-limited and could not be replaced while
unfinished. This document is a continuation handoff, not evidence of an active
goal or completed AGI, neural learning, or defense readiness.
