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
| `PaperMath/Calib.lean` | C22: the field-of-view update multiplies the footprint by the scale found and leaves a right calibration unchanged. |
| `PaperMath/Mirror.lean` | C24: a flipped photo can agree with a flat map at its own place only inside a narrow strip. |
| `PaperMath/Decoy.lean` | C24, C25: false accepts against decoy wins; the expected ratio V/(D+1) is at most one when a wrong match is no more likely for the photo than for its mirror image. At a threshold fixed in advance, the expected number of false accepts is at most the expected number of mirror wins for any dependence between photos (`decoy_expect_le`), and exchangeable copies win equally often (`exchangeable_wins`). |
| `PaperMath/Robust.lean` | C31: error control by competition when a wrong photo beats its mirror image with probability at most ρ < 1, with the threshold chosen from the data: the expected share of wrong answers is at most q ρ/(1 − ρ) (`share_control`; ρ = 1/2 gives q). |
| `PaperMath/Consensus.lean` | C27: a second pass whose settings come from unordered pairs {photo, mirror image} only exchanges the two final counts when the copies are exchanged, so the competition stays valid. |

## Build

```bash
# Lean 4.36.0 (see lean-toolchain); Mathlib v4.36.0 (lakefile.toml)
lake exe cache get   # prebuilt Mathlib
lake build
```

Every theorem depends only on Lean's standard axioms (`propext`, `Classical.choice`, `Quot.sound`). No proof uses `sorry`.
