# Decision Log

Record significant research and engineering decisions here. Do not silently convert assumptions into decisions.

Use this format:

## DEC-000 — [Short title]

- **Status:** Proposed / Accepted / Rejected / Superseded
- **Date:**
- **Context:**
- **Decision:**
- **Alternatives considered:**
- **Evidence and sources:**
- **Consequences and risks:**
- **Owner approval:** Pending / Approved / Not required

---

## Initial project constraints

### DEC-001 — Research before implementation

- **Status:** Accepted
- **Context:** The project needs a defensible architecture before code is written.
- **Decision:** The initial phase is research and design only. Implementation requires explicit project-owner approval.
- **Consequences:** Agents must not create prototypes, training scripts, or simulation code during the design phase.
- **Owner approval:** Project owner requested repository initialization for the research/design phase.

### DEC-002 — Local-first and no mandatory paid services

- **Status:** Accepted
- **Context:** The project should be accessible on modest hardware and remain usable offline.
- **Decision:** No paid API, cloud compute, subscription, or hosted inference service may be a mandatory dependency.
- **Consequences:** Optional accelerators may be discussed, but a CPU-only path must be designed.
- **Owner approval:** Project owner requirement.

---

## Phase 2 audit decisions

All entries below were made during the technical audit (`docs/review/TECHNICAL_AUDIT.md`).
They are **Proposed** where owner approval is required, and **Accepted** where they merely record
a correction that the audit demonstrated was necessary.

### DEC-003 — One canonical hypothesis set (supersedes charter numbering)

- **Status:** Accepted (correction); owner confirmation requested for the H1 definition
- **Date:** 2026-11-27
- **Context:** Charter, experiment plan, and defense used the same identifiers H1–H6 for different claims.
- **Decision:** `docs/experiments/HYPOTHESIS_MATRIX.md` is the only valid definition. Charter H2 (event-driven) becomes design property P-01.
- **Alternatives:** keep per-document numbering with prefixes (rejected: still ambiguous in prose).
- **Evidence:** audit AUD-01.
- **Consequences:** every document must cite the matrix; changing a hypothesis requires editing one file.
- **Owner approval:** Pending (definition of the central hypothesis).

### DEC-004 — Perceptual contract without semantic labels or stable identity

- **Status:** Accepted (correction)
- **Date:** 2026-11-27
- **Context:** `obs/1` delivered `type`, stable `id`, `occluded`, absolute event positions, and the true clock.
- **Decision:** `obs/2` carries only non-semantic perceptual magnitudes; references are random per episode; absence is not reported; time/weather are sensory magnitudes only.
- **Alternatives:** keep labels and evaluate T1 on held-out classes (rejected: the label is the answer; held-out classes do not remove the shortcut).
- **Evidence:** audit AUD-02 to AUD-05; `ARCHITECTURE` §4.
- **Consequences:** T2 becomes harder; the agent must bind identity by appearance and memory.
- **Owner approval:** Pending (changes what T2 can measure).

### DEC-005 — Physical cost accounting and calibrated MU

- **Status:** Accepted (correction)
- **Date:** 2026-11-27
- **Context:** MU was undefined and the knapsack assumed negligible cost.
- **Decision:** primary metrics are CPU-seconds, RSS, latency, and database bytes; MU is defined as 1 ms of CPU on a declared reference machine; the knapsack is solved exactly by enumeration for n ≤ 12.
- **Alternatives:** keep greedy with declared ratio (rejected: no justification, and exact is cheaper at n ≤ 12).
- **Evidence:** audit AUD-06, AUD-39; `RESOURCE_BUDGET` §4.
- **Consequences:** calibration must be re-run per campaign; drift > 20 % invalidates results.
- **Owner approval:** Not required (measurement correction).

### DEC-006 — No arbitrary conversion between memory and error

- **Status:** Accepted (correction)
- **Date:** 2026-11-27
- **Context:** Growth gate used `Δ > error per MU + MB` with a `tasa_declarada`.
- **Decision:** growth uses separate constraints (effect size with CI, latency, RAM, module cap) and a Pareto-admissible region. No scalarization.
- **Alternatives:** pre-register the exchange rate and report sensitivity (rejected: still an arbitrary preference disguised as a measurement).
- **Evidence:** audit AUD-07.
- **Consequences:** C4 leaves the MVP; its criterion is pre-registered for E6.
- **Owner approval:** Pending (accepting that growth is deferred).

### DEC-007 — One predictor in the MVP, ensemble as ablation

- **Status:** Accepted (correction)
- **Date:** 2026-11-27
- **Context:** 4 members in the reference, 3 in the MVP, no justification; calibration literature uses ≥ 5.
- **Decision:** MVP uses one GRU-32 (7,731 parameters) plus empirical residual quantiles; E11 tests the ensemble.
- **Alternatives:** 3 members (rejected: same cost problem, no calibration guarantee).
- **Evidence:** audit AUD-14, AUD-15; SRC-0034.
- **Consequences:** epistemic uncertainty is not decomposed in the MVP; E3 estimates it by repetition.
- **Owner approval:** Not required (scope reduction).

### DEC-008 — Episodes are append-only records with separate residency state

- **Status:** Accepted (correction)
- **Date:** 2026-11-27
- **Context:** Documents called episodes immutable and also deleted them.
- **Decision:** `episodes` rows are never rewritten; `RAW→GIST→SCHEMA_REF→ARCHIVED→PURGED` is recorded in `episode_lifecycle`; purge removes payload, keeps hash and aggregates.
- **Alternatives:** allow in-place compaction (rejected: destroys auditability).
- **Evidence:** audit AUD-13.
- **Consequences:** storage cost is slightly higher; every loss is auditable.
- **Owner approval:** Not required.

### DEC-009 — Exploratory pilot separated from confirmatory campaign

- **Status:** Accepted (correction)
- **Date:** 2026-11-27
- **Context:** n = 5/10 could not detect the 10–15 % effects used as decision thresholds.
- **Decision:** MVP is an exploratory pilot with 5 seeds and no decisive p-values; confirmation uses n = 34 with pre-registration.
- **Alternatives:** keep 10 seeds and soften thresholds (rejected: post-hoc threshold adjustment).
- **Evidence:** audit AUD-10; power calculation in `HYPOTHESIS_MATRIX` §5.
- **Consequences:** the MVP cannot confirm H1; it can only justify a campaign.
- **Owner approval:** Pending (accepting a pilot MVP).

### DEC-010 — 240-hour MVP

- **Status:** Accepted (correction)
- **Date:** 2026-11-27
- **Context:** 6-week MVP conflicted with a 29 person-week component estimate.
- **Decision:** bottom-up estimate of 240 h; 12 weeks at 20 h/week, 6 weeks full-time.
- **Alternatives:** cut features until 6 weeks part-time (rejected: would remove the metabolism condition, i.e. H2).
- **Evidence:** audit AUD-11; `MVP_AND_ROADMAP` §3.
- **Consequences:** the schedule nearly doubles; the scope is honest.
- **Owner approval:** Pending (time commitment).

### DEC-011 — Phase-1 documents are archived by reference, not reproduced

- **Status:** Accepted with limitation
- **Date:** 2026-11-27
- **Context:** The eight preliminary documents were never committed; only artifact identifiers exist.
- **Decision:** `docs/archive/preliminary-v0.1/README.md` records provenance and the mapping to canonical files; verbatim copies are not created.
- **Alternatives:** reproduce the full texts (rejected: creates two apparently current versions, which is the defect being corrected).
- **Evidence:** audit AUD-12.
- **Consequences:** a reader cannot diff the old text in-repo; the artifact IDs are the trace.
- **Owner approval:** Pending (whether to export the originals verbatim).

### DEC-012 — Novelty remains unestablished

- **Status:** Accepted
- **Date:** 2026-11-27
- **Context:** No patent search was run; the literature review is not systematic.
- **Decision:** no document may claim primacy; allowed wording is "we did not find in the sources searched on 2026-11-27".
- **Alternatives:** run a shallow patent search and claim novelty (rejected: a shallow search cannot support the claim).
- **Evidence:** `STATE_OF_THE_ART` §7; `SOURCE_REGISTER` gaps.
- **Consequences:** publication of novelty claims is blocked until the protocol is executed.
- **Owner approval:** Pending (authorize patent and DOI verification).

### DEC-013 — Residual corrections after the owner's review of PR #2

- **Status:** Accepted (correction); owner confirmation requested where noted
- **Date:** 2026-11-27
- **Context:** The owner's review found twelve contradictions still present after phase 2 (severity counts, neural total, statistical design, H1 horizon and cost claim, metabolism constraints, H2 criteria, confidence model, provenance ablation, curiosity inputs, memory lifecycle, time scale and calendar, bibliography, checklist).
- **Decision:** all twelve are corrected on `audit/design-corrections-01` and itemised in `docs/review/RESIDUAL_REVIEW.md` (R-01 to R-13).
- **Key corrections:**
  - Neural total of the MVP is **10,499** (encoder 2,768 + predictor 7,731); the novelty autoencoder is removed from every total. Reference configuration: 132,500.
  - H1 now claims a bounded **active cost per decision** and a **linear, capped storage**, not a bounded total cost. Horizons: 50 h (E5), 100 h (confirmatory campaign F5).
  - Statistics: two primary comparisons (H1; H2 only if H1 is rejected) at α = 0.05 in fixed sequence. The H3–H6 family, with Holm simulated rather than approximated, is **exploratory** at n = 34 (marginal power 0.76 for m = 4 and 0.73 for m = 6; 0.50/0.38 probability of rejecting the whole family). The 0.61 published here was only Holm's first step and is corrected in DEC-014.
  - CPU per cycle (`B_cpu` = 40 ms) and wall latency (`B_wall`, p95 120 ms) are separate constraints.
  - Cost is a feasibility constraint, not a term in the utility; the `λ` penalty is removed.
  - Confidence is a Beta model over **deduplicated** pseudo-counts, explicitly not Bayesian, calibrated empirically.
  - One time-scale definition: 1× = 1 virtual second per real second; 60× = 1 s per virtual hour.
- **Evidence:** `docs/review/RESIDUAL_REVIEW.md` §2.
- **Consequences:** the phase is **not closed**; no approval verdict is issued. The owner must decide the items in `CLOSURE_REPORT` §11.
- **Owner approval:** Pending.

### DEC-014 — Final coherence corrections after the owner's second review

- **Status:** Accepted (correction); owner confirmation requested where noted
- **Date:** 2026-11-27
- **Context:** The owner's final review found contradictions that survived phase 2: the old H2 criterion in `ARCHITECTURE` §5.8 and a rule that let the adaptive arm spend more CPU and still win; a time scale shifted by 60; power computed with the normal approximation; Holm power inferred from α/m; H1 without an operational definition; no mechanism for identity across episodes; E10 without a construction for its world pairs; a `RAW → GIST` transition that freed no bytes; FTS5 latency above the 20 ms H1 requirement; training excluded from the consumption figures; the cognitive loop able to run at 20 virtual Hz × 60; MVP conditions unmapped to E4/E8 arms; and a 48–58 week total that counted F5 twice.
- **Decision:** all are corrected on `audit/design-corrections-01` and itemised in `docs/review/FINAL_COHERENCE_REVIEW.md` (F3-01 to F3-18).
- **Key corrections:**
  - H2 is a **joint** rule: G1 latency (`p95 ≤ 120 ms`, `p99 ≤ 250 ms`, `p95 ≤ p95_B + 10 ms`), G2 memory (`RSS ≤ 700 MB`, `≤ RSS_B + 10 %`) and either S1 (+10 points **with** CPU ≤ +5 %) or S2 (−25 % CPU with capacity ≥ −5 points). No unit conversion.
  - `1×` = 1 virtual second per real second: a virtual day is 24 real hours at 1× and 24 minutes at 60×; "1 real minute = 1 virtual hour" holds only at 60×.
  - Power uses the **noncentral t**: n = 34 → 0.808; 48 (α/4) and 52 (α/6) for 0.80; the five-seed pilot detects only `d_z ≈ 1.68`.
  - H1 is operational: C1 `(S(50) − S(0))/S(0) ≥ 0.30` **and** C2 `S − S_B4 ≥ +10 points`, with pre/post-compaction checks and slope estimators. Constant parameters are declared not to be evidence.
  - Identity across episodes is built by the agent (`iid`, `match_conf` 0.45/0.75, `ID_UNCERTAIN` abstention); `agents` and `instances` key on `iid`.
  - `RAW → GIST` compresses the payload and frees hot bytes; `PURGED` deletes event rows and keeps ≈ 0.5 kB of aggregates; `content_hash`, `payload_sha256`, `archive_sha256` and `restore_hash` are never cross-compared.
  - FTS5 top-50 over the full corpus is off-cycle (T2); only the indexed path (T1) carries the p95 ≤ 20 ms requirement.
  - Training runs in a maintenance window and is charged to the **amortised CPU per decision** (5–15 ms per cycle); the loop is capped at 8 cycles/s real with coalescing and `dropped_obs`.
  - MVP conditions map to arms: M1 = C = M-struct-prov, M2 = M-flat, M3 = B, M4 = C with random curiosity, A = B3, D offline; E4 runs 10 h in the pilot and 30 h in F5.
  - Single calendar sum: **48 person-weeks** (MVP 12 + F1–F5 36); the previous 48–58 counted F5 twice.
  - SRC-0014 separates 95.7 % mean / 96.3 % best / 97.3 % mean and 97.5 % best on the pre-threshold top-1 readout; 33 DOIs and every licence remain unverified.
- **Evidence:** `docs/review/FINAL_COHERENCE_REVIEW.md` §2–§3.
- **Consequences:** the phase is **not closed**; no approval verdict is issued. The owner must decide the sixteen items in `CLOSURE_REPORT` §11.
- **Owner approval:** Pending.
