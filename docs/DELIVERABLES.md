# Required Deliverables — Design Phase

The design agent must produce the following documents. Use clear Markdown, diagrams (Mermaid where helpful), tables, equations, pseudocode, citations and reproducible criteria.

## D1 — State of the art and prior art

File: research/STATE_OF_THE_ART.md

Include search methodology and dates; relevant research areas and papers; existing architectures and open-source implementations; closest prior art for each proposed mechanism; established, unresolved or speculative claims; a carefully scoped novelty assessment; annotated bibliography.

## D2 — Integrated architecture specification

File: design/ARCHITECTURE.md

Include system-level diagram, components and responsibilities, interfaces/event schemas, control and information flow, cognitive loop, metabolic resource manager, learning and memory lifecycle, module activation/growth policies, failure handling/persistence, alternatives considered and rejected.

## D3 — Cognitive mechanisms

File: design/COGNITIVE_SYSTEMS.md

Specify perception and belief state; working, episodic, semantic, procedural and social memory; curiosity and action selection; prediction/world model; consolidation and offline replay; metacognitive monitoring; learning updates and uncertainty; provenance/conflict resolution; pseudocode and mathematical definitions.

## D4 — Virtual world specification

File: design/VIRTUAL_WORLD.md

Specify simulator architecture; entities, agents, objects, schedules and relationships; time model and acceleration; observation/action API; visibility, occlusion and information boundaries; renderer separation; persistence and deterministic replay; minimal first environment.

## D5 — Experimental plan

File: experiments/EXPERIMENT_PLAN.md

Include hypotheses and falsifiable predictions; baselines and ablations; tasks and scenarios; metrics and instrumentation; repeated runs and seeds; statistical analysis; success/failure criteria; confounders and limitations.

## D6 — Resource and implementation plan

File: design/RESOURCE_BUDGET.md

Include CPU-only target architecture; RAM, CPU, storage, latency and optional GPU estimates; parameter and memory budgets; dependency and license audit; offline installation; performance risks and measurement plan.

## D7 — MVP and development roadmap

File: planning/MVP_AND_ROADMAP.md

Define the smallest experiment; milestones/dependencies; acceptance tests; out-of-scope items; complexity/risks; conditions for proceeding.

## D8 — Design defense and open questions

File: DESIGN_REVIEW.md

Answer what is genuinely different, what already exists, plausible original contributions, why it might be more efficient, evidence that would disprove the hypothesis, what should be removed, top risks and owner decisions required.

## D9 — Owner direction and modular architecture

Files:
- vision/OWNER_DIRECTION_2026-11-30.md
- design/MODULAR_COGNITIVE_ARCHITECTURE.md

Include modular responsibilities, communication contracts, event-driven activation, memory tiers, portable artifact/host, world separation, Observer boundary and no-goals.

## D10 — Sequential module roadmap

File: planning/SEQUENTIAL_MODULE_ROADMAP.md

Define the infrastructure gate, first module, ordered module gates, acceptance process, integration rules and how the previous grouped phases map to the new sequence.

## D11 — World and observability specification

File: design/PATIO_WORLD_AND_OBSERVER.md

Define the small initial Patio-Lab, later expansion stages, alternative learning environments, world/cognition API, determinism, no-hidden-state tests and Observer panels.

## D12 — Three-agent workstreams

File: planning/THREE_AGENT_WORKSTREAMS.md

Define role boundaries, files owned, forbidden changes, parallelism/integration rule, branch convention, handoff process and ready-to-use mission prompts.

## D13 — Free compute and CI policy

File: experiments/COMPUTE_AND_FREE_CI_POLICY.md

Define hardware profiles, memory hierarchy, mandatory metrics, GitHub Actions use cases and limits, Hugging Face use cases and quotas, and a fully optional/offline fallback.

## Submission rules

- Include citations close to claims.
- Include a source register at research/SOURCE_REGISTER.md.
- Clearly label assumptions, estimates, hypotheses and demonstrated results.
- Cross-reference related deliverables.
- Do not create implementation code during the design phase.
- Do not create workflows or external compute resources without owner approval.
- Do not mark a hypothesis as validated without experimental evidence.
- Every module needs an acceptance gate; a successful demo alone is not a gate.


## Entregables de la misión Patio Vision Lab

Estos artefactos amplían los entregables de diseño sin sustituirlos:

- `../docs/world/PATIO_LAB_0_SPEC.md` — especificación del microentorno.
- `../docs/vision/VISUAL_PERCEPTION_RESEARCH.md` — comparación de familias de visión y fuentes.
- `../docs/design/VISUAL_PERCEPTION_CONTRACT.md` — contrato de observación.
- `../docs/experiments/PATIO_VISION_LAB_PROTOCOL.md` — protocolo, hipótesis y métricas.
- `../docs/experiments/PATIO_VISION_INITIAL_RESULTS.md` — smoke test real y limitaciones.
- `../labs/patio-vision/` — laboratorio modular CPU-first, separado del producto.

La implementación fue autorizada para este laboratorio aislado por el prompt de misión del propietario. No implementa el núcleo cognitivo ni modifica la integración secuencial de módulos.

- `../docs/experiments/PATIO_MISSION_REPORT.md` — informe técnico final de esta misión.
