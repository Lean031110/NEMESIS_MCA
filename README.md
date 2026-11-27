# NÉMESIS MCA

**Metabolic Cognitive Architecture — research and design project**

NÉMESIS MCA investigates whether an artificial agent can develop increasingly capable cognition
through experience while keeping computational cost bounded and controlled.

> **Scientific caution:** NÉMESIS is a research hypothesis, not a demonstrated new form of
> intelligence. Similar mechanisms exist in the literature. Novelty has **not** been established:
> the patent search has not been run and the literature review is not systematic. Human-like
> behaviour would not establish consciousness or subjective experience.

## Current status

**Phase 3: final coherence and experimental-validity audit — review delivered, phase NOT closed.**
**Implementation is not authorized.** No code, no simulation, no training script exists in this
repository, and none may be added until the project owner explicitly approves the design and
authorizes implementation.

What changed in phase 2: the preliminary delivery had three conflicting hypothesis numbering
schemes, a perceptual contract that leaked semantic labels and hidden state, an unmeasurable
metabolic budget, and a six-week MVP that contradicted a 38-week development plan. Those were
corrected, the scope was reduced, and everything was moved to the canonical paths required by
`docs/DELIVERABLES.md`.

The owner's review of PR #2 found twelve further contradictions between documents. They are
corrected on the same branch and listed in [`docs/review/RESIDUAL_REVIEW.md`](docs/review/RESIDUAL_REVIEW.md):
severity counts reconciled by identifier (13/17/14/2), the neural total fixed at **10,499**
parameters (encoder 2,768 + predictor 7,731, novelty autoencoder removed), the statistical design
rebuilt around two primary comparisons in fixed sequence, H1 restated so that active cost per
decision is bounded while storage grows to a declared limit, CPU and wall latency split into two
independent budgets, one H2 success rule, a non-Bayesian calibrated confidence, a four-arm
provenance ablation, a physical payload lifecycle, one time-scale definition, and two bibliography
entries completed.

The owner's second review found eighteen further problems of coherence and experimental validity.
They are corrected on the same branch and listed in
[`docs/review/FINAL_COHERENCE_REVIEW.md`](docs/review/FINAL_COHERENCE_REVIEW.md): the H2 success
rule now compares capacity, CPU per decision, p95/p99 latency and RSS jointly (equal latency no
longer licenses extra CPU); the time scale is derived from 1× = 1 virtual second per real second
(a virtual day is 24 real hours at 1× and 24 minutes at 60×); power is computed with the
noncentral t (n = 34 gives 0.808, and the five-seed pilot can only detect `d_z ≈ 1.68`); Holm is
simulated rather than inferred, so H3–H6 are **exploratory** at n = 34; H1 has an operational
definition with C1/C2 thresholds; perceptual re-identification is specified with agent-generated
keys; E10's accidental pairs and its three permutation tests are defined; compaction actually
frees bytes and keeps three separate hashes; training cost is charged to the amortised CPU
budget; MVP conditions are mapped to the E4/E8 arms; and the calendar has a single sum of 48
person-weeks.

What has **not** been done: nothing has been measured or run; 33 of 35 sources still lack a
verified DOI; no licence has been checked at a commit; and no patent search has been made.
Novelty is therefore **not** established. The audit is **internal** — written by the same agent
that produced the documents — not independent and not peer review.

## Review entry points

| Document | What it answers |
|---|---|
| [Technical audit](docs/review/TECHNICAL_AUDIT.md) | 46 findings (13/17/14/2), severity, correction, status |
| [Final coherence review](docs/review/FINAL_COHERENCE_REVIEW.md) | the eighteen problems of the final audit: severity, file, correction, check, open items |
| [Residual review](docs/review/RESIDUAL_REVIEW.md) | the thirteen contradictions from the owner's first review and their corrections |
| [Closure report](docs/review/CLOSURE_REPORT.md) | what was fixed, removed, kept; open risks; owner decisions |
| [Design review](docs/DESIGN_REVIEW.md) | updated ten-question defense and verdict |
| [Design review checklist](docs/DESIGN_REVIEW_CHECKLIST.md) | seven states: by definition / designed / calculated / sourced / measured / owner / unverified |
| [Hypothesis matrix](docs/experiments/HYPOTHESIS_MATRIX.md) | the only valid H1–H6 definitions |

## Core research question

> Can an artificial cognitive system learn progressively from a persistent world, keep useful
> capabilities, and allocate its computation so that total cost does not grow in proportion to
> everything it learns?

## Canonical documents

| Ref. | Path |
|---|---|
| D1 | [`docs/research/STATE_OF_THE_ART.md`](docs/research/STATE_OF_THE_ART.md) |
| D2 | [`docs/design/ARCHITECTURE.md`](docs/design/ARCHITECTURE.md) |
| D3 | [`docs/design/COGNITIVE_SYSTEMS.md`](docs/design/COGNITIVE_SYSTEMS.md) |
| D4 | [`docs/design/VIRTUAL_WORLD.md`](docs/design/VIRTUAL_WORLD.md) |
| D5 | [`docs/experiments/EXPERIMENT_PLAN.md`](docs/experiments/EXPERIMENT_PLAN.md) |
| D6 | [`docs/design/RESOURCE_BUDGET.md`](docs/design/RESOURCE_BUDGET.md) |
| D7 | [`docs/planning/MVP_AND_ROADMAP.md`](docs/planning/MVP_AND_ROADMAP.md) |
| D8 | [`docs/DESIGN_REVIEW.md`](docs/DESIGN_REVIEW.md) |
| — | [`docs/research/SOURCE_REGISTER.md`](docs/research/SOURCE_REGISTER.md) |

There are no duplicate live versions. The preliminary phase-1 delivery is recorded, by reference
and superseded, in [`docs/archive/preliminary-v0.1/README.md`](docs/archive/preliminary-v0.1/README.md).

## Principles

- Evidence before novelty claims; "we did not find" is not "it does not exist".
- Measure capability and resource use together, in physical units.
- Prefer the simplest mechanism that works; complexity must pay for itself.
- Separate programmed priors from acquired knowledge.
- Preserve provenance and uncertainty in memory.
- Respect perceptual limits: the agent never receives hidden world state.
- Reproducibility over impressive demonstrations.
- Local-first, offline-capable, no paid service.
- Publish negative results.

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
│   ├── DESIGN_REVIEW.md
│   ├── AGENT_START_HERE.md
│   ├── research/        STATE_OF_THE_ART.md · SOURCE_REGISTER.md
│   ├── design/          ARCHITECTURE.md · COGNITIVE_SYSTEMS.md · VIRTUAL_WORLD.md · RESOURCE_BUDGET.md
│   ├── experiments/     EXPERIMENT_PLAN.md · HYPOTHESIS_MATRIX.md
│   ├── planning/        MVP_AND_ROADMAP.md
│   ├── review/          TECHNICAL_AUDIT.md · CLOSURE_REPORT.md · RESIDUAL_REVIEW.md · FINAL_COHERENCE_REVIEW.md
│   └── archive/         preliminary-v0.1/README.md
└── .github/
    └── pull_request_template.md
```

## How to review this proposal

1. Read `docs/review/CLOSURE_REPORT.md` §11 — the decisions that need the owner.
2. Read `docs/experiments/HYPOTHESIS_MATRIX.md` §2 and §5 — whether the claims are falsifiable and whether the sample size supports them.
3. Read `docs/design/ARCHITECTURE.md` §4 — whether the perceptual contract is clean.
4. Read `docs/design/RESOURCE_BUDGET.md` §2 — whether the numbers add up (10,499 = 2,768 + 7,731).
5. Read `docs/planning/MVP_AND_ROADMAP.md` §3 — whether the schedule is credible.

If any of those five is wrong, the design is wrong; say so before implementation.

## Approval gate

The owner must explicitly approve the design before any implementation. This repository defines
constraints and proposals; it does not authorize code.
