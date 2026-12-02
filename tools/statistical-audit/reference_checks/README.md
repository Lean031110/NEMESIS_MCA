# Independent reference checks — statistical audit

**Planning arithmetic only.** Nothing here is a measurement of NÉMESIS, of an agent, or of a phone.

## Why this directory exists

Two GitHub Actions jobs that run the same commit on two runners show that the *engine is
reproducible*: the same code, the same pinned libraries, two machines, the same counts. They do not
show that the engine is *right*. A second runner is not a second implementation.

This directory is the second implementation — of selected claims, by different routes, without
importing the audited engine.

**Which claim decides.** Since D-26 (2026-11-30) the primary claim is **F-B**: `E[CR] > 0.30 AND
E[VD] > 10`, intersection–union test with one-sided α = 0.05 per component. `F-B` is therefore the
formulation whose minimum sizes and power matter for the design; `F-A` and `F-C` are secondary
sensitivity analyses. The checks below cover all three because a secondary analysis must also be
computed correctly, not because any of them can replace F-B.

## How independence is enforced, not asserted

1. **No import of the engine.** `reference_math.py`, `checks.py` and `conformance.py` never import
   `omega_sim`. `test_reference_checks.py` verifies this in two ways: it imports the package in a
   subprocess and asserts `omega_sim` is absent from `sys.modules`, and it scans the package sources
   for an engine import. Both run in CI.
2. **A different route for each quantity.**

| Quantity | The engine | This reference |
|---|---|---|
| Wilson interval | closed form `centre ± half` | roots of the score inequality as a quadratic in the unknown coverage |
| Student t tail | `scipy.stats.t.sf` | quadrature of the density written from `math.lgamma` |
| Holm | vectorised `argsort` / `take_along_axis` | plain rank loop |
| Adaptive residual | algebraic inversion | bisection on a correlation computed as a cosine between loading vectors |
| 3×3 determinant | `numpy.linalg` | cofactor expansion plus the closed-form identity `1 + 2abc − a² − b² − c²` |
| Minimum sample size (generic search) | Monte Carlo sweep of the engine's own generator | brute force over every integer against an exact binomial criterion (`math.comb`) |
| Published minimum sizes (F-A, F-B, F-C) | `omega_sim.min_n_formulation`, 20 000 replicates | `engine_min.py`: model re-derived from the documents, Cholesky bivariate pair, two-pass variance, t tail from the incomplete beta function (`scipy.special.betainc`), own `SeedSequence` per size, 40 000 replicates |
| E\|dS\| | closed form | quadrature |
| Divergence of `E[1/|S0|]` | analytic argument in a docstring | quadrature on a shrinking neighbourhood of zero, with the per-decade increment compared to `f(0)·ln 10` |

3. **Values that come from outside the repository.** Wilson (1927) limits for 5/10 at 95 %, textbook
   t critical values for df = 10 and df = 30, and the identity `upper(k=0) = z²/(n+z²)`. These are
   reference cases, not outputs of any implementation here.
4. **Nothing is promoted silently.** A claim without a valid independent reference is registered as
   `PENDIENTE`, never as a pass.

## Status vocabulary

| Status | Meaning |
|---|---|
| `REPRODUCIDO ENTRE RUNNERS` | two independent GitHub Actions runners produced structurally equivalent results (`compare_runs.py`) |
| `VERIFICADO POR PRUEBAS INTERNAS` | an internal test checks the property; it cannot validate the property itself |
| `CONTRASTADO ANALÍTICAMENTE` | established by algebra (an identity or a limit), not by a run |
| `CONTRASTADO MEDIANTE IMPLEMENTACIÓN INDEPENDIENTE` | recomputed by a different route and matched |
| `PENDIENTE DE VALIDACIÓN EXTERNA` | no independent reference exists yet; reported, not claimed |

A claim is only "validated" when the last two categories support it *and* the first one holds.
`docs/review/OMEGA3_REPRODUCIBILITY.md` keeps the combined table.

## The 20 checks

| id | Proposition | Status |
|---|---|---|
| REF-WILSON-1 | Wilson limits are the roots of the score inequality | independent |
| REF-WILSON-2 | `upper(k=0) = z²/(n+z²)` | analytic |
| REF-WILSON-3 | interval contains `p̂`, stays in [0,1], is symmetric | analytic |
| REF-HOLM-1 | step-down stops at the first p above its threshold | analytic |
| REF-HOLM-2 | the comparison is inclusive; all-null and all-alternative behave | analytic |
| REF-HOLM-3 | rejections form a prefix and respect `α/(m−k+1)` | analytic |
| REF-T-1 | quadrature reproduces published t critical values | independent |
| REF-T-2 | t rebuilt from sample, margin, sd, df; p from the density | independent |
| REF-ZV-1 | the zero-variance convention is the limit of the t test | analytic |
| REF-IUT-1 | the conjunction rejects iff every clause rejects (512 configurations) | analytic |
| REF-CORR-1 | a residual exists and reproduces the declared total correlation | independent |
| REF-CORR-2 | algebraic inversion and numerical root agree | independent |
| REF-CORR-3 | infeasible declarations are refused, not clamped | independent |
| REF-PSD-1 | the declared correlation matrices are positive semidefinite | analytic |
| REF-MIN-1 | the first size for a 3-clause exact-binomial conjunction | independent |
| REF-MIN-2 | one clause is cheaper than three | independent |
| REF-RATIO-1 | `E[CR]` does not exist when `S0` has positive density at 0 | analytic |
| REF-ENGINE-MIN-1 | the published minimum sizes are the crossings of an independently generated power curve (every size of every declared search) | independent |
| REF-ENGINE-MIN | the whole trace, `n_lo .. n_hi`, is reproduced by the independent implementation, with the point and Wilson minima derived separately | independent |
| REF-DIST-CR | `CR` is normal in the real system | **pending** |

`REF-ENGINE-MIN` and `REF-ENGINE-MIN-1` share one piece of evidence: the committed trace
`engine_min_trace.json`, produced by the second implementation over **every integer size** of every
search the recorded results declare — 1 105 sizes across five searches, `n_lo .. n_hi` with no gap.
`checks.py` verifies that trace against the engine's recorded estimates; it does not re-simulate, so
the check is cheap, and `.github/workflows/statistical-audit-trace.yml` regenerates the trace from
scratch in eight shards whenever the implementation or the recorded results change. A shard that
fails to upload is not a silent hole: `engine_min.py coverage` compares the merged trace with the
committed one and fails on any missing size.

`REF-DIST-CR` is pending because no measurement of `CR` exists.

The trace is explicit about the resolution it has. With 20 000 engine replicates the step of the
power curve at the planning values is smaller than three standard errors, so adjacent sizes are not
distinguishable by a point estimate alone. The independent point minima are 35, 34, 126, 34 and 126
against recorded 35, 33, 125, 33 and 125 — within one size everywhere — and the largest disagreement at
any size of any trace is 2.84 combined standard errors. The defensible statement is therefore "the
published point minimum is the crossing, to within one size", never "the minimum is exactly this
integer for any sample". Sizes whose interval still contains the target after doubling up to 160 000
replicates are published as unresolved (`35`, `33`, `126`, `33`) rather than rounded to an integer.

The **Wilson minimum** is a different number and is compared differently: a lower confidence bound is a
property of the precision, so it is compared with the engine's at the *same* replicate count (129, 34,
129, 34, 128 against 129, 34, 129, 34, 129) and the value with the increased count is reported
separately as the better estimate (36, 34, 127, 34, 126). Without that separation the check would
compare 129 with 126 and call a difference in replicate counts a difference in the model.

## Conformance with the recorded artifact

`conformance.py` reads `results/omega2_results.json` and recomputes what can be recomputed from it:
all 1 470 recorded Wilson intervals (worst deviation 3.7e-13), every proportion from its own `k` and
`n`, every theoretical correlation matrix (determinant and eigenvalues; 28 matrices), the ratio
model's tail identity `2·f_S0(0)·E|dS|`, and the completeness and finiteness of the document.

The two cells with an empty denominator (`robustness_sd0/1.0/e_comp_in_crp`,
`robustness_sd0/2.0/e_comp_in_crp`) are no longer a finding but a **contract**: with `n = 0` the only
accepted representation is `p = null`, `status = undefined_no_observations` and a `[0, 1]` interval
flagged `wilson_informative = false`. A numeric `p` there is refused as a fabricated rate, and so is a
missing status or an invented interval. The defect (a `p = 0` that nothing observed) was fixed in the
round of 2026-11-30 and the JSON was regenerated from scratch (OMEGA3-013).

## Run

From `tools/statistical-audit`:

```bash
python reference_checks/checks.py            # 24 checks: 22 passed, 0 failed, 2 pending
python reference_checks/conformance.py       # 4 checks over the recorded JSON
python -m unittest discover -s reference_checks -t . -p "test_*.py" -v   # 25 tests
python reference_checks/engine_min.py        # regenerate the independent trace and report it
python reference_checks/engine_min.py trace --shard 0/8 --out /tmp/trace-0.json
python reference_checks/engine_min.py merge --inputs '/tmp/trace-*.json' \
    --out reference_checks/engine_min_trace.json
python reference_checks/engine_min.py coverage --trace /tmp/merged.json
python reference_checks/engine_min.py report --markdown reference_checks/ENGINE_MIN_TRACE.md
```

No paid service, no network, no secret. `numpy` and `scipy` are the same pinned dependencies the
engine uses; the independence claimed here is independence of *implementation and route*, not of
libraries, and the document says so explicitly rather than implying more.
