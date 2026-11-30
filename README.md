# NÉMESIS MCA

**Metabolic Cognitive Architecture — research and design project**

NÉMESIS MCA investigates whether an artificial agent can develop increasingly capable cognition
through experience while keeping computational cost bounded and controlled.

> **Scientific caution:** NÉMESIS is a research hypothesis, not a demonstrated new form of
> intelligence. Similar mechanisms exist in the literature. Novelty has **not** been established:
> the patent search has not been run and the literature review is not systematic. Human-like
> behaviour would not establish consciousness or subjective experience.

## Current status

**Phases 2–4, plus the final statistical reconciliation — review delivered, phase NOT closed.**
**Implementation is not authorized.** No NÉMESIS implementation exists in this repository: no agent
code, no world, no training script, and none may be added until the project owner explicitly
approves the design and authorizes implementation. What does exist is **isolated statistical-audit
instrumentation** in `tools/statistical-audit/` — the planning calculations behind the hypothesis
matrix, a document checker and an automated test suite. It is not the product, it imports nothing
from it, it produces no evidence about the system. The history matters: it was added **without
express authorisation**, and that scope expansion is recorded in
[`docs/review/OMEGA2_STATISTICAL_VALIDITY.md`](docs/review/OMEGA2_STATISTICAL_VALIDITY.md) §7.2. It was
then **ratified by the project owner on 2026-11-29** (`DECISION_LOG` DEC-021, decision **D-24**) as
isolated research and verification tooling that stays outside the product. The ratification does not
make it part of NÉMESIS and does not authorise implementation.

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
simulated rather than inferred, so H3–H6 are **exploratory**; H1 has an operational definition
with the CR/VD thresholds (called C1/C2 back then); perceptual re-identification is specified with agent-generated
keys; E10's accidental pairs and its three permutation tests are defined; compaction actually
frees bytes and keeps three separate hashes; training cost is charged to the amortised CPU
budget; MVP conditions are mapped to the E4/E8 arms; and the calendar has a single sum of 48
person-weeks.

The owner's third review found problems that survive a coherence pass because they are
**mathematical or physical**, not editorial. They are corrected on the same branch and listed in
[`docs/review/FINAL_COHERENCE_REVIEW.md`](docs/review/FINAL_COHERENCE_REVIEW.md) §7:

- **H1 is one conjunction, not two decorations.** The null is now `μ_CR ≤ 0.30` **or** `μ_VD ≤ 10`,
  tested by intersection-union with 95 % intervals; testing `Δcapacity = 0` never proved either
  threshold. A pre-registered rule decides what happens if `S(0)` is 0 or below 20 points.
- **One score formula.** T1–T3 weights (0.20/0.25/0.20) are renormalised to 4/13, 5/13, 4/13, so
  `S = 100·(4T₁+5T₂+4T₃)/13` for `S(0)`, `S(50)`, `S(100)` and every baseline. T4–T5 stay out.
- **Joint power is computed.** The conjunction of CR and VD is not 0.808. With the procedure the
  documents now adopt — a union-free **intersection-union test with one-sided 5 % tests**, no alpha
  split — n = 34 gives **0.781–0.858** and n = 41 gives **0.871–0.910** across ρ_c ∈ [0; 0,9], each
  cell with its Wilson interval and its rejection count. The rejected alternative (lower bound of a
  two-sided 95 % CI, i.e. 2.5 % per component) would give 0.654–0.757 and 0.765–0.840, so it does not
  reach 0.80 at n = 41 unless ρ_c is high. The minimum is 30–35 depending on ρ_c; **41 is a declared
  scope choice, not the minimum**.
- **H1 has one statistical reading.** The documents previously said one-sided tests in one section,
  a bilateral α in another and simulated two-sided tests in a third. Both coherent alternatives were
  computed and the IUT one-sided form was adopted because an intersection does not require splitting
  alpha — a union does, which is why H2 splits α/2 between S1 and S2. The change is recorded as an
  owner decision to ratify, not as an approval.
- **The CR′ fallback is a hypothesis, not a footnote.** It has its own null (`μ_ΔS ≤ 15`), its own
  variable (`S(100) − S(0)` in points), its own rejection rule and its own power — **not** CR's:
  because `ΔS = CR·S(0)`, the standardised effect differs, and with the document's planning
  assumptions the reserve branch reaches 0.17–0.56 at n = 41. It is selected campaign-wide and only
  from `S(0)`, before `S(100)` is read. The branch-conditional type I error stays at or below 0.05 in
  the simulated grid, but the **union** of the two branch nulls is not controlled (up to 0.67 in a
  declared scenario), so the branch reading of H1 is an open owner decision (D-22). The 20-point floor
  and the +15 reserve also remain the owner's decisions.
- **Holm is re-simulated with paired t statistics** rather than normal `z`, over four scenarios and
  four correlations: FWER **0.033–0.0495** with per-cell Wilson intervals and counts whose upper limits
  reach 0.05 at ρ = 0 (so the simulation is compatible with α and does not establish it), marginal
  power 0.69–0.73, whole-family power 0.39–0.61, and a partial-null FWER of 0.032–0.044. The
  confirmatory size is **n ≈ 53 only for ρ ≥ 0.2** (54–55 at ρ = 0), not 50/56, and the m = 6 variant
  is retired. Strong control is a mathematical property of Holm under **arbitrary dependence** (Holm
  1979), valid whenever the marginal p-values are valid; the simulation illustrates the implementation
  and caught a shared-factor bug, but it proves nothing — the report says both things separately.
- **A single comparator for H2.** The matrix still demanded a win over both A and B while the
  procedural section said A does not decide. Now **B decides, A is a pre-registered secondary check
  that is reported, and D is a retrospective oracle**, in every document.
- **The temporal contract is closed.** `tick` is transport metadata stripped before perception;
  `t_obs` is declared elapsed time; observation counters have an explicit denominator
  (`obs_frames_generated`), because 1 % of *ticks* was arithmetically impossible; actions carry a
  `decision_id` and a validity window and are re-validated on the current state instead of being
  rejected for being old.
- **SQLite frees space physically only with `auto_vacuum = INCREMENTAL`**, set before the tables
  are created; `page_count` alone never proved the file shrank, and six separate figures are now
  reported.
- **Identity, E10 and the algorithm are unified**: one `ref` procedure, one hash field list, an
  `id_error_rate` acceptance threshold, three spy families with the AUC judged on held-out
  episodes, and a knapsack pseudocode that no longer iterates over subsets of the set of subsets.

What has **not** been done: nothing has been measured or run; 33 of 35 sources still lack a
verified DOI; no licence has been checked at a commit; and no patent search has been made.
Novelty is therefore **not** established. The audit is **internal** — written by the same agent
that produced the documents — not independent and not peer review.

## NÉMESIS OMEGA — shared research and audit skill

The canonical specialist skill lives at `.agents/skills/nemesis-omega/SKILL.md`. It is intended for independent audits of AI-produced work, difficult or unresolved problems, prior-art investigations, falsifiable conjectures, and evidence-based correction handoffs.

Repository instruction adapters are provided for AGENTS-based agents, Claude Code, Gemini CLI, GitHub Copilot, Cursor, Windsurf, and Cline. All adapters point to the same canonical skill rather than maintaining divergent copies. See [the integration guide](docs/OMEGA_INTEGRATION.md).

Validate the wiring with the dependency-free command:

```bash
python3 scripts/validate_omega_integration.py
```

The validator checks repository files and references; it cannot prove that a third-party AI provider actually loaded or obeyed the instructions. The skill does not override the owner or the current research/design-only gate.

## Review entry points

| Document | What it answers |
|---|---|
| [Technical audit](docs/review/TECHNICAL_AUDIT.md) | 46 findings (13/17/14/2), severity, correction, status |
| [Final coherence review](docs/review/FINAL_COHERENCE_REVIEW.md) | the eighteen problems of the phase-3 audit (§2) and the sixteen of phase 4 (§7): severity, file, correction, check, open items |
| [Residual review](docs/review/RESIDUAL_REVIEW.md) | the thirteen contradictions from the owner's first review and their corrections |
| [Closure report](docs/review/CLOSURE_REPORT.md) | what was fixed, removed, kept; open risks; owner decisions |
| [Design review](docs/DESIGN_REVIEW.md) | updated ten-question defense and verdict |
| [Design review checklist](docs/DESIGN_REVIEW_CHECKLIST.md) | seven states: by definition / designed / calculated / sourced / measured / owner / unverified |
| [Hypothesis matrix](docs/experiments/HYPOTHESIS_MATRIX.md) | the only valid H1–H6 definitions |
| [OMEGA-2 statistical validity](docs/review/OMEGA2_STATISTICAL_VALIDITY.md) | diagnosis of the adaptive selector, the two estimands of CR, alternatives A–E, the fixed-claim **proposal pending D-22**, the corrected comparison of D, F-B sensitivity and open owner decisions |
| [Statistical-audit engine](tools/statistical-audit/README.md) | reproducible planning calculations: pinned dependencies, master seed, per-cell streams, document checker (9 rows / 22 values), 27 tests |
| [Decision log](docs/DECISION_LOG.md) | DEC-018 is a **proposal** pending D-22; DEC-019 records the second OMEGA-2 pass |

## Fundamental research question

> **Can we create an artificial neural architecture whose components are as small and computationally efficient as possible, yet which, through interaction and learning over time, develops increasingly complex cognitive capabilities collectively?**

This is the central question NÉMESIS MCA must answer. It asks whether a population of minimal, adaptive neural components can acquire capabilities through their interactions, rather than relying on one large, monolithic model. The architecture must be evaluated as a whole: the capabilities of individual components, the capabilities that arise from their interaction, and the computational cost of both.

### Primary deployment objective: run locally on a smartphone

The first major engineering constraint is that the resulting AI should run **locally on an ordinary mobile phone**, without requiring a permanent cloud connection or a large external language model. The research must set and measure explicit budgets for RAM, CPU time, latency, storage, battery/energy use and thermal behavior. It must also measure capability and resource consumption together: an architecture is not more efficient if it saves resources by losing the ability to learn or solve tasks.

The intended result is to investigate a potentially new class of compact, adaptive and collectively organized AI. Its novelty, intelligence and efficiency are research questions—not established achievements. No particular neural mechanism is assumed to be the winner, and human-like behavior is not evidence of consciousness or human-equivalent cognition.

The previous supporting question remains relevant:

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

## Original documents at the repository root

The owner's initial upload — merged into `main` through PR #1 — lives at the root as eight
Markdown files:

| File | Content |
|---|---|
| `defensa-t-cnica-de-n-mesis-mca.md` | the ten-question defence |
| `n-mesis-mca-documento-1-investigaci-n-cient-fica-y-estado-de.md` | state of the art |
| `n-mesis-mca-documento-2-arquitectura-integrada.md` | integrated architecture |
| `n-mesis-mca-documento-3-dise-o-del-cerebro.md` | the brain |
| `n-mesis-mca-documento-4-dise-o-del-mundo-virtual.md` | the virtual world |
| `n-mesis-mca-documento-5-plan-experimental.md` | experimental plan |
| `n-mesis-mca-documento-6-plan-de-desarrollo.md` | development plan |
| `n-mesis-mca-documento-7-especificaci-n-del-mvp.md` | MVP specification |

They are **preserved byte-for-byte** (their blob hashes equal `main`'s) and are **not normative**:
the canonical versions are D1–D7 under `docs/`. Where they differ, `docs/` wins. The divergences
are known and were not silently edited out of the originals:

| Claim in the originals | Where the canonical version says something else |
|---|---|
| 10 seeds per experiment (Document 5) | pilot 5; primaries **41**; secondary confirmatory ≈ 53 (`HYPOTHESIS_MATRIX` §5.9, §5.6) |
| H2: “capacity per MU ≥ 15 % better” (defence §6, D5) | capacity + CPU + p95/p99 + RSS as one joint rule, judged on interval bounds (`HYPOTHESIS_MATRIX` §5.10) |
| MVP ≤ 300 k parameters, predictor “45 k × 4” (defence §8, Documents 2 and 7) | **10,499** parameters: encoder 2,768 + predictor 7,731 (`RESOURCE_BUDGET` §2) |
| MVP in 6 weeks; programme 38 weeks (defence §8, D6 §7) | MVP **240 h / 12 weeks** at 20 h/week; programme **48 person-weeks** (`MVP_AND_ROADMAP` §3, §8) |
| H1: “≥ 30 % improvement, ≤ 20 % parameter growth, ≤ 1 GB RAM, 10 seeds” | CR **and** VD with `S(100)`, ≤ 700 MB RSS, constant 10,499 parameters, n = 41 (`HYPOTHESIS_MATRIX` §2.1) |
| 11 MVP acceptance criteria | twelve (A1–A11 with A9a/A9b and A10a–A10c) (`MVP_AND_ROADMAP` §4) |

These are historical records, not open findings: the audit corrected the canonical documents and
left the originals as they were written.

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
├── CLAUDE.md
├── GEMINI.md
├── README.md
├── .agents/skills/nemesis-omega/SKILL.md
├── .cursor/rules/nemesis-omega.mdc
├── .clinerules/01-nemesis-omega.md
├── .windsurfrules
├── scripts/validate_omega_integration.py
├── defensa-t-cnica-de-n-mesis-mca.md        (original, superseded)
├── n-mesis-mca-documento-1…7-*.md           (originals, superseded)
├── docs/
│   ├── PROJECT_CHARTER.md
│   ├── RESEARCH_PROTOCOL.md
│   ├── DELIVERABLES.md
│   ├── DESIGN_REVIEW_CHECKLIST.md
│   ├── DECISION_LOG.md
│   ├── DESIGN_REVIEW.md
│   ├── AGENT_START_HERE.md
│   ├── OMEGA_INTEGRATION.md
│   ├── research/        STATE_OF_THE_ART.md · SOURCE_REGISTER.md
│   ├── design/          ARCHITECTURE.md · COGNITIVE_SYSTEMS.md · VIRTUAL_WORLD.md · RESOURCE_BUDGET.md
│   ├── experiments/     EXPERIMENT_PLAN.md · HYPOTHESIS_MATRIX.md
│   ├── planning/        MVP_AND_ROADMAP.md
│   ├── review/          TECHNICAL_AUDIT.md · CLOSURE_REPORT.md · RESIDUAL_REVIEW.md · FINAL_COHERENCE_REVIEW.md
│   └── archive/         preliminary-v0.1/README.md
└── .github/
    ├── copilot-instructions.md
    └── pull_request_template.md
```

## How to review this proposal

1. Read `docs/review/CLOSURE_REPORT.md` §11 — the decisions that need the owner.
2. Read `docs/experiments/HYPOTHESIS_MATRIX.md` §2 and §5 — whether the claims are falsifiable and whether the sample size supports them — and §2.4.3 / §5.12 on why the branch selector cannot be part of the confirmatory procedure.
3. Read `docs/design/ARCHITECTURE.md` §4 — whether the perceptual contract is clean.
4. Read `docs/design/RESOURCE_BUDGET.md` §2 — whether the numbers add up (10,499 = 2,768 + 7,731).
5. Read `docs/planning/MVP_AND_ROADMAP.md` §3 — whether the schedule is credible.

If any of those five is wrong, the design is wrong; say so before implementation.

## Approval gate

The owner must explicitly approve the design before any implementation. This repository defines
constraints and proposals; it does not authorize code.
