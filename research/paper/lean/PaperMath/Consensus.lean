import Mathlib

/-!
# A second pass that cannot tell a photo from its mirror image (C27)

In C27 the photos of a flight agree on a footprint width, and the photos without a good registration are processed again at
that width. The competition between a photo and its mirror image needs one property: exchanging the two copies of a photo
exchanges its two final counts and changes nothing else (the flip-sign property of the knockoff filter). It holds whenever
the settings of the second pass are computed from the unordered pairs of copies. The rule `L` that computes them and the
processing `f` of a copy are arbitrary here; in C27 `L` returns the width and the list of photos to process again.
-/

namespace PaperMath

variable {ι α β γ : Type*}

/-- The data with the two copies of the photos in `S` exchanged. -/
def exchange (S : Set ι) [DecidablePred (· ∈ S)] (p : ι → α × α) : ι → α × α :=
  fun i => if i ∈ S then (p i).swap else p i

/-- What the consensus sees of every photo: its two copies, without knowing which is which. -/
def unordered (p : ι → α × α) : ι → Sym2 α := fun i => s((p i).1, (p i).2)

/-- The second pass: settings from all unordered pairs, then the same processing of both copies of every photo. -/
def secondPass (L : (ι → Sym2 α) → β) (f : ι → β → α → γ) (p : ι → α × α) : ι → γ × γ :=
  fun i => (f i (L (unordered p)) (p i).1, f i (L (unordered p)) (p i).2)

theorem unordered_exchange (S : Set ι) [DecidablePred (· ∈ S)] (p : ι → α × α) :
    unordered (exchange S p) = unordered p := by
  funext i
  by_cases h : i ∈ S
  · simp only [unordered, exchange, h, ite_true, Prod.fst_swap, Prod.snd_swap]
    exact Sym2.eq_swap
  · simp only [unordered, exchange, h, ite_false]

/-- Exchanging copies before the second pass is the same as exchanging the results after it. -/
theorem secondPass_exchange (S : Set ι) [DecidablePred (· ∈ S)] (L : (ι → Sym2 α) → β) (f : ι → β → α → γ)
    (p : ι → α × α) : secondPass L f (exchange S p) = exchange S (secondPass L f p) := by
  funext i
  simp only [secondPass, unordered_exchange]
  by_cases h : i ∈ S
  · simp only [exchange, h, ite_true, Prod.fst_swap, Prod.snd_swap]
    rfl
  · simp only [exchange, h, ite_false]
    rfl

/-- The flip-sign property: the difference of the two counts changes its sign for the exchanged photos and for no other,
and the larger count stays the same. -/
theorem secondPass_flip (S : Set ι) [DecidablePred (· ∈ S)] (L : (ι → Sym2 α) → β) (f : ι → β → α → ℤ)
    (p : ι → α × α) (i : ι) :
    (secondPass L f (exchange S p) i).1 - (secondPass L f (exchange S p) i).2
        = (if i ∈ S then -1 else 1) * ((secondPass L f p i).1 - (secondPass L f p i).2)
      ∧ max (secondPass L f (exchange S p) i).1 (secondPass L f (exchange S p) i).2
        = max (secondPass L f p i).1 (secondPass L f p i).2 := by
  rw [secondPass_exchange]
  by_cases h : i ∈ S
  · have e : exchange S (secondPass L f p) i = (secondPass L f p i).swap := by
      simp only [exchange, h, ite_true]
    rw [e, ite_eq_left h, Prod.fst_swap, Prod.snd_swap]
    exact ⟨by ring, max_comm _ _⟩
  · have e : exchange S (secondPass L f p) i = secondPass L f p i := by
      simp only [exchange, h, ite_false]
    rw [e, ite_eq_right h]
    exact ⟨by ring, rfl⟩

/-- If exchanging the copies of the photos in `S` does not change the law of the data, it does not change the law of the
final counts either. -/
theorem secondPass_law (S : Set ι) [DecidablePred (· ∈ S)] (L : (ι → Sym2 α) → β) (f : ι → β → α → γ)
    (P : PMF (ι → α × α)) (h : P.map (exchange S) = P) :
    (P.map (secondPass L f)).map (exchange S) = P.map (secondPass L f) := by
  have e : exchange S ∘ secondPass L f = secondPass L f ∘ exchange S := by
    funext p
    exact (secondPass_exchange S L f p).symm
  rw [PMF.map_comp, e, ← PMF.map_comp, h]

end PaperMath

#print axioms PaperMath.secondPass_exchange
#print axioms PaperMath.secondPass_flip
#print axioms PaperMath.secondPass_law
