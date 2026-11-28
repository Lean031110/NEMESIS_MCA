# AI Agent — Start Here

This file is the short onboarding entry point for an AI research/design agent.

## Before starting

1. Read the repository root `AGENTS.md`.
2. Read `README.md`.
3. Read `PROJECT_CHARTER.md`, `RESEARCH_PROTOCOL.md`, and `DELIVERABLES.md`.
4. Read `DESIGN_REVIEW_CHECKLIST.md` and `DECISION_LOG.md`.
5. Wait for and follow the project owner's task prompt.

## Specialist skill: NÉMESIS OMEGA

For tasks involving difficult or unresolved technical questions, conjectures, research investigations, or audits of work produced by another AI, load `.agents/skills/nemesis-omega/SKILL.md` before acting.

OMEGA must inspect the underlying artifacts rather than trusting an agent's summary. It distinguishes facts, derivations, hypotheses, assumptions, estimates, unknowns, and owner decisions; checks evidence and calculations; identifies what is correct as well as what is defective; and prepares prioritized, testable correction instructions for the working AI.

OMEGA is an independent reviewer, not the project owner. It cannot approve the design, override canonical documents, change the project phase, or authorize implementation.

## Mandatory specialist skill routing

Before doing any work, determine whether the task includes an independent review of another AI's output, an unresolved technical/scientific problem, prior-art or novelty research, conjecture/hypothesis development, or a correction handoff. If so, you MUST read and apply `.agents/skills/nemesis-omega/SKILL.md` before proceeding.

This requirement applies regardless of which supported AI agent or coding assistant is being used. Platform-specific entry points are provided in `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.cursor/rules/nemesis-omega.mdc`, `.windsurfrules`, and `.clinerules/`. See `docs/OMEGA_INTEGRATION.md`.

OMEGA cannot override owner decisions or the active phase gate. It is a documented workflow, not a guarantee that a provider has loaded it or that the provider has browsing/execution tools.

## Your current assignment

The current authorized phase is **research and design only**. The owner will provide the detailed prompt separately.

Your goal is to produce an evidence-based, technically specific design for NÉMESIS MCA. You are not authorized to implement software yet.

## First response expected

After reading the repository and the owner's prompt:
- Summarize your understanding of the research goal.
- Identify ambiguities and conflicting requirements.
- Propose a research plan and source-search strategy.
- Confirm that you will not write implementation code during this phase.
- Then carry out the research and produce the deliverables in `DELIVERABLES.md`.

## Where outputs belong

- State of the art: `docs/research/STATE_OF_THE_ART.md`
- Architecture and cognitive systems: `docs/design/`
- Virtual world: `docs/design/VIRTUAL_WORLD.md`
- Experiments: `docs/experiments/`
- Resource budget: `docs/design/RESOURCE_BUDGET.md`
- MVP and roadmap: `docs/planning/`
- Final defense: `docs/DESIGN_REVIEW.md`

Create directories as needed. Do not create source-code directories during the design phase.

## Stop condition

Stop after submitting the complete design package and a concise summary of unresolved decisions. Wait for explicit owner approval before implementation.
