# Statistical-audit engine — NÉMESIS MCA

Planning calculations for the hypothesis matrix: **no agent, no world, no product code**.
This directory exists so that every probability, sample size and Monte Carlo interval
quoted in `docs/experiments/HYPOTHESIS_MATRIX.md` and `docs/review/OMEGA2_STATISTICAL_VALIDITY.md`
can be recomputed by someone who is not the author.

## Scope and phase gate

`AGENTS.md` restricts the research phase to documentation and forbids "simulation code".
This directory was added **without express authorisation**: the OMEGA-2 instruction asked for
the exact calculation code to be kept, with automated tests, and in the same document forbade
adding scripts. That contradiction was resolved in favour of reproducibility, and the result is
recorded as a **scope expansion pending ratification** in
`docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §7.2 and `docs/review/FINAL_COHERENCE_REVIEW.md`
§13.1 (OMEGA2-REV-009). It is:

- **isolated**: nothing under `src/`, no import from the future application, no build step;
- **audit tooling only**: it computes sampling distributions of the *design*, not of NÉMESIS;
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
# full reproduction, ~2 minutes on one core, writes results/omega2_results.json
python omega_sim.py --sections all

# fast smoke run (2 000 replicates per cell) to check that the code executes
python omega_sim.py --quick --sections all

# compare the published numbers with a fresh run (exit status 1 on discrepancy)
python check_documents.py

# automated checks of the statistical claims (27 tests, ~3 s)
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
| `estimand` | `mean_ratios` (default) | tests `E[CR_i] > 0.30`: a one-sided t on the individual ratios. **This is the definition in `HYPOTHESIS_MATRIX` §2.3** |
| | `ratio_of_means` | tests `E[dS]/E[S0] > 0.30`, i.e. the linear contrast `E[dS − 0.30·S0] > 0`. An **alternative**, not the normative one: choosing it is owner decision D-23 |
| `model` | `normal_ratio` (default) | `CR ~ N(mu_cr, sd_cr²)`, `dS = CR·S0`. The declared planning model |
| | `ratio_of_normals` | `dS` normal and independent of `S0`, so `CR = dS/S0` is skewed and heavy tailed (measured skewness −359 at the planning point) |

Passing the same `tag` runs both estimands on the **same** simulated sample, so the comparison
between them is paired.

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
| `fb_sensitivity`, `fb_minn` | §4.7 (one-factor-at-a-time bands and two pessimistic joint cases) |
| `calibrated`, `calibrated_legit` | §4.4: **one** decision rule at two levels, null and legitimate configuration |

`check_documents.py` verifies **9 published rows (22 individual values)** against a fresh run,
with tolerances of three Monte Carlo standard errors. Each published value is matched to a
**distinct** number in its line, so one number cannot satisfy two checks by accident. A missing
line, a missing value or a difference beyond the tolerance is a **DISCREPANCY** and the command
exits non-zero. The nine rows and everything that is **outside** the check are listed in
`docs/review/OMEGA2_STATISTICAL_VALIDITY.md` §7.1; the checker is not a validation of every
table in `docs/`.

Two published items are deliberately *not* asserted, because they were not reproducible:
the type-I grid of §2.4.2 Result 2 (recomputed values differ; see the OMEGA-2 report §2.4)
and the `SD entre semillas` column of Result 1 (its values are not the seed-level SD).

## Files

| File | Role |
|---|---|
| `omega_sim.py` | engine: models, estimators, Wilson intervals, cell registry, CLI |
| `check_documents.py` | document-versus-recomputation checker |
| `tests/test_statistics.py` | 27 unit tests: Wilson, Holm, t distribution, IUT level, selector mechanism, thresholds, generator prefix, the two estimands, the ratio model, measurement error, and the single decision rule of option D |
| `results/omega2_results.json` | the record of the run quoted by the documents |
| `requirements.txt` | pinned, free dependencies |
