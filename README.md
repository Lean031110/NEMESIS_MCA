# NÉMESIS MCA

**Metabolic Cognitive Architecture — research and development project**

NÉMESIS MCA is an experimental research project investigating whether an artificial agent can develop increasingly capable cognition through experience while keeping computational cost low and controlled.

The project combines research into:
- Event-driven and sparse computation.
- Adaptive computational budgeting ("metabolic" resource management).
- Continual learning and memory consolidation.
- Curiosity-driven exploration and world models.
- Modular cognitive systems with controlled growth.
- A persistent 2D virtual world in which an agent can learn through limited perception and interaction.

> **Scientific caution:** NÉMESIS is a research hypothesis, not a demonstrated new form of intelligence. Similar mechanisms already exist in the literature. Novelty must be established through a careful state-of-the-art and prior-art review, and claims must be supported by reproducible experiments. Human-like behavior does not establish consciousness or subjective experience.

## Current status

**Phase: research and architecture design only.**

The initial task is to investigate the field and deliver a technically defensible design. Do not begin implementation until the project owner explicitly approves the design phase deliverables.

## Start here

1. Read [AGENTS.md](AGENTS.md) before doing any work.
2. Read [docs/PROJECT_CHARTER.md](docs/PROJECT_CHARTER.md).
3. Follow [docs/RESEARCH_PROTOCOL.md](docs/RESEARCH_PROTOCOL.md).
4. Produce the deliverables listed in [docs/DELIVERABLES.md](docs/DELIVERABLES.md).
5. Record major choices in [docs/DECISION_LOG.md](docs/DECISION_LOG.md).

## Fundamental research question

> **Can we create an artificial neural architecture whose components are as small and computationally efficient as possible, yet which, through interaction and learning over time, develops increasingly complex cognitive capabilities collectively?**

This is the central question NÉMESIS MCA must answer. It asks whether a population of minimal, adaptive neural components can acquire capabilities through their interactions, rather than relying on one large, monolithic model. The architecture must be evaluated as a whole: the capabilities of individual components, the capabilities that arise from their interaction, and the computational cost of both.

### Primary deployment objective: run locally on a smartphone

The first major engineering constraint is that the resulting AI should run **locally on an ordinary mobile phone**, without requiring a permanent cloud connection or a large external language model. The research must set and measure explicit budgets for RAM, CPU time, latency, storage, battery/energy use and thermal behavior. It must also measure capability and resource consumption together: an architecture is not more efficient if it saves resources by losing the ability to learn or solve tasks.

The intended result is to investigate a potentially new class of compact, adaptive and collectively organized AI. Its novelty, intelligence and efficiency are research questions—not established achievements. No particular neural mechanism is assumed to be the winner, and human-like behavior is not evidence of consciousness or human-equivalent cognition.

The previous supporting question remains relevant:

Can a small artificial cognitive system begin with limited capabilities, learn progressively from a persistent world, and acquire useful new skills without computational cost or model size growing proportionally with its experience?

## Principles

- Evidence before novelty claims.
- Measure capability and resource use together.
- Prefer the simplest mechanism that works.
- Separate programmed priors from acquired knowledge.
- Preserve provenance and uncertainty in memory.
- Respect the agent's perceptual limits.
- Reproducibility over impressive demonstrations.
- Local-first, offline-capable, and free-to-use tooling wherever practical.

## Repository structure

```text
.
├── AGENTS.md
├── README.md
├── docs/
│   ├── PROJECT_CHARTER.md
│   ├── RESEARCH_PROTOCOL.md
│   ├── DELIVERABLES.md
│   ├── DESIGN_REVIEW_CHECKLIST.md
│   ├── DECISION_LOG.md
│   └── research/
│       └── SOURCE_REGISTER.md
└── .github/
    └── pull_request_template.md
```

The structure may evolve after the design is approved.