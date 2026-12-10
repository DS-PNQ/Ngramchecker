# Machine-checked statements for the paper

Lean 4 proofs of the probabilistic and geometric statements used in the paper's Method section.
The paper's appendix "Machine-checked statements" lists each statement with what it assumes.

| File | What it proves |
|---|---|
| `PaperMath/Tail.lean` | C16 threshold: the exponential and Pareto tail thresholds meet the budget, and stay within it for any pass rate and mean excess inside the confidence bounds (rounding and floor included). Also the Clopper–Pearson bound with zero passes. |
| `PaperMath/Bonferroni.lean` | Per-photo budget: 20 tries at α/20 give at most α, with no independence assumption. |
| `PaperMath/LookElsewhere.lean` | C8: 1 − (1 − p)^n for independent events; monotonicity; never above Bonferroni. |
| `PaperMath/Conformal.lean` | C12: rank-counting lemma (ties allowed); P(p ≤ α) ≤ α under exchangeability. |
| `PaperMath/Heading.lean` | C17 heading grid (within 180/N); exact correction; C18 exclusion argument, robust to logged-heading error. |
| `PaperMath/Filter.lean` | Particle weights and softmax; InfoNCE bounds; C15 null rule; AMCL share. |

## Build

```bash
# Lean 4.36.0 (see lean-toolchain); Mathlib v4.36.0 (lakefile.toml)
lake exe cache get   # prebuilt Mathlib
lake build
```

Every theorem depends only on Lean's standard axioms (`propext`, `Classical.choice`, `Quot.sound`). No proof uses `sorry`.
