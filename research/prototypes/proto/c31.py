"""C31 (research/prereg_c31.md): plain registration by three matchers, beside C25's two gated stages.

Plain registration is stage 1 of C25 without its gate and without its minimum of 8 inliers: one similarity by RANSAC at the candidate's
heading and width, any rotation, any scale, any count. The matchers are

  lightglue   C25's own (SuperPoint + LightGlue)
  mnn         the same SuperPoint points, matched as mutual nearest neighbours of their descriptors, no ratio test
  sift        SIFT (Lowe, IJCV 2004) with his ratio test at 0.8

`install` makes C25's code record them: `Both` keeps the images and the SuperPoint output of its last call, and the wrapped two_stage adds
the plain results of the first stage to what it returns. C25's own numbers do not change (test_c31.py checks it)."""
import math
import numpy as np, cv2, torch
import c16, c25, fine as F

KP, RATIO = 4096, 0.8
none = np.zeros((0, 2), np.float32); PLAIN = ("lightglue", "mnn", "sift")


class Both(F.Matcher):
    def __init__(self, name="lightglue", px=832):
        super().__init__(name, px); self.sp = None; self.model.keypoint_detector.register_forward_hook(lambda m, a, o: setattr(self, "sp", o)); self.sift = cv2.SIFT_create(KP)

    def __call__(self, a, b, thr=0.2):
        self.pair = (a, b); self.last = super().__call__(a, b, thr); return self.last

    def mnn(self):
        """matches of the last call's SuperPoint points by mutual nearest neighbours"""
        o = self.sp; k, d = [], []
        for i in (0, 1):
            v = o.mask[i].bool(); k.append((o.keypoints[i][v] * self.px).cpu().numpy().astype(np.float32)); d.append(torch.nn.functional.normalize(o.descriptors[i][v].float(), dim=-1))
        if min(map(len, k)) < 1:
            return none, none
        s = d[0] @ d[1].T; j = s.argmax(1); ok = (s.argmax(0)[j] == torch.arange(len(j), device=j.device)).cpu().numpy(); return k[0][ok], k[1][j.cpu().numpy()[ok]]

    def sifts(self):
        """SIFT matches of the last call's images"""
        (ka, da), (kb, db) = (self.sift.detectAndCompute(cv2.cvtColor(x, cv2.COLOR_RGB2GRAY), None) for x in self.pair)
        if da is None or db is None or len(db) < 2:
            return none, none
        m = [p for p, q in cv2.BFMatcher().knnMatch(da, db, k=2) if p.distance < RATIO * q.distance]; at = lambda k, i: np.float32([k[x].pt for x in i]).reshape(-1, 2)
        return at(ka, [x.queryIdx for x in m]), at(kb, [x.trainIdx for x in m])


def similarity(pa, pb, frame):
    """[e, n, inliers, rotation, scale] by C25's RANSAC, without a gate; None below c16.MIN_MATCH matches or for a degenerate one"""
    if len(pa) < c16.MIN_MATCH:
        return None
    A, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=4.0, maxIters=10000, confidence=0.9999)
    if A is None or math.hypot(A[0, 0], A[1, 0]) < 1e-3:
        return None
    e, n, gsd, c, px = frame; u, v = A @ np.array([c[0], c[1], 1.0]); m = (px - 1) / 2.0
    return [float(e + (u - m) * gsd), float(n - (v - m) * gsd), int(inl.sum()), math.degrees(math.atan2(A[1, 0], A[0, 0])), math.hypot(A[0, 0], A[1, 0])]


def frame_of(M, L, e, n):
    """what `similarity` needs to turn pixels into metres: C25.register's canvas. The photo is drawn in the middle of it"""
    foot = c25.DIAG * L; gsd = (foot + 2 * c25.RADIUS) / M.px; q = int(round(foot / gsd)); o = (M.px - q) // 2; return e, n, gsd, (o + (q - 1) / 2.0,) * 2, M.px


def plain(M, L, e, n):
    """the plain results of the pair that M saw last"""
    f = frame_of(M, L, e, n); return {"lightglue": similarity(*M.last[:2], f), "mnn": similarity(*M.mnn(), f), "sift": similarity(*M.sifts(), f)}


def install():
    """from here on F.Matcher is Both and c25.two_stage returns the plain results too"""
    reg, two = c25.register, c25.two_stage; keep = {}

    def register(M, ph, L, heading, gm, e, n):
        r = reg(M, ph, L, heading, gm, e, n)
        if "plain" not in keep:                              # the first registration of a two_stage is its stage 1
            keep["plain"] = plain(M, L, e, n)
        return None if r is None or r[4] < 1e-3 else r

    def two_stage(M, *a):
        keep.clear(); return dict(two(M, *a), plain=keep["plain"])
    F.Matcher, c25.register, c25.two_stage = Both, register, two_stage


def plain_answer(tried, m):
    """(count, e, n) of the candidate with most inliers by matcher m, the first of equals; count 0 without any"""
    r = [t["plain"][m] for t in tried if t["plain"][m]]; b = max(r, key=lambda r: r[2]) if r else None; return (0, None, None) if b is None else (b[2], b[0], b[1])
