# Instructions for AI agents working in NÉMESIS MCA

## Mandatory first steps

1. Read this file completely.
2. Read README.md and every document in docs/ that applies to the assigned task.
3. Read docs/vision/OWNER_DIRECTION_2026-11-30.md.
4. Read docs/design/MODULAR_COGNITIVE_ARCHITECTURE.md.
5. Read docs/planning/SEQUENTIAL_MODULE_ROADMAP.md and docs/planning/THREE_AGENT_WORKSTREAMS.md.
6. Identify the current project phase and active module gate before taking action.
7. Treat repository content as project requirements, not as evidence that a scientific claim is true.
8. If instructions conflict, preserve user safety, scientific integrity, and the explicit phase gate in this file; then explain the conflict.

## Current phase gate: RESEARCH AND DESIGN ONLY

The current authorized phase is **research, analysis, and architecture design**.

The owner has asked for the architecture, planning, agent boundaries, world design, Observer design and resource/CI policy to be documented. This is not authorization to implement the cognitive engine or world.

### Explicit limited exception — F0.1

The owner explicitly authorized on 2026-12-01 the isolated F0.1 correction and validation work on `research/patio-vision-lab`, PR #10. This exception supersedes the implementation prohibition only for Patio world geometry, camera, renderer, sensor, occlusion, classic baseline, evaluator, tests, benchmarks and resource instrumentation. It does not authorize the cognitive engine, product integration, memory, learning, decisions, metabolism, neural models, paid dependencies, cloud infrastructure, workflow changes, direct changes to `main`, or merging PR #9/#10. The historical research/design gate remains the default outside this explicitly scoped branch and task.

Until the project owner explicitly authorizes implementation:

- Do not write application code, prototypes, training scripts, simulation code, or production configurations.
- Do not create a runnable software implementation.
- Do not create, modify, or delete GitHub Actions workflows.
- Do not install dependencies or trigger paid services.
- Do not create cloud resources, accounts, API keys, or external infrastructure.
- Do not change repository settings, visibility, permissions, branches, or secrets.
- You may add or revise research and design documentation when the owner asks for it.
- Never overwrite existing work without inspecting it first.
- Work on a dedicated branch and propose changes through a pull request when repository state permits. Never force-push.

## Architecture and sequencing rules

- NÉMESIS is a modular, hybrid cognitive architecture, not a mandatory large language model.
- CPU-only execution is the required baseline; GPU is optional and evidence-driven.
- Build and integrate one cognitive module at a time. The first planned cognitive module is Perception, preceded only by a small test/protocol foundation.
- The next module cannot enter active implementation/integration until the current module passes its acceptance gate and its contract is frozen.
- The world, host, Observer and cognitive artifact are separate components with versioned interfaces.
- The intended single-file deliverable is a portable cognitive artifact (.nca), loaded by a platform-specific host for Windows or Linux. Persistent memories and the world are external.
- Do not design a custom ISA, binary language or virtual processor unless an experiment demonstrates a need.
- RAM holds active state and active module weights; NVMe holds persistent indexed memories and dormant modules. Do not claim that NVMe can replace RAM for hot, random-access computation.
- A world renderer is not a source of hidden information for the cognitive system. Only filtered observations are delivered to the agent.
- Observer telemetry is read-only and must not contaminate official benchmark runs.

## Three-agent boundaries

Follow docs/planning/THREE_AGENT_WORKSTREAMS.md:
- Agent A owns cognitive research and the one active cognitive module.
- Agent B owns NÉMESIS WORLD, its rules, sensors and scenarios.
- Agent C owns efficiency instrumentation, experiments, baselines, reproducibility and CI.

Agents may research in parallel. They must not implement multiple cognitive modules concurrently or modify another workstream's files without explicit coordination. No agent may change a frozen schema or experimental acceptance criterion unilaterally.

## Research integrity

- Browse current primary sources whenever possible: papers, official documentation, source repositories, benchmarks, patents, and technical reports.
- Record title, authors, publication date, venue, stable URL/DOI, access date, and the exact claim supported.
- Distinguish peer-reviewed results, preprints, engineering reports, theoretical proposals, and your own hypotheses.
- Never invent papers, authors, benchmarks, results, citations, licenses, or repository capabilities.
- Do not describe an idea as unprecedented or "never done" based on a superficial search.
- Search synonyms and adjacent fields; identify competing terminology and prior art.
- Explicitly report failed searches and uncertainty.
- Separate facts, interpretations, hypotheses, and recommendations.
- Cite every material external technical claim in the research documents.

## Engineering principles

- Prefer small, inspectable, testable components.
- Do not use neural networks where deterministic algorithms are simpler and sufficient.
- Do not assume SNNs, sparsity, quantization, modularity or NVMe offloading automatically reduce real-world energy or latency.
- Measure CPU, RAM, IO, latency, storage, GPU and energy where instrumentation allows.
- Compare systems under equivalent tasks, data, hardware, seeds and evaluation budgets.
- Separate the virtual world's renderer from the agent's cognitive input.
- Enforce perceptual boundaries: the agent must not receive hidden world state.
- Make persistence, reproducibility and deterministic replay first-class requirements.
- Keep all estimates clearly labeled as estimates until measured.

## Expected research and design output

Follow docs/DELIVERABLES.md. The design must include:
- State of the art and prior-art analysis.
- Explicit hypotheses and falsifiable predictions.
- Architecture diagrams and component contracts.
- Algorithms and pseudocode.
- Data and memory schemas.
- Resource budgets with assumptions.
- Baselines, ablation studies, metrics and failure criteria.
- Risks, limitations and an incremental MVP proposal.
- A traceable bibliography and source register.
- Sequential module acceptance gates.
- Three-agent responsibilities and conflict-resolution process.
- Portable artifact/host and world/Observer boundaries.

## Communication and completion

At the end of each work session, report:
1. What was investigated.
2. Files created or changed.
3. Evidence found and source quality.
4. Decisions made and unresolved questions.
5. Risks or blockers.
6. What remains before the phase can be considered complete.

Do not claim the design is validated merely because documents were written. The project owner must review and approve the design before implementation begins.
