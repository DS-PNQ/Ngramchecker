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

/-! ### C19: a coarse heading prior

The prior p is within E of the true heading t (circularly). C19 tries only the grid
hypotheses within E + 15° of p. -/

/-- The hypothesis nearest the truth (within 15°) is within E + 15° of the prior, so the
window always keeps it. -/
theorem prior_window_covers {t p E : ℝ} (hp : ∃ n : ℤ, |t - p - 360 * n| ≤ E) :
    ∃ j : Fin 12, (∃ m : ℤ, |t - 30 * j - 360 * m| ≤ 15) ∧
      (∃ m : ℤ, |p - 30 * j - 360 * m| ≤ E + 15) := by
  obtain ⟨n, hn⟩ := hp
  obtain ⟨j, m, hjm⟩ := exists_hyp_within_15 t
  refine ⟨j, ⟨m, hjm⟩, m - n, ?_⟩
  have hid : p - 30 * (j : ℝ) - 360 * ((m - n : ℤ) : ℝ)
      = (t - 30 * (j : ℝ) - 360 * m) - (t - p - 360 * n) := by push_cast; ring
  rw [hid]
  calc _ ≤ |t - 30 * (j : ℝ) - 360 * m| + |t - p - 360 * n| := abs_sub _ _
    _ ≤ 15 + E := add_le_add hjm hn
    _ = E + 15 := by ring

/-- Every hypothesis in the window is within 2E + 15° of the truth. -/
theorem prior_window_bound {t p h E : ℝ} (hp : ∃ n : ℤ, |t - p - 360 * n| ≤ E)
    (hh : ∃ m : ℤ, |p - h - 360 * m| ≤ E + 15) :
    ∃ m : ℤ, |t - h - 360 * m| ≤ 2 * E + 15 := by
  obtain ⟨n, hn⟩ := hp
  obtain ⟨m, hm⟩ := hh
  refine ⟨n + m, ?_⟩
  have hid : t - h - 360 * ((n + m : ℤ) : ℝ) = (t - p - 360 * n) + (p - h - 360 * m) := by
    push_cast; ring
  rw [hid]
  calc _ ≤ |t - p - 360 * (n : ℝ)| + |p - h - 360 * (m : ℝ)| := abs_add_le _ _
    _ ≤ E + (E + 15) := add_le_add hn hm
    _ = 2 * E + 15 := by ring

/-- With the pre-registered E = 30°, the window is 45° and every hypothesis tried is within
75° of the truth, so none is a reversed or a C18-type (≥ 90°) hypothesis. -/
theorem prior_excludes_far {t p h : ℝ} (hp : ∃ n : ℤ, |t - p - 360 * n| ≤ 30)
    (hh : ∃ m : ℤ, |p - h - 360 * m| ≤ 45) :
    ¬ ∀ m : ℤ, 90 ≤ |t - h - 360 * m| := by
  intro hfar
  obtain ⟨m, hm⟩ := prior_window_bound (E := 30) hp (by norm_num; exact hh)
  have := hfar m
  linarith

/-- Two grid headings 30k, 30k' (k, k' integers, any representatives) both within 45° of the
prior are at most 3 steps apart, so a 45° window holds at most four grid headings. -/
theorem prior_window_span {p : ℝ} {k k' : ℤ} (hk : |p - 30 * k| ≤ 45) (hk' : |p - 30 * k'| ≤ 45) :
    |k - k'| ≤ 3 := by
  have h1 : |(30 : ℝ) * k - 30 * k'| ≤ 90 := by
    have hid : (30 : ℝ) * k - 30 * k' = (p - 30 * k') - (p - 30 * k) := by ring
    rw [hid]
    calc _ ≤ |p - 30 * (k' : ℝ)| + |p - 30 * (k : ℝ)| := abs_sub _ _
      _ ≤ 45 + 45 := add_le_add hk' hk
      _ = 90 := by norm_num
  have hid2 : (30 : ℝ) * k - 30 * k' = 30 * ((k - k' : ℤ) : ℝ) := by push_cast; ring
  rw [hid2, abs_mul, abs_of_pos (by norm_num : (0 : ℝ) < 30)] at h1
  have h2 : |((k - k' : ℤ) : ℝ)| ≤ 3 := by linarith
  have h3 : ((|k - k'| : ℤ) : ℝ) ≤ 3 := by rw [Int.cast_abs]; exact h2
  exact_mod_cast h3

end PaperMath
