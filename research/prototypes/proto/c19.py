"""C19, a coarse heading prior: shared pieces. See research/prereg_c19.md.

C17 searches all 12 heading hypotheses (0, 30, ..., 330 deg) for every test photo. C19 assumes a coarse heading
source, such as a magnetometer disturbed by motors, power lines or jamming hardware, whose error is bounded by
E_PRIOR. It is simulated: prior = logged yaw + calibrated mount offset + e, with e uniform in [-E_PRIOR, E_PRIOR],
drawn once per photo of the flight (seed 19), independently of the split.

Only hypotheses within WINDOW = E_PRIOR + 15 deg of the prior are tried. If |e| <= E_PRIOR, the hypothesis nearest the
true heading (at most 15 deg from it) is within E_PRIOR + 15 deg of the prior, so it is always in the window
(Lean: prior_window_covers), and every hypothesis tried is within 2 E_PRIOR + 15 = 75 deg of the logged heading
(Lean: prior_window_bound). The window holds 3 hypotheses, or 4 when the prior is exactly 15 deg from two grid
headings (Lean: prior_window_span); with a continuous prior, the second case has probability zero.

Everything else is C17's, with C17's frozen parameters (c17_params.json)."""
import numpy as np
import c17

E_PRIOR = 30.0
WINDOW = E_PRIOR + c17.HALF_SPACING
SEED = 19


def prior_headings(head, e_max=E_PRIOR, seed=SEED):
    """Simulated coarse heading for every photo of a flight: (prior, e), e uniform in [-e_max, e_max]."""
    e = np.random.default_rng(seed).uniform(-e_max, e_max, len(head))
    return (np.asarray(head, float) + e) % 360.0, e


def allowed(prior_k, window=WINDOW):
    """Boolean mask over c17.HYP: hypotheses within `window` degrees (circularly) of the prior."""
    return np.abs(c17.wrap(c17.HYP - prior_k)) <= window + 1e-9


def mask_rows(S, prior_k, window=WINDOW):
    """Copy of S (12, n) with the rows of hypotheses outside the window set to -inf. c17.pairs and the fallback's
    argmax then never select them."""
    S = np.array(S, float, copy=True)
    S[~allowed(prior_k, window)] = -np.inf
    return S


if __name__ == "__main__":                       # self-check, no data
    rng = np.random.default_rng(0)
    for _ in range(100000):
        h = rng.uniform(0, 360); p, e = prior_headings(np.array([h]), seed=int(rng.integers(1 << 30)))
        a = allowed(p[0]); j = int(np.argmin(np.abs(c17.wrap(c17.HYP - h))))
        assert a[j] and a.sum() in (3, 4), (h, p, a)
        assert np.all(np.abs(c17.wrap(c17.HYP[a] - h)) <= 2 * E_PRIOR + c17.HALF_SPACING + 1e-6)
    print("ok: the nearest hypothesis is always in the window; 3 or 4 hypotheses; all within 75 deg of the truth")
