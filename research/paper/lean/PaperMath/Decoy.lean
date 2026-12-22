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

/-! ### Photos that depend on one another

Neighbouring photos of a flight share ground, so whether they are matched wrongly is not independent. At a threshold fixed in
advance this does not matter for the average: expectation is linear. `I` are the photos whose place was not found, `X i` and
`D i` the inlier counts of photo `i` and of its mirror image. Nothing is assumed about how different photos depend on one another.
-/

open MeasureTheory in
/-- If each wrongly placed photo wins with a count of at least `t` no more often than its mirror image does, the expected number of
false accepts at `t` is at most the expected number of wins of the mirror images at `t`, for any dependence between photos. -/
theorem decoy_expect_le {Ω ι : Type*} [MeasurableSpace Ω] (μ : Measure Ω) (I : Finset ι) (X D : ι → Ω → ℕ)
    (hX : ∀ i ∈ I, Measurable (X i)) (hD : ∀ i ∈ I, Measurable (D i)) (t : ℕ)
    (h : ∀ i ∈ I, μ {ω | D i ω < X i ω ∧ t ≤ X i ω} ≤ μ {ω | X i ω < D i ω ∧ t ≤ D i ω}) :
    ∫⁻ ω, ((I.filter fun i => D i ω < X i ω ∧ t ≤ X i ω).card : ENNReal) ∂μ
      ≤ ∫⁻ ω, ((I.filter fun i => X i ω < D i ω ∧ t ≤ D i ω).card : ENNReal) ∂μ := by
  have key : ∀ (U V : ι → Ω → ℕ), (∀ i ∈ I, Measurable (U i)) → (∀ i ∈ I, Measurable (V i)) →
      ∫⁻ ω, ((I.filter fun i => V i ω < U i ω ∧ t ≤ U i ω).card : ENNReal) ∂μ
        = ∑ i ∈ I, μ {ω | V i ω < U i ω ∧ t ≤ U i ω} := by
    intro U V hU hV
    have m : ∀ i ∈ I, MeasurableSet {ω | V i ω < U i ω ∧ t ≤ U i ω} := fun i hi =>
      (measurableSet_lt (hV i hi) (hU i hi)).inter (measurableSet_le measurable_const (hU i hi))
    have e : ∀ ω, ((I.filter fun i => V i ω < U i ω ∧ t ≤ U i ω).card : ENNReal)
        = ∑ i ∈ I, Set.indicator {ω | V i ω < U i ω ∧ t ≤ U i ω} (fun _ => (1 : ENNReal)) ω := by
      intro ω
      rw [Finset.card_filter]
      push_cast
      refine Finset.sum_congr rfl fun i _ => ?_
      by_cases c : V i ω < U i ω ∧ t ≤ U i ω
      · simp [Set.indicator, c]
      · simp [Set.indicator, c]
    simp_rw [e]
    rw [lintegral_finsetSum I (fun i hi => measurable_const.indicator (m i hi))]
    refine Finset.sum_congr rfl fun i hi => ?_
    rw [lintegral_indicator (m i hi)]
    simp
  rw [key X D hX hD, key D X hD hX]
  exact Finset.sum_le_sum h

open MeasureTheory in
/-- Exchangeable copies satisfy the assumption, with equality: a photo and its mirror image whose counts have the same joint law
in either order win equally often at every threshold. -/
theorem exchangeable_wins {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω) (X D : Ω → ℕ) (hX : Measurable X) (hD : Measurable D)
    (h : μ.map (fun ω => (X ω, D ω)) = μ.map (fun ω => (D ω, X ω))) (t : ℕ) :
    μ {ω | D ω < X ω ∧ t ≤ X ω} = μ {ω | X ω < D ω ∧ t ≤ D ω} := by
  have m : MeasurableSet {p : ℕ × ℕ | p.2 < p.1 ∧ t ≤ p.1} := (Set.to_countable _).measurableSet
  have a := Measure.map_apply (μ := μ) (hX.prodMk hD) m
  have b := Measure.map_apply (μ := μ) (hD.prodMk hX) m
  rw [h] at a
  exact a.symm.trans b

open MeasureTheory in
/-- The same for real scores, which C30 needs: a photo's score is its inlier count, or, without a registration, `squash` of the margin
between the first and the second place of its search. -/
theorem exchangeable_wins_real {Ω : Type*} [MeasurableSpace Ω] (μ : Measure Ω) (X D : Ω → ℝ) (hX : Measurable X) (hD : Measurable D)
    (h : μ.map (fun ω => (X ω, D ω)) = μ.map (fun ω => (D ω, X ω))) (t : ℝ) :
    μ {ω | D ω < X ω ∧ t ≤ X ω} = μ {ω | X ω < D ω ∧ t ≤ D ω} := by
  have m : MeasurableSet {p : ℝ × ℝ | p.2 < p.1 ∧ t ≤ p.1} :=
    (measurableSet_lt measurable_snd measurable_fst).inter (measurableSet_le measurable_const measurable_fst)
  have a := Measure.map_apply (μ := μ) (hX.prodMk hD) m
  have b := Measure.map_apply (μ := μ) (hD.prodMk hX) m
  rw [h] at a
  exact a.symm.trans b

/-- The competition looks at thresholds of at least `c` only. That is the same as leaving out, before it starts, the photos for which neither
copy reaches `c`, a choice that does not look at which copy is which: at every `t ≥ c` both counts of the rule stay the same. -/
theorem floor_same_counts {ι : Type*} (I : Finset ι) (x d : ι → ℝ) {c t : ℝ} (h : c ≤ t) :
    (I.filter fun i => x i ≤ d i ∧ t ≤ d i) = ((I.filter fun i => c ≤ max (x i) (d i)).filter fun i => x i ≤ d i ∧ t ≤ d i) ∧
    (I.filter fun i => d i < x i ∧ t ≤ x i) = ((I.filter fun i => c ≤ max (x i) (d i)).filter fun i => d i < x i ∧ t ≤ x i) := by
  constructor <;> ext i <;> simp only [Finset.mem_filter] <;> constructor
  · rintro ⟨a, b, e⟩; exact ⟨⟨a, le_max_of_le_right (h.trans e)⟩, b, e⟩
  · rintro ⟨⟨a, _⟩, b, e⟩; exact ⟨a, b, e⟩
  · rintro ⟨a, b, e⟩; exact ⟨⟨a, le_max_of_le_left (h.trans e)⟩, b, e⟩
  · rintro ⟨⟨a, _⟩, b, e⟩; exact ⟨a, b, e⟩

/-- The margin as a score: `m / (1 + m)`. -/
noncomputable def squash (m : ℝ) : ℝ := m / (1 + m)

/-- It stays below 1, hence below every inlier count of a registration (at least 8). -/
theorem squash_lt_one (m : ℝ) (h : 0 ≤ m) : squash m < 1 := by
  unfold squash; rw [div_lt_one (by linarith)]; linarith

/-- It keeps the order of the margins. -/
theorem squash_lt_squash_iff (a b : ℝ) (ha : 0 ≤ a) (hb : 0 ≤ b) : squash a < squash b ↔ a < b := by
  unfold squash; rw [div_lt_div_iff₀ (by linarith) (by linarith)]; constructor <;> intro h <;> nlinarith

end PaperMath

#print axioms PaperMath.decoy_ratio
#print axioms PaperMath.decoy_ratio_le_one
#print axioms PaperMath.decoy_expect_le
#print axioms PaperMath.exchangeable_wins
#print axioms PaperMath.exchangeable_wins_real
#print axioms PaperMath.floor_same_counts
#print axioms PaperMath.squash_lt_one
#print axioms PaperMath.squash_lt_squash_iff
