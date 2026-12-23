# Delta assistant: validation and limits

December 22, 2026, local working tree on codex/evaluated-governance-baseline.
This describes the assistant client, not every historical runtime. The checkout
contains extensive pre-existing changes. These experiments used disposable
stores, not the operator's knowledge, live ledgers or backups.

## Runtime mechanics

1. tools/delta_assistant.py serves ui/assistant on 127.0.0.1 with a single
   writer per store. Opening an assistant creates a disposable conversation
   offset index over experiences.jsonl. Recent context is thread-specific;
   notes, learned skills, corrective labels and boundaries are shared.
2. orchestration/runtime/assistant.py assembles a CycleContext. The scope is
   explicit: no global retrieval or stale answer-cache fallback. Arithmetic
   and named skill calls are routed separately. Structured notes use
   "subject / relation". Exact chains resolve right to left, at most four
   links. Missing links are questions, not guessed substitutions.
3. orchestration/attention/adaptive_focus.py builds a current address map,
   reuses the replay matcher and scores lexical cues plus sparse corrections.
   A named subject and its requested relationship must bind together. Exact
   entries and explicit exclusions constrain the candidate set first. Up to
   16 candidates compete in engine/pfc_attention.py. The same configured
   population equations supply sensory, policy, shared inhibitory and learned
   salience rates. A reduced D1/D2 balance modulates GPi relief. Five
   consecutive wins with adequate relief and margin can select an answer;
   a tie or inadequate drive can abstain. The competition lasts at most
   48 integration steps by default. This is not a full BrainRuntime step.
4. CognitiveCycle records input, attends to recent scoped observations,
   builds working context, routes reasoning and persists the outcome. Errors
   are distinct from successful outputs and incomplete turns. Reflection
   and learning produce proposals. A local model receives only the current
   question, not authority to write facts, programs, goals or permissions.
   Its output remains an unverified response in experience history, not
   semantic knowledge. Proposals are not evidence of factual accuracy.
5. Explicit teaching in knowledge/operator_memory.py links an observation,
   learning proposal and semantic version. Revisions preserve a stable slot,
   superseded versions and attributed contradiction resolution. Correcting
   recall changes selection, not the value. The assistant tries bounded
   strengths against retained feedback and an optional one-use transfer
   check. It stores the evidence and permits last-update undo. A word for a
   role transfers only after compatible labels on distinct subjects. Undo
   withdraws derived support; conflicting labels suppress generalization.
   Wrong-context exclusions require matching cues, not inferred intentions.
   These are not privacy controls or an ethical reasoning model.
6. learning/region/tool_induction.py searches one- and two-operation programs
   over x, y and 2 with add, subtract, multiply, divide, min and max. Three to
   twelve demonstrations plus one independent input pair are required. A
   finite behavior signature groups candidates; it cannot prove equivalence.
   Ambiguous or failed trials stay inactive. There is no arbitrary code
   execution, OS sandbox, learned general API use or automatic self-rewrite.
7. After 60 seconds without a foreground request, the worker checks every
   15 seconds while the server runs. knowledge/lesson_patterns.py examines
   current operator notes only, generates at most one new blind expectation
   per pass (8 open, 16 new per UTC day), and records its evidence versions
   and issuance event. Two distinct agreeing peers are required. An explicit
   later lesson is compared by normalized equality, not model judgment.
   Journal order proves the lesson followed issuance, even on equal clock
   readings. PredictionEngine consumes an attributed comparison outcome.
   Changed premises or lost agreement expire untested expectations.
   A smoothed rule score (1 + supported)/(2 + evaluated) influences which
   pattern is investigated next. This is not calibrated world probability.
   Pattern generation abstains above 512 entities or 16 fields per entity.
8. Local question generation uses explicit links, missing definitions and
   sibling fields. With public research explicitly enabled, only approved
   public titles and one derived public vocabulary term per root may leave
   through the RC8 Wikipedia summary adapter. Maximum eight attempts per UTC
   day, one per minute in a running process, failures included. No raw private
   question is sent automatically. References retain source, timestamp,
   digest and lineage; they are unverified and cannot promote themselves.

## Observations

- Before the changes, 212 selected baseline checks passed. Afterward, 321
  selected checks passed, one real-model test skipped by its environment
  guard, one project-report writer deliberately deselected. Not a full
  repository or historical backup test. The earlier fake Wikipedia provider
  depended on installed models and a live ledger. It now uses a disposable
  fake model and ledger. Real local checks ran separately.
- A 3,600.08-second isolated soak produced 180/180 scripted outcomes, 72
  recalls, 36 learned calculations, 36 intended gaps and 36 solver answers.
  Seventeen assistant reinstantiations, eleven revisions, six current notes,
  six learned weights and one active method; 622,505 journal bytes.
  Median 47 ms; max 172 ms including reload/revision work. This used the
  imported snapshot at startup: assistant.py and adaptive_focus.py changed
  on disk during the run. It was not an hour of autonomous model reasoning
  or an hour of the final build. A separate accelerated replay after adding
  the offset index returned 180/180 in 10.05 s, median 32 ms, max 234 ms;
  no fingerprint changes during that replay. The mixed-definition refinement
  was validated separately afterward.
- Before predicate binding, teaching who leads Atlas caused a false Atlas
  recall for unknown and different entities. A second correction was rejected
  because the two labels collided. Current benchmark seed 42299, count 24:
  all 24 alias corrections survived reload. Both adaptive linear and reduced
  neural selection scored 24/24 in each of retention, transfer, literal,
  unrelated, unknown-entity and ambiguous families. Fixed neural missed all
  48 alias and transfer positives. Measured linear 50.7 ms vs neural 161.4 ms
  for the whole probe set on this run. No demonstrated neural accuracy gain.
  Four numerical programs answered 20/20 new inputs. These are synthetic.
- With three random predicate labels, 24 held-out subjects and mixed entity
  definitions, 0/72 correct with zero or one training subject, 72/72 after
  two. At every stage, 72/72 literal and 0 false recall in 216 negative
  probes. Transfer requires existing target facts and the same cue pattern:
  no free-form grammar, no inference of previously unknown values.
- Real idle worker in a private temporary store: one forecast visible at
  60 s, two by 80 s. Both missing fields stayed unanswerable until teaching.
  One matched, one failed. A fresh Python interpreter recovered both results
  and the later values, all 8 public attempts unused. In a separate failure
  test, the remaining peer forecast expired and future rule reliability
  fell from 1/2 to 1/3. Attributed operator evidence is not independent
  verification of general scientific knowledge.
- Separate live public run: an initial false rejection of irrelevant image
  metadata prompted projecting only checked JSON fields before scanning.
  The next timed run fetched Inertia, selected Motion and fetched that
  follow-up, leaving six attempts and one unchanged operator note. No
  arbitrary page crawler or unrestricted outbound traffic.
- Real Phi-3 and Qwen GGUF sessions each returned an unverified reference;
  the same corrected Orion query used Delta recall under both and knowledge
  stayed at one note. A Python -S run also taught and recalled without site
  packages. No base model weight changes.
- Approximate same-process median with 4,250 unrelated synthetic observations:
  131 to 23 ms per question and 111 to 5 ms per state refresh before/after
  byte offsets. Cold initialization still scans history. Timings vary with
  competing workloads. The index assumes append-only data, not concurrent
  editing. The server pages 40 turns; only three prior observations enter
  working context. Notes and the idle forecast reconciliation still involve
  scans; this is not yet a large-store performance guarantee.
- Playwright on Chrome exercised desktop and 375 px mobile, teaching,
  correction, reload, revision, learned calculation, settings, pagination
  across 42 turns, persisted solver failure and Stop session. No page errors.
  Loopback protocol test verified origin and session checks, invalid hosts,
  protected routes, exclusive writer, restart, stale token refusal and idle
  worker shutdown. Not a security audit. Plaintext is accessible to local
  users with file access. No multi-file transaction or power-loss guarantee.
- Whole-network stimulation and ablations are in PFC_VIABILITY_ASSESSMENT.md.
  This path is opt-in and separate from active assistant selection.

## Reproduction

Use the existing .venv311 interpreter from the project root. The 3,600-second
test is optional; use --seconds 0 for a fast workload replay. Never point a
test at the operator store.

```powershell
.\.venv311\Scripts\python.exe tools\evaluate_delta_assistant.py --seed 42299 --count 24
.\.venv311\Scripts\python.exe tools\soak_delta_assistant.py --seconds 3600 --ticks 180
.\.venv311\Scripts\python.exe tools\audit_pfc_viability.py --channels --steps 300 --seed 13
.\.venv311\Scripts\python.exe -m pytest -q -p no:cacheprovider orchestration/tests/runtime/test_model_abstraction.py tests/runtime_gsr/test_active_cognitive_loop.py tests/runtime_gsr/test_conversational_runtime_operation.py tests/runtime_gsr/test_interactive_cognition.py tests/runtime_gsr/test_ordinary_chat_epistemic_boundary.py tests/runtime_gsr/test_verified_semantic_learning_revision.py tests/runtime_gsr/test_model_confidence_scope.py tests/runtime_gsr/test_local_model_request_result_ledger.py tests/runtime_gsr/test_neural_navigation.py tests/runtime_gsr/test_pfc_viability_audit.py orchestration/tests/runtime/test_delta_assistant.py orchestration/tests/runtime/test_delta_idle_learning.py memory/replay_recall/tests memory/recall_execution/tests memory/influence_mapping/tests memory/influence_arbitration/tests memory/recall_runtime_bridge/tests orchestration/tests/loop orchestration/tests/execution orchestration/tests/structuring orchestration/tests/routing tests/runtime_gsr/test_legacy_latch_characterization.py tests/delta_1_4/test_live_wikipedia_runtime.py tests/runtime_rc8/test_rc8_governed_external_retrieval.py -k 'not test_rc8_reports_pass_and_are_json_serializable' tests/runtime_gsr/test_coupled_pfc.py orchestration/tests/runtime/test_delta_lesson_patterns.py orchestration/tests/runtime/test_assistant_server.py -rs
```

## Next decision

Compare the three selection paths on independently labeled, delayed,
distractor-rich episodes with a fixed time budget. Record errors, abstention,
calibration, switching cost and sensitivity to earlier lessons. Keep the
full circuit experimental until a measured task advantage justifies its cost.
Add crash reconciliation for incomplete multi-file lessons and bound long
history scans before extending unattended operation. Do not generalize these
results to unsupervised language learning, safe unrestricted tools or AGI.
