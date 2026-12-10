/-
  Per-photo false-accept budget (C16, C17, C18).

  A photo may try at most N registrations at wrong places (C16: 2 radii × 10 candidates,
  so N = 20). If every single registration at a wrong place passes the threshold with
  probability at most α/N, the photo is accepted at a wrong place with probability at
  most α, whatever the dependence between the registrations (union bound).
  This holds for any measure, so it is stated for a general measure `μ`.
-/
import Mathlib

namespace PaperMath

open MeasureTheory ENNReal

/-- Union (Bonferroni) bound: N events, each of measure ≤ α/N, have a union of measure ≤ α. -/
theorem union_budget {Ω ι : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    (I : Finset ι) (E : ι → Set Ω) (α : ℝ≥0∞)
    (h : ∀ i ∈ I, μ (E i) ≤ α / I.card) :
    μ (⋃ i ∈ I, E i) ≤ α := by
  rcases Nat.eq_zero_or_pos I.card with h0 | hpos
  · rw [Finset.card_eq_zero.mp h0]; simp
  calc μ (⋃ i ∈ I, E i) ≤ ∑ i ∈ I, μ (E i) := measure_biUnion_finset_le I E
    _ ≤ ∑ _i ∈ I, α / I.card := Finset.sum_le_sum h
    _ = I.card * (α / I.card) := by rw [Finset.sum_const, nsmul_eq_mul]
    _ = α := by
        apply ENNReal.mul_div_cancel
        · exact_mod_cast hpos.ne'
        · exact ENNReal.natCast_ne_top _

/-- The same with a fixed per-registration level `a` and at most `N` tries: the union has
measure at most `N * a`. With `a = α/20` and `N ≤ 20` this is at most α. -/
theorem union_budget_le {Ω ι : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    (I : Finset ι) (E : ι → Set Ω) (a : ℝ≥0∞) (N : ℕ) (hN : I.card ≤ N)
    (h : ∀ i ∈ I, μ (E i) ≤ a) :
    μ (⋃ i ∈ I, E i) ≤ N * a := by
  calc μ (⋃ i ∈ I, E i) ≤ ∑ i ∈ I, μ (E i) := measure_biUnion_finset_le I E
    _ ≤ ∑ _i ∈ I, a := Finset.sum_le_sum h
    _ = I.card * a := by rw [Finset.sum_const, nsmul_eq_mul]
    _ ≤ N * a := by gcongr

/-- The concrete C16 budget: up to 20 registrations at level 0.01/20 give at most 0.01. -/
theorem c16_budget {Ω ι : Type*} [MeasurableSpace Ω] (μ : Measure Ω)
    (I : Finset ι) (E : ι → Set Ω) (hN : I.card ≤ 20)
    (h : ∀ i ∈ I, μ (E i) ≤ (1 / 100 : ℝ≥0∞) / 20) :
    μ (⋃ i ∈ I, E i) ≤ 1 / 100 := by
  have := union_budget_le μ I E _ 20 hN h
  refine le_trans this (le_of_eq ?_)
  have h20 : ((20 : ℕ) : ℝ≥0∞) = 20 := by norm_num
  rw [h20]
  exact ENNReal.mul_div_cancel (by norm_num) (by norm_num)

end PaperMath
