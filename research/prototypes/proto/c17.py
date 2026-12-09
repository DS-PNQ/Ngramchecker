"""C17, heading search: shared pieces. See research/prereg_c17.md.

C16 orthorectifies every test photo with its logged yaw (plus a calibrated mount offset). C17 does not read the
yaw of a test photo. Pitch, roll and height still come from the log (IMU and barometer).

  retrieval   query descriptors at 12 heading hypotheses (0, 30, ..., 330 deg); a map cell scores the best of
              the 12; candidates are (place, heading) pairs ranked by score, 10 per pass as in C16.
  stage 1     register the photo warped with the hypothesis heading; geometric gate widened in rotation by
              the matcher's heading tolerance tau (amendment 1, from development data); inliers >= the threshold.
  stage 2     re-warp the photo with the heading corrected by the stage-1 rotation and register again at +-100 m
              around the stage-1 position, with C16's gate unchanged; inliers >= the same threshold.
  accepted    both stages pass. The position and the heading come from stage 2.

Training photos (and the sequential system that labels them) keep their logged yaw: they play the role of
ContinuLoc's posed training images."""
import math
import numpy as np, cv2
import fine as F, uavloc_utils as U, c16

HYP = np.arange(12) * 30.0          # heading hypotheses (deg)
HALF_SPACING = 15.0                  # the nearest hypothesis is at most this far from the true heading
TOP_ROT = 3                          # rotations per place (as pre-registered; amendment 1 sets m from D2 at freezing)
N_PEAKS = 10                         # places considered (peaks of the best-of-12 score, >= 400 m apart)
CONFIRM_R = 100.0                    # stage-2 search radius (C16's refinement radius)


def wrap(a):
    """Angle difference in (-180, 180]."""
    return (np.asarray(a, float) + 180.0) % 360.0 - 180.0


def corrected(h_hyp, rot, sign):
    """Heading estimate from a registration made at h_hyp that returned rotation rot, given
    rot ~ sign * (h_hyp - h_true)  (sign measured on development photos, D1)."""
    return float((h_hyp - sign * rot) % 360.0)


def wide_gate(gate, extra=HALF_SPACING):
    return dict(rot=float(gate["rot"]) + extra, lnscale=tuple(gate["lnscale"]))


def peaks(score, centers, k_max, sep=400.0):
    out = []
    for j in np.argsort(score)[::-1]:
        c = centers[j]
        if all(np.hypot(*(c - centers[o])) > sep for o in out):
            out.append(j)
        if len(out) == k_max:
            break
    return out


def pairs(S, centers, n_pairs, n_peaks=N_PEAKS, top_rot=TOP_ROT):
    """S: (12, cells) scores of one photo. Returns up to n_pairs (cell, hypothesis index) ranked by score, from the
    n_peaks best places (best-of-12 score, >= 400 m apart) and their top_rot rotations each."""
    best = S.max(0)
    pk = peaks(best, centers, n_peaks)
    cand = [(float(S[j, c]), c, j) for c in pk for j in np.argsort(S[:, c])[::-1][:top_rot]]
    cand.sort(key=lambda x: -x[0])
    return [(c, j) for _, c, j in cand[:n_pairs]], pk


def collect_gate(gate):
    """Development collection (amendment 1): stage 2 runs for any rotation, within the scale gate."""
    return dict(rot=180.0, lnscale=tuple(gate["lnscale"]))


def two_stage_map(M, ph, alt, h_hyp, hfov, gm, ce, cn, search, pitch, roll, gate, sign, thr=None, gate1=None):
    """Stage 1 at (ce, cn) +- search with heading h_hyp; stage 2 (if stage 1 passes gate1, and reaches thr
    when thr is given) at the stage-1 position +- CONFIRM_R with the corrected heading and C16's gate.
    Returns dict(r1, g1, h1, r2, g2, h2); r* are register_raw results (or None), g* gated inlier counts."""
    out = dict(r1=None, g1=0, h1=None, r2=None, g2=0, h2=None)
    r1 = c16.register_raw(M, ph, alt, h_hyp, hfov, gm, ce, cn, search, pitch, roll)
    out["r1"] = r1
    if r1 is None:
        return out
    g1 = c16.gated(r1[2], r1[3], r1[4], gate1 if gate1 is not None else wide_gate(gate))
    out["g1"] = g1
    if g1 == 0 or (thr is not None and g1 < thr):
        return out
    h1 = corrected(h_hyp, r1[3], sign); out["h1"] = h1
    r2 = c16.register_raw(M, ph, alt, h1, hfov, gm, r1[0], r1[1], CONFIRM_R, pitch, roll)
    out["r2"] = r2
    if r2 is None:
        return out
    out["g2"] = c16.gated(r2[2], r2[3], r2[4], gate)
    out["h2"] = corrected(h1, r2[3], sign)
    return out


def pair_raw(M, photo_k, alt_k, head_k, photo_j, alt_j, head_j, hfov, pitch_k, roll_k, pitch_j, roll_j,
             foot=480.0, search=200.0):
    """Photo-to-photo registration (p_d2d.register_pair) without its gate, with an explicit heading for photo k:
    (east offset, north offset, inliers, rot, scale) of k's nadir relative to j's, or None."""
    px = M.px; side = foot + 2 * search; gsd = side / px
    q = F.warp_ground(photo_k, alt_k, head_k, hfov, foot, gsd, pitch_k, roll_k)
    canvas = np.zeros((px, px, 3), np.uint8); o = (px - q.shape[0]) // 2
    canvas[o:o + q.shape[0], o:o + q.shape[1]] = q
    r = F.warp_ground(photo_j, alt_j, head_j, hfov, side, gsd, pitch_j, roll_j)[:px, :px]
    pa, pb, _ = M(canvas, r)
    if len(pa) < c16.MIN_MATCH:
        return None
    A, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=4.0, maxIters=10000, confidence=0.9999)
    if A is None:
        return None
    s = math.hypot(A[0, 0], A[1, 0]); rot = math.degrees(math.atan2(A[1, 0], A[0, 0]))
    c = (px - 1) / 2.0
    u, v = A @ np.array([o + (q.shape[1] - 1) / 2.0, o + (q.shape[0] - 1) / 2.0, 1.0])
    return (u - c) * gsd, -(v - c) * gsd, int(inl.sum()), rot, s


def two_stage_pair(M, k_args, j_args, h_hyp, hfov, sign, thr=None, gate1=None):
    """Photo-to-photo two-stage check. k_args = (photo, alt, pitch, roll) of the photo without heading;
    j_args = (photo, alt, head, pitch, roll) of the training photo. Stage 1 gate: C15's fallback gate widened by
    tau (amendment 1; gate1); stage 2: C15's fallback gate (rot 15) at the corrected heading."""
    pk_, ak, tk, rk = k_args; pj, aj, hj, tj, rj = j_args
    out = dict(r1=None, g1=0, h1=None, r2=None, g2=0, h2=None)
    r1 = pair_raw(M, pk_, ak, h_hyp, pj, aj, hj, hfov, tk, rk, tj, rj)
    out["r1"] = r1
    if r1 is None:
        return out
    g1 = c16.gated(r1[2], r1[3], r1[4], gate1 if gate1 is not None else wide_gate(c16.OLD_GATE))
    out["g1"] = g1
    if g1 == 0 or (thr is not None and g1 < thr):
        return out
    h1 = corrected(h_hyp, r1[3], sign); out["h1"] = h1
    r2 = pair_raw(M, pk_, ak, h1, pj, aj, hj, hfov, tk, rk, tj, rj)
    out["r2"] = r2
    if r2 is None:
        return out
    out["g2"] = c16.gated(r2[2], r2[3], r2[4], c16.OLD_GATE)
    out["h2"] = corrected(h1, r2[3], sign)
    return out


def stat(res):
    """Null statistic of one two-stage check: the smaller of the two gated counts (0 if stage 2 never ran)."""
    return int(min(res["g1"], res["g2"])) if res["r2"] is not None else 0


def stat_raw(r1, r2, gate1, gate2):
    """The same statistic recomputed from raw development records for a given stage-1 gate (amendment 1)."""
    if r1 is None or r2 is None:
        return 0
    g1 = c16.gated(r1[2], r1[3], r1[4], gate1)
    return 0 if g1 == 0 else int(min(g1, c16.gated(r2[2], r2[3], r2[4], gate2)))


def load_rot(FL, mu, W):
    """Whitened rotation-search descriptors (T, 12, D) of a flight."""
    Qr = np.load(f"cache/q{FL}_rot12.npy")
    T, H, D = Qr.shape
    return U.apply_whitening(Qr.reshape(T * H, D), mu, W).reshape(T, H, -1)
