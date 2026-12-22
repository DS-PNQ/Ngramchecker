import Mathlib

/-!
# Decoys: false accepts against decoy wins (C24, C25)

Every photo competes with its own mirror image. For a photo whose right place was not found, the photo wins with some
probability `p` and its mirror image with probability `1 - p`. Of `n` such photos let `V` be the number that win (false
accepts) and `D = n - V` the number that lose (decoy wins, which can be counted without a label). At a threshold fixed in
advance, the expected value of `V / (D + 1)` is `p / (1 - p) * (1 - p ^ n)`, so it is at most one when a wrong match is no
more likely for the photo than for its mirror image (`p ≤ 1/2`). That is why `(D + 1) / T` is a conservative estimate of the
share of false accepts among the `T` accepted photos.
-/

open Finset

namespace PaperMath

/-- `E[V / (D + 1)]` for `V` binomial with parameters `n`, `p` and `D = n - V`. -/
theorem decoy_ratio (n : ℕ) (p : ℝ) (hp : p ≠ 1) :
    ∑ v ∈ range (n + 1), p ^ v * (1 - p) ^ (n - v) * (n.choose v : ℝ) * ((v : ℝ) / (((n - v : ℕ) : ℝ) + 1))
      = p / (1 - p) * (1 - p ^ n) := by
  have h1 : (1 - p) ≠ 0 := sub_ne_zero.mpr (Ne.symm hp)
  have key : ∀ k ∈ range n,
      p ^ (k + 1) * (1 - p) ^ (n - (k + 1)) * (n.choose (k + 1) : ℝ) * (((k + 1 : ℕ) : ℝ) / (((n - (k + 1) : ℕ) : ℝ) + 1))
        = p / (1 - p) * (p ^ k * (1 - p) ^ (n - k) * (n.choose k : ℝ)) := by
    intro k hk
    have hk' : k < n := mem_range.mp hk
    have e : n - k = (n - (k + 1)) + 1 := by omega
    have c : (n.choose (k + 1) : ℝ) * ((k + 1 : ℕ) : ℝ) = (n.choose k : ℝ) * (((n - (k + 1) : ℕ) : ℝ) + 1) := by
      have h := Nat.choose_succ_right_eq n k
      rw [e] at h
      exact_mod_cast h
    have d : (((n - (k + 1) : ℕ) : ℝ) + 1) ≠ 0 := by positivity
    have q : (n.choose (k + 1) : ℝ) * (((k + 1 : ℕ) : ℝ) / (((n - (k + 1) : ℕ) : ℝ) + 1)) = (n.choose k : ℝ) := by
      rw [← mul_div_assoc, c, mul_div_assoc, div_self d, mul_one]
    rw [mul_assoc, q, e, pow_succ p k, pow_succ (1 - p) (n - (k + 1))]
    field_simp
  have binom : ∑ k ∈ range n, p ^ k * (1 - p) ^ (n - k) * (n.choose k : ℝ) = 1 - p ^ n := by
    have h := add_pow p (1 - p) n
    rw [sum_range_succ] at h
    simp only [add_sub_cancel, one_pow, Nat.sub_self, pow_zero, mul_one, Nat.choose_self, Nat.cast_one] at h
    linarith
  rw [sum_range_succ', sum_congr rfl key, ← mul_sum, binom]
  simp

/-- When a wrong match is no more likely for the photo than for its mirror image, the ratio is at most one on average. -/
theorem decoy_ratio_le_one (n : ℕ) (p : ℝ) (h0 : 0 ≤ p) (h : p ≤ 1 / 2) :
    ∑ v ∈ range (n + 1), p ^ v * (1 - p) ^ (n - v) * (n.choose v : ℝ) * ((v : ℝ) / (((n - v : ℕ) : ℝ) + 1)) ≤ 1 := by
  rw [decoy_ratio n p (by linarith)]
  have a : p / (1 - p) ≤ 1 := by rw [div_le_one (by linarith)]; linarith
  have b : 0 ≤ p / (1 - p) := div_nonneg h0 (by linarith)
  have c : 0 ≤ p ^ n := pow_nonneg h0 n
  have d : p ^ n ≤ 1 := pow_le_one₀ h0 (by linarith)
  nlinarith

end PaperMath

#print axioms PaperMath.decoy_ratio
#print axioms PaperMath.decoy_ratio_le_one
