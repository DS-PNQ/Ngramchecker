/-
  Look-elsewhere correction of the recovery gate (C8).

  The corrected p-value  p = 1 - (1 - p_loc)^n  is the probability that the best of n
  independent background places, each exceeding the peak score with probability p_loc,
  exceeds it. `union_indep_eq` proves this for independent events of equal probability.
  The real-valued lemmas give the properties the paper relies on: p is a probability,
  grows with the number of places (also for a real effective number n_eff ≥ 1), and never
  exceeds the Bonferroni bound n · p_loc.
  NOT formalized: that the correlated map places behave like n_eff independent ones, and
  that the exponential tail gives the right p_loc. Both are modelling assumptions, tested
  empirically in the paper (and found optimistic in small windows).
-/
import Mathlib

namespace PaperMath

open MeasureTheory ProbabilityTheory ENNReal

/-- For independent events of equal probability q, the probability that at least one of
them happens is 1 - (1 - q)^n. -/
theorem union_indep_eq {Ω ι : Type*} [MeasurableSpace Ω] {μ : Measure Ω}
    {E : ι → Set Ω} (hind : iIndepSet E μ) (hE : ∀ i, MeasurableSet (E i))
    (S : Finset ι) (q : ℝ≥0∞) (hq : ∀ i ∈ S, μ (E i) = q) :
    μ (⋃ i ∈ S, E i) = 1 - (1 - q) ^ S.card := by
  have := hind.isProbabilityMeasure
  have hcompl : μ (⋂ i ∈ S, (E i)ᶜ) = (1 - q) ^ S.card := by
    rw [(iIndepSet_iff_iIndep _ _).1 hind |>.meas_biInter
      (fun i _ => (MeasurableSpace.measurableSet_generateFrom (Set.mem_singleton _)).compl)]
    rw [Finset.prod_congr rfl (fun i hi => by rw [prob_compl_eq_one_sub (hE i), hq i hi])]
    simp
  have hU : MeasurableSet (⋃ i ∈ S, E i) := Finset.measurableSet_biUnion S (fun i _ => hE i)
  have h1 : μ (⋃ i ∈ S, E i)ᶜ = 1 - μ (⋃ i ∈ S, E i) := prob_compl_eq_one_sub hU
  have h2 : (⋃ i ∈ S, E i)ᶜ = ⋂ i ∈ S, (E i)ᶜ := by simp [Set.compl_iUnion]
  rw [h2, hcompl] at h1
  rw [h1, ENNReal.sub_sub_cancel ENNReal.one_ne_top prob_le_one]

/-- The corrected p-value with a real effective number of places. -/
noncomputable def leeP (ploc neff : ℝ) : ℝ := 1 - (1 - ploc) ^ neff

theorem leeP_nonneg {ploc neff : ℝ} (h0 : 0 ≤ ploc) (h1 : ploc ≤ 1) (hn : 0 ≤ neff) :
    0 ≤ leeP ploc neff := by
  unfold leeP
  have : (1 - ploc) ^ neff ≤ 1 := Real.rpow_le_one (by linarith) (by linarith) hn
  linarith

theorem leeP_le_one {ploc neff : ℝ} (h1 : ploc ≤ 1) : leeP ploc neff ≤ 1 := by
  unfold leeP
  have : 0 ≤ (1 - ploc) ^ neff := Real.rpow_nonneg (by linarith) _
  linarith

/-- Searching more places can only make a peak less significant. -/
theorem leeP_mono_neff {ploc n n' : ℝ} (h0 : 0 ≤ ploc) (h1 : ploc < 1) (hn : n ≤ n') :
    leeP ploc n ≤ leeP ploc n' := by
  unfold leeP
  have : (1 - ploc) ^ n' ≤ (1 - ploc) ^ n :=
    Real.rpow_le_rpow_of_exponent_ge (by linarith) (by linarith) hn
  linarith

/-- A larger local p-value gives a larger corrected p-value. -/
theorem leeP_mono_ploc {p p' neff : ℝ} (hp : p ≤ p') (hp' : p' ≤ 1) (hn : 0 ≤ neff) :
    leeP p neff ≤ leeP p' neff := by
  unfold leeP
  have : (1 - p') ^ neff ≤ (1 - p) ^ neff :=
    Real.rpow_le_rpow (by linarith) (by linarith) hn
  linarith

/-- The correction is never stricter than Bonferroni: p ≤ n_eff · p_loc (for n_eff ≥ 1). -/
theorem leeP_le_bonferroni {ploc neff : ℝ} (h1 : ploc ≤ 1) (hn : 1 ≤ neff) :
    leeP ploc neff ≤ neff * ploc := by
  unfold leeP
  have := one_add_mul_self_le_rpow_one_add (s := -ploc) (by linarith) hn
  rw [show 1 + -ploc = 1 - ploc by ring] at this
  linarith

/-- The local p-value of C8: empirical 0.1 at the 90th percentile u, exponential above it.
It is decreasing in the peak score and at most 0.1 for peaks above u. -/
noncomputable def pLoc (u σ s : ℝ) : ℝ := 0.1 * Real.exp (-(s - u) / σ)

theorem pLoc_antitone {u σ s s' : ℝ} (hσ : 0 < σ) (h : s ≤ s') : pLoc u σ s' ≤ pLoc u σ s := by
  unfold pLoc
  apply mul_le_mul_of_nonneg_left _ (by norm_num)
  apply Real.exp_le_exp.mpr
  apply div_le_div_of_nonneg_right _ hσ.le
  linarith

theorem pLoc_le {u σ s : ℝ} (hσ : 0 < σ) (h : u ≤ s) : pLoc u σ s ≤ 0.1 := by
  unfold pLoc
  have : Real.exp (-(s - u) / σ) ≤ 1 := by
    rw [Real.exp_le_one_iff]; apply div_nonpos_of_nonpos_of_nonneg <;> linarith
  nlinarith [Real.exp_pos (-(s - u) / σ)]

/-- The gate as a threshold on the score. In its Bonferroni form n_eff · p_loc ≤ α, the peak
score a frame must reach grows with the logarithm of the number of places searched, with
slope σ, the mean excess of the frame's own background. -/
theorem pLoc_bonferroni_threshold {u σ s neff α : ℝ} (hσ : 0 < σ) (hn : 0 < neff) (hα : 0 < α) :
    neff * pLoc u σ s ≤ α ↔ u + σ * Real.log (0.1 / α) + σ * Real.log neff ≤ s := by
  have h01 : (0 : ℝ) < 0.1 := by norm_num
  have hpos : 0 < α / (0.1 * neff) := by positivity
  have h1 : neff * pLoc u σ s ≤ α ↔ Real.exp (-(s - u) / σ) ≤ α / (0.1 * neff) := by
    unfold pLoc
    rw [le_div_iff₀ (by positivity)]
    constructor <;> intro h <;> linarith
  have h2 : Real.log (α / (0.1 * neff)) = Real.log α - Real.log 0.1 - Real.log neff := by
    rw [Real.log_div hα.ne' (by positivity), Real.log_mul h01.ne' hn.ne']; ring
  have h3 : Real.log (0.1 / α) = Real.log 0.1 - Real.log α := Real.log_div h01.ne' hα.ne'
  rw [h1, ← Real.le_log_iff_exp_le hpos, h2, h3, div_le_iff₀ hσ]
  constructor <;> intro h <;> nlinarith

#print axioms pLoc_bonferroni_threshold

end PaperMath
