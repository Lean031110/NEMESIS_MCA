# Required Deliverables — Design Phase

The design agent must produce the following documents. Use clear Markdown, diagrams (Mermaid where helpful), tables, equations, pseudocode, and citations.

## D1 — State of the art and prior art

File: `research/STATE_OF_THE_ART.md`

Include:
- Search methodology and dates.
- Relevant research areas and representative papers.
- Existing architectures and open-source implementations.
- Closest prior art for each proposed mechanism.
- What is established, unresolved, or speculative.
- Carefully scoped novelty assessment.
- Annotated bibliography.

## D2 — Integrated architecture specification

File: `design/ARCHITECTURE.md`

Include:
- System-level diagram.
- Components and responsibilities.
- Component interfaces and event/data schemas.
- Control flow and information flow.
- Cognitive loop.
- Metabolic resource manager.
- Learning and memory lifecycle.
- Module activation and growth policies.
- Failure handling and persistence.
- Alternatives considered and rejected.

## D3 — Cognitive mechanisms

File: `design/COGNITIVE_SYSTEMS.md`

Specify:
- Perception and belief state.
- Working, episodic, semantic, procedural, and social memory.
- Curiosity and action selection.
- Prediction/world model.
- Consolidation and offline replay.
- Metacognitive monitoring.
- Learning updates and uncertainty.
- Provenance and conflict resolution.
- Pseudocode and mathematical definitions.

## D4 — Virtual world specification

File: `design/VIRTUAL_WORLD.md`

Specify:
- Simulator architecture.
- Entities, agents, objects, schedules, and relationships.
- Time model and acceleration.
- Observation/action API.
- Visibility, occlusion, hearing, and information boundaries.
- Renderer separation.
- Persistence and deterministic replay.
- Minimal first environment.

## D5 — Experimental plan

File: `experiments/EXPERIMENT_PLAN.md`

Include:
- Hypotheses and falsifiable predictions.
- Baselines and ablations.
- Tasks and environment scenarios.
- Metrics and instrumentation.
- Repeated runs and seeds.
- Statistical analysis approach.
- Success/failure criteria.
- Expected confounders and limitations.

## D6 — Resource and implementation plan

File: `design/RESOURCE_BUDGET.md`

Include:
- CPU-only target architecture.
- RAM, CPU, storage, latency, and optional GPU estimates.
- Parameter and memory budgets.
- Dependency and license audit.
- Offline installation strategy.
- Performance risks and measurement plan.

## D7 — MVP and development roadmap

File: `planning/MVP_AND_ROADMAP.md`

Define:
- Smallest experiment that can test the central claim.
- Milestones and dependencies.
- Acceptance tests per milestone.
- What is explicitly out of scope.
- Estimated complexity and risks.
- Conditions for proceeding to the next phase.

## D8 — Design defense and open questions

File: `DESIGN_REVIEW.md`

Answer:
- What is genuinely different?
- What already exists?
- What is the plausible original contribution?
- Why might it be more efficient?
- What evidence would disprove the main hypothesis?
- What should be removed or simplified?
- What are the top technical risks?
- What decisions require owner approval?

## D9 — First flagship mission: life-simulation director

File: `vision/LIFE_SIMULATION_DIRECTOR.md`

Specify the long-term integrated mission in which NÉMESIS acts as the Chief Simulation Intelligence of a persistent life-simulation game. Include:
- The director's strategic responsibilities and limits.
- The separation between the deterministic world engine, the director and individual inhabitants.
- A non-LLM-first cognitive design; language models are optional, not mandatory.
- Shared neural mechanisms with distinct per-agent state, memory, goals and relationships.
- Candidate brain-inspired and resource-adaptive architectures, with no assumed winner.
- Event-triggered, multi-rate and low-detail simulation strategies.
- Baselines, population-scaling experiments, capability metrics, resource metrics and failure criteria.
- Prior art, limitations, unresolved questions and implementation gates.

This is a research/design deliverable. It does not authorize code or replace the existing cognitive MVP.

## Submission rules

- Include citations close to claims.
- Include a source register at `docs/research/SOURCE_REGISTER.md`.
- Clearly label assumptions, estimates, hypotheses, and demonstrated results.
- Cross-reference related deliverables.
- Do not create implementation code during this phase.
- Do not mark any hypothesis as validated without experimental evidence.