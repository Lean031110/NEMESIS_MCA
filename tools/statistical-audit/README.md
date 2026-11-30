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

# automated checks of the statistical claims (41 tests, ~4 s)
python -m unittest discover -s tests -v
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
| `tests/test_statistics.py` | 47 unit tests: Wilson, Holm, t distribution, IUT level with a two-sided Monte Carlo criterion, the zero-variance convention in all three t routines, correlation propagation in both models, minimum-size search, selector mechanism, thresholds, generator prefix, the two estimands, the ratio model's moments, the paired measurement-error identity, the single decision rule of option D, and the adaptive correlation inversion with its infeasible-case rejection |
| `make_manifest.py` | writes `results/omega2_manifest.json`: hashes, versions, seeds, streams, replicate counts and per-cell denominators |
| `compare_runs.py` | compares two runs: every count exactly, every float within a declared relative tolerance, with the worst difference and its path |
| `verify_manifest.py` | checks the manifest against the engine and the results file: engine, results and body hashes, block hashes, minimum-search parameters and traces, cell denominators and Wilson intervals |
| `results/omega2_results.json` | the record of the run quoted by the documents (carries `script_sha256` and `results_body_sha256`) |
| `results/omega2_manifest.json` | the manifest of that run: what was executed, with which versions and seeds, and the hash of every published block |
| `requirements.txt` | pinned, free dependencies |
