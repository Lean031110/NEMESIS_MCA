# Statistical-audit engine — NÉMESIS MCA

Planning calculations for the hypothesis matrix: **no agent, no world, no product code**.
This directory exists so that every probability, sample size and Monte Carlo interval
quoted in `docs/experiments/HYPOTHESIS_MATRIX.md` and `docs/review/OMEGA2_STATISTICAL_VALIDITY.md`
can be recomputed by someone who is not the author.

## Scope and phase gate

`AGENTS.md` restricts the research phase to documentation and forbids "simulation code".
This directory is the exception the project owner requested explicitly in the OMEGA-2
instruction ("conserva el código exacto utilizado para los cálculos … si añades
herramientas, deben estar aisladas de la aplicación principal y no introducir
dependencias innecesarias en NÉMESIS"). It is:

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

# automated checks of the statistical claims (19 tests, ~3 s)
python -m unittest discover -s tests -v
```

Sections: `holm` (H3–H6 family), `conj` (H1 conjunction power and minimum n),
`adaptive` (branch selector and its error rates), `omega2` (the OMEGA-2 diagnostics:
fixed-claim formulations, alternatives A–E, threshold map, selection bias).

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

`check_documents.py` verifies 9 published rows (22 individual values) against a fresh run,
with tolerances of three Monte Carlo standard errors. A missing line, a missing value or a
difference beyond the tolerance is a **DISCREPANCY** and the command exits non-zero.

Two published items are deliberately *not* asserted, because they were not reproducible:
the type-I grid of §2.4.2 Result 2 (recomputed values differ; see the OMEGA-2 report §2.4)
and the `SD entre semillas` column of Result 1 (its values are not the seed-level SD).

## Files

| File | Role |
|---|---|
| `omega_sim.py` | engine: models, estimators, Wilson intervals, cell registry, CLI |
| `check_documents.py` | document-versus-recomputation checker |
| `tests/test_statistics.py` | unit tests (Wilson, Holm, t distribution, IUT level, selector mechanism, thresholds, determinism) |
| `results/omega2_results.json` | the record of the run quoted by the documents |
| `requirements.txt` | pinned, free dependencies |
