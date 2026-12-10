/-
  Conformal self-calibration of the recovery gate (C12).

  With calibration scores z_1..z_n (best wrong place near each accepted fix) and the test
  score s, the conformal p-value is  p = (1 + #{j : z_j ≥ s}) / (n + 1).
  Put the n + 1 scores in one vector w with the test score at index 0. Then
  1 + #{j : z_j ≥ s} is `rank w 0`, the number of entries at least as large as w 0
  (counting itself), so p ≤ α iff rank w 0 ≤ ⌊α (n+1)⌋.

  `rank_count_le`  (deterministic): for any vector, at most k entries have rank ≤ k,
                   ties included.
  `conformal_valid` (probabilistic): if the n + 1 scores are exchangeable, the test score
                   has rank ≤ k with probability at most k/(n+1); so P(p ≤ α) ≤ α.
  Assumed, not proved: that a false peak's score is exchangeable with the calibration
  scores (the paper states this as the condition of the guarantee).
-/
import Mathlib

namespace PaperMath

open MeasureTheory ENNReal Finset

variable {ι : Type*} [Fintype ι] [DecidableEq ι]

/-- 1 + the number of other entries at least as large as entry i. -/
noncomputable def rank (w : ι → ℝ) (i : ι) : ℕ := 1 + (univ.filter (fun j => j ≠ i ∧ w i ≤ w j)).card

/-- At most k entries of any vector have rank at most k (ties allowed). -/
theorem rank_count_le (w : ι → ℝ) (k : ℕ) :
    (univ.filter (fun i => rank w i ≤ k)).card ≤ k := by
  set S := univ.filter (fun i => rank w i ≤ k) with hS
  rcases S.eq_empty_or_nonempty with h | h
  · rw [h]; simp
  obtain ⟨i, hi, hmin⟩ := S.exists_min_image w h
  have hik : rank w i ≤ k := (mem_filter.mp hi).2
  have hsub : S.erase i ⊆ univ.filter (fun j => j ≠ i ∧ w i ≤ w j) := by
    intro j hj
    rw [mem_erase] at hj
    rw [mem_filter]
    exact ⟨mem_univ _, hj.1, hmin j hj.2⟩
  have hc := card_le_card hsub
  rw [card_erase_of_mem hi] at hc
  unfold rank at hik
  omega

/-- Relabelling the entries relabels the ranks. -/
theorem rank_perm (w : ι → ℝ) (σ : Equiv.Perm ι) (a : ι) :
    rank (w ∘ σ) a = rank w (σ a) := by
  unfold rank
  congr 1
  apply card_equiv σ
  intro j
  simp

/-- The conformal p-value of entry 0 is rank/(n+1); it lies in (0, 1]. -/
theorem conformal_p_mem (n : ℕ) (w : Fin (n + 1) → ℝ) :
    0 < (rank w 0 : ℝ) / (n + 1) ∧ (rank w 0 : ℝ) / (n + 1) ≤ 1 := by
  have hr : rank w 0 ≤ n + 1 := by
    unfold rank
    have : (univ.filter (fun j : Fin (n+1) => j ≠ 0 ∧ w 0 ≤ w j)).card ≤ n := by
      calc _ ≤ (univ.erase (0 : Fin (n+1))).card := by
              apply card_le_card; intro j hj
              rw [mem_filter] at hj; exact mem_erase.mpr ⟨hj.2.1, mem_univ _⟩
        _ = n := by simp
    omega
  have h1 : 1 ≤ rank w 0 := by unfold rank; omega
  constructor
  · apply div_pos (by exact_mod_cast h1) (by positivity)
  · rw [div_le_one (by positivity)]; exact_mod_cast hr

/-- Validity of the conformal p-value. `A i` is the event that score i has rank ≤ k.
If the events have equal probability (which exchangeability gives, see
`exchangeable_same`), then P(rank of the test score ≤ k) ≤ k/(n+1). -/
theorem conformal_valid {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] (n : ℕ) (W : Ω → Fin (n + 1) → ℝ) (k : ℕ)
    (hmeas : ∀ i, MeasurableSet {ω | rank (W ω) i ≤ k})
    (hsame : ∀ i, μ {ω | rank (W ω) i ≤ k} = μ {ω | rank (W ω) 0 ≤ k}) :
    μ {ω | rank (W ω) 0 ≤ k} ≤ (k : ℝ≥0∞) / (n + 1) := by
  set A : Fin (n + 1) → Set Ω := fun i => {ω | rank (W ω) i ≤ k}
  have hsum : ∑ i, μ (A i) = ∫⁻ ω, ∑ i, (A i).indicator 1 ω ∂μ := by
    rw [lintegral_finsetSum]
    · congr 1; ext i; rw [lintegral_indicator_one (hmeas i)]
    · intro i _; exact measurable_one.indicator (hmeas i)
  have hpt : ∀ ω, ∑ i, (A i).indicator (1 : Ω → ℝ≥0∞) ω ≤ k := by
    intro ω
    have : ∑ i, (A i).indicator (1 : Ω → ℝ≥0∞) ω
        = ((univ.filter (fun i => rank (W ω) i ≤ k)).card : ℝ≥0∞) := by
      rw [card_eq_sum_ones, Nat.cast_sum, sum_filter]
      apply sum_congr rfl; intro i _
      by_cases h : rank (W ω) i ≤ k
      · simp [A, Set.indicator, h]
      · simp [A, Set.indicator, h]
    rw [this]; exact_mod_cast rank_count_le (W ω) k
  have hle : ∑ i, μ (A i) ≤ k := by
    rw [hsum]
    calc ∫⁻ ω, ∑ i, (A i).indicator 1 ω ∂μ ≤ ∫⁻ _ω, (k : ℝ≥0∞) ∂μ := lintegral_mono hpt
      _ = k := by simp
  have heq : ∑ i, μ (A i) = (n + 1) * μ (A 0) := by
    rw [sum_congr rfl (fun i _ => hsame i)]; simp [A]
  rw [heq] at hle
  rw [ENNReal.le_div_iff_mul_le (by simp) (by simp), mul_comm]
  exact hle

/-- Exchangeability (the joint law is invariant under relabelling) makes every entry's
rank event as likely as the test entry's. -/
theorem exchangeable_same {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    (n : ℕ) (W : Ω → Fin (n + 1) → ℝ) (hW : Measurable W) (k : ℕ)
    (hB : MeasurableSet {w : Fin (n + 1) → ℝ | rank w 0 ≤ k})
    (hexch : ∀ σ : Equiv.Perm (Fin (n + 1)), μ.map (fun ω => W ω ∘ σ) = μ.map W)
    (i : Fin (n + 1)) :
    μ {ω | rank (W ω) i ≤ k} = μ {ω | rank (W ω) 0 ≤ k} := by
  set σ := Equiv.swap (0 : Fin (n + 1)) i
  have hσ : Measurable (fun ω => W ω ∘ σ) :=
    measurable_pi_iff.mpr (fun j => (measurable_pi_apply (σ j)).comp hW)
  have h1 : {ω | rank (W ω) i ≤ k} = (fun ω => W ω ∘ σ) ⁻¹' {w | rank w 0 ≤ k} := by
    ext ω
    show rank (W ω) i ≤ k ↔ rank (W ω ∘ σ) 0 ≤ k
    rw [rank_perm]; simp [σ]
  rw [h1, ← Measure.map_apply hσ hB, hexch σ, Measure.map_apply hW hB]
  rfl

/-- The rank event is measurable, so `exchangeable_same` applies to any measurable W. -/
theorem measurable_rank (n : ℕ) (i : Fin (n + 1)) :
    Measurable (fun w : Fin (n + 1) → ℝ => rank w i) := by
  have : (fun w : Fin (n + 1) → ℝ => rank w i) =
      fun w => 1 + ∑ j, if (j ≠ i ∧ w i ≤ w j) then 1 else 0 := by
    ext w; unfold rank; rw [card_filter]
  rw [this]
  apply Measurable.const_add
  apply Finset.measurable_sum
  intro j _
  apply Measurable.ite _ measurable_const measurable_const
  by_cases hj : j = i
  · simp [hj]
  · simp only [hj, ne_eq, not_false_eq_true, true_and]
    exact measurableSet_le (measurable_pi_apply i) (measurable_pi_apply j)

theorem measurableSet_rank_le (n : ℕ) (i : Fin (n + 1)) (k : ℕ) :
    MeasurableSet {w : Fin (n + 1) → ℝ | rank w i ≤ k} := by
  have := measurable_rank n i (DiscreteMeasurableSpace.forall_measurableSet (Set.Iic k))
  exact this

/-- The conformal guarantee in one statement: for exchangeable scores (measurable W),
P(rank of the test score ≤ k) ≤ k/(n+1). With k = ⌊α (n+1)⌋ this is P(p ≤ α) ≤ α. -/
theorem conformal_guarantee {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    [IsProbabilityMeasure μ] (n : ℕ) (W : Ω → Fin (n + 1) → ℝ) (hW : Measurable W)
    (hexch : ∀ σ : Equiv.Perm (Fin (n + 1)), μ.map (fun ω => W ω ∘ σ) = μ.map W) (k : ℕ) :
    μ {ω | rank (W ω) 0 ≤ k} ≤ (k : ℝ≥0∞) / (n + 1) :=
  conformal_valid μ n W k
    (fun i => measurableSet_rank_le n i k |>.preimage hW)
    (fun i => exchangeable_same μ n W hW k (measurableSet_rank_le n 0 k) hexch i)

/-- p ≤ α iff rank ≤ ⌊α (n+1)⌋, and ⌊α (n+1)⌋/(n+1) ≤ α. -/
theorem floor_div_le (α : ℝ) (hα : 0 ≤ α) (n : ℕ) :
    ((⌊α * (n + 1)⌋₊ : ℕ) : ℝ) / (n + 1) ≤ α := by
  rw [div_le_iff₀ (by positivity)]
  exact Nat.floor_le (by positivity)

end PaperMath
