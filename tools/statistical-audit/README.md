# Statistical-audit engine — NÉMESIS MCA

Planning calculations for the hypothesis matrix: **no agent, no world, no product code**.
This directory exists so that every probability, sample size and Monte Carlo interval
quoted in `docs/experiments/HYPOTHESIS_MATRIX.md` and `docs/review/OMEGA2_STATISTICAL_VALIDITY.md`
can be recomputed by someone who is not the author.

## Scope and phase gate

`AGENTS.md` restricts the research phase to documentation and forbids "simulation code".
This directory was added **without express authorisation** in the OMEGA-2 round and registered
as a scope expansion pending ratification. **The owner ratified it on 2026-11-29 (D-24)**, as a
research and verification tool that stays outside the product. See
`docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §7.2 and `DECISION_LOG` DEC-021. Limits that D-24
does not lift:

- **isolated**: nothing under `src/`, no import from the future application, no build step;
- **audit tooling only**: it computes sampling distributions of the *design*, not of NÉMESIS;
- **not a runtime component**: no place in the cognitive architecture or the learning
  mechanisms of the product;
- **free of paid services**: NumPy and SciPy, installed from the lockfile below.

It is not an implementation of NÉMESIS and it produces no evidence about the system.

## Install

Requirements: CPython ≥ 3.10. No paid dependency, no network service.

```bash
cd tools/statistical-audit
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt          # numpy==2.5.5, scipy==1.18.1
```

## Run

```bash
# full reproduction, ~4 min 30 s on one core, writes results/omega2_results.json
python omega_sim.py --sections all

# record hashes, versions, seeds and per-cell counts next to the JSON
python make_manifest.py

# fast smoke run (2 000 replicates per cell) to check that the code executes
python omega_sim.py --quick --sections all

# compare the published numbers with a fresh run (exit status 1 on discrepancy)
python check_documents.py

# automated checks of the statistical claims and of the tools (151 tests, ~25 s)
python -m unittest discover -s tests -v

# independent reference checks: a different route for each selected claim
python -m unittest discover -s reference_checks -t . -p "test_*.py" -v   # 21 tests
python reference_checks/checks.py        # 20 checks: 18 passed, 2 pending
python reference_checks/conformance.py   # the recorded JSON against independent recomputation

# structural comparison of two runs (counts exact, floats within a scaled tolerance)
python compare_runs.py --reference results/omega2_results.json \
                       --candidate /tmp/out/omega2_results.json --tol 1e-9

# manifest integrity: hashes, exact block set, cell inventory, search parameters
python verify_manifest.py --json results/omega2_results.json \
                          --manifest results/omega2_manifest.json
```

Sections: `holm` (H3–H6 family), `conj` (H1 conjunction power and minimum n),
`adaptive` (branch selector and its error rates), `omega2` (the OMEGA-2 diagnostics:
fixed-claim formulations, alternatives A–E, threshold map, selection bias, the two estimands
of `CR`, the measurement-error scenarios, the F-B sensitivity bands and the corrected
comparison of option D).

### Two modelling choices, two arguments

`formulation_cell` takes `model` and `estimand` explicitly, because they answer different
questions and must not be mixed:

| Argument | Value | What it means |
|---|---|---|
| `estimand` | `mean_ratios` (default) | tests `E[CR_i] > 0.30`: a one-sided t on the individual ratios. **Normative estimand (D-23)** and the definition in `HYPOTHESIS_MATRIX` §2.3 |
| | `ratio_of_means` | tests `E[dS]/E[S0] > 0.30`, i.e. the linear contrast `E[dS − 0.30·S0] > 0`. **Secondary** estimand for comparison only (D-23) |
| `model` | `normal_ratio` (default) | `CR ~ N(mu_cr, sd_cr²)`, `dS = CR·S0`. **Normative model (D-25)**; `E[CR]` and `Var[CR]` exist |
| | `ratio_of_normals` | `dS ~ N(mu_ds, sd_ds²)` and `CR = dS/S0`. **Diagnostic only**: `S0` has positive density at 0 (1.2852e-4 at the planning point), so `E[CR]` does not exist. Its `sample_*` outputs are sample statistics, never population moments |

Passing the same `tag` runs both estimands on the **same** simulated sample, so the comparison
between them is paired. The two models are *not* the same generator and their results are never
tabulated together.

### Correlation parameters: two names, two magnitudes

| Model | Parameter | Meaning | Generated (n = 41, 8 000 reps) |
|---|---|---|---:|
| `normal_ratio` | `rho_cr_vd` | `corr(CR, VD)` exactly | 0.5001 for 0.5 |
| `ratio_of_normals` | `rho_ds_vd` | `corr(dS, VD)` exactly | 0.4993 for 0.5 |

`ratio_of_normals` **requires** `rho_ds_vd` and **rejects** `rho_cr_vd` with a `ValueError`:
the model does not set the correlation of `CR` with `VD`, and calling that parameter
`rho_cr_vd` would name a magnitude the model never controlled (OMEGA3-002/003). `corr(CR, VD)`
is a *derived* quantity there: it is 0.0294 when `corr(dS, VD) = 0.5`, not 0.5 and certainly not
the 1.0000 the old generator produced by reusing one draw for both variables.

## Determinism

| Element | Value |
|---|---|
| Master seed | `20261128` |
| Generator | `numpy.random.PCG64(numpy.random.SeedSequence([20261128, *cell]))` |
| Cell identifier | strings and integers derived from the cell's parameters; a longer run keeps the first replicates of a shorter one |
| Replicates | 20 000 per cell by default; 8 000 in the n-sweeps; 2 000 with `--quick` |
| Wilson | `p_w = (p + z²/2n)/(1 + z²/n)`, `h = z·sqrt(p(1−p)/n + z²/4n²)/(1 + z²/n)`, `z = 1.959964`, no continuity correction |

Every cell is stored with its count `k`, its denominator `n`, its estimate and its Wilson
interval, so no probability is published without its uncertainty.

### A cell with no observations is not a rate of zero

`wilson(0, 0)` raises `ValueError`: with no trials there is no proportion, no standard error and no
interval, so the function refuses instead of returning a fabricated `0.0`. The explicit representation
is built by `cell()`, and there are exactly two states:

| Field | `n > 0` | `n = 0` |
|---|---|---|
| `k`, `n` | count and denominator | kept unchanged (`0`, `0`) |
| `p` | `k/n` | **`null`** |
| `status` | `"estimated"` | `"undefined_no_observations"` |
| `wilson` | the score interval | `[0, 1]`, the whole range |
| `wilson_informative` | `true` | **`false`** |

Two cells of the recorded run are in that state (`robustness_sd0/1.0/e_comp_in_crp` and
`robustness_sd0/2.0/e_comp_in_crp`: no campaign took the reserve branch, so its conditional cell has no
denominator). They are kept, not deleted, and `_meta.zero_denominator_convention` states the rule inside
the JSON. `branch_crp` at the same sizes is a *different* object: `k = 0` out of `n = 20 000`, a real
observed zero. `verify_manifest.py` enforces the contract in both directions and
`reference_checks/conformance.py` rejects a numeric `p` in a cell without observations.

## Comparing two runs: what the comparison does and does not prove

`compare_runs.py` walks both documents in parallel. At every path it compares the **type**
(int, float, bool, str, null, list, dict), the **exact set of keys**, the **length of every list**,
and the value. Integers, booleans, strings and null are compared exactly; floats with this rule,
stated precisely and not simply as "relative":

```
|reference - candidate| / max(1, |reference|, |candidate|) <= tolerance
```

The denominator is floored at 1, so values below 1 are compared with an **absolute** tolerance and
larger values with a **relative** one. The rule is symmetric. The default `tolerance = 1e-9` is not
a guess: the largest scaled difference measured between two independent GitHub Actions runners with
this engine is **4.0e-15** (`/formulations_plan/80/corr_cr_vd`, run 46326750734), so the default is
~250 000× the observed rounding and still far below half a unit in the fourth decimal, which is the
precision at which any published number is quoted. The worst difference and its path are printed on
every run.

Nothing discrete is ever compared with a tolerance: `k`, `n`, sample sizes, degrees of freedom,
`step`, replicate counts and decision counts are exact, and an integer never passes by being close.

`NaN`, `+Infinity` and `-Infinity` are refused in **both** documents: a comparison in which `NaN`
fails a tolerance test cannot be reported as agreement. Malformed JSON, a missing `_meta`, an empty
document, an empty block where the reference has content, a shorter list and any structural
difference all leave exit status non-zero.

### The experiment, not only the numbers

The body is not the whole run: the seed, the generator, the streams, the replicate counts, the level,
the conventions and the engine hash are part of the experiment. `_meta` is therefore classified key by
key and nothing is skipped:

- **experiment metadata** (`script_sha256`, `master_seed`, `generator`, `streams`, `reps`,
  `reps_sweep`, `reps_min`, `alpha`, `wilson_z`, `zero_variance_convention`, `moment_conventions`,
  `sections`, `cell_schema_version`, `cell_fields`, `zero_denominator_convention`) is compared
  **exactly**, with the same type and key-set rules as the body;
- **numerical stack** (`python`, `numpy`, `scipy`) must match the laboratory's pinned line (CPython 3.12,
  `numpy` 2.5, `scipy` 1.18 — the `requirements.txt` pins). Another minor version is reported as
  **`ENVIRONMENT CHANGED`** and the comparison fails; it can never pass silently;
- **environmental whitelist** (`platform`, `results_body_sha256`) may differ between runners: it is
  printed as "allowed to differ", never compared;
- **anything else** fails as an unclassified field, because a key that is not classified cannot be
  compared and must not be ignored.

A comparison that reports `EQUIVALENT` now means: same experiment, same numerical stack, same structure,
same counts, statistics within the declared scaled tolerance.

What this proves: **two runs evaluated the same design**. What it does not prove: that the design or
the implementation is correct. That is what `reference_checks/` is for, and it covers selected claims
only; a full second implementation of the engine does not exist.

## What reproduces what

| Output | Reproduces |
|---|---|
| `holm_main_n34`, `holm_sweep` | `HYPOTHESIS_MATRIX` §5.6 (paired t, m = 4) |
| `conj_A`, `conj_B`, `conj_vd035`, `minn_*` | §5.9 (H1 conjunction, both readings) |
| `branch_prob`, `typeI_grid`, `globalnull` | §2.4.2 (the adaptive branch) |
| `formulations_*`, `minn`, `pilot`, `split`, `calibrated`, `bias` | `OMEGA2_STATISTICAL_VALIDITY` §3–§5 |
| `estimand`, `measure_error`, `measure_error_boundary` | §3.4 and §4.5 (the two estimands, the SD-3 measurement error) |
| `fb_sensitivity`, `fb_minn` | §4.7 and §11.3 (one-factor-at-a-time bands, two pessimistic joints, F-B minimum size at ρ = 0 and ρ = 0.5) |
| `minn`, `fb_minn` | §11.3: minimum size searched over **every integer** (`step = 1`) with the correlation propagated; point estimate and Wilson bound reported separately |
| `ratio_model_diagnostics` | §11.5–§11.6: generated correlations of the ratio model and the analytic reason why `E[CR]` does not exist |
| `adaptive_correlation` | §11.10: declared versus generated `corr(CR, VD)`, residual used, theoretical matrix and its minimum eigenvalue, for null, positive and negative marginals |
| `calibrated`, `calibrated_legit` | §4.4: **one** decision rule at two levels, null and legitimate configuration |

`check_documents.py` verifies **31 published rows (68 individual values)** against a fresh run,
with tolerances of three Monte Carlo standard errors. Each published value is matched to a
**distinct** number in its line, so one number cannot satisfy two checks by accident. A missing
line, a missing value or a difference beyond the tolerance is a **DISCREPANCY** and the command
exits non-zero. The rows are: `HYPOTHESIS_MATRIX` 5.6 (3), 5.9 (3) and 2.4.2 (5, including the
conditional rates with non-zero baseline correlation); `OMEGA2` 3.4 (3, the two estimands and the
diagnostic model), 4.4 (3, option D with one rule in both columns), 4.5 (3, F-A/F-B/F-C at n = 41
and F-A/F-C at 80 and 120), 4.7 (3, sensitivity rows), 11.3 (4, minimum sizes per correlation),
11.4 (2, paired measurement error) and 11.5 (2, declared versus generated correlations).
Everything that is **outside** the check is listed in
`docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §7.1; the checker is not a validation of every
table in `docs/`.

The type-I grid of `HYPOTHESIS_MATRIX` §2.4.2 was not asserted in the previous round because the
recomputed values differed. The cause was OMEGA3-012: `adaptive_cell` used the declared total
correlation as a residual loading. With the residual inverted analytically the conditional rates
reproduce and two rows are now checked. The `SD entre semillas` column of Result 1 is still not
asserted: its values are not the seed-level SD.

## Files

| File | Role |
|---|---|
| `omega_sim.py` | engine: models, estimators, Wilson intervals, cell registry, CLI |
| `check_documents.py` | document-versus-recomputation checker |
| `tests/test_statistics.py` | 54 unit tests: Wilson, Holm, t distribution, IUT level with a two-sided Monte Carlo criterion, the zero-variance convention in all three t routines, correlation propagation in both models, minimum-size search, selector mechanism, thresholds, generator prefix, the two estimands, the ratio model's moments, the paired measurement-error identity, the single decision rule of option D, the adaptive correlation inversion with its infeasible-case rejection, and the explicit no-observation cell contract |
| `tests/test_compare_runs.py` | 59 tests of the comparator on small in-memory documents: identical, integer, float in and out of tolerance, extra and missing field, renamed path, string, null, type change, non-finite values, incomplete and malformed documents, nested structures, the CLI exit codes, and one case per provenance field (seed, replicates, generator, streams, engine hash, level, conventions, sections, stack version, whitelisted platform, body plus provenance together). No simulation is run |
| `tests/test_verify_manifest.py` | 38 tests on manipulated copies of the recorded run: missing and invented blocks, missing and invented cells, changed denominators, intervals that exclude the estimate, invented `p` in a cell without observations, missing or changed status, missing or inverted `wilson_informative`, gaps in a search trace, stale and incomplete manifests, non-finite values |
| `make_manifest.py` | writes `results/omega2_manifest.json`: hashes, versions, seeds, streams, replicate counts and per-cell denominators |
| `compare_runs.py` | structural comparison of two runs: type, key set, list length, every count exactly, every float within a declared scaled tolerance, non-finite values refused, the worst difference and its path |
| `verify_manifest.py` | 9 checks against the engine and the results file: engine, results and body hashes, exact block inventory, block hashes, exact cell inventory, cell validity under the two-state contract, minimum-search parameters and consequences, finiteness |
| `reference_checks/` | independent reference implementations and checks (Wilson, Holm, t, zero variance, IUT, adaptive correlation, positive semidefiniteness, integer minimum search, ratio moments, and `engine_min.py`, a second implementation of the published minimum sizes) that never import the engine; see its `README.md` |
| `results/omega2_results.json` | the record of the run quoted by the documents (carries `script_sha256` and `results_body_sha256`) |
| `results/omega2_manifest.json` | the manifest of that run: what was executed, with which versions and seeds, and the hash of every published block |
| `requirements.txt` | pinned, free dependencies |
