# Independent re-derivation of the minimum sizes

- seeds: 20261130, base replicates 20000, maximum 160000
- target: 0.8
- comparison rule: for every size the engine recorded, |p_engine - p_independent| must be at most 4 combined Monte Carlo standard errors; the point minima must differ by at most one size; the Wilson minima must differ by at most 2 sizes *at the same replicate count*, because a confidence bound is a property of the precision and the independent trace doubles its replicates near the crossing; sizes whose interval still contains the target after the adaptive increase are reported as an interval, never as one integer

| search | rho | sizes | recorded point | independent point | recorded Wilson | independent Wilson (base / resolved) | unresolved | worst z |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| fb_minn/rho0.0 | 0.0 | 233 (28..260) | 35 | 35 | 36 | 36 / 36 | [35] | 1.89 |
| fb_minn/rho0.5 | 0.5 | 233 (28..260) | 33 | 34 | 34 | 34 / 34 | [33] | 1.91 |
| minn/F_A_abs_vd | 0.5 | 213 (28..240) | 125 | 126 | 129 | 129 / 127 | [126] | 2.84 |
| minn/F_B_rel_vd | 0.5 | 213 (28..240) | 33 | 34 | 34 | 34 / 34 | [33] | 1.91 |
| minn/F_C_all3 | 0.5 | 213 (28..240) | 125 | 126 | 129 | 128 / 126 | — | 2.69 |

## Result

- ok: fb_minn/rho0.0 (rho=0.0): 233 sizes 28..260; point 35 -> 35; Wilson 36 -> 36 at the base count, 36 with the increased count; simultaneous band (Bonferroni, 36); worst disagreement 1.89 combined SE at n=31 over 15 comparable size(s)
- ok:     unresolved at [35] (the interval still contains the target)
- ok: fb_minn/rho0.5 (rho=0.5): 233 sizes 28..260; point 33 -> 34; Wilson 34 -> 34 at the base count, 34 with the increased count; simultaneous band (Bonferroni, 35); worst disagreement 1.91 combined SE at n=34 over 13 comparable size(s)
- ok:     unresolved at [33] (the interval still contains the target)
- ok: minn/F_A_abs_vd (rho=0.5): 213 sizes 28..240; point 125 -> 126; Wilson 129 -> 129 at the base count, 127 with the increased count; simultaneous band (Bonferroni, 130); worst disagreement 2.84 combined SE at n=42 over 105 comparable size(s)
- ok:     unresolved at [126] (the interval still contains the target)
- ok: minn/F_B_rel_vd (rho=0.5): 213 sizes 28..240; point 33 -> 34; Wilson 34 -> 34 at the base count, 34 with the increased count; simultaneous band (Bonferroni, 35); worst disagreement 1.91 combined SE at n=34 over 13 comparable size(s)
- ok:     unresolved at [33] (the interval still contains the target)
- ok: minn/F_C_all3 (rho=0.5): 213 sizes 28..240; point 125 -> 126; Wilson 129 -> 128 at the base count, 126 with the increased count; simultaneous band (Bonferroni, 130); worst disagreement 2.69 combined SE at n=73 over 105 comparable size(s)

0 problem(s).
