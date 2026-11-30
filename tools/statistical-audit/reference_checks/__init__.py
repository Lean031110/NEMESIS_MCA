#!/usr/bin/env python3
"""Independent mathematical reference for the statistical-audit claims.

This package exists because two GitHub Actions jobs that run the *same* code on
two runners prove reproducibility, not correctness.  A second runner is not a
second implementation.

Rules this package follows, and how it enforces them
---------------------------------------------------
1. **It never imports the audited engine.**  No module here imports
   `omega_sim`; `test_reference_checks.py` asserts that
   `sys.modules` contains no `omega_sim` after the package has been used and
   that no source file of the package mentions it in an import statement.
2. **It re-derives each quantity by a different route.**  The Wilson interval is
   recovered by solving the score equation as a quadratic in the unknown
   coverage probability, not by evaluating the engine's closed form.  The t
   tail is obtained by numerical quadrature of the density written out from
   `math.lgamma`, not by calling the same survival function the engine calls.
   The adaptive correlation is recovered by solving for the residual with a
   root finder on a correlation computed from loading vectors, not by the
   algebraic inversion the engine uses.  The minimum sizes are recovered by
   brute force over every integer against an exact binomial criterion, not by
   the engine's Monte Carlo sweep.
3. **Every check states an equation, its data, its tolerance and its status.**
   The status vocabulary distinguishes what has actually been established:
   reproduced between runners, verified by internal tests, established
   analytically, established through an independent implementation, and
   pending external validation.
4. **Nothing is invented when a reference is missing.**  A check without a valid
   independent reference is registered as PENDING rather than passed.

Scope: planning arithmetic.  No claim is made here about NÉMESIS itself.
"""
