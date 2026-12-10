/-
  Small facts used by the filter, the adapter and the C15 threshold.

  * Particle weights (baseline): log L_i = c (S_i - max S) with c = β γ ≥ 0.
    Weights lie in (0, 1], the particle at the maximum has weight 1 (so the normalizer is
    ≥ 1 and never underflows to 0), and normalized weights equal softmax(c S):
    subtracting the maximum changes nothing but the numerics.
  * InfoNCE loss of the adapter (C9/C13) is non-negative, equals log-sum-exp minus the
    positive logit, and is at most log |C| whenever the labelled cell scores highest.
  * C15's null rule θ = max(40, 2 · max null) rejects every development null registration.
-/
import Mathlib

namespace PaperMath

open Real Finset

section Weights

variable {ι : Type*} (s : Finset ι) (S : ι → ℝ) (c M : ℝ)

/-- Unnormalized particle weight exp(c (S_i - M)). -/
noncomputable def pw (i : ι) : ℝ := exp (c * (S i - M))

theorem pw_pos (i : ι) : 0 < pw S c M i := exp_pos _

theorem pw_le_one {i : ι} (hc : 0 ≤ c) (hi : S i ≤ M) : pw S c M i ≤ 1 := by
  unfold pw; rw [exp_le_one_iff]; nlinarith

/-- If some particle attains the maximum, the normalizer is at least 1. -/
theorem pw_sum_ge_one {i₀ : ι} (h₀ : i₀ ∈ s) (hmax : S i₀ = M) :
    1 ≤ ∑ i ∈ s, pw S c M i := by
  have : pw S c M i₀ = 1 := by unfold pw; rw [hmax, sub_self, mul_zero, exp_zero]
  calc (1 : ℝ) = pw S c M i₀ := this.symm
    _ ≤ ∑ i ∈ s, pw S c M i :=
        single_le_sum (fun i _ => (pw_pos S c M i).le) h₀

/-- Subtracting the maximum does not change the normalized weights. -/
theorem pw_normalized_eq_softmax (i : ι) (hs : s.Nonempty) :
    pw S c M i / ∑ j ∈ s, pw S c M j = exp (c * S i) / ∑ j ∈ s, exp (c * S j) := by
  unfold pw
  have hfac : ∀ j, exp (c * (S j - M)) = exp (c * S j) * exp (-(c * M)) := by
    intro j; rw [← exp_add]; ring_nf
  simp only [hfac]
  rw [← sum_mul]
  have hpos : 0 < ∑ j ∈ s, exp (c * S j) := sum_pos (fun j _ => exp_pos _) hs
  field_simp

end Weights

section InfoNCE

variable {κ : Type*} (C : Finset κ) (a : κ → ℝ) (ℓ : κ)

/-- InfoNCE loss for one labelled frame: logits a_c = sim(q, g_c)/τ, positive cell ℓ. -/
noncomputable def infoNCE : ℝ := -log (exp (a ℓ) / ∑ c ∈ C, exp (a c))

theorem infoNCE_eq_lse (hℓ : ℓ ∈ C) :
    infoNCE C a ℓ = log (∑ c ∈ C, exp (a c)) - a ℓ := by
  unfold infoNCE
  have hpos : 0 < ∑ c ∈ C, exp (a c) := sum_pos (fun c _ => exp_pos _) ⟨ℓ, hℓ⟩
  rw [log_div (exp_pos _).ne' hpos.ne', log_exp]; ring

theorem infoNCE_nonneg (hℓ : ℓ ∈ C) : 0 ≤ infoNCE C a ℓ := by
  rw [infoNCE_eq_lse C a ℓ hℓ, sub_nonneg]
  have : exp (a ℓ) ≤ ∑ c ∈ C, exp (a c) :=
    single_le_sum (fun c _ => (exp_pos (a c)).le) hℓ
  calc a ℓ = log (exp (a ℓ)) := (log_exp _).symm
    _ ≤ log (∑ c ∈ C, exp (a c)) := log_le_log (exp_pos _) this

/-- If the labelled cell has the highest logit, the loss is at most log |C|. -/
theorem infoNCE_le_log_card (hℓ : ℓ ∈ C) (hmax : ∀ c ∈ C, a c ≤ a ℓ) :
    infoNCE C a ℓ ≤ log C.card := by
  rw [infoNCE_eq_lse C a ℓ hℓ]
  have hpos : 0 < ∑ c ∈ C, exp (a c) := sum_pos (fun c _ => exp_pos _) ⟨ℓ, hℓ⟩
  have hle : ∑ c ∈ C, exp (a c) ≤ C.card * exp (a ℓ) := by
    calc ∑ c ∈ C, exp (a c) ≤ ∑ _c ∈ C, exp (a ℓ) :=
          sum_le_sum (fun c hc => exp_le_exp.mpr (hmax c hc))
      _ = C.card * exp (a ℓ) := by rw [sum_const, nsmul_eq_mul]
  have hcard : (0 : ℝ) < C.card := by exact_mod_cast card_pos.mpr ⟨ℓ, hℓ⟩
  have := log_le_log hpos hle
  rw [log_mul hcard.ne' (exp_pos _).ne', log_exp] at this
  linarith

/-- The full adapter objective (mean loss plus the ridge term to the identity) is ≥ 0. -/
theorem adapter_objective_nonneg {n : ℕ} (losses : Fin n → ℝ) (hl : ∀ i, 0 ≤ losses i)
    (reg lam : ℝ) (hreg : 0 ≤ reg) (hlam : 0 ≤ lam) :
    0 ≤ (∑ i, losses i) / n + 0.01 * lam * reg := by
  have h1 : 0 ≤ (∑ i, losses i) / n := div_nonneg (sum_nonneg fun i _ => hl i) (by positivity)
  have h2 : 0 ≤ 0.01 * lam * reg := by positivity
  linarith

end InfoNCE

/-- C15's null rule: θ = max(40, 2M) with M the largest null inlier count (≥ 0)
is above every null value, so no development null registration would be accepted. -/
theorem c15_rule_rejects_null {x M : ℝ} (hx : x ≤ M) (hM : 0 ≤ M) :
    x < max 40 (2 * M) := by
  rcases lt_or_eq_of_le hM with hpos | hzero
  · exact lt_of_lt_of_le (by linarith) (le_max_right _ _)
  · subst hzero; exact lt_of_lt_of_le (by linarith) (le_max_left _ _)

/-- AMCL's injected share ρ = clip(1 - w_fast/w_slow, 0, 0.25) is a valid fraction. -/
theorem amcl_share_mem (r : ℝ) : 0 ≤ max 0 (min (1 - r) 0.25) ∧ max 0 (min (1 - r) 0.25) ≤ 0.25 := by
  constructor
  · exact le_max_left _ _
  · apply max_le (by norm_num) (min_le_right _ _)

end PaperMath
