"""C16, error-controlled verification: shared pieces.

C15 accepts a registration when its inlier count reaches max(40, 2 x the largest count seen at 96 known-wrong
places). That threshold is set by one sample and a loose geometric gate (scale 0.85-1.18, rotation +-15 deg).
C16 keeps the matcher and the registration, and changes only the acceptance rule:
  1. a geometric gate calibrated on GT-free positives (registrations of training photos near their self-label);
  2. an inlier threshold from a fitted tail model of the null (hard negatives: look-alike places far from the
     self-label), set so that the chance of accepting any wrong place for a photo is at most ALPHA
     (Bonferroni over the registrations a photo may try).
No ground truth and no test photo is used to set anything. See research/prereg_c16.md."""
import math
import numpy as np, cv2
from scipy import stats
import fine as F, uavloc_utils as U

ALPHA = 0.01          # per-photo false-accept budget
MIN_MATCH = 8         # matcher output below this: no registration (as in C15)
FLOOR = 30            # smallest threshold the tail model may return
OLD_GATE = dict(rot=15.0, lnscale=(math.log(0.85), math.log(1.18)))


def dev_pool(fk, T):
    """Labelled photos that are training photos in BOTH splits (same-area: k % 5 != 2; cross-area: k < 0.8 T)."""
    return np.array([k for k in fk if k % 5 != 2 and k < int(0.8 * T)], int)


def register_raw(matcher, photo, alt, heading, hfov, gmap, e_hat, n_hat, search_m, pitch, roll, foot_m=480.0, ransac_px=4.0):
    """fine.register without its gate: (e, n, inliers, rot_deg, scale) of the camera nadir, or None when the matcher
    returns fewer than MIN_MATCH matches or RANSAC finds no model. Same rendering and RANSAC as fine.register."""
    side = foot_m + 2 * search_m
    px = matcher.px
    gsd = side / px
    q = F.warp_ground(photo, alt, heading, hfov, foot_m, gsd, pitch, roll)
    canvas = np.zeros((px, px, 3), np.uint8)
    o = (px - q.shape[0]) // 2
    canvas[o:o + q.shape[0], o:o + q.shape[1]] = q
    r = U.crop_north_up(gmap, e_hat, n_hat, side, px)
    pa, pb, _ = matcher(canvas, r)
    if len(pa) < MIN_MATCH:
        return None
    M, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=ransac_px,
                                         maxIters=10000, confidence=0.9999)
    if M is None:
        return None
    n_in = int(inl.sum())
    scale = math.hypot(M[0, 0], M[1, 0]); rot = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    c = (px - 1) / 2.0
    u, v = M @ np.array([o + (q.shape[1] - 1) / 2.0, o + (q.shape[0] - 1) / 2.0, 1.0])
    return e_hat + (u - c) * gsd, n_hat - (v - c) * gsd, n_in, rot, scale


def gated(n_in, rot, scale, gate):
    """Inlier count if the registration passes the gate (and has >= MIN_MATCH inliers), else 0."""
    if n_in is None or n_in < MIN_MATCH:
        return 0
    lo, hi = gate["lnscale"]
    if abs(rot) > gate["rot"] or not (lo <= math.log(scale) <= hi):
        return 0
    return int(n_in)


def tail_threshold(null_vals, alpha_reg, pooled_excess=None, model="exp", floor=FLOOR):
    """Smallest integer theta with (upper-bound) P(gated null inliers >= theta) <= alpha_reg.
    P(X >= theta) = p * S(theta), p = pass rate (Clopper-Pearson 95% upper bound),
    S = exponential tail of the excess over MIN_MATCH (95% upper bound on its mean) or, model='pareto',
    a Pareto tail with a 95% lower bound on its index. Fewer than 5 passes: the tail shape comes from pooled_excess."""
    x = np.asarray(null_vals, float); n = len(x); pas = x[x > 0]; m = len(pas)
    p_u = 1.0 if m == n else float(stats.beta.ppf(0.95, m + 1, n - m))
    if model == "c15_rule":                     # amendment 2: tail model failed its held-out check
        return int(max(40, 2 * (x.max() if n else 0))), dict(n=n, m=m, p_u=p_u, model=model, shape=None, pooled=False)
    if p_u <= alpha_reg:
        return floor, dict(n=n, m=m, p_u=p_u, model=model, shape=None, pooled=False)
    tail = pas if m >= 5 else np.asarray(pooled_excess if pooled_excess is not None else [], float)
    pooled = m < 5
    k = len(tail)
    if k < 5:                                   # amendment 1: no tail to fit, even pooled -> C15's rule on this null
        return int(max(40, 2 * (x.max() if n else 0))), dict(n=n, m=m, p_u=p_u, model="c15_rule", shape=None, pooled=True)
    if model == "exp":
        s = float(np.sum(tail - MIN_MATCH))
        mu_u = 2 * s / stats.chi2.ppf(0.05, 2 * k)
        theta = MIN_MATCH + mu_u * math.log(p_u / alpha_reg)
        shape = mu_u
    else:
        s = float(np.sum(np.log(tail / MIN_MATCH)))
        beta_l = stats.chi2.ppf(0.05, 2 * k) / (2 * s)
        theta = MIN_MATCH * (p_u / alpha_reg) ** (1.0 / beta_l)
        shape = beta_l
    return int(max(floor, math.ceil(theta))), dict(n=n, m=m, p_u=p_u, model=model, shape=float(shape), pooled=pooled)


def point_threshold(null_vals, alpha_reg, model="exp"):
    """Same tail model with point estimates (no confidence bounds), for the calibration check."""
    x = np.asarray(null_vals, float); n = len(x); pas = x[x > 0]; m = len(pas)
    if m < 5:
        return None
    p = m / n
    if p <= alpha_reg:
        return MIN_MATCH
    if model == "exp":
        return MIN_MATCH + float(np.mean(pas - MIN_MATCH)) * math.log(p / alpha_reg)
    return MIN_MATCH * (p / alpha_reg) ** (1.0 / (m / float(np.sum(np.log(pas / MIN_MATCH)))))
