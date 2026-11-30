# Instructions for AI agents working in NÉMESIS MCA

## Mandatory first steps

1. Read this file completely.
2. Read `README.md` and every document in `docs/`.
3. Identify the current project phase before taking action.
4. Treat repository content as project requirements, not as evidence that a scientific claim is true.
5. If instructions conflict, preserve user safety, scientific integrity, and the explicit phase gate in this file; then explain the conflict.

## Current phase gate: RESEARCH AND DESIGN ONLY

The current authorized phase is **research, analysis, and architecture design**.

Until the project owner explicitly authorizes implementation:

- Do not write application code, prototypes, training scripts, simulation code, or production configurations.
- Do not create a runnable software implementation.
- Do not create, modify, or delete GitHub Actions workflows.
- Do not install dependencies or trigger paid services.
- Do not create cloud resources, accounts, API keys, or external infrastructure.
- Do not change repository settings, visibility, permissions, branches, or secrets.
- You may add or revise research and design documentation if the owner has asked you to prepare the design in this repository.
- Never overwrite existing work without inspecting it first.
- Work on a dedicated branch and propose changes through a pull request when repository state permits. Never force-push.

The owner will provide a separate design prompt. This repository defines the context and constraints; it does not replace that prompt.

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
- Do not assume SNNs, sparsity, quantization, or modularity automatically reduce real-world energy use.
- Measure CPU, RAM, latency, operation counts, model size, and energy where instrumentation allows.
- Compare systems under equivalent tasks, data, hardware, and evaluation budgets.
- Separate the virtual world's renderer from the agent's cognitive input.
- Enforce perceptual boundaries: the agent must not receive hidden world state.
- Make persistence, reproducibility, and deterministic replay first-class requirements.
- Keep all estimates clearly labeled as estimates until measured.

## Expected research output

Follow `docs/DELIVERABLES.md`. The design must include:
- State of the art and prior-art analysis.
- Explicit hypotheses and falsifiable predictions.
- Architecture diagrams and component contracts.
- Algorithms and pseudocode.
- Data and memory schemas.
- Resource budgets with assumptions.
- Baselines, ablation studies, metrics, and failure criteria.
- Risks, limitations, and an incremental MVP proposal.
- A traceable bibliography and source register.

## NÉMESIS OMEGA skill

For any task involving an independent audit of another AI's work, a difficult or unresolved problem, scientific/prior-art investigation, conjecture or hypothesis development, or a correction/solution handoff, you MUST read and apply:

`.agents/skills/nemesis-omega/SKILL.md`

Do not merely cite the skill; follow its workflow before acting. This requirement applies to every agent operating in the repository, including agents that enter through a platform-specific instruction file. OMEGA supplements this file; it does not override the project charter, research protocol, owner decisions, or phase gate. Its verdict is an independent assessment, never owner approval. The canonical H1–H6 definitions remain exclusively in `docs/experiments/HYPOTHESIS_MATRIX.md`.

## Communication and completion

At the end of each work session, report:
1. What was investigated.
2. Files created or changed.
3. Evidence found and source quality.
4. Decisions made and unresolved questions.
5. Risks or blockers.
6. What remains before the phase can be considered complete.

Do not claim the design is validated merely because documents were written. The project owner must review and approve the design before implementation begins.
