"""C25, registration when heading and footprint are unknown (research/prereg_c25.md): C17's two stages, correcting both.

  stage 1  the photo at the candidate's heading and footprint width L, against the map within +-RADIUS of the candidate
  stage 2  the photo at the heading and at the width that stage 1 found, within +-RADIUS of the stage-1 position
Both images are drawn at one resolution on a canvas of side DIAG L + 2 RADIUS (1.25 L is the diagonal of a 4:3 photo). Stage 2
has C15's generic gate (rotation 15 deg, scale 0.85-1.18). Stage 1 is wider by half a step of the search in heading (15 deg,
as in C17) and by a whole step in width (a factor 1.4): on development photos the search often preferred the neighbour of the
right width."""
import math
import numpy as np, cv2
import uavloc_utils as U, fine as F, c16, c17, scalefield as SF

RADIUS, DIAG = 100.0, 1.25
K_CAND, STOP = 5, 40                       # candidates per photo; a count of STOP ends the list, for a photo and for its mirror image alike
GATE = c16.OLD_GATE; step = math.log(SF.RATIO); SIGN = -1.0
GATE1 = dict(rot=c17.wide_gate(GATE)["rot"], lnscale=(GATE["lnscale"][0] - step, GATE["lnscale"][1] + step))      # scale 0.61-1.65


def register(M, ph, L, heading, gm, e, n):
    """(e, n, inliers, rotation, scale) of the photo's centre, without a gate; None below c16.MIN_MATCH matches"""
    foot = DIAG * L; side = foot + 2 * RADIUS; gsd = side / M.px
    q = F.warp_ground(ph, SF.nominal_alt(L), heading, SF.HFOV, foot, gsd); canvas = np.zeros((M.px, M.px, 3), np.uint8)
    o = (M.px - q.shape[0]) // 2; canvas[o:o + q.shape[0], o:o + q.shape[1]] = q
    pa, pb, _ = M(canvas, U.crop_north_up(gm, e, n, side, M.px))
    if len(pa) < c16.MIN_MATCH:
        return None
    A, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=4.0, maxIters=10000, confidence=0.9999)
    if A is None:
        return None
    c = (M.px - 1) / 2.0; u, v = A @ np.array([o + (q.shape[1] - 1) / 2.0, o + (q.shape[0] - 1) / 2.0, 1.0])
    return e + (u - c) * gsd, n - (v - c) * gsd, int(inl.sum()), math.degrees(math.atan2(A[1, 0], A[0, 0])), math.hypot(A[0, 0], A[1, 0])


def two_stage(M, ph, L, h, gm, e, n):
    """dict(r1, g1, h1, L1, r2, g2, h2, L2, count): registrations, gated counts, corrected headings and widths; count = min(g1, g2)"""
    out = dict(r1=None, g1=0, h1=None, L1=None, r2=None, g2=0, h2=None, L2=None, count=0)
    r1 = out["r1"] = register(M, ph, L, h, gm, e, n)
    if r1 is None:
        return out
    out["g1"] = c16.gated(r1[2], r1[3], r1[4], GATE1)
    if out["g1"] == 0:
        return out
    out["h1"], out["L1"] = c17.corrected(h, r1[3], SIGN), L * r1[4]
    r2 = out["r2"] = register(M, ph, out["L1"], out["h1"], gm, r1[0], r1[1])
    if r2 is None:
        return out
    out["g2"] = c16.gated(r2[2], r2[3], r2[4], GATE); out["h2"], out["L2"] = c17.corrected(out["h1"], r2[3], SIGN), out["L1"] * r2[4]
    out["count"] = min(out["g1"], out["g2"])
    return out


def answer(cands, tried):
    """the registration with the largest count; without one, the stage-1 position with most gated inliers; else the best-scoring place"""
    b = max(tried, key=lambda t: t["count"])
    if b["count"] > 0:
        return dict(e=b["r2"][0], n=b["r2"][1], heading=b["h2"], width=b["L2"], count=b["count"], stage=2, rank=b["rank"])
    b = max(tried, key=lambda t: t["g1"])
    if b["g1"] > 0:
        return dict(e=b["r1"][0], n=b["r1"][1], heading=b["h1"], width=b["L1"], count=0, stage=1, rank=b["rank"])
    e, n, h, L = cands[0][:4]
    return dict(e=e, n=n, heading=h, width=L, count=0, stage=0, rank=0)


def compete(x, d, q):
    """Target-decoy competition. x, d: counts of the photos and of their mirror images. A photo wins if x > d (a tie goes to the
    decoy). The threshold is the smallest t >= c16.MIN_MATCH with (1 + #{decoy wins, d >= t}) / #{photo wins, x >= t} <= q.
    Returns (t or None, accepted photos)."""
    x, d = np.asarray(x), np.asarray(d); win = x > d
    for t in range(c16.MIN_MATCH, int(max(x.max(), d.max())) + 1):
        acc = win & (x >= t)
        if acc.any() and (1 + int((~win & (d >= t)).sum())) <= q * acc.sum():
            return t, acc
    return None, np.zeros(len(x), bool)
