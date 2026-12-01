# AI Agent — Start Here

This file is the short onboarding entry point for an AI research/design agent.

## Before starting

1. Read the repository root AGENTS.md.
2. Read README.md.
3. Read docs/PROJECT_CHARTER.md, docs/RESEARCH_PROTOCOL.md and docs/DELIVERABLES.md.
4. Read docs/DESIGN_REVIEW_CHECKLIST.md and docs/DECISION_LOG.md.
5. Read docs/vision/OWNER_DIRECTION_2026-11-30.md.
6. Read docs/design/MODULAR_COGNITIVE_ARCHITECTURE.md and docs/design/PATIO_WORLD_AND_OBSERVER.md.
7. Read docs/planning/SEQUENTIAL_MODULE_ROADMAP.md and docs/planning/THREE_AGENT_WORKSTREAMS.md.
8. Read docs/experiments/COMPUTE_AND_FREE_CI_POLICY.md.
9. Wait for and follow the project owner's task prompt.

## Current assignment

The repository default remains **research and design only**. The owner explicitly authorized on 2026-12-01 a limited F0.1 implementation on `research/patio-vision-lab`, PR #10: only world geometry, camera, renderer, sensor, occlusion, classic baseline, evaluator, tests, benchmarks and resource instrumentation may change. This exception does not authorize the cognitive engine, training, memory, learning, decisions, metabolism, neural models, product integration, workflows, cloud resources or changes to `main`.

## First response expected

After reading the repository and the owner's task:
- Summarize the current research goal and active module gate.
- Identify conflicts between the task and the repository documents.
- Confirm the assigned workstream and exact files it may change.
- Propose a research plan and source-search strategy.
- State explicitly what it will not modify.
- Then carry out only the authorized work. Under the explicit F0.1 exception, implementation may proceed only in the scoped Patio files and documentation listed by the owner.

## Where outputs belong

- State of the art: docs/research/STATE_OF_THE_ART.md
- Architecture and cognitive systems: docs/design/
- Virtual world and Observer: docs/design/PATIO_WORLD_AND_OBSERVER.md
- Experiments and benchmarks: docs/experiments/
- Resource budget and compute policy: docs/experiments/COMPUTE_AND_FREE_CI_POLICY.md
- Sequential roadmap: docs/planning/SEQUENTIAL_MODULE_ROADMAP.md
- Three-agent responsibilities: docs/planning/THREE_AGENT_WORKSTREAMS.md
- Owner direction: docs/vision/OWNER_DIRECTION_2026-11-30.md

Create source-code directories only after implementation is approved.

## Stop condition

Stop after submitting the assigned research/design package and reporting unresolved decisions. Wait for explicit owner approval before implementation.
