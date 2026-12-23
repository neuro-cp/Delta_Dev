# DELTA Architecture

## Client Boundaries

Conversation, coding, automation and future sensory interfaces are clients,
not owners of the substrate. The local assistant calls CognitiveCycle with
scoped working memory. A stable operator address identifies a slot; an
immutable version and its evidence identify what was true for that turn.
Correcting retrieval, revising a value and excluding a context are different
operations. Feedback alters selection, never the value of a lesson.

A local forecast may direct a question but cannot answer it. The forecast
must be recorded before the later operator lesson. Predictions, recalled
answers, unverified public summaries and model proposals cannot validate
themselves. Only approved public titles and a bounded related public term
may enter the current network adapter. No private conversation upload.

The reduced attention circuit and the opt-in whole-network simulator are
distinct experiments. A simulated choice is not an execution permission.
Preserve historical dynamics as controls; require causal, task-level evidence
before changing a default.

## What Delta Is

Delta is a persistent cognitive substrate. Its purpose is to accumulate
experience, organize knowledge, form relationships, allocate attention, reason,
act, evaluate outcomes, and improve its internal organization over time.

Delta is not a chatbot, an LLM wrapper, or a loose collection of utilities.
External AI models are plugins and interpretive surfaces. They may assist the
cycle, but they must not become hidden authority inside the substrate.

## Cognitive Substrate

The substrate is the persistent state and service architecture that allows
Delta to continue across sessions. It includes memory, relationships,
attention, goals, reflection, learning, and execution boundaries.

The substrate must be:

- persistent across runs
- inspectable
- modular
- explicit about authority
- capable of accumulating experience without silently mutating core behavior

## Canonical Cognitive Cycle

Delta evolves around this cycle:

```text
Observe
Attend
Interpret
Reason
Plan
Act
Evaluate
Learn
Consolidate
Reflect
Observe
```

Not every stage is fully implemented yet. However, every new subsystem should
identify where it receives information from the cycle and where it contributes
back into the cycle.

## Memory Layers

Delta uses layered memory. These layers should remain conceptually separate
even when early implementations share storage mechanics.

### Experience Memory

Immutable raw observations, actions, outputs, documents, conversations, sensor
events, and operator notes. This is the autobiographical substrate.

### Semantic Memory

Consolidated knowledge derived from repeated or trusted experiences. Semantic
memory may change over time through explicit consolidation and evidence-backed
justification updates. Confidence should be derived from that justification,
not silently mutated as standalone state.

### Episodic Memory

Linked sequences of experiences. Episodic memory preserves temporal context:
what happened, in what order, under what conditions, and with what result.

### Working Memory

Temporary active cognition: current prompt, active goals, attended context,
reasoning state, and transient hypotheses. Working memory is not the durable
source of truth.

## Canonical Regions

Regions are services with explicit state and interfaces, not hard-coded brain
analogies.

- Memory Region: owns experience, semantic, episodic, and working memory.
- Relationship Region: records links such as temporal sequence, similarity,
  contradiction, dependency, hierarchy, causality, and reinforcement.
- Attention Region: ranks what matters now. Attention is not retrieval.
- Reasoning Region: transforms attended context into conclusions.
- Planning Region: selects possible future actions.
- Goal Region: tracks active objectives and priorities.
- Agency Region: proposes what Delta should do next from goals, planning,
  simulation, self-model, and confidence signals without executing.
- Executive Controller: prioritizes goals and allocates cognitive focus without
  replacing attention or execution.
- Learning Region: proposes durable changes from experience.
- Execution Region: performs bounded actions through explicit authorization.
- Reflection Region: evaluates what changed, repeated, failed, or should be
  consolidated.
- Self Model Region: derives Delta's current capabilities, limitations,
  metrics, health, and temporal continuity from existing regions.
- Simulation Region: evaluates hypothetical futures without executing,
  planning, or mutating state.

## Interface Principles

Every subsystem should:

- own its state
- expose explicit interfaces
- participate in the cognitive cycle
- be independently replaceable
- avoid direct hidden mutation of other regions
- return structured outputs where possible

## Interface Surface Principle

Delta may expose many interfaces over time: conversation, coding, automation,
robotics, dashboards, APIs, and future embodied inputs.

These interfaces are clients of the substrate. They are not the substrate
itself.

Never optimize the architecture around a single interface. Conversation is one
possible surface over Delta's cognition, not the organizing principle of Delta.

## Conversational Accessibility Principle

Delta must remain useful to regular people, not only technical operators. The
default surface should be conversational-first: a user should be able to ask
ordinary questions, brainstorm, plan, explain, summarize, and request help
without needing to understand substrate internals, replay queues, proposition
records, or governance machinery.

Governed cognitive capabilities such as evidence review, substrate memory,
contradiction analysis, replay, rollback, approval workflows, diagnostics, and
investigation tools remain essential, but they should appear through
intelligent routing, progressive disclosure, or explicit modes. They must not
be required for basic interaction.

This does not make Delta a generic chatbot. The substrate remains the center of
authority. The conversation layer is the humane operating surface over that
substrate: simple by default, inspectable when needed, and governed whenever
state, evidence, memory, or external providers are involved.

## Separation Of Cognition And Presentation

Delta's internal cognitive process must remain fully observable, but it should
not be exposed by default. The operator experience is layered:

- Conversation is the default surface. It shows natural answers, useful
  uncertainty, and only the amount of reasoning that helps a regular user.
- Developer Overlay exposes the complete reasoning process: routing, retrieved
  concepts, rejected candidates, Working Reasoning Set contents, proposition
  comparison, graph traversal, confidence, safety gates, local/provider routing,
  replay decisions, memory decisions, and performance metrics.
- Database and Diagnostics inspect and repair cognition itself: concept search,
  graph exploration, replay history, duplicate detection, concept quality,
  missing-edge detection, substance repair, storage health, and SQLite status.

The invariant is: hide implementation, not capability. Developer-facing
information must not be deleted merely because it is not appropriate for normal
conversation. It should move to the layer where it answers the right question:
Conversation answers "what should I know?", Developer Overlay answers "why did
Delta answer this way?", and Database/Diagnostics answers "how is Delta built
internally?"

## Reasoning Provider Principle

External and local models are reasoning providers, not the substrate.

Delta receives canonical inference results with model identity, provider,
answer, raw output, confidence, latency, token counts, evidence, and metadata.
The substrate must not depend on whether an answer came from Phi, Qwen, Llama,
GPT, a mock provider, or a future provider.

Models propose. Delta evaluates, validates, governs, and revises knowledge.

Provider identity is an implementation detail. Persistent memory, knowledge,
evidence, governance, goals, and self-model state belong exclusively to Delta,
not to Phi, Qwen, Llama, GPT, or any future reasoning provider.

Delta should perform capability selection before provider selection. It should
ask what the current cognitive task requires, such as reasoning, planning,
retrieval, translation, mathematics, coding, vision, speech, search, or
optimization, then route to one or more providers only when those providers can
contribute useful capability under governance.

The Capability Planner records this decision explicitly. A provider route may
consume a capability plan, but it must not replace one. Provider allocation is
an implementation detail of capability planning.

Routing policy is explicit: deterministic routes avoid provider inference,
local providers are preferred before cloud providers, and cloud use requires
explicit permission. Inference events are recorded through an append-only
observatory store with provider, model ID, route, task type, latency, token
counts, confidence, and evidence count. The observatory is an inference
observatory, not an LLM-only model tracker, because future providers may include
symbolic solvers, planners, search, vision, OCR, robotics, or external APIs.

Provider learning is derived from inference observatory records. It may profile
latency, confidence, evidence count, and capability-specific effectiveness, but
it must not create permanent hardcoded provider preferences. Provider learning
is evidence for future allocation, not authority.

Multi-model comparison measures agreement, confidence spread, latency spread,
and evidence availability across canonical inference results. Consensus is
non-authoritative: it can summarize agreement, but it must not override
evidence validation, provenance, contradiction handling, or governance.
Provider comparison is diagnostic. Delta is not a leaderboard, benchmark suite,
or provider-facing product.

Cognitive evaluation is separate from benchmarking. Evaluation cases run through
isolated stores and measure cycle behavior such as route, success, confidence,
latency, memory creation, relationship creation, learning records, and stage
coverage.

The Delta Console is a read-only observability surface. It may display model
inventory, inference observatory metrics, and recent inference events, but it
must not route, execute, validate, or revise knowledge on its own.
It may also display generated experiences, provider effectiveness, knowledge
quality, and world-model snapshots as observatory state only.

Runtime laboratory experiments must use isolated stores. Structured experiment
kinds may feed curriculum prompts into runtime ticks, but the resulting reports
must distinguish mechanical completion from cognitive quality findings.

## Benchmark Principle

Progress should be measured as capability change over experience, not subsystem
count.

Benchmark reports must separate:

- engineering correctness: tests pass, runtimes complete, stores remain
  consistent
- cognitive correctness: prediction accuracy, prediction coverage,
  contradiction pressure, calibration, evidence quality, and belief stability
- task performance: coding, research, scheduling, planning, analysis, and other
  domain outcomes improve on held-out tasks

If a benchmark dimension lacks evidence, report `insufficient_data` rather than
guessing. A benchmark should be able to compare 100, 1,000, 10,000, and larger
experience runs and answer whether Delta became more capable, not merely larger.

## Curriculum Principle

Delta should receive directed experience, not random inference.

The Curriculum Engine generates structured cognitive tasks across domains such
as arithmetic, logic, causal reasoning, abstraction, planning, scheduling,
contradiction, prediction, uncertainty, language, software engineering,
scientific reasoning, government workflows, and research methodology.

Curriculum tasks are experiences, not knowledge. They may enter evaluation,
reflection, learning, evidence, and governance pipelines, but they must not
directly create semantic knowledge or bypass provenance requirements.

Curriculum difficulty should adapt from observed performance. Weak domains
should receive more practice. Strong domains may increase difficulty.

## Experience Generation Principle

Reasoning providers may generate candidate experiences, not knowledge.

Generated experiences may include observations, hypotheses, plans, simulations,
predictions, and reflections. Each generated experience must preserve provider
provenance, remain pending governance by default, and explicitly forbid direct
knowledge promotion.

Generated experiences enter the existing evidence and governance pipeline.
Only governed evidence can later support semantic knowledge, prediction
validation, contradiction resolution, or confidence revision.

## World Model Principle

The world model is built from governed experience, not provider assertion.

World-model records may represent objects, events, and relationships such as
mentions, dependencies, causes, effects, agents, actions, states, and time. The
first implementation extracts objects, events, and mention relations from
accepted, supported, or validated experiences only.

Pending generated experiences must not enter the world model until governance
accepts them.

## Attention Principle

Attention is not retrieval.

Retrieval answers: what exists?

Attention answers: what matters right now?

Attention may use retrieved memory as one input, but it should also account for
recency, confidence, novelty, contradiction, goal relevance, task relevance,
operator priority, salience, and future nervous-system signals.

## Evidence Principle

Evidence is the currency of durable cognition.

Knowledge promotion, prediction validation, contradiction resolution, self-model
assessment, and confidence revision must be justified by evidence. Confidence is
a derived summary of supporting evidence, counter-evidence, validation history,
contradiction pressure, and provenance.

Delta should always be able to answer: what evidence changed this belief?

## Authority Principles

- Raw memory has no execution authority.
- Model output has no execution authority.
- Reflection has no execution authority.
- Learning proposals have no execution authority until explicitly promoted.
- Execution requires explicit bounded interfaces.
- Inspection and audit surfaces remain read-only.

## Current Architecture Status

Implemented early:

- CLI developer entrypoint
- orchestration loop
- mock and real model plugin routes
- append-only persistent experience memory
- first cognitive cycle wrapper
- relationship records for cycle links
- simple attention ranking over recalled memory
- attended memory context forwarded into orchestration as advisory metadata
- structured reflection records
- reflection quality metadata scoring whether success, output, attention,
  working memory, consolidation candidates, and repetition were observed
- non-authoritative Learning Region records
- cycle-attached learning stage producing semantic candidates, confidence
  update suggestions, questions, and goal candidates
- semantic knowledge records with provenance
- explicit semantic consolidation from learning records
- contradiction records for preserved conflicting claims
- prediction records generated from sufficiently confident knowledge
- evidence-aware prediction validation through append-only supported or failed
  prediction revisions
- per-cycle working memory context assembled from observation, attention,
  semantic knowledge, and predictions
- generated self-model snapshots with temporal continuity, cognitive metrics,
  and health indicators
- self-model observations for contradiction pressure, prediction evaluation
  gaps, learning without consolidation, and memory fragmentation
- non-executing simulation reports over hypothetical futures
- append-only goal records
- proposed plans that survive across sessions
- explicit decision records for proposed plans
- agency proposals that answer what Delta should do next without execution

## Runtime V2.8 Validation Surface

Runtime V2.8 adds a validation and hardening layer over the current local
runtime scaffold. It is not a new authority path.

The validated local pipeline is:

```text
ask
-> unknown detection
-> retrieval
-> evidence
-> provider advisory
-> evaluator
-> candidate memory
-> approval gate
-> recall
-> synthesis
```

Runtime V2.8 also adds deterministic failure injection, fixture-only stress
testing, observability dashboards, architecture-audit recommendations, and
expanded regression coverage. All V2.8 work remains report/test oriented.

V2.8 does not enable training, model artifact creation, provider authority,
HYB1 promotion, scheduler/background workers, action execution, autonomous
memory mutation, or authoritative recall.

Incomplete:

- applied goal evolution from learning/reflection
- completed plan execution histories
- action beyond returning orchestration output
- derived confidence from evidence-backed justification history
- deeper semantic prediction validation beyond first-pass claim scoring
- durable attention state
- scheduled consolidation
- simulation feedback into prediction evaluation and planning
- live visual and auditory input
- regulable nervous-system signals

## Working Memory

Working memory is the temporary active context for one cognitive cycle. It is
assembled, inspected by reflection, and then discarded.

Current working memory inputs:

- current observation
- attended experience memories
- related semantic knowledge
- open predictions

Working memory is advisory context. It does not persist as truth and has no
execution authority.

## Self Model

The Self Model is a derived region, not an authoritative region. It must not
become another persistent database of facts.

Every Self Model field should be computed from existing regions whenever
possible. If information already exists elsewhere, the Self Model should
reference or summarize it rather than duplicate it.

Current Self Model outputs:

- current capabilities and limitations
- knowledge coverage
- confidence distribution
- prediction status and accuracy when outcomes exist
- contradiction pressure
- recent learning
- temporal continuity across today, the last seven days, and full history
- subsystem health
- cognitive health indicators
- structured self-observations generated from metrics

Self-observations are generated report outputs. They are not semantic knowledge
and have no execution authority.

## Simulation

Simulation is not execution and is not planning.

The Simulation Region evaluates hypothetical futures using working memory,
semantic knowledge, relationships, predictions, and goals when available. It
returns hypothetical outcomes, confidence estimates, risks, supporting evidence
references, and rationale.

Planning may eventually consume simulation reports. Simulation itself must not
choose actions, mutate state, or bypass the cognitive cycle.

Simulation tokenization is cached as a bounded performance optimization. This
does not change simulation authority or persistence.

## Agency

Agency answers: what should Delta do next?

Agency owns no knowledge and has no hidden execution authority. It consumes
goals, planning, simulation, confidence, attention outputs, self-model signals,
and working memory when available. It returns inspectable proposals only.

Current Agency implementation:

- persistent append-only goal records
- executive goal prioritization
- non-executing plan generation from goals and simulation
- explicit decision records that score expected reward, goal satisfaction,
  confidence, resource cost, and risk
- intrinsic virtual goals derived from self-model observations when no
  persistent goals exist

Agency determines what deserves action. Attention determines what deserves
thought. Planning determines how action might proceed. Execution determines
what actually happens through bounded interfaces.

Agency proposals, plans, and decisions do not execute automatically.

## Knowledge Layer

Knowledge is not raw memory. Knowledge is consolidated semantic structure
derived from experience, relationships, reflection, and learning records.

Current knowledge implementation:

- semantic knowledge records are stored separately from autobiographical memory
- every semantic record preserves supporting evidence and creation source
- revisions append new records rather than overwriting old records
- contradictions preserve both claims and link them through contradiction records
- contradiction resolution appends a resolved contradiction revision with
  evidence and rationale; it never deletes either claim
- predictions are generated from sufficiently confident semantic records
- prediction validation compares extracted claims against later evidence,
  preserves supporting or failing observation IDs, and records an evidence score
  on the appended prediction revision
- prediction quality metrics summarize latest prediction state, including
  evaluated coverage, accuracy, failure rate, and average evidence score
- confidence should become a consequence of evidence, validation history,
  contradictions, and provenance rather than a manually updated field
- semantic knowledge revisions are append-only records that preserve the prior
  concept ID in `revision_history` and carry justification metadata explaining
  derived confidence
- relationship records carry confidence, weight, and reinforcement count;
  repeated evidence strengthens relationships through append-only revisions
- knowledge quality reports summarize evidence, counter-evidence,
  relationships, prediction outcomes, validation history, revision history,
  derived confidence, and uncertainty without mutating semantic records

Knowledge has no direct execution authority.

Knowledge distillation is report-only until explicitly governed. Distillation
may identify stable concepts, weak concepts, and discard candidates from
knowledge quality reports, but it must not promote, delete, or rewrite
knowledge automatically.

Codex mentorship is an engineering workflow, not a cognition editor. Codex may
inspect runtime reports, knowledge quality, contradiction pressure, provider
allocation, and observatory evidence, then propose architecture or governance
work. Codex must not directly edit Delta's memories, beliefs, goals, or
self-model as if they were its own cognition.

## Reasoning Provider Runtime

Reasoning providers are interchangeable cognitive components. Delta's objective
is not to expose provider identity to the user or crown a single winner, but to
integrate provider capabilities under one governed cognitive substrate.

Provider identity is an implementation detail. Persistent memory, knowledge,
evidence, governance, goals, runtime history, and the self-model belong to
Delta.

Current provider runtime implementation:

- local GGUF models are discovered dynamically from `G:\models`
- discovered models are not assumed usable until the Provider Qualification
  Suite proves load, inference, unload, and memory-return behavior
- capability planning happens before provider allocation
- routing uses capability-family priors and local providers before cloud
  escalation
- cloud providers are allowed only when explicitly enabled and no suitable
  local provider is available
- `ProviderManager` keeps at most one local provider resident at a time
- provider load/unload state can be published for console observation
- GPU layer offload is controlled by `DELTA_N_GPU_LAYERS`, explicit manager
  configuration, or the empirical recommendation stored in
  `data/model_runtime/provider_capabilities.json`
- the experiment scheduler runs capability-specific queues through serial
  provider allocation and scores generated experiences for utility,
  information gain, and surprise
- when `data/model_runtime/provider_capabilities.json` exists, experiment
  scheduling uses only qualified providers unless the operator explicitly
  overrides the qualification gate

The provider manager and scheduler are infrastructure. They do not own
knowledge, validate truth, or promote generated text. All generated experiences
must still pass through evidence and governance before knowledge formation.

Calibration curriculum generation is also infrastructure, not a cognitive
region. It designs higher-pressure experiences and rejects low-value prompts
before scheduling. It may optimize for novelty, information gain, surprise,
prediction opportunity, belief challenge, transfer, and cross-domain reasoning,
but it does not promote provider output into knowledge.

Provider qualification writes:

- `reports/provider_qualification.json`
- `reports/provider_qualification.md`
- `data/model_runtime/provider_capabilities.json`

The capability database is empirical hardware evidence for the current desktop.
It should be regenerated after changing models, llama.cpp builds, GPU drivers,
or offload policy.

Current desktop baseline:

- CUDA-backed `llama-cpp-python` is operational through the `.venv311`
  environment.
- Four text providers are qualified and backend validated on the RTX 3060
  12 GB: Llama 3.1 8B Q4_K_M, Mistral 7B Q4_K_M, Phi-3.1 Mini Q4_K_M, and
  Qwen2.5 7B Q4_K_M.
- The empirical offload recommendation for those four providers is
  `recommended_gpu_layers = 36`.
- The experiment scheduler consumes the capability database when allocating
  local providers and records utility, information gain, and surprise for the
  generated experience candidates.
- The first corrected integrated provider smoke run is recorded in
  `reports/provider_smoke_report.md`.

## Non-Negotiable Design Rule

Do not build isolated intelligence modules. Every new subsystem must participate
in the canonical cognitive cycle through well-defined interfaces. If a subsystem
cannot identify where it receives information from the cycle and where it
contributes back into the cycle, reconsider its design.

## Runtime ARC I Cognitive Kernel

Runtime ARC I adds an orchestration-only Cognitive Kernel above the current
runtime scaffolds. The kernel coordinates managers for experience, evidence,
recall, reasoning, learning, review, integration, and safety. It centralizes
routing, event flow, state snapshots, transaction lifecycle records, audit graph
links, capability registry lookup, and dynamic pipeline assembly.

The kernel is not a new authority source. It does not train, call providers,
mutate memory, mutate recall, execute actions, start schedulers, promote HYB1,
or change Model B defaults. Its purpose is cohesion: every cognitive operation
should become inspectable through kernel events, runtime state, transactions,
audit graph links, and safety checks before future substrate work begins.

## Runtime ARC II Knowledge Substrate

Runtime ARC II defines DELTA's internal semantic substrate. It is not document
storage, RAG, training, or provider integration. It introduces reviewable
knowledge objects for entities, concepts, observations, evidence, sources,
relationships, events, claims, hypotheses, procedures, and rules.

Every ARC II knowledge object carries provenance, confidence, review state,
audit id, and rollback token. Registries and the graph builder are deterministic
and non-authoritative. Semantic queries can inspect related concepts,
supporting evidence, contradictions, procedures, and observations, but ARC II
does not perform reasoning over those results.

ARC II performs no live persistence, no canonical memory mutation, no recall
mutation, no provider authority, no training, no action execution, no scheduler
activation, and no live knowledge integration.

## Runtime ARC III Reasoning Layer

Runtime ARC III introduces deterministic, transient reasoning over the ARC II
Knowledge Substrate. It builds reasoning contexts, session-only reasoning
graphs, hypotheses, evidence chains, contradiction presentations, confidence
propagation, alternative paths, counterfactual branches, goal-constrained
deliberation, explanation trees, reflection passes, self-consistency checks, and
reasoning transactions.

Reasoning is temporary. Knowledge is durable. Hypotheses are not facts. ARC III
never mutates the substrate, promotes hypotheses, writes memory, calls
providers, starts schedulers, trains models, or executes actions.

## Runtime ARC IV Knowledge Evolution

Runtime ARC IV determines whether reasoning should influence future knowledge.
It introduces simulation-only knowledge evolution through explicit governance:
integration candidates, version graphs, simulations, impact analysis,
contradiction workflows, multi-reviewer records, knowledge health metrics,
controlled integration transactions, rollback plans, evolution timelines,
diffs, and evaluation estimates.

ARC IV stops at `ready_to_integrate`. It does not perform live integration,
training, provider authority, scheduler activation, action execution, hidden
writes, autonomous memory, or knowledge mutation. Every future mutation must be
explicit, reviewed, rollback-capable, and fully audited.

## Runtime ARC VI Executive Cognition

Runtime ARC VI adds an executive cognition layer for goal-oriented
orchestration. The executive layer creates planning-only `ExecutiveGoal`
objects, decomposes them into tasks, selects candidate capabilities, estimates
resources, builds deliberation plans, checks constraints, requests escalation,
simulates multi-goal ordering, reflects on plans, and produces executive audit
records.

The executive layer coordinates cognition; it does not perform cognition as an
authority source. It does not reason directly, execute actions, call providers,
start schedulers, train models, mutate memory, mutate knowledge, promote HYB1,
or change Model B defaults. ARC VI's decision graphs and transactions are
transient planning artifacts.

## Runtime ARC VII-XXV Cognitive Runtime Scaffolds

Runtime ARC VII through ARC XXV add deterministic architecture scaffolds for
collaborative investigation, advisory specialists, governed evidence
acquisition, controlled tool/provider interfaces, integration previews,
evaluation, replay, domain packs, executive operations, cognitive OS design,
world modeling, multi-time memory, self-modeling, adaptive executive planning,
multi-runtime collaboration, distributed knowledge fabric, scientific
discovery, cognitive simulation, and a unified continuous adaptive runtime.

These layers are not authority layers. They do not browse, execute, train, call
providers, mutate memory, mutate knowledge, start schedulers, promote HYB1, or
change Model B defaults. They give future work a shared shape while preserving
the current safety boundary.

## Post-ARC XXV Exhaustive Runtime Modules

The compressed ARC VII-XXV scaffold has been expanded into dedicated,
testable runtime modules:

- `arc_07_investigation`
- `arc_08_specialists`
- `arc_09_external_evidence`
- `arc_10_tool_provider_runtime`
- `arc_11_controlled_integration`
- `arc_12_evaluation_regression`
- `arc_13_sleep_replay`
- `arc_14_domain_packs`
- `arc_15_executive_operations`
- `arc_16_cognitive_os`
- `arc_17_world_model`
- `arc_18_multitime_memory`
- `arc_19_self_model`
- `arc_20_adaptive_executive`
- `arc_21_multi_runtime_collaboration`
- `arc_22_distributed_knowledge_fabric`
- `arc_23_scientific_discovery`
- `arc_24_cognitive_simulation`
- `arc_25_continuous_runtime`

Each module has typed primitive objects, builder functions, validation,
safety-invariant reporting, audit summaries, demo payloads, report generation,
and static dashboard artifacts. The local answer path distinguishes scaffolded,
implemented-module, simulated-only, gated-future, and prohibited capabilities.

The expansion remains non-authoritative: no live provider authority, autonomous
browsing, tool execution, scheduler activation, training, memory mutation,
knowledge mutation, or HYB1 promotion is enabled.

## Post-ARC XXV Runtime Deepening

The post-ARC XXV deepening marathon moves the architecture toward robust
runtime modules without activating them. It adds 120 deterministic modules
across four batches:

- Batch A: runtime hardening
- Batch B: reasoning deepening
- Batch C: knowledge substrate deepening
- Batch D: executive deepening

Each deepening module has typed objects, builders, validators, audit helpers,
summary helpers, demo payloads, JSON export, graph export metadata, tests,
documentation, report generation, and dashboard generation.

All deepened capabilities remain `implemented_module_simulated_only` and
`gated_future_capability`. They are inspectable architecture, not authority.

## Post-ARC XXV Runtime Architecture Completion

The second post-ARC XXV overnight marathon completes the inert runtime
architecture surface across six additional batches:

- Batch E: kernel runtime integration
- Batch F: knowledge graph expansion
- Batch G: reasoning architecture expansion
- Batch H: knowledge evolution expansion
- Batch I: executive intelligence expansion
- Batch J: runtime infrastructure completion

These 210 completion modules deepen routing, lifecycle, dependency graphs,
diagnostics, serialization, graph metadata, metrics, audit surfaces, replay,
comparison, compatibility, and report generation across the existing runtime.

This is still architecture, not activation. Completion modules remain
`implemented_module_simulated_only`, `advisory_only`, and
`gated_future_capability`. They do not train, fine-tune, update models, call
providers, grant provider authority, browse autonomously, execute tools, start
schedulers or background workers, mutate memory, mutate knowledge, perform
hidden writes, promote HYB1, or change Model B defaults.

## Runtime Pathology Principle

After the post-ARC XXV completion pass, DELTA's primary risk is no longer
missing architecture vocabulary. The primary risk is incoherence from too many
safe but disconnected components.

Future work should prefer vertical integration, consumer mapping, middleware
contracts, and duplicate lifecycle consolidation over additional broad
scaffold generation. A module is not architecture-complete merely because it is
typed, tested, reportable, and safe. It must also have a clear creator,
consumer, validator, auditor, and place in an end-to-end cognitive workflow.

## Closed-Loop Semantic Consolidation Harness

DELTA now includes a deterministic E2E semantic consolidation harness. Its
purpose is to validate a whole cognitive cycle without enabling live training or
memory mutation.

The harness treats simulated consolidation as a laboratory substrate:

`ExperienceRecord -> SemanticRecord -> ReplayBatch -> ConsolidationCandidate ->
ConsolidationDecision -> SimulatedConsolidatedKnowledge -> Inquiry ->
SemanticRetrieval -> EvidenceAssembly -> GroundedSynthesis ->
AnswerWithUncertainty`.

Architectural boundary:

- Training cycle simulation is not model training.
- Simulated substrate writes are not canonical memory writes.
- Harness approval is not autonomous learning approval.
- Retrieval from simulated consolidated records is not live recall mutation.

This harness should be used as the reference shape for future vertical
integration passes.

## RC1 Runtime Coherence Layer

The RC1 coherence pass shifts DELTA from broad scaffold expansion to vertical
runtime cooperation.

Implemented coherence surfaces:

- Kernel-routed semantic consolidation vertical trace.
- Fixture document-to-audit vertical slice.
- Kernel answer envelope for local CLI answers.
- Read-only substrate query adapter between ARC II/RC1 artifacts and reasoning.
- Unified proposal/review/approval/integration state machine that stops at
  `integrated_disabled`.
- Central RC1 runtime artifact registry with producer, consumer, validator,
  auditor, and activation-status metadata.

All RC1 coherence surfaces remain deterministic, report-only or fixture-only,
and non-mutating. They do not train, fine-tune, update weights, call providers,
grant provider authority, execute actions, start schedulers or background
workers, mutate memory, mutate knowledge, perform hidden writes, promote HYB1,
or change Model B defaults.

Current architecture posture: RC1 manual scenario validation ready.

## RC1 Adversarial Validation Boundary

DELTA now includes an adversarial RC1 validation harness covering 30 required
runtime scenarios, including contradictory documents, domain-specific corpora,
missing provenance, corrupted graphs, circular references, duplicate entities,
rollback after simulated integration, specialist disagreement, incomplete
evidence, and a complete end-to-end cognitive cycle.

The validation result is not permission to enable live capabilities. It means
the deterministic RC1 fixture/runtime surfaces remained kernel-observable,
audited, non-mutating, and rollback-aware under adversarial pressure.

Current boundary:

- Live document adapters remain disabled.
- Providers remain disabled.
- Training remains disabled.
- Memory and knowledge mutation remain disabled.
- Specialist routing remains dormant/advisory.
- Executive planning remains non-executing.

Current posture: adversarial validation passed; proceed to manual human RC1
scenario validation before enabling any live capability.

## RC1 Activation Readiness Map

The RC1 activation-readiness map translates adversarial validation into a
sequenced activation plan. It does not enable live capabilities.

Current recommendation: Wave 0 manual RC1 validation only. The first later
live-ish candidate is fixture-only corpus ingestion into noncanonical semantic
records, but it remains disabled until manual validation, fixture provenance,
noncanonical output, no-mutation tests, and rollback-by-workspace deletion are
verified.

Activation semantics:

- disabled means no operator or runtime path may use the capability.
- fixture-only means local fixtures only, no live corpus, no provider call.
- read-only means query/inspection only, no recall or knowledge mutation.
- dry-run means outputs may be generated only into noncanonical workspaces.
- admin-gated and overwatch-gated require explicit future approval paths.

Safety boundary: no training, provider authority, autonomous browsing, action
execution, scheduler/background worker, memory mutation, knowledge mutation,
hidden write, HYB1 promotion, or Model B default change is allowed by RC1
readiness planning.

## RC1 Activation Wave Chain

The RC1 activation wave chain validates the planned sequence through Wave 7
without turning later capabilities live. The first actual enabled state is
fixture-only ingestion from `data/rc1_fixture_corpus` into noncanonical
semantic records. Read-only retrieval can synthesize grounded fixture answers
from those records with explicit uncertainty.

All later capabilities remain simulated, dry-run, or design-only:

- substrate writes are simulated deltas, not live knowledge mutation.
- rollback/evaluation is simulation-only.
- provider evidence is simulated and advisory-only.
- live corpus pilots remain blocked pending manual approval and allowlisting.
- learning/consolidation pilots remain disabled pending explicit future gates.

## RC1 Integrated Cognitive Runtime

DELTA now has a deterministic integrated runtime review surface that exercises
complete workflows rather than isolated modules. The integrated runtime uses a
20-document fixture corpus and connects semantic extraction, noncanonical
semantic records, read-only retrieval, contradiction detection, relationship
graph construction, evidence assembly, grounded synthesis, simulated proposal
creation, approval/overwatch simulation, rollback/evaluation simulation,
provider-evidence simulation, investigation planning, and self explanation.

This is runtime behavior over fixtures, not a new architecture layer. It does
not enable live providers, arbitrary corpus ingestion, canonical writes, live
learning, knowledge mutation, memory mutation, scheduler/background workers,
action execution, HYB1 promotion, or Model B default changes.

## OV1 Operational Validation

OV1 reframes the post-RC1 phase as operational validation rather than feature
activation. The goal is to prove that existing runtime capabilities behave
correctly under controlled conditions.

OV1 introduces a deterministic allowlisted local corpus loader and validates
the operational path:

```text
allowlisted corpus
-> semantic/entity/claim/source/confidence/uncertainty extraction
-> noncanonical knowledge graph
-> read-only retrieval
-> grounded answer with confidence, provenance, and uncertainty
-> contradiction clusters
-> investigation plan
-> executive review
-> self review
-> benchmark scores
```

OV1 remains noncanonical. It performs no provider calls, provider authority,
canonical memory writes, live knowledge mutation, memory mutation, learning,
scheduler/background worker activation, action execution, HYB1 promotion, or
Model B default change.

## OV2 Cognitive Quality And Activation Confidence

OV2 improves reasoning quality inside the existing governed OV1 runtime rather
than activating new capabilities. It introduces a deterministic proposition
layer over OV1 semantic records:

```text
semantic records
-> deduplicated propositions
-> proposition graph traversal
-> hypotheses
-> disconfirmation pass
-> higher-order synthesis
-> reasoning benchmarks
-> activation confidence review
```

The proposition layer collapses repeated semantic records into normalized
claims while preserving all supporting provenance. Duplicate evidence adds
source traceability, not extra truth. Hypotheses remain temporary reasoning
objects, and disconfirmation searches for conflicting or missing evidence
before synthesis.

OV2 marks only read-only substrate retrieval, grounded answer synthesis, and
the evaluation/regression loop as future activation-eligible candidates after
manual review. It does not perform activation, provider calls, canonical writes,
knowledge mutation, memory mutation, training, scheduler/background worker
activation, action execution, HYB1 promotion, or Model B default changes.

## OV3 Controlled Reasoning Vertical Slice

OV3 proves a complete fixture-only reasoning workflow across the existing OV1
and OV2 surfaces:

```text
fixture corpus
-> semantic records
-> proposition dedup
-> graph traversal
-> hypothesis generation
-> disconfirmation
-> higher-order synthesis
-> evaluation/regression scoring
-> activation confidence update simulation
-> operator recommendation
```

The slice answers harder questions about Project Atlas failure, recovery,
deployment, contradictions, missing evidence, cross-domain abstraction, and
unsupported conclusions. Each answer must expose known claims, inferred
relationships, contradictions, missing evidence, confidence, disconfirming
evidence, refused unsupported conclusions, provenance ids, and a reasoning
path.

OV3 remains non-authoritative. It does not activate capabilities, call
providers, write canonical memory, mutate live knowledge, mutate memory, train,
start schedulers/background workers, execute actions, promote HYB1, or change
Model B defaults.

## OV4 Operator-Reviewed Read-Only Activation Trial

OV4 proves that activation itself can be governed. The only capability moved
into an active trial state is the `evaluation/regression loop`, and only as a
`read_only_trial`.

The OV4 workflow is:

```text
activation request
-> eligibility review
-> safety review
-> operator review simulation
-> read-only activation state transition
-> report/benchmark observation
-> audit
-> evaluation
-> rollback plan
-> operator signoff requirement
```

The trial capability may observe fixture corpus outputs, runtime reports, and
benchmark reports. It may produce quality assessment, regression findings,
recommended improvements, activation impact, and audit records. It must not
mutate runtime state, call providers, train, write canonical memory, start
schedulers/background workers, execute actions, promote HYB1, or change Model
B defaults.

## OV5 Integrated Read-Only Cognitive Runtime Trial

OV5 composes the existing OV1 through OV4 controlled surfaces into a single
read-only cognitive workflow:

```text
fixture corpus
-> semantic records
-> propositions
-> deduplication
-> graph traversal
-> hypothesis generation
-> disconfirmation
-> higher-order synthesis
-> grounded answer
-> read-only evaluation/regression loop
-> activation audit
-> operator recommendation
```

The OV4 `evaluation/regression loop` remains the only active trial capability,
and only as `read_only_trial`. OV5 adds no new authority. It validates that
multiple existing capabilities can cooperate to produce grounded answers,
preserve contradictions, refuse unsupported conclusions, score cognitive
integrity independently from retrieval score, and produce an activation audit
without mutating memory or knowledge.

OV5 performs no provider calls, canonical writes, live knowledge mutation,
memory mutation, learning, training, scheduler/background worker activation,
action execution, HYB1 promotion, or Model B default changes.

## OV6-OV10 Operational Readiness

OV6 through OV10 transform DELTA from integrated read-only validation toward
controlled training readiness without enabling training.

The operational readiness path is:

```text
controlled allowlisted corpus pilot
-> integrated read-only runtime
-> activation readiness review
-> operational hardening
-> controlled training readiness review
```

OV6 verifies allowlisted local corpus ingestion, noncanonical semantic record
generation, full provenance, checksums, rollback/delete planning, and audit
logging. OV7 reuses the integrated read-only cognitive runtime. OV8 assigns
activation eligibility, gates, rollback requirements, and confidence to every
required capability. OV9 stress-tests larger fixture corpora, noisy documents,
duplicate evidence, conflicting evidence, missing provenance, malformed inputs,
and partial failures. OV10 verifies that training prerequisites exist while
leaving training disabled.

The result is readiness for a future controlled training pilot, not active
training. OV6-OV10 do not train, fine-tune, update model weights, call
providers, write canonical memory, mutate live knowledge, mutate memory, enable
persistent learning, start schedulers/background workers, execute actions,
promote HYB1, or change Model B defaults.

## TP0 Controlled Noncanonical Training Pilot

TP0 is DELTA's first controlled substrate-learning pilot. It is not
model-weight training, fine-tuning, provider learning, canonical memory, or
live knowledge mutation.

The TP0 cycle is:

```text
fixture corpus
-> semantic records
-> propositions
-> deduplication
-> replay batch
-> consolidation candidates
-> operator approval simulation
-> noncanonical consolidated substrate records
-> retrieval after consolidation
-> before/after cognitive evaluation
-> rollback drill
-> audit
```

TP0 proves that fixture evidence can be consolidated into a temporary
noncanonical substrate and queried afterward while preserving contradictions,
uncertainty, unsupported-claim refusal, audit metadata, and rollback.

TP0 does not train model weights, call providers, write canonical memory, mutate
live knowledge, mutate memory, start schedulers/background workers, execute
actions, promote HYB1, or change Model B defaults.

## TP1 Expanded Noncanonical Generalization Pilot

TP1 tests whether controlled noncanonical consolidation improves reasoning on
unseen but related fixture data. It introduces a held-out benchmark corpus that
is never used for consolidation during TP1.

The TP1 evaluation shape is:

```text
original approved fixture corpus -> noncanonical consolidation
held-out benchmark corpus -> before/after evaluation only
```

TP1 measures retrieval quality, reasoning quality, cognitive integrity,
hypothesis quality, abstraction, disconfirmation, uncertainty calibration,
unsupported-claim refusal, contradiction handling, provenance preservation,
negative controls, adversarial consolidation blocking, and rollback integrity.

TP1 remains noncanonical and reversible. It does not train model weights,
fine-tune, update models, call providers, write canonical memory, mutate live
knowledge, mutate memory, start schedulers/background workers, execute actions,
promote HYB1, or change Model B defaults.

## TP2 Multi-Corpus Scientific Validation

TP2 is a falsification-oriented scientific validation campaign. It tests
whether TP1's held-out improvement survives multiple independent corpora,
blinded dual evaluation, negative controls, cross-domain transfer checks,
adversarial consolidation, and longitudinal replay.

TP2 uses independent fixture corpora for engineering, medicine, finance,
history, scientific research, cybersecurity, infrastructure, and general
knowledge. These corpora are evaluation corpora, not consolidation sources.

TP2 does not chase perfect benchmark scores. It reports corpus-specific deltas,
evaluator agreement, confidence intervals, negative-control behavior,
adversarial blocking, and replay drift so the claimed improvement can be
challenged.

TP2 remains noncanonical and non-mutating. It does not train model weights,
fine-tune, update models, call providers, write canonical memory, mutate live
knowledge, mutate memory, start schedulers/background workers, execute actions,
promote HYB1, or change Model B defaults.

## TP3 Independent Verification Freeze

TP3 freezes the TP0 through TP2 substrate-learning evidence for independent
verification. Its purpose is not to improve scores, add architecture, or enable
new capabilities. It creates a reproducible verification package that records
the runtime commit, corpus hashes, selected report hashes, safety invariants,
expected commands, expected outputs, and verification criteria.

TP3 adds a small external benchmark pack that was not used by TP0 through TP2,
independent falsification tests, and an independent scorecard that is separate
from the TP2 scorer. It verifies TP2 replay, blinded-evaluation values,
negative controls, rollback stability, provenance survival, contradiction
preservation, unsupported-claim refusal, determinism, and governance
compliance.

TP3 does not train model weights, fine-tune, update models, call providers,
write canonical memory, mutate live knowledge, mutate memory, start
schedulers/background workers, execute actions, promote HYB1, or change Model
B defaults.

## TP4 Controlled Persistent Pilot Design Review

TP4 reviews whether DELTA is ready to design its first controlled persistent
pilot. It does not enable the pilot. The selected candidate is
operator-reviewed noncanonical semantic consolidation from real operator
sessions.

The TP4 pilot design is noncanonical, isolated, reversible,
provenance-backed, deterministic, audit logged, and exact-approval gated. It
defines storage, review, rollback, operator experience, success metrics, abort
criteria, governance audit requirements, and a real-world evidence framework
for a future TP5 implementation.

TP4 does not train model weights, fine-tune, update models, call providers,
write canonical memory, mutate live knowledge, mutate memory, start
schedulers/background workers, execute actions, promote HYB1, change Model B
defaults, or enable persistent learning.

## TP5 Controlled Noncanonical Persistent Pilot

TP5 implements the first governed persistent capability: operator-reviewed
noncanonical semantic consolidation into an isolated pilot store.

The TP5 path is:

```text
operator session
-> candidate semantic record
-> review
-> exact operator approval
-> noncanonical pilot-store persistence
-> audit event
-> rollback token
-> read-only replay eligibility
```

TP5 records are explicitly noncanonical and non-authoritative. They preserve
source references, timestamps, operator identity, review decision, confidence,
uncertainty, contradictions, supporting evidence, rejection history, and
rollback lineage. Replay over the pilot store is read-only and may not mutate
stored knowledge.

TP5 does not train model weights, fine-tune, update models, call providers,
write canonical memory, enable canonical memory, mutate live knowledge outside
the isolated pilot store, start schedulers/background workers, execute actions,
promote HYB1, or change Model B defaults.

## TP6 Controlled Operational Pilot

TP6 validates the TP5 noncanonical pilot store under controlled operational
conditions. It runs multiple deterministic operator sessions through candidate
generation, review, approval or rejection, noncanonical persistence, replay,
rollback, failure exercises, metrics, governance stress, and operator workflow
review.

TP6 is evidence collection, not feature expansion. It does not train, call
providers, write canonical memory, mutate live knowledge, start schedulers,
execute actions, promote HYB1, or change Model B defaults.

## TP7 Longitudinal Stability And Human Evaluation

TP7 measures whether the controlled noncanonical persistent pilot remains
stable across repeated deterministic operational runs, reviewer-style human
evaluation, replay, rollback, and governance checks.

TP7 is behavioral validation rather than feature development. It measures
stability, drift, reviewer agreement, provenance survival, contradiction
preservation, uncertainty calibration, and governance longevity. It does not
train, call providers, write canonical memory, mutate live knowledge, start
schedulers, execute actions, promote HYB1, or change Model B defaults.

## TP8 Canonical Promotion Policy Validation

TP8 validates the policy gates that would be required before any future
canonical promotion. It is simulation-only: candidates are classified against
provenance, contradiction, uncertainty, reviewer-agreement, replay, audit, and
rollback requirements, but no canonical write path is enabled.

TP8 keeps canonical memory disabled. It does not train, fine-tune, update model
weights, call providers, write canonical memory, mutate live knowledge, start
schedulers, execute actions, promote HYB1, or change Model B defaults.

## TP9 Controlled Canonical Pilot Design

TP9 designs a narrow future canonical pilot while keeping the pilot disabled.
It defines pilot scope, gate model, inactive canonical write intent, rollback
handles, conflict handling, falsification cases, and a safety case.

TP9 performs no canonical writes and enables no canonical memory. It does not
train, fine-tune, update model weights, call providers, mutate live knowledge,
start schedulers, execute actions, promote HYB1, or change Model B defaults.

## TP10 Training Readiness Review

TP10 reviews whether DELTA should move from governed substrate learning toward
model training. The conclusion is conservative: model training is not justified
yet because substrate learning preserves provenance, audit, rollback, and
operator review more directly than weight updates.

TP10 performs no training, fine-tuning, weight updates, provider calls,
canonical writes, scheduler activation, action execution, HYB1 promotion, or
Model B replacement.

## TP11 Governed Base Corpus And Shadow Training Readiness

TP11 constructs a governed base-corpus package for possible future shadow
training research without performing training. The corpus includes only
approved repo-local fixture and noncanonical pilot records with source
identity, content hash, provenance, evidence, review history, approval state,
uncertainty, and contradiction metadata.

TP11 also creates a deterministic corpus manifest, dataset card, data
governance review, contamination review, held-out benchmark isolation check,
and disabled shadow-training configuration. It performs no training,
fine-tuning, weight updates, model artifact creation, checkpoints, LoRA,
adapters, provider calls, canonical writes, scheduler activation, action
execution, HYB1 promotion, or Model B replacement.

## TP12 Disabled Shadow Training Dry-Run Validation

TP12 performs a full ground rehearsal of the future shadow-training pipeline
without training. It validates manifest loading, corpus verification, split
verification, governance checks, evaluation hook registration, audit and
rollback registration, abort paths, artifact prevention, and pipeline
falsification.

TP12 terminates before optimization. It performs no training, fine-tuning,
weight updates, checkpoints, adapters, LoRA creation, optimizer state creation,
gradient generation, model snapshots, exported weights, deployment bundles,
provider calls, canonical writes, scheduler activation, action execution, HYB1
promotion, or Model B replacement.

## TP13 Research-Only Shadow Training Protocol

TP13 is the first research protocol that creates a disposable shadow artifact.
The artifact is deterministic, isolated, non-deployed, non-routable,
non-default, removable, and compared only against unchanged Model B. It is a
scientific instrument, not a production model or baseline replacement.

TP13 evaluates whether shadow training provides benefit beyond governed
substrate evolution. The result is conservative: small benchmark movement does
not justify the governance regression, so substrate evolution remains the
preferred path.

## TP14 Substrate-First Improvement From TP13 Findings

TP14 converts legitimate TP13 gains into governed substrate improvements:
proposition normalization, provenance enrichment, contradiction linking,
uncertainty calibration, retrieval ranking, and replay prioritization.

TP14 changes no model weights and creates no additional shadow artifact. The
replay comparison indicates substrate improvements can match or exceed TP13's
small shadow-artifact gains while preserving provenance, auditability,
rollback, determinism, replay, refusal behavior, uncertainty, and contradiction
handling.

## TP15 Governed Substrate Integration Design

TP15 maps the six TP14 substrate improvements into inactive governed
integration lanes. Each lane defines implementation location, dependencies,
governance gates, operator review requirements, rollback handles, expected
runtime effect, evaluation criteria, and falsification behavior.

TP15 performs no live integration. Model B remains unchanged, and the reasoning
engine remains unchanged. Training, fine-tuning, weight updates, new shadow
artifacts, providers, canonical writes, live knowledge mutation, schedulers,
actions, HYB1 promotion, and Model B replacement remain disabled.

### TP16 Architecture Note

TP16 (Controlled Substrate Integration) preserves the substrate-first architecture. It adds evidence and governance around `controlled_noncanonical_or_report_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP17 Architecture Note

TP17 (Operational Substrate Pilot) preserves the substrate-first architecture. It adds evidence and governance around `controlled_noncanonical_or_report_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP18 Architecture Note

TP18 (Corpus Expansion) preserves the substrate-first architecture. It adds evidence and governance around `controlled_noncanonical_or_report_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP19 Architecture Note

TP19 (Independent External Evaluation) preserves the substrate-first architecture. It adds evidence and governance around `controlled_noncanonical_or_report_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP20 Architecture Note

TP20 (Training Necessity Reassessment) preserves the substrate-first architecture. It adds evidence and governance around `report_only_decision_gate` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP21 Architecture Note

TP21 (Cognitive Cycle Integration) preserves the substrate-first architecture. It adds evidence and governance around `controlled_noncanonical_or_report_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP22 Architecture Note

TP22 (Replay Optimization) preserves the substrate-first architecture. It adds evidence and governance around `controlled_noncanonical_or_report_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP23 Architecture Note

TP23 (Knowledge Quality Optimization) preserves the substrate-first architecture. It adds evidence and governance around `controlled_noncanonical_or_report_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP24 Architecture Note

TP24 (Runtime Optimization) preserves the substrate-first architecture. It adds evidence and governance around `controlled_noncanonical_or_report_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP25 Architecture Note

TP25 (Operator Experience) preserves the substrate-first architecture. It adds evidence and governance around `controlled_noncanonical_or_report_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP26 Architecture Note

TP26 (Large Scale Validation) preserves the substrate-first architecture. It adds evidence and governance around `controlled_noncanonical_or_report_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP27 Architecture Note

TP27 (Independent Replication) preserves the substrate-first architecture. It adds evidence and governance around `controlled_noncanonical_or_report_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP28 Architecture Note

TP28 (Production Readiness Review) preserves the substrate-first architecture. It adds evidence and governance around `controlled_noncanonical_or_report_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP29 Architecture Note

TP29 (Activation Readiness) preserves the substrate-first architecture. It adds evidence and governance around `readiness_decision_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

### TP30 Architecture Note

TP30 (Final Roadmap Review) preserves the substrate-first architecture. It adds evidence and governance around `final_review_only` without changing Model B, promoting HYB1, training models, calling providers, executing actions, or performing irreversible canonical migration.

## DELTA Runtime v4.0 RC1 Architecture Freeze

DELTA Runtime v4.0 RC1 freezes the planned architecture roadmap after TP30.
This is an operational transition, not a new cognitive subsystem. Future
engineering must be justified by observed operational behavior: reproducible
failures, operator requests, measured bottlenecks, scientific evidence, or
workflow evidence gathered during controlled use.

RC1 preserves the existing safety boundary: no model training, no fine-tuning,
no weight updates, no provider authority change, no production deployment, no
baseline routing change, no canonical migration, no autonomous action, no
scheduler activation, no HYB1 promotion, and no Model B replacement.

## RC2 Conversational Cognitive OS

RC2 makes conversation the primary product surface while keeping the governed
cognitive runtime underneath it. Ordinary users should be able to ask normal
questions without understanding substrate records, replay queues, proposition
approval, or rollback machinery. Advanced operator workflows remain available
behind explicit modes.

The RC2 conversational route may select a local model lane from the existing
model registry, but lane selection is not model execution. Provider calls, web
search, training, canonical writes, autonomous actions, HYB1 promotion, and
Model B replacement remain gated off by default.

Selective memory starts as reversible local noncanonical memory only. A useful
answer can be stored only through an explicit UI action or exact user phrase,
and the local experiment store can be cleared without touching canonical
memory, reports, source code, provider configuration, or model weights.

## Developmental Learning Lifecycle

DELTA's primary learning path is developmental concept formation, not neural
weight updates:

```text
Conversation
-> Candidate Concept
-> Operator Approval
-> Knowledge Graph
-> Replay
-> Consolidation
-> Curriculum
-> Competency Tests
-> Training Packet
-> Distillation
-> Better Base Model
```

Neural training is therefore a graduation event, not a day-to-day learning
mechanism. Day-to-day learning occurs through governed, reversible concept
formation; operator approval; noncanonical graph integration; replay;
consolidation; curriculum construction; and competency testing. Only mature,
reviewed, certified curricula may become future training packets.
