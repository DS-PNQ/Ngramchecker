/-
  C22 camera self-calibration (research/prereg_c22.md): the field-of-view update.
  A registration of a photo warped with field of view f returns a scale s (map size / warped size).
  The update is f' = 2 arctan (s tan (f/2)); it multiplies the ground footprint half-width h tan(f/2) by s
  and leaves f unchanged when s = 1. Angles are in radians here.
-/
import Mathlib

namespace PaperMath.Calib

/-- The updated half-angle has tangent s · tan(f/2). -/
theorem fov_update (s f : ℝ) :
    Real.tan ((2 * Real.arctan (s * Real.tan (f / 2))) / 2) = s * Real.tan (f / 2) := by
  have : (2 * Real.arctan (s * Real.tan (f / 2))) / 2 = Real.arctan (s * Real.tan (f / 2)) := by ring
  rw [this, Real.tan_arctan]

/-- The footprint half-width at height h scales by s. -/
theorem footprint_scales (h s f : ℝ) :
    h * Real.tan ((2 * Real.arctan (s * Real.tan (f / 2))) / 2) = s * (h * Real.tan (f / 2)) := by
  rw [fov_update]; ring

/-- A registration at the right scale (s = 1) leaves a field of view in (-π, π) unchanged. -/
theorem fov_fixed (f : ℝ) (h1 : -Real.pi < f) (h2 : f < Real.pi) :
    2 * Real.arctan (1 * Real.tan (f / 2)) = f := by
  rw [one_mul, Real.arctan_tan] <;> linarith

/-- The footprint ratio used by C22's primary test: tan(f/2) / tan(f_GT/2) = s when f is f_GT updated by s
    (and tan(f_GT/2) ≠ 0). -/
theorem footprint_ratio (s g : ℝ) (hg : Real.tan (g / 2) ≠ 0) :
    Real.tan ((2 * Real.arctan (s * Real.tan (g / 2))) / 2) / Real.tan (g / 2) = s := by
  rw [fov_update]; field_simp

end PaperMath.Calib

#print axioms PaperMath.Calib.fov_update
#print axioms PaperMath.Calib.fov_fixed
#print axioms PaperMath.Calib.footprint_ratio
