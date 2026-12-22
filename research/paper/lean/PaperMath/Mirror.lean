import Mathlib.Analysis.Complex.Basic
import Mathlib.Analysis.Complex.Polynomial.Basic
import Mathlib.Analysis.Normed.Affine.AddTorsorBases
import Mathlib.LinearAlgebra.AffineSpace.FiniteDimensional

/-! C24: a mirrored photo as a decoy.

The plane is ℂ. A registration places the photo by an orientation-preserving similarity `z ↦ α z + β`. When the photo has been
flipped, the true correspondence with a flat map is orientation-reversing, `z ↦ γ conj z + δ`. The two agree within `ε` only in a
strip of width `2 ε / (‖α‖ + ‖γ‖)`; exact agreement happens on a line. So even at its own place a mirrored photo can be matched only
along one line of the scene. -/

open ComplexConjugate

namespace PaperMath

/-- The points at which the two maps agree within `ε` lie in a strip: along some unit direction `u` any two of them differ by at most
`2 ε / (‖α‖ + ‖γ‖)`. -/
theorem mirror_strip {α γ : ℂ} (hα : α ≠ 0) (hγ : γ ≠ 0) (β δ : ℂ) (ε : ℝ) :
    ∃ u : ℂ, ‖u‖ = 1 ∧ ∀ z₁ z₂ : ℂ, ‖(α * z₁ + β) - (γ * conj z₁ + δ)‖ ≤ ε →
      ‖(α * z₂ + β) - (γ * conj z₂ + δ)‖ ≤ ε →
      |((z₁ - z₂) * conj u).re| ≤ 2 * ε / (‖α‖ + ‖γ‖) := by
  have hα' : (‖α‖ : ℂ) ≠ 0 := by exact_mod_cast norm_ne_zero_iff.mpr hα
  have hγ' : (‖γ‖ : ℂ) ≠ 0 := by exact_mod_cast norm_ne_zero_iff.mpr hγ
  -- `u` turns the two maps into the same direction: `α u / ‖α‖ = - γ conj u / ‖γ‖`
  obtain ⟨u, hu⟩ := IsAlgClosed.exists_pow_nat_eq (-(γ / ‖γ‖) * (‖α‖ / α)) (n := 2) (by norm_num)
  have hun : ‖u‖ = 1 := by
    have h : ‖u‖ ^ 2 = 1 := by
      rw [← norm_pow, hu, norm_mul, norm_neg, norm_div, norm_div, Complex.norm_real, Complex.norm_real, norm_norm, norm_norm,
        div_self (norm_ne_zero_iff.mpr hγ), div_self (norm_ne_zero_iff.mpr hα), one_mul]
    nlinarith [norm_nonneg u]
  have huc : u * conj u = 1 := by
    rw [Complex.mul_conj, Complex.normSq_eq_norm_sq, hun]; norm_num
  have key : γ * conj u = -(‖γ‖ : ℂ) * (α * u / ‖α‖) := by
    have h1 : u ^ 2 * conj u = u := by rw [pow_two, mul_assoc, huc, mul_one]
    have h2 : α * u / ‖α‖ = -(γ / ‖γ‖) * conj u := by
      calc α * u / ‖α‖ = α * (u ^ 2 * conj u) / ‖α‖ := by rw [h1]
        _ = -(γ / ‖γ‖) * conj u := by rw [hu]; field_simp
    rw [h2]; field_simp
  refine ⟨u, hun, fun z₁ z₂ h₁ h₂ => ?_⟩
  set w := z₁ - z₂ with hw
  -- coordinates of `w` along `u`
  set c := w * conj u with hc
  have hwc : w = c * u := by rw [hc, mul_assoc, mul_comm (conj u), huc, mul_one]
  have hsplit : α * w - γ * conj w = (α * u / ‖α‖) * (‖α‖ * c + ‖γ‖ * conj c) := by
    rw [hwc, map_mul]
    calc α * (c * u) - γ * (conj c * conj u) = α * u * c - (γ * conj u) * conj c := by ring
      _ = (α * u / ‖α‖) * (‖α‖ * c + ‖γ‖ * conj c) := by rw [key]; field_simp; ring
  have hunit : ‖α * u / ‖α‖‖ = 1 := by
    rw [norm_div, norm_mul, hun, mul_one, Complex.norm_real, norm_norm, div_self (norm_ne_zero_iff.mpr hα)]
  have hle : ‖α * w - γ * conj w‖ ≤ 2 * ε := by
    have : α * w - γ * conj w = ((α * z₁ + β) - (γ * conj z₁ + δ)) - ((α * z₂ + β) - (γ * conj z₂ + δ)) := by
      rw [hw, map_sub]; ring
    rw [this]; calc _ ≤ _ := norm_sub_le _ _
      _ ≤ 2 * ε := by linarith
  have hre : (‖α‖ + ‖γ‖) * |c.re| ≤ ‖α * w - γ * conj w‖ := by
    rw [hsplit, norm_mul, hunit, one_mul]
    have h := Complex.abs_re_le_norm (‖α‖ * c + ‖γ‖ * conj c)
    have e : ((‖α‖ : ℂ) * c + ‖γ‖ * conj c).re = (‖α‖ + ‖γ‖) * c.re := by simp; ring
    rwa [e, abs_mul, abs_of_nonneg (by positivity)] at h
  have hpos : 0 < ‖α‖ + ‖γ‖ := by have := norm_pos_iff.mpr hα; positivity
  rw [le_div_iff₀ hpos]; linarith [hre, hle]

/-- Exact agreement: the points lie on one line. -/
theorem mirror_collinear {α γ : ℂ} (hα : α ≠ 0) (hγ : γ ≠ 0) (β δ : ℂ) :
    Collinear ℝ {z : ℂ | α * z + β = γ * conj z + δ} := by
  obtain ⟨u, hu, h⟩ := mirror_strip hα hγ β δ 0
  rcases Set.eq_empty_or_nonempty {z : ℂ | α * z + β = γ * conj z + δ} with h0 | ⟨p, hp⟩
  · rw [h0]; exact collinear_empty ℝ ℂ
  · rw [collinear_iff_of_mem hp]
    have huc : u * conj u = 1 := by rw [Complex.mul_conj, Complex.normSq_eq_norm_sq, hu]; norm_num
    refine ⟨Complex.I * u, fun z hz => ⟨((z - p) * conj u).im, ?_⟩⟩
    have hz' : ‖(α * z + β) - (γ * conj z + δ)‖ ≤ 0 := by rw [show α * z + β = γ * conj z + δ from hz, sub_self, norm_zero]
    have hp' : ‖(α * p + β) - (γ * conj p + δ)‖ ≤ 0 := by rw [show α * p + β = γ * conj p + δ from hp, sub_self, norm_zero]
    have hr : ((z - p) * conj u).re = 0 := by
      have := h z p hz' hp'; rw [mul_zero, zero_div] at this; exact abs_nonpos_iff.mp this
    have hc : (z - p) * conj u = (((z - p) * conj u).im : ℂ) * Complex.I := by
      apply Complex.ext <;> simp [hr]
    have : z - p = ((z - p) * conj u) * u := by rw [mul_assoc, mul_comm (conj u), huc, mul_one]
    rw [vadd_eq_add, Complex.real_smul, ← mul_assoc, ← hc, ← this, sub_add_cancel]

/-- The numbers of the registration: tolerance 4 px, both images at 680 / 832 m per px, scale at least 0.85: a strip under 3.6 m. -/
theorem mirror_strip_numbers {a : ℝ} (ha : 0.85 ≤ a) : 2 * 4 / (a + 1) * (680 / 832) < 3.6 := by
  have h : 2 * 4 / (a + 1) ≤ 2 * 4 / (0.85 + 1 : ℝ) := by gcongr
  calc 2 * 4 / (a + 1) * (680 / 832) ≤ 2 * 4 / (0.85 + 1 : ℝ) * (680 / 832) := by gcongr
    _ < 3.6 := by norm_num

end PaperMath
