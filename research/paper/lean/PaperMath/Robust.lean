/-
Error control by competition when a wrong photo beats its mirror image with probability at most ρ < 1, not only 1/2, with the threshold chosen
from the data. Photos are numbered 0, 1, ... by decreasing larger count. B is the set of photos in W that win. The rule looks at the first k
photos, k from the largest to the smallest, and stops at the first k that passes. `S k v` says that k passes when v of the first k photos win.
-/
import PaperMath.Decoy

open Finset

namespace PaperMath

/-- number of winners among the first k photos -/
def wins (B : Finset ℕ) (k : ℕ) : ℕ := (B ∩ range k).card

/-- winners over 1 + losers at the k where the rule stops, 0 if it never stops -/
noncomputable def stopped (S : ℕ → ℕ → Prop) [∀ k v, Decidable (S k v)] (B : Finset ℕ) : ℕ → ℝ
  | 0 => 0
  | k + 1 => if S (k + 1) (wins B (k + 1)) then (wins B (k + 1) : ℝ) / (1 + ((k + 1 : ℕ) : ℝ) - wins B (k + 1)) else stopped S B k

theorem wins_le (B : Finset ℕ) (k : ℕ) : wins B k ≤ k := by
  simpa [wins] using card_le_card (inter_subset_right : B ∩ range k ⊆ range k)

theorem stopped_congr (S : ℕ → ℕ → Prop) [∀ k v, Decidable (S k v)] (B : Finset ℕ) (k n : ℕ) (h : n ≤ k) :
    stopped S (B ∩ range k) n = stopped S B n := by
  have e : ∀ j ≤ k, wins (B ∩ range k) j = wins B j := by
    intro j hj
    unfold wins
    rw [inter_assoc, inter_eq_right.mpr (range_subset_range.mpr hj)]
  induction n with
  | zero => rfl
  | succ n ih => simp only [stopped, e (n + 1) h, ih (by omega)]

/-- the counting form of the supermartingale: over all sets of v winners in A -/
theorem stopped_count (S : ℕ → ℕ → Prop) [∀ k v, Decidable (S k v)] (n : ℕ) :
    ∀ A ⊆ range n, ∀ v, ∑ B ∈ powersetCard v A, stopped S B n ≤ (A.card.choose v : ℝ) * ((v : ℝ) / (((A.card - v : ℕ) : ℝ) + 1)) := by
  induction n with
  | zero =>
    intro A hA v
    simp only [stopped, sum_const_zero]; positivity
  | succ n ih =>
    intro A hA v
    have full : ∀ B ∈ powersetCard v A, wins B (n + 1) = v := by
      intro B hB
      obtain ⟨h1, h2⟩ := mem_powersetCard.mp hB
      unfold wins
      rw [inter_eq_left.mpr (h1.trans hA), h2]
    by_cases hs : S (n + 1) v
    · -- the rule stops here
      have hv : ∀ B ∈ powersetCard v A, stopped S B (n + 1) = (v : ℝ) / (1 + ((n + 1 : ℕ) : ℝ) - v) := by
        intro B hB; simp only [stopped, full B hB, hs, ite_true]
      rw [sum_congr rfl hv, sum_const, card_powersetCard, nsmul_eq_mul]
      by_cases hc : v ≤ A.card
      · have ha : A.card ≤ n + 1 := by simpa using card_le_card hA
        have h1 : (((A.card - v : ℕ) : ℝ)) = (A.card : ℝ) - v := by push_cast [Nat.cast_sub hc]; ring
        have h2 : (A.card : ℝ) ≤ ((n + 1 : ℕ) : ℝ) := by exact_mod_cast ha
        have h3 : (v : ℝ) ≤ A.card := by exact_mod_cast hc
        apply mul_le_mul_of_nonneg_left _ (by positivity)
        apply div_le_div_of_nonneg_left (by positivity) (by rw [h1]; linarith) (by rw [h1]; linarith)
      · rw [Nat.choose_eq_zero_of_lt (by omega)]; simp
    · have hv : ∀ B ∈ powersetCard v A, stopped S B (n + 1) = stopped S B n := by
        intro B hB; simp only [stopped, full B hB, hs, ite_false]
      rw [sum_congr rfl hv]
      by_cases hn : n ∈ A
      · -- photo n is free: split by its outcome
        obtain ⟨A', hA', rfl⟩ : ∃ A', n ∉ A' ∧ A = insert n A' := ⟨A.erase n, notMem_erase n A, (insert_erase hn).symm⟩
        have hsub : A' ⊆ range n := by
          intro x hx
          have := hA (mem_insert_of_mem hx)
          rw [mem_range] at this ⊢
          have : x ≠ n := fun h => hA' (h ▸ hx)
          omega
        have drop : ∀ B ⊆ A', stopped S (insert n B) n = stopped S B n := by
          intro B hB
          rw [← stopped_congr S (insert n B) n n le_rfl, ← stopped_congr S B n n le_rfl, insert_inter_of_notMem (by simp)]
        rw [card_insert_of_notMem hA']
        cases v with
        | zero =>
          have h0 := ih A' hsub 0
          simp only [powersetCard_zero, sum_singleton] at h0 ⊢
          simpa using h0
        | succ v =>
          rw [powersetCard_succ_insert hA', sum_union (by
            rw [disjoint_left]; intro B h1 h2
            obtain ⟨C, _, rfl⟩ := mem_image.mp h2
            exact hA' ((mem_powersetCard.mp h1).1 (mem_insert_self n C)))]
          rw [sum_image (by
            intro B hB C hC h
            have b : n ∉ B := fun h => hA' ((mem_powersetCard.mp hB).1 h)
            have c : n ∉ C := fun h => hA' ((mem_powersetCard.mp hC).1 h)
            rw [← erase_insert b, ← erase_insert c]; exact congrArg (fun D => D.erase n) h)]
          rw [sum_congr rfl (fun B hB => drop B (mem_powersetCard.mp hB).1)]
          have h1 := ih A' hsub (v + 1)
          have h2 := ih A' hsub v
          refine (add_le_add h1 h2).trans ?_
          set a := A'.card
          by_cases hva : v + 1 ≤ a
          · obtain ⟨r, hr⟩ : ∃ r, a = v + 1 + r := ⟨a - (v + 1), by omega⟩
            have k := Nat.choose_succ_right_eq a v                  -- C(a,v+1)(v+1) = C(a,v)(a-v)
            have e1 : a - (v + 1) = r := by omega
            have e2 : a - v = r + 1 := by omega
            have e3 : a + 1 - (v + 1) = r + 1 := by omega
            rw [e2] at k
            have k' : (a.choose (v + 1) : ℝ) * ((v : ℝ) + 1) = (a.choose v : ℝ) * ((r : ℝ) + 1) := by exact_mod_cast k
            rw [e1, e2, e3, Nat.choose_succ_succ]
            push_cast
            have r1 : (0 : ℝ) < (r : ℝ) + 1 := by positivity
            have r2 : (0 : ℝ) < (r : ℝ) + 1 + 1 := by positivity
            have x1 : (a.choose (v + 1) : ℝ) * (((v : ℝ) + 1) / ((r : ℝ) + 1)) = (a.choose v : ℝ) := by
              rw [← mul_div_assoc, k', mul_div_assoc, div_self r1.ne', mul_one]
            rw [x1]
            have x2 : (a.choose v : ℝ) + (a.choose v : ℝ) * ((v : ℝ) / ((r : ℝ) + 1 + 1))
                = ((a.choose v : ℝ) + (a.choose (v + 1) : ℝ)) * (((v : ℝ) + 1) / ((r : ℝ) + 1 + 1)) := by
              field_simp
              nlinarith [k']
            exact x2.le
          · have : a.choose (v + 1) = 0 := Nat.choose_eq_zero_of_lt (by omega)
            rw [this, Nat.choose_succ_succ, this]
            push_cast
            by_cases hva' : v ≤ a
            · have : a = v := by omega
              rw [this]; simp
            · rw [Nat.choose_eq_zero_of_lt (by omega : a < v)]; simp
      · exact ih A (by
          intro x hx
          have := hA hx
          rw [mem_range] at this ⊢
          have : x ≠ n := fun h => hn (h ▸ hx)
          omega) v

/-- independent photos of A that all win with probability ρ, the others never -/
theorem stopped_iid (S : ℕ → ℕ → Prop) [∀ k v, Decidable (S k v)] (n : ℕ) (A : Finset ℕ) (hA : A ⊆ range n) (ρ : ℝ) (h0 : 0 ≤ ρ) (h1 : ρ < 1) :
    ∑ B ∈ A.powerset, ρ ^ B.card * (1 - ρ) ^ (A.card - B.card) * stopped S B n ≤ ρ / (1 - ρ) := by
  have hq : 0 < 1 - ρ := by linarith
  rw [sum_powerset]
  calc ∑ v ∈ range (A.card + 1), ∑ B ∈ powersetCard v A, ρ ^ B.card * (1 - ρ) ^ (A.card - B.card) * stopped S B n
      = ∑ v ∈ range (A.card + 1), ρ ^ v * (1 - ρ) ^ (A.card - v) * ∑ B ∈ powersetCard v A, stopped S B n := by
        refine sum_congr rfl fun v _ => ?_
        rw [mul_sum]
        refine sum_congr rfl fun B hB => ?_
        rw [(mem_powersetCard.mp hB).2]
    _ ≤ ∑ v ∈ range (A.card + 1), ρ ^ v * (1 - ρ) ^ (A.card - v) * (A.card.choose v : ℝ) * ((v : ℝ) / (((A.card - v : ℕ) : ℝ) + 1)) := by
        refine sum_le_sum fun v _ => ?_
        rw [mul_assoc (ρ ^ v * (1 - ρ) ^ (A.card - v))]
        exact mul_le_mul_of_nonneg_left (stopped_count S n A hA v) (by positivity)
    _ = ρ / (1 - ρ) * (1 - ρ ^ A.card) := decoy_ratio A.card ρ (by linarith)
    _ ≤ ρ / (1 - ρ) := by
        have a : 0 ≤ ρ / (1 - ρ) := div_nonneg h0 hq.le
        have b : 0 ≤ ρ ^ A.card := pow_nonneg h0 _
        nlinarith

/-- the probability that exactly the photos of B win, when photo i wins with probability p i, independently -/
noncomputable def law (p : ℕ → ℝ) (n : ℕ) (B : Finset ℕ) : ℝ := (∏ i ∈ B, p i) * ∏ i ∈ range n \ B, (1 - p i)

/-- a law with p i = ρ (e i) is a mixture of laws in which a photo wins with probability ρ or never -/
theorem law_mixture (e : ℕ → ℝ) (ρ : ℝ) (n : ℕ) (f : Finset ℕ → ℝ) :
    ∑ B ∈ (range n).powerset, law (fun i => ρ * e i) n B * f B
      = ∑ A ∈ (range n).powerset, ((∏ i ∈ A, e i) * ∏ i ∈ range n \ A, (1 - e i)) * ∑ B ∈ A.powerset, ρ ^ B.card * (1 - ρ) ^ (A.card - B.card) * f B := by
  have expand : ∀ B ∈ (range n).powerset, law (fun i => ρ * e i) n B * f B
      = ∑ C ∈ (range n \ B).powerset, ((∏ i ∈ B ∪ C, e i) * ∏ i ∈ range n \ (B ∪ C), (1 - e i)) * (ρ ^ B.card * (1 - ρ) ^ ((B ∪ C).card - B.card) * f B) := by
    intro B hB
    have hB' := mem_powerset.mp hB
    have h : ∏ i ∈ range n \ B, (1 - ρ * e i) = ∑ C ∈ (range n \ B).powerset, (∏ i ∈ C, (1 - ρ) * e i) * ∏ i ∈ (range n \ B) \ C, (1 - e i) := by
      rw [← prod_add]; exact prod_congr rfl fun i _ => by ring
    unfold law
    rw [h, mul_sum, sum_mul]
    refine sum_congr rfl fun C hC => ?_
    have hd : Disjoint B C := by
      rw [disjoint_left]; intro i hi hc
      exact (mem_sdiff.mp (mem_powerset.mp hC hc)).2 hi
    rw [prod_union hd, card_union_of_disjoint hd, Nat.add_sub_cancel_left, prod_mul_distrib, prod_mul_distrib, prod_const, prod_const, sdiff_sdiff_left]
    ring
  rw [sum_congr rfl expand]
  simp only [mul_sum]
  rw [sum_sigma', sum_sigma']
  refine sum_nbij' (fun x => ⟨x.1 ∪ x.2, x.1⟩) (fun x => ⟨x.2, x.1 \ x.2⟩) ?_ ?_ ?_ ?_ ?_
  · rintro ⟨B, C⟩ h
    simp only [mem_sigma, mem_powerset] at h ⊢
    exact ⟨union_subset h.1 (h.2.trans sdiff_subset), subset_union_left⟩
  · rintro ⟨A, B⟩ h
    simp only [mem_sigma, mem_powerset] at h ⊢
    exact ⟨h.2.trans h.1, sdiff_subset_sdiff h.1 le_rfl⟩
  · rintro ⟨B, C⟩ h
    simp only [mem_sigma, mem_powerset] at h
    have hd : Disjoint B C := by
      rw [disjoint_left]; intro i hi hc
      exact (mem_sdiff.mp (h.2 hc)).2 hi
    simp [union_sdiff_cancel_left hd]
  · rintro ⟨A, B⟩ h
    simp only [mem_sigma, mem_powerset] at h
    simp [union_sdiff_of_subset h.2]
  · rintro ⟨B, C⟩ h
    rfl

/-- **Error control with imperfect decoys.** Photo i wins with probability p i ≤ ρ < 1, independently. Wherever the rule stops, the expected
number of winners over one plus the losers is at most ρ / (1 - ρ). -/
theorem stopped_le (S : ℕ → ℕ → Prop) [∀ k v, Decidable (S k v)] (n : ℕ) (p : ℕ → ℝ) (ρ : ℝ) (h0 : 0 < ρ) (h1 : ρ < 1) (hp : ∀ i, 0 ≤ p i ∧ p i ≤ ρ) :
    ∑ B ∈ (range n).powerset, law p n B * stopped S B n ≤ ρ / (1 - ρ) := by
  set e : ℕ → ℝ := fun i => p i / ρ
  have he : p = fun i => ρ * e i := by funext i; simp only [e]; field_simp
  have e0 : ∀ i, 0 ≤ e i := fun i => div_nonneg (hp i).1 h0.le
  have e1 : ∀ i, 0 ≤ 1 - e i := fun i => by have := (div_le_one h0).mpr (hp i).2; simp only [e]; linarith
  rw [he, law_mixture]
  calc _ ≤ ∑ A ∈ (range n).powerset, ((∏ i ∈ A, e i) * ∏ i ∈ range n \ A, (1 - e i)) * (ρ / (1 - ρ)) := by
        refine sum_le_sum fun A hA => mul_le_mul_of_nonneg_left (stopped_iid S n A (mem_powerset.mp hA) ρ h0.le h1) ?_
        exact mul_nonneg (prod_nonneg fun i _ => e0 i) (prod_nonneg fun i _ => e1 i)
    _ = ρ / (1 - ρ) := by
        rw [← sum_mul, ← prod_add]; simp

/-- the rule of the paper, seen from W. `T k`: some allowed threshold keeps exactly the first k photos of W. `a k v` and `d k v`: the photos and the
mirror images outside W that win at the smallest such threshold that passes with v winners (at any one of them if none passes). -/
def passes (q : ℝ) (a d : ℕ → ℕ → ℕ) (T : ℕ → Prop) (k v : ℕ) : Prop := T k ∧ 1 + ((k : ℝ) - v) + d k v ≤ q * ((v : ℝ) + a k v)

/-- share of the photos of W among the accepted ones at the threshold that the rule takes, 0 if it accepts nothing -/
noncomputable def share (q : ℝ) (a d : ℕ → ℕ → ℕ) (T : ℕ → Prop) [∀ k v, Decidable (passes q a d T k v)] (B : Finset ℕ) : ℕ → ℝ
  | 0 => 0
  | k + 1 => if passes q a d T (k + 1) (wins B (k + 1)) then (wins B (k + 1) : ℝ) / ((wins B (k + 1) : ℝ) + a (k + 1) (wins B (k + 1))) else share q a d T B k

theorem share_le (q : ℝ) (a d : ℕ → ℕ → ℕ) (T : ℕ → Prop) [∀ k v, Decidable (passes q a d T k v)] (B : Finset ℕ) (n : ℕ) :
    share q a d T B n ≤ q * stopped (passes q a d T) B n := by
  induction n with
  | zero => simp [share, stopped]
  | succ n ih =>
    simp only [share, stopped]
    split_ifs with h
    · obtain ⟨-, h⟩ := h
      have w : (wins B (n + 1) : ℝ) ≤ ((n + 1 : ℕ) : ℝ) := by exact_mod_cast wins_le B (n + 1)
      set v : ℝ := (wins B (n + 1) : ℝ)
      set k : ℝ := ((n + 1 : ℕ) : ℝ)
      have v0 : 0 ≤ v := by positivity
      have d0 : (0 : ℝ) ≤ d (n + 1) (wins B (n + 1)) := by positivity
      have hD : 0 < 1 + k - v := by linarith
      have hA : 0 < v + a (n + 1) (wins B (n + 1)) := by
        rcases (by positivity : 0 ≤ v + (a (n + 1) (wins B (n + 1)) : ℝ)).lt_or_eq with h' | h'
        · exact h'
        · rw [← h'] at h; linarith
      rw [← mul_div_assoc, div_le_div_iff₀ hA hD]
      nlinarith
    · exact ih

/-- **Proposition 1.** If every photo of W wins with probability at most ρ < 1, independently, the expected share of photos of W among the accepted
ones is at most q ρ / (1 - ρ); at ρ = 1/2 this is q. -/
theorem share_control (q : ℝ) (hq : 0 ≤ q) (a d : ℕ → ℕ → ℕ) (T : ℕ → Prop) [∀ k v, Decidable (passes q a d T k v)] (n : ℕ) (p : ℕ → ℝ) (ρ : ℝ) (h0 : 0 < ρ) (h1 : ρ < 1)
    (hp : ∀ i, 0 ≤ p i ∧ p i ≤ ρ) :
    ∑ B ∈ (range n).powerset, law p n B * share q a d T B n ≤ q * (ρ / (1 - ρ)) := by
  have hl : ∀ B, 0 ≤ law p n B := fun B => mul_nonneg (prod_nonneg fun i _ => (hp i).1) (prod_nonneg fun i _ => by have := (hp i).2; linarith)
  calc _ ≤ ∑ B ∈ (range n).powerset, q * (law p n B * stopped (passes q a d T) B n) := by
        refine sum_le_sum fun B _ => ?_
        have := mul_le_mul_of_nonneg_left (share_le q a d T B n) (hl B)
        linarith
    _ ≤ q * (ρ / (1 - ρ)) := by
        rw [← mul_sum]; exact mul_le_mul_of_nonneg_left (stopped_le _ n p ρ h0 h1 hp) hq

#print axioms PaperMath.stopped_le
#print axioms PaperMath.share_control

end PaperMath
