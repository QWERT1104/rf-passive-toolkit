# Measurement conventions

Use one-based Touchstone file indices. Each port must appear exactly once. A terminal name in a layout may differ from the wave port used in an extraction, particularly for local reference conductors. Keep a separate mapping for each export.

## Impedance and normalization

With equal real reference impedance `Z0`, the projection onto the rows of a real drive matrix `D` is

```text
Zmode = Z0 D (I + S) solve(I - S, Dᵀ)
```

For a singular common mode, the solver checks that the requested currents are achievable and the requested voltages are independent of the null space. Otherwise it reports the offending frequency. Frequencies must be positive and strictly increasing.

- A two-terminal part uses `D = [1, -1]`. Its differential impedance is `Z11 + Z22 - Z12 - Z21`. With `ω = 2πf`, compute series `C = -1/(ωX)` for X < 0 or `L = X/ω` for X > 0. Series Q is `|X|/R` for R > 0. Invalid values become NaN. Always check the sign of X around resonance.
- Two windings use `[1, -1, 1, -1]/2` and `[1, -1, -1, 1]/2`. These unit-norm projections explain the scaling. Two identical uncoupled 600 pH differential windings give 300 pH per projected mode. Reversing the second winding interchanges the two modes.
- For a line, extra ideal ground terminals satisfy reflected wave = minus incident wave at the short. The reduced matrix is `Sss - Ssg solve(I + Sgg, Sgs)`. At each end, odd and even vectors are `[1, -1]/√2` and `[1, 1]/√2`. For each uniform modal line take the principal square root of `det(Zmode) = B/C`. Differential impedance is twice the odd impedance, and common impedance is half the even impedance. The maximum Frobenius norm of the off-diagonal modal blocks divided by the maximum diagonal-block norm gives `mode_coupling_ratio`. Strong conversion or asymmetry calls for a full multi-conductor analysis. Inspect branch continuity for low-loss sweeps.
- An eight-port hybrid uses only the differential-to-differential block of the orthonormal pair transform. Other modes are matched. Imbalance is the absolute difference between through and coupled dB magnitudes. Phase is coupled minus through, wrapped to [−180°, 180°). Phase error subtracts the chosen signed quadrature target before wrapping. Zero reflection or leakage yields infinite return loss or isolation. A missing through or coupled signal makes phase and imbalance undefined.

## Reading results

The CLI writes CSV to stdout or creates a new file with `-o`. Summary rows contain unweighted finite-sample statistics and both finite and total counts. Phase statistics use wrapped values and a linear median. Examine the original sweep when a phase crosses the wrap boundary.

The package does not de-embed fixtures or certify passivity, model validity, or measurement uncertainty. Check the [tests](tests/test_analysis.py) for independent expected values and the [scikit-rf project](https://scikit-rf.org/) for network I/O.

