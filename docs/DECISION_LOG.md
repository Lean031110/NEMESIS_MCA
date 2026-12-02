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
- **Decision:** MVP is an exploratory pilot with 5 seeds and no decisive p-values; confirmation uses n = 34 with pre-registration. *(Superseded by DEC-015: the confirmatory size for the two joint conditions of H1 is n = 41, pending owner approval.)*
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
  - Statistics: two primary comparisons (H1; H2 only if H1 is rejected) at α = 0.05 in fixed sequence. The H3–H6 family, with Holm simulated rather than approximated, is **exploratory** at n = 34 (marginal power 0.76 for m = 4 and 0.73 for m = 6; 0.50/0.38 probability of rejecting the whole family). The 0.61 published here was only Holm's first step and is corrected in DEC-014. *(Numbers superseded by DEC-015: those figures came from a normal-`z` simulation; with paired t they are 0.69–0.73 marginal and 0.39–0.62 for the whole family.)*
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
  - Power uses the **noncentral t**: n = 34 → 0.808; 48 (α/4) and 52 (α/6) for 0.80; the five-seed pilot detects only `d_z ≈ 1.68`. *(Superseded by DEC-015: 0.808 is a single-test figure; the H1 conjunction gives 0.695–0.754 at n = 34 and 0.80 at n ≈ 41.)*
  - H1 is operational: C1 `(S(50) − S(0))/S(0) ≥ 0.30` **and** C2 `S − S_B4 ≥ +10 points`, with pre/post-compaction checks and slope estimators. Constant parameters are declared not to be evidence. *(Superseded by DEC-015: the criteria are CR and VD on `S(100)`, tested as a conjunction.)*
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
### DEC-015 — Statistical validity, temporal protocol and persistence corrections after the owner's third review

- **Status:** Accepted (correction); owner confirmation requested for the four items marked as scope decisions
- **Date:** 2026-11-27
- **Context:** The owner's third review found defects that a coherence pass cannot catch because they are mathematical or physical rather than editorial: H1 carried two primary endpoints and a null of `Δ = 0` that tested neither of its thresholds; the 0–100 score was undefined for the MVP because the T1–T3 weights sum to 0.65; the power of H1's conjunction had never been computed; Holm had been simulated with `z` while the analysis declares a paired `t`; H2 had no margins or interval bounds and no control for its `S1 ∨ S2` union; `CPU_C` was ambiguous between cycle CPU and amortised CPU; `dropped_obs ≤ 1 % of ticks` was arithmetically impossible at 60×; the action protocol could reject every action as stale because the world advances while the brain deliberates; and the documents asserted that SQLite shrinks its file when rows are compressed or deleted.
- **Decision:** all are corrected on `audit/design-corrections-01` and itemised in `docs/review/FINAL_COHERENCE_REVIEW.md` §6 (F4-01 to F4-16). The owner's eight original documents are present on the branch with content and blob SHA identical to `main` (`b4f5109`, `3afe706`, `030a858`, `63722f4`, `6a5650a`, `b383811`, `df00984`, `3197b00`, verified against `f88b064`). The two corresponding commits are **not** integrated into this branch's Git history: the branch remains two commits behind `main`.
- **Key corrections:**
  - **H1 is a conjunction with margins.** `H0₁: μ_CR ≤ 0.30` **or** `μ_VD ≤ 10`; intersection-union with **one-sided 95 % bounds** (DEC-016); α = 0.05 per component without splitting. The old criteria `C1`/`C2` are renamed **CR** and **VD** to stop colliding with the metabolic and curiosity modules. Primary endpoint: `S(100)`; `S(50)` is a declared trajectory.
  - **One score formula.** `S = 100·(4T₁+5T₂+4T₃)/13`, with 4/13, 5/13, 4/13 obtained by renormalising 0.20/0.25/0.20 over 0.65; identical for `S(0)`, `S(50)`, `S(100)` and every baseline; T4–T5 excluded. Frozen rule when `S(0) < 20`: fallback CR′ `S(100) − S(0) ≥ +15 points`, triggered only by `S(0)`, never by the result.
  - **Joint power.** Simulated with correlated paired differences: n = 34 gives **0.695 / 0.719 / 0.754** for ρ_c = 0.5 / 0.7 / 0.9; **0.80 at n ≈ 41**. n = 34 is no longer presented as adequate for H1. *(Superseded by DEC-016: those figures are the two-sided-CI alternative; with the adopted one-sided IUT the conjunction is 0.789–0.856 at n = 34 and 0.873–0.912 at n = 41.)*
  - **Holm re-simulated with paired t** (m = 4, factor shared per seed, 20 000 replicates, fixed seed): FWER 0.032–0.052; marginal 0.69–0.73; whole family 0.39–0.62; **n ≈ 53** for 0.80. The m = 6 variant is retired because the secondary family is H3–H6.
  - **H2 as a procedure.** Every gate is a contrast with a margin judged on an interval bound (G1a/b/c, G2a/b, S1a/b, S2a/b); `H0₂ = ¬G1 ∨ ¬G2 ∨ (¬S1 ∧ ¬S2)`; **α/2 = 0.025 per route** to control the union; **B is the primary comparator**, A a reported secondary check, D not compared.
  - **Five CPU quantities**, with **total CPU per fixed virtual horizon** as the efficiency metric of H2; amortised CPU per decision is reported alongside because a different number of decisions changes the denominator.
  - **Observation counters** with `obs_frames_generated` as denominator; intentional coalescing is not a loss; `critical_events_lost` must be 0.
  - **Temporal contract.** `tick` is transport metadata stripped before perception; `t_obs` is declared elapsed time and may be inferred from; a new clock-leak test uses ±3 h start offsets. `act/2` carries `decision_id`, `obs_tick` and `valid_until_tick`; preconditions are re-validated on the current state; the world is not paused.
  - **SQLite frees space only with `auto_vacuum = INCREMENTAL`**, set before the tables exist, plus `incremental_vacuum` in maintenance; six separate measurements replace `page_count` as evidence. `ARCHIVED` (reversible) is separated from `PURGED` (irreversible) in E2 and E5, each with its own battery.
  - **One `ref` procedure** (`HMAC-SHA256(HKDF(world_seed, "obs-ref"‖episode_key), index)`) and one `iid` definition (counter + hash of the first three 24-d frames, with the field list enumerated); `false_merge_rate ≤ 0.05` and `false_split_rate ≤ 0.10` as interpretability thresholds.
  - **E10 unified**: three spy families in all documents, model chosen on calibration and AUC judged on held-out episodes; P-verdad, P-texto and P-ambos with distinct expected outcomes.
  - **Knapsack pseudocode**: iterates over admissible subsets, initialises `mejor_valor`/`mejor_costo`, and states the real operation bound (4 096 × 12 ≈ 4.9 × 10⁴).
- **Evidence:** `docs/review/FINAL_COHERENCE_REVIEW.md` §6–§7.
- **Consequences:** the phase is **not closed**; no approval verdict is issued. Twenty items in `CLOSURE_REPORT` §11 need the owner, four of them new scope decisions (n = 41, the `S(0)` floor, B as sole comparator of H2, and the non-pausing action protocol).
- **Owner approval:** Pending.

### DEC-016 — One statistical reading for H1, a formal CR′ branch and reconciled sample sizes

- **Status:** Accepted (correction); owner ratification requested for the H1 procedure (D-21)
- **Date:** 2026-11-28
- **Context:** The documents declared three incompatible procedures for the same hypothesis: one-sided tests in `HYPOTHESIS_MATRIX` §2.3, a bilateral α = 0.05 in §5.1, and a simulation of two two-sided tests in §5.9. "95 % interval" could mean a one-sided bound or the lower limit of a two-sided interval, and the two give different power. At the same time F5 still carried n = 34 in the experimental plan and roadmap while other documents said 41, the secondary family still appeared as 50/56 with an m = 6 variant that matches no list of six hypotheses, the CR′ fallback had no null hypothesis and no power, CR's standard deviation was borrowed from VD's 20 points, Holm's simulated probabilities were published without Monte Carlo intervals and the 0.052 FWER was described as "below 0.05", and the H2 row of the matrix still required a win against both A and B while §5.10 said A does not decide.
- **Decision:**
  1. **H1 is an intersection-union test with one-sided 5 % tests per component** (Alternative A). No alpha is split, because under the union null at least one component is null and requiring both rejections already bounds the error at 0.05. The bound that decides is the **one-sided 95 % lower confidence limit** of each component (the lower limit of a two-sided 90 % interval); the two-sided 95 % interval is reported alongside for estimation only. Alternative B — the lower bound of a two-sided 95 % interval, equivalent to 2.5 % per component — was computed and rejected: it is valid but strictly more conservative, and at n = 41 it only reaches 0.80 for ρ_c ≥ 0.4.
  2. **CR′ is a hypothesis with its own null** (`μ_ΔS ≤ 15`, variable `ΔS = S(100) − S(0)` in points), its own rejection rule and its own power. The branch is chosen campaign-wide, from `S(0)` only, before `S(100)` is read, and recorded in `branch_decision.json`.
  3. **Sample sizes are one plan:** 5 pilot; **41** primaries (power 0.871–0.910, minimum 30–35); H3–H6 **exploratory** at 41; **≈ 53** for a confirmatory secondary family under the stated assumptions. n = 34 is retained only as labelled planning history.
  4. **SD_CR ≠ SD_VD.** CR is a dimensionless ratio, VD is in points; the 20-point figure is VD's planning assumption and its validity is unverified. `SD_CR`, `SD_VD`, `SD_ΔS` and `ρ_c` are estimated by the pilot.
  5. **Every simulated probability carries a Wilson 95 % interval** and its replicate count; the 0.052 FWER is reported as compatible with α (1.3 standard errors away), not as "below 0.05". Strong control of Holm is stated as a mathematical property and separated from the Monte Carlo check, which illustrates it and caught the shared-factor bug.
  6. **B is the single primary comparator of H2**; A is a pre-registered secondary check that is reported and does not decide; D is a retrospective oracle. α/2 = 0.025 per S1/S2 route still controls the union.
- **Evidence:** `docs/review/FINAL_COHERENCE_REVIEW.md` §9 (F4-17 to F4-26) and §10; `docs/experiments/HYPOTHESIS_MATRIX.md` §2.3, §2.4, §5.6, §5.8, §5.9, §5.10.
- **Consequences:** n = 41 stops being the minimum and becomes a declared scope choice that buys margin against ρ_c ≈ 0 and a smaller `δ_VD`; if VD sits at δ = 0.35 even 41 only gives 0.66–0.71 and 54–55 seeds would be needed. The phase remains **open**: `CLOSURE_REPORT` §11 now lists 21 owner decisions, and the H1 procedure itself is D-21.
- **Owner approval:** Pending.

### DEC-017 — OMEGA review: the adaptive branch procedure is documented as partial, Holm under arbitrary dependence, per-cell Monte Carlo intervals

- **Status:** Accepted (correction); two items are owner decisions (D-22, D-18)
- **Date:** 2026-11-28
- **Context:** An independent review round (OMEGA method, Mode A) on top of `4ca5f64` found that the CR/CR′ selector had never been calibrated as a *procedure*: the documents computed the probability of entering CR′ and a branch power under a standardised effect, but never simulated the selection-then-test sequence, never wrote the correlations between `S(0)`, `CR`, `ΔS` and `VD` with distinct symbols, and assumed that measuring `S(0)` before the experience made the selection independent of the outcome. It also found that Holm's guarantee had been stated as requiring independence or positive dependence (that is Hochberg/Hommel, not Holm), that the text said no FWER interval crossed 0.05 while two of them did, that ±0.005 / ±0.009 were presented as generic Monte Carlo bounds, that `n ≈ 53` was extrapolated beyond the simulated correlations, that the calculations had no reproducibility record, and that the operational relation between H1 and H2 was never stated.
- **Decision:**
  1. **H1 is defined per branch** with its complete null and alternative (`HYPOTHESIS_MATRIX` §2.4.1) and declared **conditional on the branch** fixed by `S(0)`. `ΔS_i = CR_i · S(0)_i` implies `δ_CR′ = (μ_CR·E[S(0)] − 15)/SD_ΔS`, so **CR′ does not inherit CR's power**: with the document's own planning values it gives 0.11–0.30 and 0.17–0.56 power at n = 41. The branch's documentary status changes to **partial / unverified** (§2.4.2).
  2. **The union of the two branch nulls is not controlled**: a declared scenario with `E[ΔS] = 12.8 ≤ 15` rejects in 67.0 % of campaigns while the reserve condition fails. Three readings (strictly conditional, nested conditions, both conditions in both branches) are documented; **none is adopted** — owner decision **D-22**.
  3. **Holm controls the FWER under arbitrary dependence**, provided each marginal p-value is valid (Holm 1979, *Scand. J. Statist.* 6(2):65–70; Lehmann & Romano 2005, §9.1). The document separates the mathematical guarantee, the assumptions for valid marginal p-values, the Monte Carlo check of the implementation, and the specific configurations simulated.
  4. **Every simulated probability carries its own Wilson interval, its rejection count and its denominator**; no generic margin. The FWER intervals are described as **including** 0.05 where they do, and the historical 0.052 is reported as Monte Carlo noise around 0.05, not as "below 0.05".
  5. **`n ≈ 53` is delimited to ρ ≥ 0.2**: at ρ = 0 the whole-family criterion needs n = 54 (0.8059 [0.8003; 0.8113]) and 54–55 seeds.
  6. **Reproducibility section added** (`HYPOTHESIS_MATRIX` §5.11): interpreter, library versions, generator, master seed, per-cell seed rule, distributions, formulas, replica counts, Wilson formula, minimum-n criterion, and an explicit statement that the temporary program is **not** retained, so a third party can re-implement but not re-run it.
  7. **H1/H2 operational relation stated** (`EXPERIMENT_PLAN` §3.3): same 41 confirmatory seeds, one campaign, H2 read at the 30 h checkpoint inside the 100 h runs, pairing by seed, no seed counted twice, fixed sequence as the only family protection.
- **Alternatives considered:** keep the CR′ power as a derived identity (rejected: it is only true if `δ_CR = δ_CR′` is postulated twice); state Holm under "positive dependence" (rejected: false for Holm and would weaken a valid guarantee); keep a generic ±0.005 margin (rejected: it is not a bound for the probabilities reported).
- **Evidence:** `docs/review/FINAL_COHERENCE_REVIEW.md` §11 (OMEGA-AUD-001 to OMEGA-AUD-010); `HYPOTHESIS_MATRIX` §2.4.1, §2.4.2, §5.6, §5.9, §5.11.
- **Consequences:** CR′ and the reading of H1 are no longer presentable as validated; `CLOSURE_REPORT` §11 grows to **22** decisions; the numbers of the conjunction power, the minimum n and the Holm FWER change within Monte Carlo noise and the previous values are kept only as marked history.
- **Owner approval:** Pending (D-22 and D-18).


### DEC-018 — OMEGA-2 (PROPUESTA): el selector saldría del procedimiento inferencial; tres reclamaciones fijas comparadas

- **Status:** **Adopted in substance by D-26 (2026-11-30, recorded as DEC-024)** — retirement of the selector from the inferential procedure and a fixed primary claim (F-B). It was *Proposed — pending D-22* when written (reclasificado en la revisión 2 de OMEGA-2, OMEGA2-REV-002); the first version said «Accepted (correction)», which was incorrect because withdrawing the selector changes the primary hypothesis and no scope decision belongs to the auditor. What was already a correction is the **diagnosis** and the replacement of the type-I table, which was false. DEC-018 stays as the record of the proposal; DEC-024 is the decision.
- **Effect while pending:** none on the normative procedure. `HYPOTHESIS_MATRIX` §2.3–§2.4 stays in force, including the branch and `branch_decision.json` — until DEC-024 replaced the branch with basal eligibility.
- **Date:** 2026-11-28
- **Context:** The owner opened OMEGA-2 after the OMEGA round: close the diagnosis of the adaptive selector, compare alternatives with a mathematical guarantee, make the planning calculations reproducible, and re-audit the statistical guarantees. The OMEGA round had documented that the union of the two branch nulls was not controlled and that three readings of H1 existed; it had not established **what** the 0.6695 counted, and the calculations were not retained.
- **Decision:**
  1. **The 0.6695 is a component rejection, not a rejection of the conjunction.** With `E[ΔS] = 12.8 ≤ 15` and `μ_CR = 0.40 > 0.30`, 13,400 of 13,400 decisions come from the CR branch and none from CR′; 11 of 20,000 survive the nested reading. The branch test's own error is conservative (0.0020 uncondicional with `ρ_{S0,CR} = 0`). The defect is the **definition of the hypothesis**, not the level, and no calibration of α repairs it (`HYPOTHESIS_MATRIX` §2.4.3).
  2. **The branch-conditional rate is not a type-I probability.** Conditioning on `min S(0) ≥ 20` shifts the estimand: the rate runs from 0.0208 (ρ = −0.5) to 0.0918 (ρ = +0.5) and exceeds α for `ρ_{S0,CR} ≥ 0`. The published 0.0059–0.0263 does not reproduce (§2.4.2 Result 2).
  3. **The selector leaves the inferential procedure in every document.** `S(0) < 20` is retained as a **descriptive flag** (stratum and frequency), not as a switch of hypothesis. No owner threshold changes.
  4. **Three fixed claims are documented and none is adopted**: F-A (`μ_ΔS > 15` ∧ `μ_VD > 10`), F-B (`μ_CR > 0.30` ∧ `μ_VD > 10`), F-C (the three). All have an exact IUT level; their power at n = 41 is 0.383 / 0.887 / 0.383 and the seeds needed for 0.80 are 126 / 34 / 126. F-C is what readings (b) and (c) of D-22 actually mean; reading (a) does not reach the mandatory objective; F-B is a fourth reading.
  5. **Option D (calibrated thresholds) is infeasible**, not merely unattractive: with the absolute clause false and the CR branch almost sure, the decision rate is 0.9789 and 0.9414 of it asserts the false clause; reaching 0.05 needs `α_c` two orders of magnitude below 1e-6, where the true claim's power is 0.004.
  6. **Reproducibility is no longer a declared limitation.** The engine lives in `tools/statistical-audit/` with pinned free dependencies, master seed, per-cell PCG64 stream, a document checker (9 rows, 22 values, 0 discrepancies) and 19 tests. It is a **reimplementation** of the declared model, not the lost original.
  7. **`n = 41` stays as the campaign size** until the owner decides, because F-B keeps 0.887 there; F-A/F-C would require ≈126.
- **Alternatives considered:** A (independent pilot), B (independent baseline), C (data splitting), D (calibrated selector), E (fixed claim). A, B and C make the branch independent of the confirmatory data but do **not** cover the two-condition claim; A is additionally broken for a min-over-n rule (branch mismatch 0.706 with 5 pilot seeds). Only E reaches the objective.
- **Evidence:** `docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §1–§6; `HYPOTHESIS_MATRIX` §2.4.2, §2.4.3, §5.11, §5.12; `tools/statistical-audit/` (`results/omega2_results.json`); `FINAL_COHERENCE_REVIEW` §12.
- **Consequences:** the phase remains **open**; the 22 owner decisions are untouched; D-22 now carries four readings instead of three. Any document that still presents the CR/CR′ branch as a procedure with a guarantee is inconsistent with this entry.
- **Owner approval:** Pending (D-22, D-21, D-18, D-17 untouched).

### DEC-019 — Second OMEGA-2 pass: declared estimand, like-for-like D comparison, measurement error and sensitivity

- **Status:** Accepted (correction of the audit's own work); the estimand itself is owner decision D-23
- **Date:** 2026-11-28
- **Context:** The owner's second review found four defects in the OMEGA-2 delivery: the report recommended a ratio-of-means estimand that contradicted H1's normative definition and that the engine never implemented; the presentation of the selector's removal read as an adopted decision; the D comparison used two different decision rules; the measurement error of `S(0)` and the sensitivity of F-B were absent; and one test and the document checker overstated their coverage.
- **Decision:**
  1. **The normative estimand is the mean of ratios** (`μ_CR = E[CR_i]`), as `HYPOTHESIS_MATRIX` §2.3 stated. The recommendation of ratio of means is **withdrawn**, not because it is wrong but because choosing it changes what H1 says. Ratio of means is documented as an alternative with its own test (a linear contrast), its interval methods and its unbounded case; the choice is **D-23**.
  2. **The engine's declared path implements estimand 1** and now also implements estimand 2, on the same simulated sample, so the two are compared paired: 0.8844 vs 0.8688 under the declared model at n = 41.
  3. **D is compared with one rule, not two.** Both columns now come from `calibrated_selector`. Measured to `α_c = 10⁻⁸`: the false-clause rate reaches 0.0257 and the legitimate power of the same rule falls to 0.0001. The conclusion is scoped to the studied configurations.
  4. **Measurement error and sensitivity are measured, not assumed away.** Five measurements with SD 3 add 1.3 % to `Var(S(0))` and move F-A's power by less than 0.002; F-B's band is 0.38–0.93 across reasonable values of `SD_VD`, `SD_CR`, `μ_CR` and `μ_VD`, so 0.887 is the best plausible case, not the expected one.
  5. **The test suite and the checker state what they cover.** The prefix test now checks the generator stream, not an aggregate; the checker matches each published value to a distinct number and its 9 rows / 22 values are listed, with everything else declared outside.
  6. **The scope expansion is recorded, not justified.** Seven files were added under `tools/` in the first pass without express authorisation; that is registered as pending ratification. No new file is added in this pass.
- **Alternatives considered:** deleting the tooling (would restore the irreproducibility defect and destroy the evidence for §2.4.3); keeping ratio of means as normative (would silently change H1); keeping the D table with its two rules (would keep an invalid comparison).
- **Evidence:** `docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §3.4, §4.4, §4.5, §4.7, §7.1–§7.2, §8; `tools/statistical-audit/` (`results/omega2_results.json`, 27 tests, 9 rows / 22 values); `HYPOTHESIS_MATRIX` §2.3, §2.4.3, §5.12; `EXPERIMENT_PLAN` §1, §6, §10.
- **Consequences:** the phase remains **open**; the normative procedure is unchanged; D-22 keeps its four readings and D-23 is added. Every number that depends on the estimand is now labelled with the estimand it uses.
- **Owner approval:** Pending (D-22, D-23, D-21, D-18, D-17 untouched).

### DEC-021 — Ronda correctiva OMEGA-3: decisiones D-17 a D-25 **adoptadas por el propietario** y reparación de la instrumentación estadística

- **Status:** **Aceptada — decisión del propietario** (2026-11-29). No es una propuesta del auditor: las siete decisiones siguientes son instrucciones del propietario y este registro las transcribe con su justificación, alcance, limitaciones y documentos afectados.
- **Effect:** cambia el estatus de D-17, D-18, D-21, D-22, D-23 y D-25 de «abiertas» a **adoptadas**, y ratifica D-24. **No** elige cuál de F-A, F-B o F-C es la reclamación primaria, no retira el selector del procedimiento vigente y no declara validado NÉMESIS.
- **Date:** 2026-11-29
- **Context:** La tercera auditoría (OMEGA-3) encontró once defectos en la instrumentación estadística y en las cifras publicadas: la búsqueda del tamaño mínimo no propagaba la correlación y sólo recorría números pares; el modelo de razones generaba dependencia perfecta entre `ΔS` y `VD`; se publicaban estadísticos muestrales de una razón cuyo denominador tiene densidad positiva en cero como si fueran momentos poblacionales; el error de medición no estaba pareado; los tests de IUT se conformaban con una cota unilateral; la convención de varianza cero era implícita; y el verificador documental no cubría ninguna cifra de F-B. El propietario aceptó los hallazgos OMEGA3-001 a OMEGA3-010, exigió resolver o reclasificar OMEGA3-011 y autorizó una ronda correctiva limitada a `tools/statistical-audit/` y a los documentos afectados.
- **Decisiones adoptadas.**

| ID | Decisión | Justificación | Alcance | Limitaciones | Documentos y componentes afectados |
|---|---|---|---|---|---|
| **D-17** | **41 observaciones** como tamaño de campaña de referencia | 41 supera los mínimos reproducidos de F-B en las dos correlaciones examinadas (35/36 con ρ = 0; 33/34 con ρ = 0,5); no hay justificación para bajar la campaña a 34, 35 o 36, que son mínimos de una formulación y no una garantía global; se conserva margen operativo sobre la formulación más exigente | Tamaño del diseño estadístico | **No** es una afirmación de validez experimental de NÉMESIS; **no** aprueba coste económico (no hay datos de coste verificables) | `HYPOTHESIS_MATRIX` §2.4.3, §5.9, §5.12; `OMEGA2` §8, §11.3; `EXPERIMENT_PLAN` F5; `CLOSURE_REPORT` §11 |
| **D-18** | Suelo de **20** y reserva de **15** conservados **exclusivamente** como reglas operativas de selección y seguridad | El suelo determina la condición operativa; la reserva es margen adicional; ninguna de las dos trunca la distribución | Reglas operativas del procedimiento | Prohibido leer el suelo aplicado como rama de decisión equivalente a una truncación; prohibido usarlo para justificar momentos poblacionales no demostrados. El modelo truncado `S(0) ≥ 20` queda como **escenario alternativo de investigación** | `HYPOTHESIS_MATRIX` §2.4, §5.13; `OMEGA2` §3.1, §11.7; `EXPERIMENT_PLAN` |
| **D-21** | **IUT unilateral** sobre las cláusulas fijadas de antemano, cada una con su dirección y margen | Es la regla ya implementada y válida; la reclamación global sólo se sostiene si se satisfacen todas las cláusulas | Procedimiento de H1 | No se sustituye una cláusula fallida por otra más favorable después de ver los datos; los intervalos bilaterales son descriptivos y no reemplazan la regla de decisión; el IUT no valida el diseño experimentalmente | `HYPOTHESIS_MATRIX` §2.3, §5.9; `OMEGA2` §4.5, §6; `omega_sim.py` (`t_one_sided`, `t_cols`) |
| **D-22** | Lectura **conjunta y conservadora**: la reclamación principal no se sostiene por el cumplimiento aislado de una condición | Es la única lectura compatible con la frase que H1 enuncia | Informe y reclamación | El informe debe distinguir reclamación global respaldada / cláusulas respaldadas / no respaldadas / inconclusas, y no usar una lectura parcial como demostración. **No elige** entre F-A, F-B y F-C | `HYPOTHESIS_MATRIX` §2.3, §2.4.3, §5.12; `OMEGA2` §8; `EXPERIMENT_PLAN` §1 |
| **D-23** | **`E[CR]` (media poblacional de razones)** como estimando normativo principal; `E[ΔS]/E[S(0)]` como secundario de comparación | Es la definición de H1 y la que el modelo normativo permite definir de forma coherente | Significado de `μ_CR` | El modelo debe garantizar que el estimando existe y que el procedimiento es válido; no se comparan estimandos de distribuciones distintas como si la diferencia fuera atribuible al estimando; se documentan por separado | `OMEGA2` §3.4; `HYPOTHESIS_MATRIX` §2.3, §5.11; `omega_sim.py` (`estimand=`) |
| **D-24** | **Ratificación** de `tools/statistical-audit/` como herramienta de investigación y verificación independiente | La instrumentación es reproducible, aislada y verificable, y su retirada destruiría la evidencia | Motor, pruebas, verificadores, resultados y manifiestos | **No** es un componente de NÉMESIS MCA: no entra en el runtime, la arquitectura cognitiva ni el aprendizaje; mantiene dependencias, pruebas y documentación propias | `tools/statistical-audit/`; `OMEGA2` §7.2; `HYPOTHESIS_MATRIX` §5.11; `README` del motor |
| **D-25** | **`normal_ratio`** como modelo estadístico normativo; `ratio_of_normals` diagnóstico; truncado `S(0) ≥ 20` alternativo; procedimiento adaptativo escenario operativo independiente | Es el único modelo declarado con distribución explícita de `CR` y momentos finitos bajo los parámetros declarados; permite comprobar el control del nivel y evita basar la evidencia principal en una razón con denominador arbitrariamente próximo a cero | Cálculos principales de potencia, nivel, estimandos y dimensionamiento | El modelo de razones no puede publicar momentos poblacionales ni tasas de rechazo como potencia; el truncado no sustituye al normativo; el suelo operativo no es truncación. No se cambia el modelo normativo sin nueva decisión expresa | `OMEGA2` §3.4, §6, §11.6–§11.7; `HYPOTHESIS_MATRIX` §5.11, §5.13; `omega_sim.py` (`model=`); `check_documents.py` |

- **Correcciones que acompañan a las decisiones** (no son decisiones de alcance, son reparaciones): `min_n_formulation` propaga correlación, modelo, estimando y error de medición, recorre todos los enteros (`step = 1`) y registra los parámetros de la búsqueda; `ratio_of_normals` declara `rho_ds_vd` y genera la correlación declarada; la inexistencia de `E[CR]` bajo ese modelo se justifica analíticamente (`φ_{S(0)}(0) = 1,2852·10⁻⁴`) y sus estadísticos se etiquetan `sample_*`; el error de medición usa una corriente propia y las dos ramas comparten la muestra base bit a bit; `t_one_sided`, `t_cols` y `t_two_sided_cols` documentan y aplican una convención explícita de varianza cero; los tests de IUT usan un criterio bilateral de Monte Carlo; `infer_sd0` usa números aleatorios comunes fijos; el verificador documental cubría 16 filas y 40 valores al adoptarse esta decisión y cubre hoy 31 filas y 68 valores. Registro completo en `OMEGA2` §11.
- **Alternatives considered:** dejar las decisiones como propuestas (rechazado: el propietario las ha adoptado); mantener 34 como tamaño de campaña (rechazado en D-17); presentar el suelo como truncación para «salvar» los momentos (rechazado en D-18 y D-25: la selección no es truncación); seguir publicando medias muestrales del modelo de razones (rechazado en D-25).
- **Contradicciones nuevas declaradas:** ninguna decisión se ha cambiado en silencio. La única cifra que contradice el registro anterior es el mínimo de F-B con ρ = 0, que pasa de 34/34 a **35/36**: no contradice D-17 (41 sigue siendo mayor) y sí a `FINAL_COHERENCE_REVIEW` §13, corregido en su §14 y en `OMEGA2` §11.3.
- **Evidence:** `docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §11; `docs/review/FINAL_COHERENCE_REVIEW.md` §14; `tools/statistical-audit/results/omega2_results.json` y `results/omega2_manifest.json`; `check_documents.py` (hoy **31 filas / 68 valores**, 0 discrepancias). En el momento de adoptar la decisión el laboratorio tenía 41 pruebas; tras la ronda de cierre OMEGA-3 posterior tiene **151 pruebas internas** (`tests/`: 54 estadísticas, 59 del comparador y 38 del manifiesto) y **21 más** en `reference_checks/`. Cifras de estado actual en `docs/review/OMEGA3_REPRODUCIBILITY.md` §C y §D.
- **Consequences:** la fase sigue **abierta**; NÉMESIS **no** se declara validado; el tamaño de campaña es 41 y el modelo normativo es `normal_ratio`; los cuatro escenarios dejan de mezclarse; sigue pendiente elegir la reclamación primaria entre F-A, F-B y F-C.
- **Owner approval:** **Adoptada por el propietario (2026-11-29)** para D-17, D-18, D-21, D-22, D-23, D-24 y D-25.

### DEC-022 — Excepción limitada a la regla de workflows: GitHub Actions sólo para la evidencia de `tools/statistical-audit/`

- **Status:** **Accepted — autorización del propietario** (2026-11-29). Es una excepción explícita y acotada a la regla de `AGENTS.md` que prohíbe crear o modificar workflows de GitHub Actions.
- **Date:** 2026-11-29
- **Context:** La reproducibilidad de la ronda OMEGA-3 se había declarado en un README y se había comprobado sólo en la máquina del auditor. Una reproducción que no se ejecuta en infraestructura distinta de la que la produjo no es una reproducción independiente. El propietario autorizó una excepción limitada para ejecutar, comprobar y conservar la evidencia del laboratorio estadístico.
- **Decision:** se autoriza crear y modificar workflows en `.github/workflows/` **exclusivamente** para `tools/statistical-audit/`: tests, comprobación documental, smoke test de secciones, reproducción completa desde cero, manifiesto y comparación estructural entre dos jobs (cada recuento exacto, cada flotante dentro de una tolerancia declarada; no se comparan hashes de cuerpo como si un último bit de redondeo fuese una diferencia matemática). Los workflows usan permisos mínimos, no requieren secretos, no consumen servicios de pago y no publican artefactos que no sean JSON, manifiestos y logs del propio laboratorio.
- **Scope:** ejecución y conservación de evidencia del laboratorio. **No** autoriza workflows del producto, ni simuladores de NÉMESIS, ni entrenamiento, ni despliegues, ni infraestructura de pago.
- **Limitations:** un runner de GitHub no mide batería, temperatura ni rendimiento en un teléfono real; sus mediciones de CPU y memoria son del runner, no del dispositivo objetivo. La reproducibilidad entre jobs se declara para los recuentos (exactos) y para los estadísticos (dentro de una tolerancia escalada declarada); las diferencias de plataforma o de versión se registran y no se interpretan como diferencias matemáticas. La infraestructura principal sigue siendo GitHub Actions; Hugging Face Jobs queda como especificación opcional y no se activa.
- **Evidence:** `.github/workflows/statistical-audit-fast.yml`, `.github/workflows/statistical-audit-full.yml`; `docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §12; las ejecuciones reales, con su SHA, su identificador y su URL, están en `docs/review/OMEGA3_REPRODUCIBILITY.md` §C (tabla «Primera ejecución real») y los artefactos que producen se listan en el mismo apartado.
- **Consequences:** el laboratorio deja de depender de una ejecución local no verificable. Cualquier workflow fuera de `tools/statistical-audit/` seguiría violando `AGENTS.md`.
- **Owner approval:** **Aprobada por el propietario (2026-11-29)**, con el alcance limitado descrito.


### DEC-023 — OMEGA-3 closing round: explicit no-observation cells, provenance-aware comparison and an independent reference for the published minima

- **Status:** Accepted — repair of the audit's own instrumentation (2026-11-30). It changes **no** owner decision: D-17, D-18, D-21, D-22, D-23, D-24 and D-25 are untouched, and the choice between F-A, F-B and F-C remains the owner's.
- **Date:** 2026-11-30
- **Context:** Two concrete defects survived the previous round. (1) Two cells published `p = 0` with interval `[0, 1]` while their denominator was zero — `robustness_sd0/1.0/e_comp_in_crp` and `robustness_sd0/2.0/e_comp_in_crp`. The interval was honest, the point estimate was not: no observation supported a rate of zero. (2) `compare_runs.py` excluded `_meta` entirely, so two runs with a different master seed, replicate count or engine hash would have been reported `EQUIVALENT`. The independent suite also had no reference for the minima the documents publish.
- **Decision:**
  1. **One representation for a cell without observations (OMEGA3-013).** `wilson(0, 0)` raises `ValueError` instead of returning `0.0`; `cell()` is the only constructor of the no-observation state, which keeps `k = 0`, `n = 0`, publishes `p = null`, `status = "undefined_no_observations"`, `wilson = [0, 1]` and `wilson_informative = false`, and refuses `k > 0` with `n = 0` or a negative denominator. The rule is declared inside the JSON (`_meta.zero_denominator_convention`, `cell_schema_version = 2`), and the two cells are kept and explained rather than deleted or re-based. `branch_crp` at the same sizes stays an estimated zero (`k = 0`, `n = 20 000`): an observed zero and an unobserved branch are different objects.
  2. **Provenance is compared (OMEGA3-014).** Every `_meta` key is classified: the experiment fields exactly, the numerical stack (`python`, `numpy`, `scipy`) against the pinned release lines with an explicit `ENVIRONMENT CHANGED` failure, a documented whitelist (`platform`, `results_body_sha256`) recorded and printed as allowed to differ, and anything else refused as unclassified. `EQUIVALENT` now means the same experiment, not merely the same shape of numbers.
  3. **The verifier enforces the contract in both directions.** `verify_manifest.py` requires the estimated state for `n > 0` (with `p = k/n`) and the declared state for `n = 0`, rejects any mixing, and now covers a block it did not hash before (`robustness_sd0`, which contained the two defective cells).
  4. **An independent reference for the published minima (`REF-ENGINE-MIN-1`).** `reference_checks/engine_min.py` re-derives the planning model from the documents, generates the correlated pair by a Cholesky factor, computes the t tail through the incomplete beta function and uses its own seeds with 40 000 replicates. It reproduces 125, 33, 35 and 125 within one size (independent crossings 125, 33, 36, 126; worst disagreement 2.69 combined standard errors). Because the power step between adjacent sizes is smaller than three standard errors at 20 000 replicates, the claim is stated as "the published point minimum is the crossing, to within one size", never as a resolved integer.
  5. **The full trace stays pending.** `REF-ENGINE-MIN` remains `PENDIENTE`: only the neighbourhood of each minimum is re-simulated, and the trace's own counts are the engine's.
     **Update (2026-11-30, work item 3):** the second implementation now re-simulates every integer size of every declared search — 1 105 sizes, `n_lo .. n_hi` with no gap — with its own seeds, adaptive replicates and a rule declared before the results were seen, and the full trace is committed as `reference_checks/engine_min_trace.json` and regenerated by `.github/workflows/statistical-audit-trace.yml`. `REF-ENGINE-MIN` is therefore **no longer pending**, and what remains pending is `REF-DIST-CR` alone. The trace also settled a point this item had left implicit: the *Wilson* minimum depends on the replicate count, so it is compared at the same count and the resolved value is reported separately. What the trace does **not** do is resolve the crossing to one integer: four sizes remain unresolved after doubling to 160 000 replicates, and that is stated in the report.
  6. **The record is regenerated from scratch**, not patched: new `script_sha256 = 949592f665e676455212dc5617134bd6c5999549670c3bef54a1e54ff0bed022` and `results_body_sha256 = 0e559279fc6551292ce364655e174d6ecfb95483ada02838875ce64f7bc45413`, new manifest with 878 cells over 16 hashed blocks.
- **Alternatives considered:** publishing `p = null` while leaving `wilson` unset (rejected: a missing field is indistinguishable from a truncated file, and `null` versus `0.0` must be a type change in the comparator); clamping or dropping the two cells (rejected: it would hide the branch behaviour that produced them and change no denominator honestly); keeping `_meta` out of the comparison and documenting it (rejected: silence is exactly the defect); accepting a second full engine as the only valid reference (rejected for this round: its cost is not justified while a window check with declared Monte Carlo tolerance settles the published numbers, and the pending item is stated).
- **Evidence:** `tools/statistical-audit/` — `omega_sim.py`, `compare_runs.py`, `verify_manifest.py`, `make_manifest.py`, `reference_checks/engine_min.py`, `reference_checks/conformance.py`, `tests/` (151 internal tests), `reference_checks/` (21 tests, 20 checks: 18 passed, 2 pending), `results/omega2_results.json`, `results/omega2_manifest.json`; `docs/review/OMEGA3_REPRODUCIBILITY.md` §A.2, §D.4, §E, §F, §J, §K.
- **Consequences:** the phase remains **open**; NÉMESIS is **not** validated; the second complete implementation of the engine (H2 and the alternative B) and the owner's scientific decisions were still outstanding at the end of this round. The full minimum trace listed here as outstanding was completed later the same day (see the update under item 5). No workflow, permission, secret or branch protection was changed.
- **Owner approval:** not required for the repairs; no owner decision was altered. Integration order (#8 → #2 → #6 → #3 → #4 → #5) unchanged and still the owner's call.

### DEC-024 — **D-26**: la H1 primaria es F-B, el selector es elegibilidad basal y no decide, y n = 41 es referencia de diseño

- **Status:** **Aceptada — decisión del propietario** (2026-11-30). Es una instrucción de dirección, no una propuesta del auditor: fija cuál de las tres reclamaciones de `OMEGA2_STATISTICAL_VALIDITY` §8 es la primaria, y con ello cierra el último elemento abierto de D-22 (qué lectura de H1 se adopta). **No** cambia D-17, D-18, D-21, D-23, D-24 ni D-25; **no** declara validado NÉMESIS; **no** cierra `REF-DIST-CR` ni `REF-ENGINE-MIN`.
- **Date:** 2026-11-30
- **Context:** `OMEGA2_STATISTICAL_VALIDITY` §8 dejó tres reclamaciones fijas documentadas y ninguna adoptada (F-A `μ_ΔS > 15 ∧ μ_VD > 10`, F-B `μ_CR > 0.30 ∧ μ_VD > 10`, F-C las tres), mientras D-22 sólo fijaba que la reclamación no se sostiene por el cumplimiento aislado de una condición. Sin una reclamación primaria nombrada, el procedimiento de H1 no tenía objeto único: el selector `S(0) ≥ 20` podía leerse como una rama que cambia la hipótesis, F-A y F-C podían presentarse como alternativas de rescate, y las cifras de potencia de las tres formulaciones convivían como si fueran intercambiables. `DEC-018` (propuesta, pendiente de D-22) y `DEC-021` (D-22) dejan el hueco explícito: «sigue pendiente elegir la reclamación primaria entre F-A, F-B y F-C».
- **Decision:** se adoptan los seis puntos siguientes como procedimiento vigente.
  1. **Reclamación primaria fija, F-B.** `H1: E[CR] > 0.30 AND E[VD] > 10`. La nula es la **unión** de los casos en que falla al menos una condición. Se conserva el procedimiento de intersección-unión **unilateral**: α = 0,05 **por componente**, sin dividir α entre las dos; ambas condiciones deben superar sus umbrales con cotas inferiores unilaterales del 95 %; se publican estimandos, valores p y cotas. F-B coincide con el estimando normativo aprobado en D-23 (`E[CR]`, media de razones individuales) y con la estructura de H1 en `HYPOTHESIS_MATRIX` §2.3.
  2. **El selector no decide la hipótesis primaria.** No se cambia de CR a CR′ para salvar una campaña. `S(0) ≥ 20` se conserva como **condición de elegibilidad basal**, definida antes de la experiencia: los casos que no la cumplen se registran, se identifican **antes** del análisis confirmatorio, quedan **fuera** de la población confirmatoria elegible y se contabilizan en el informe de selección. Está prohibido reemplazarlos en silencio o escoger casos según resultados posteriores. La conclusión estadística primaria se limita expresamente a la población que cumple la condición y **la tasa de casos excluidos se publica** con la conclusión.
  3. **F-A y F-C son análisis secundarios de sensibilidad.** Nunca sustituyen a F-B ni rescatan una H1 primaria que no haya satisfecho sus criterios; se reportan con su propio nivel IUT y se etiquetan como secundarios.
  4. **n = 41 sigue siendo referencia de diseño.** No se reduce a 33 o 34 a partir de las simulaciones ideales actuales, porque los parámetros reales (`SD_CR`, `SD_VD`, `ρ_c`, `δ_VD`) no se han medido. n = 41 **no** se presenta como garantía de potencia real: las potencias publicadas son del modelo normativo, no del sistema.
  5. **Estimando.** `E[CR]` (media de razones individuales) es el estimando primario (D-23). Fieller **no** es necesario para la hipótesis primaria; si se implementa para la razón de medias, es un estimando **secundario**, con interpretación separada y tratamiento explícito de los intervalos no acotados.
  6. **Modelo de planificación.** `normal_ratio` sigue siendo el modelo normativo de planificación (D-25), lo que **no** demuestra que la distribución de `CR` del sistema real sea normal. `REF-DIST-CR` permanece **PENDIENTE** hasta obtener datos reales; no se inventan `SD_CR`, `SD_VD`, `ΔS`, `S(0)` ni correlaciones.
- **Alternatives considered:** F-C como primaria (rechazado: exige también `μ_ΔS > 15`, con potencia 0,383 a n = 41 y ≈126 semillas para 0,80, y con `ΔS = CR · S(0)` no es independiente de la condición ya incluida); F-A como primaria (rechazado: misma potencia baja y dependencia de `S(0)`, cuyo error de medición no está caracterizado en el sistema real); mantener las tres como co-primarias (rechazado: ninguna familia de hipótesis queda definida y el IUT no tendría objeto único); conservar el selector como rama de decisión (rechazado por D-22 y por DEC-018 §2: la tasa condicional no es una probabilidad de tipo I y el selector redefinía la hipótesis después de observar `S(0)`); bajar la campaña a 33–34 (rechazado: son mínimos del modelo ideal, no del sistema, y D-17 conserva 41 como referencia).
- **Consequences:**
  - La frase «sigue pendiente elegir la reclamación primaria» deja de ser cierta: `HYPOTHESIS_MATRIX` §2.3, §2.4 y §5.12, `EXPERIMENT_PLAN` §1 y F5, `OMEGA2_STATISTICAL_VALIDITY` §8 y §12, `OMEGA3_REPRODUCIBILITY` y los dos `README` del motor se reconcilian con este texto; el procedimiento CR/CR′ de D-18 queda **fuera del procedimiento inferencial** y `branch_decision.json` pasa a ser un registro descriptivo de elegibilidad, no una rama de hipótesis.
  - La conclusión primaria se publica **condicionada a la población elegible** y acompañada de la tasa de exclusión; un informe sin esa tasa es incompleto aunque el IUT sea válido.
  - `REF-DIST-CR` y toda potencia real siguen pendientes: la decisión fija **qué** se afirmará cuando existan datos, no que existan. (`REF-ENGINE-MIN` no estaba cerrado cuando se adoptó esta decisión y quedó cerrado ese mismo día por la traza completa, cf. la actualización de DEC-023 §5; nada de esta decisión depende de ello.)
  - La fase sigue **abierta**; NÉMESIS **no** se declara validado, inteligente, consciente ni eficiente en móvil.
- **Evidence:** `docs/experiments/HYPOTHESIS_MATRIX.md` §2.3, §2.4, §5.9, §5.12, §5.13; `docs/experiments/EXPERIMENT_PLAN.md` §1, §3.3, §6, F5; `docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §3.4, §4.5, §6, §8, §11.3, §12; `docs/review/OMEGA3_REPRODUCIBILITY.md` §C, §D, §J; `tools/statistical-audit/` (`omega_sim.py`, `results/omega2_results.json`, `README.md`); potencias de las tres formulaciones en `results/omega2_results.json` (`formulations_plan`, `holm_main_n34`, `fb_sensitivity`) y su lectura en `OMEGA2_STATISTICAL_VALIDITY` §8.
- **Owner approval:** **Adoptada por el propietario (2026-11-30)**, con el alcance descrito y sin cambios en las demás decisiones.
