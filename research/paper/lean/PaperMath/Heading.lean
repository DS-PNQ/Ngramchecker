/-
  Heading search (C17) and the wrong-heading null (C18).

  Angles are in degrees. "The circular distance between a and b is at least D" is written
  ∀ m : ℤ, D ≤ |a - b - 360 m|, which avoids choosing a representative.
  A registration "recovers the true alignment" when its rotation estimate equals the heading
  error up to a full turn and the frozen sign convention s ∈ {1, -1}:
      rot = s · (h - h_true - 360 m)  for some integer m.
-/
import Mathlib

namespace PaperMath

/-- N headings spaced 360/N apart: every heading is within 180/N of one of them. -/
theorem exists_hyp_near (N : ℕ) (hN : 0 < N) (h : ℝ) :
    ∃ j : Fin N, ∃ m : ℤ, |h - 360 / N * j - 360 * m| ≤ 180 / N := by
  have hNr : (0 : ℝ) < N := by exact_mod_cast hN
  set d : ℝ := 360 / N with hd
  have hdpos : 0 < d := by positivity
  set k : ℤ := round (h / d) with hk
  have hr : |h / d - k| ≤ 1 / 2 := abs_sub_round (h / d)
  have hNz : (0 : ℤ) < N := by exact_mod_cast hN
  set j : ℤ := k % N
  set m : ℤ := k / N
  have hj0 : 0 ≤ j := Int.emod_nonneg k hNz.ne'
  have hjN : j < N := Int.emod_lt_of_pos k hNz
  have hkjm : k = j + N * m := by have := Int.emod_add_mul_ediv k N; linarith
  refine ⟨⟨j.toNat, by omega⟩, m, ?_⟩
  have hjcast : ((j.toNat : ℕ) : ℝ) = (j : ℝ) := by
    have : ((j.toNat : ℕ) : ℤ) = j := Int.toNat_of_nonneg hj0
    exact_mod_cast this
  simp only [hjcast]
  have key : h - d * j - 360 * m = d * (h / d - k) := by
    have hk' : (k : ℝ) = j + N * m := by exact_mod_cast hkjm
    have hdN : d * (N : ℝ) = 360 := by rw [hd]; field_simp
    have hdk : d * (h / d - k) = h - d * k := by field_simp
    rw [hdk, hk', mul_add, ← mul_assoc, hdN]; ring
  rw [key, abs_mul, abs_of_pos hdpos]
  calc d * |h / d - k| ≤ d * (1 / 2) := by gcongr
    _ = 180 / N := by rw [hd]; ring

/-- C17's grid: 12 hypotheses 30° apart, so the nearest is within 15° of any heading. -/
theorem exists_hyp_within_15 (h : ℝ) :
    ∃ j : Fin 12, ∃ m : ℤ, |h - 30 * j - 360 * m| ≤ 15 := by
  obtain ⟨j, m, hjm⟩ := exists_hyp_near 12 (by norm_num) h
  refine ⟨j, m, ?_⟩
  norm_num at hjm ⊢
  exact hjm

/-- Stage-2 correction: if stage 1 recovered the true alignment exactly, the corrected
heading h_hyp - s·rot is the true heading (s² = 1). -/
theorem corrected_heading_exact {s hhyp htrue rot : ℝ} (hs : s * s = 1)
    (hrot : rot = s * (hhyp - htrue)) : hhyp - s * rot = htrue := by
  rw [hrot, ← mul_assoc, hs]; ring

/-- If stage 1's rotation is within its bound `b1`, the corrected heading is within `b1`
of the hypothesis: correction can move the heading by at most the stage-1 bound. -/
theorem correction_moves_at_most {s hhyp rot b1 : ℝ} (hs : s = 1 ∨ s = -1)
    (hb : |rot| ≤ b1) : |(hhyp - s * rot) - hhyp| ≤ b1 := by
  rcases hs with rfl | rfl <;> simpa [abs_neg] using hb

/-- C18's exclusion argument, for a hypothesis at circular distance ≥ D from the truth.
Stage 1 cannot be the true alignment, because that needs a rotation of ≥ D > b1. Stage 2
cannot either, because the corrected heading is still ≥ D - b1 > gate2 from the truth.
Hence any registration of such a hypothesis that passes the gates is a wrong match. -/
theorem c18_exclusion_gen {s h0 htrue rot1 rot2 b1 gate2 D : ℝ}
    (hs : s = 1 ∨ s = -1)
    (hfar : ∀ m : ℤ, D ≤ |h0 - htrue - 360 * m|)
    (hb : D - b1 > gate2) (hb1 : b1 < D)
    (h1 : |rot1| ≤ b1) (h2 : |rot2| ≤ gate2) :
    (¬ ∃ m : ℤ, rot1 = s * (h0 - htrue - 360 * m)) ∧
    (¬ ∃ m : ℤ, rot2 = s * ((h0 - s * rot1) - htrue - 360 * m)) := by
  have habs : ∀ x : ℝ, |s * x| = |x| := by
    intro x; rcases hs with rfl | rfl <;> simp
  constructor
  · rintro ⟨m, hm⟩
    have := hfar m
    rw [hm, habs] at h1
    linarith
  · rintro ⟨m, hm⟩
    rw [hm, habs] at h2
    have hsr : |s * rot1| = |rot1| := habs rot1
    have htri : |h0 - htrue - 360 * m| ≤ |h0 - s * rot1 - htrue - 360 * m| + |s * rot1| := by
      have : h0 - htrue - 360 * m = (h0 - s * rot1 - htrue - 360 * m) + s * rot1 := by ring
      rw [this]; exact abs_add_le _ _
    have := hfar m
    linarith

/-- The pre-registered case: hypotheses ≥ 90° from the (logged) heading. -/
theorem c18_exclusion {s h0 htrue rot1 rot2 b1 gate2 : ℝ}
    (hs : s = 1 ∨ s = -1)
    (hfar : ∀ m : ℤ, 90 ≤ |h0 - htrue - 360 * m|)
    (hb : 90 - b1 > gate2) (hb1 : b1 < 90)
    (h1 : |rot1| ≤ b1) (h2 : |rot2| ≤ gate2) :
    (¬ ∃ m : ℤ, rot1 = s * (h0 - htrue - 360 * m)) ∧
    (¬ ∃ m : ℤ, rot2 = s * ((h0 - s * rot1) - htrue - 360 * m)) :=
  c18_exclusion_gen hs hfar hb hb1 h1 h2

/-- If the logged heading h_log is itself off the truth by at most e (circularly), a
hypothesis ≥ 90° from h_log is ≥ 90 - e from the truth. -/
theorem far_from_truth {h0 hlog htrue e : ℝ}
    (hfar : ∀ m : ℤ, 90 ≤ |h0 - hlog - 360 * m|) (he : |hlog - htrue| ≤ e) :
    ∀ m : ℤ, 90 - e ≤ |h0 - htrue - 360 * m| := by
  intro m
  have h := hfar m
  have : |h0 - hlog - 360 * m| ≤ |h0 - htrue - 360 * m| + |hlog - htrue| := by
    have : h0 - hlog - 360 * m = (h0 - htrue - 360 * m) - (hlog - htrue) := by ring
    rw [this]; exact abs_sub _ _
  linarith

/-- The frozen C17 numbers: stage-1 bounds 24.4° / 28.6° and C16 gates 9.4° / 13.6°
(flights 04 / 01) satisfy the condition of `c18_exclusion`, and still do if the logged
heading is off by up to 56° (flight 04) or 47° (flight 01). -/
theorem c18_numbers :
    (90 - (24.4 : ℝ) > 9.4 ∧ (24.4 : ℝ) < 90) ∧ (90 - (28.6 : ℝ) > 13.6 ∧ (28.6 : ℝ) < 90) ∧
    ((90 - 56) - (24.4 : ℝ) > 9.4 ∧ (24.4 : ℝ) < 90 - 56) ∧
    ((90 - 47) - (28.6 : ℝ) > 13.6 ∧ (28.6 : ℝ) < 90 - 47) := by
  norm_num

/-- Raising a threshold can only remove acceptances (C18 keeps max(thr_C17, new)). -/
theorem raise_threshold_subset (stat : ℕ → ℝ) (t t' : ℝ) (h : t ≤ t') :
    {i | t' ≤ stat i} ⊆ {i | t ≤ stat i} := by
  intro i hi; exact le_trans h hi

end PaperMath
