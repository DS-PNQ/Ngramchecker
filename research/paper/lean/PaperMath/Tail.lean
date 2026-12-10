/-
  C16 acceptance threshold (Section "Error-controlled verification").

  Model: a null registration that passes the gate reaches at least θ inliers with
  probability  P(X ≥ θ) = p · exp(-(θ - 8)/μ)   (exponential tail above MIN_MATCH = 8),
  or, in the Pareto variant,  P(X ≥ θ) = p · (θ/8)^(-β).
  The code (`c16.tail_threshold`) plugs in upper confidence bounds p_u ≥ p, μ_u ≥ μ
  (lower bound β_l ≤ β for Pareto) and returns θ = 8 + μ_u log(p_u/α).
  What is proved here: that threshold meets the budget α exactly under the plugged-in
  values, and it still meets the budget for every (p, μ) inside the confidence bounds.
  The confidence bounds themselves (that the true p and μ lie below p_u and μ_u with 95%
  probability) are standard statistics and are NOT formalized here.
-/
import Mathlib

namespace PaperMath

open Real

/-- Exponential tail model: probability that a gated null registration has ≥ θ inliers. -/
noncomputable def expTail (p μ θ : ℝ) : ℝ := p * exp (-(θ - 8) / μ)

/-- The threshold returned by the exponential model (before rounding up and the floor). -/
noncomputable def expThreshold (p μ α : ℝ) : ℝ := 8 + μ * log (p / α)

/-- At the threshold, the modelled tail probability equals the budget exactly. -/
theorem expTail_at_threshold {p μ α : ℝ} (hp : 0 < p) (hμ : 0 < μ) (hα : 0 < α) :
    expTail p μ (expThreshold p μ α) = α := by
  unfold expTail expThreshold
  have hμ' : μ ≠ 0 := hμ.ne'
  have : -(8 + μ * log (p / α) - 8) / μ = -log (p / α) := by field_simp; ring
  rw [this, exp_neg, exp_log (div_pos hp hα)]
  field_simp

/-- The tail is non-increasing in θ. -/
theorem expTail_antitone {p μ θ θ' : ℝ} (hp : 0 ≤ p) (hμ : 0 < μ) (h : θ ≤ θ') :
    expTail p μ θ' ≤ expTail p μ θ := by
  unfold expTail
  apply mul_le_mul_of_nonneg_left _ hp
  apply exp_le_exp.mpr
  apply div_le_div_of_nonneg_right _ hμ.le
  linarith

/-- Conservativeness of the plug-in rule: if the true pass rate and mean excess lie below
their upper bounds, any θ at or above the plug-in threshold keeps the true tail ≤ α.
(`hpu` : the budget is below the pass-rate bound; otherwise see `tail_floor_case`.) -/
theorem expTail_conservative {p μ pu μu α θ : ℝ}
    (hp : p ≤ pu) (hμ0 : 0 < μ) (hμ : μ ≤ μu) (hα : 0 < α) (hpu : α ≤ pu)
    (hθ : expThreshold pu μu α ≤ θ) :
    expTail p μ θ ≤ α := by
  have hpu0 : 0 < pu := lt_of_lt_of_le hα hpu
  have hμu0 : 0 < μu := lt_of_lt_of_le hμ0 hμ
  have hlog : 0 ≤ log (pu / α) := log_nonneg ((one_le_div hα).mpr hpu)
  have hθ8 : 0 ≤ θ - 8 := by
    unfold expThreshold at hθ; nlinarith [mul_nonneg hμu0.le hlog]
  calc expTail p μ θ = p * exp (-(θ - 8) / μ) := rfl
    _ ≤ pu * exp (-(θ - 8) / μu) := by
        apply mul_le_mul hp _ (exp_pos _).le hpu0.le
        apply exp_le_exp.mpr
        rw [neg_div, neg_div, neg_le_neg_iff]
        exact div_le_div_of_nonneg_left hθ8 hμ0 hμ
    _ = expTail pu μu θ := rfl
    _ ≤ expTail pu μu (expThreshold pu μu α) := expTail_antitone hpu0.le hμu0 hθ
    _ = α := expTail_at_threshold hpu0 hμu0 hα

/-- If the pass-rate bound is already within budget, any θ ≥ 8 (the floor 30 is) suffices. -/
theorem tail_floor_case {p μ pu α θ : ℝ} (hp0 : 0 ≤ p) (hp : p ≤ pu) (hμ0 : 0 < μ)
    (hpu : pu ≤ α) (hθ : 8 ≤ θ) : expTail p μ θ ≤ α := by
  unfold expTail
  have : exp (-(θ - 8) / μ) ≤ 1 := by
    rw [exp_le_one_iff]; apply div_nonpos_of_nonpos_of_nonneg <;> linarith
  nlinarith [exp_pos (-(θ - 8) / μ)]

/-- Rounding up and taking a floor only raise the threshold, so the budget is kept. -/
theorem expTail_floor_ceil {p μ pu μu α : ℝ} (floor : ℤ)
    (hp : p ≤ pu) (hμ0 : 0 < μ) (hμ : μ ≤ μu) (hα : 0 < α) (hpu : α ≤ pu) :
    expTail p μ (max (floor : ℝ) (⌈expThreshold pu μu α⌉ : ℝ)) ≤ α :=
  expTail_conservative hp hμ0 hμ hα hpu
    (le_trans (Int.le_ceil _) (le_max_right _ _))

/-! Pareto variant: P(X ≥ θ) = p (θ/8)^(-β), threshold θ = 8 (p/α)^(1/β). -/

noncomputable def paretoTail (p β θ : ℝ) : ℝ := p * (θ / 8) ^ (-β)

noncomputable def paretoThreshold (p β α : ℝ) : ℝ := 8 * (p / α) ^ (1 / β)

theorem paretoTail_at_threshold {p β α : ℝ} (hp : 0 < p) (hβ : 0 < β) (hα : 0 < α) :
    paretoTail p β (paretoThreshold p β α) = α := by
  unfold paretoTail paretoThreshold
  have hq : 0 < p / α := div_pos hp hα
  have : 8 * (p / α) ^ (1 / β) / 8 = (p / α) ^ (1 / β) := by ring
  rw [this, ← rpow_mul hq.le, show 1 / β * -β = -1 by field_simp, rpow_neg_one]
  field_simp

/-- Using a lower bound β_l ≤ β on the tail index (a heavier tail) is conservative. -/
theorem paretoTail_conservative {p β pu βl α θ : ℝ}
    (hp : p ≤ pu) (hβl : 0 < βl) (hβ : βl ≤ β) (hα : 0 < α) (hpu : α ≤ pu)
    (hθ : paretoThreshold pu βl α ≤ θ) :
    paretoTail p β θ ≤ α := by
  have hpu0 : 0 < pu := lt_of_lt_of_le hα hpu
  have hq1 : 1 ≤ pu / α := (one_le_div hα).mpr hpu
  have hT1 : 1 ≤ paretoThreshold pu βl α / 8 := by
    unfold paretoThreshold
    rw [show 8 * (pu / α) ^ (1 / βl) / 8 = (pu / α) ^ (1 / βl) by ring]
    exact one_le_rpow hq1 (by positivity)
  have hθ1 : 1 ≤ θ / 8 := le_trans hT1 (by linarith)
  calc paretoTail p β θ = p * (θ / 8) ^ (-β) := rfl
    _ ≤ pu * (θ / 8) ^ (-βl) := by
        apply mul_le_mul hp _ (by positivity) hpu0.le
        exact rpow_le_rpow_of_exponent_le hθ1 (by linarith)
    _ ≤ pu * (paretoThreshold pu βl α / 8) ^ (-βl) := by
        apply mul_le_mul_of_nonneg_left _ hpu0.le
        apply rpow_le_rpow_of_nonpos (by linarith) (by linarith) (by linarith)
    _ = α := paretoTail_at_threshold hpu0 hβl hα

/-! Clopper–Pearson bound on the pass rate when no null registration passes (m = 0).
The one-sided 95% upper bound is p_u = 1 - 0.05^(1/n): the pass rate at which n trials
show zero passes with probability exactly 5%. Any larger pass rate would show zero passes
with probability at most 5%. (For m > 0 the code uses the Beta quantile; not formalized.) -/

theorem cp_zero_exact (n : ℕ) (hn : n ≠ 0) :
    (1 - (1 - (0.05 : ℝ) ^ ((n : ℝ)⁻¹))) ^ n = 0.05 := by
  rw [sub_sub_cancel]
  exact rpow_inv_natCast_pow (by norm_num) hn

theorem cp_zero_reject (n : ℕ) (hn : n ≠ 0) {p : ℝ}
    (hp : 1 - (0.05 : ℝ) ^ ((n : ℝ)⁻¹) ≤ p) (hp1 : p ≤ 1) :
    (1 - p) ^ n ≤ 0.05 := by
  calc (1 - p) ^ n ≤ ((0.05 : ℝ) ^ ((n : ℝ)⁻¹)) ^ n := by
        apply pow_le_pow_left₀ (by linarith); linarith
    _ = 0.05 := rpow_inv_natCast_pow (by norm_num) hn

end PaperMath
