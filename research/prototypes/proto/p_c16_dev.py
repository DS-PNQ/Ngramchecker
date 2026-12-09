"""C16 development data for one flight (env FL), GT-free and test-photo-free.

Photos: N_DEV labelled photos drawn (seed 16) from those that are training photos in BOTH splits; labels are the
fixes the sequential system accepted (no ground truth). For each photo and each search radius r in (200, 280):
  positive: one registration centred at label + a random offset (uniform in a disc of radius 0.6 r);
  null:     registrations centred at the 3 best retrieval peaks (raw V2 descriptors, no adapter, peaks >= 400 m
            apart) that lie >= r + 600 m from the label: look-alike places where the photo cannot be.
Photo-to-photo fallback null: the photo against its 4 most similar labelled pool photos whose labels are >= 1 km
from its own (as in p_d2d.py, but on the pool only, and 80 photos instead of 24).
Everything is recorded raw (no gate) so the acceptance rule can be fitted afterwards (c16_freeze.py).

usage: FL=04 p_c16_dev.py"""
import os, sys, json, time, math
import numpy as np, pandas as pd, cv2
import fine as F, uavloc_utils as U, c16

N_DEV = int(os.environ.get("N_DEV", "80"))
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
cal = json.load(open(f"p_v2_prep{SUF}.json"))["calibration"]
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df)
alt = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
head = (yaw + cal["offset"]) % 360
lever = U.lever_offset(head, cal["fwd"], cal["right"])
z = np.load("cache/p_v2_cold_s0.npz" if FL == "03" else f"cache/p_v2_{FL}_cold_s0_tb2.npz")
fk, fp = z["fix_k"], z["fix_pos"]
pool = c16.dev_pool(fk, T)
nadir = {int(k): fp[i] + lever[k] for i, k in enumerate(fk) if k in set(pool)}
rng = np.random.default_rng(16)
sel = np.sort(rng.choice(pool, min(N_DEV, len(pool)), replace=False))

grid = U.RefGrid(gm, 280.0, 80.0)
G_raw = np.load("cache/grid_280_80.npy" if FL == "03" else f"cache/grid{FL}_280_80.npy")
Q_raw = np.load(f"cache/q{FL}_v2.npy")
mu, W = U.fit_whitening(G_raw, 0.5)
G = U.apply_whitening(G_raw, mu, W); Q = U.apply_whitening(Q_raw, mu, W)
Qn = Q / np.linalg.norm(Q, axis=1, keepdims=True)
M = F.Matcher("lightglue")


def peaks(s, sep=400.0, k_max=40):
    out = []
    for j in np.argsort(s)[::-1]:
        c = grid.centers[j]
        if all(np.hypot(*(c - o)) > sep for o in out):
            out.append(c)
        if len(out) == k_max:
            break
    return out


FOOT, SEARCH_D = 480.0, 200.0
SIDE = FOOT + 2 * SEARCH_D; GSD = SIDE / M.px
_ph = {}


def photo(k):
    if k not in _ph:
        _ph[k] = F.load_photo(FL, df["filename"][k], 2)
    return _ph[k]


def pair_raw(k, j):
    """p_d2d.register_pair without its gate: (inliers, rot, scale) or None."""
    px = M.px
    q = F.warp_ground(photo(k), alt[k], head[k], cal["hfov"], FOOT, GSD, pitch[k], roll[k])
    canvas = np.zeros((px, px, 3), np.uint8); o = (px - q.shape[0]) // 2
    canvas[o:o + q.shape[0], o:o + q.shape[1]] = q
    r = F.warp_ground(photo(j), alt[j], head[j], cal["hfov"], SIDE, GSD, pitch[j], roll[j])[:px, :px]
    pa, pb, _ = M(canvas, r)
    if len(pa) < c16.MIN_MATCH:
        return None
    A, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=4.0, maxIters=10000, confidence=0.9999)
    if A is None:
        return None
    return int(inl.sum()), math.degrees(math.atan2(A[1, 0], A[0, 0])), math.hypot(A[0, 0], A[1, 0])


pool_k = np.array(sorted(nadir)); pool_xy = np.array([nadir[k] for k in pool_k])
rec = []
t0 = time.time()
for i, k in enumerate(sel):
    k = int(k); lab = nadir[k]; ph = photo(k)
    pk = peaks(Q[k] @ G.T)
    for r in (200.0, 280.0):
        a = rng.uniform(0, 2 * np.pi); d = 0.6 * r * math.sqrt(rng.uniform())
        ce, cn = lab[0] + d * math.sin(a), lab[1] + d * math.cos(a)
        res = c16.register_raw(M, ph, alt[k], head[k], cal["hfov"], gm, ce, cn, r, pitch[k], roll[k])
        rec.append(dict(k=k, r=r, kind="pos", inl=None if res is None else res[2], rot=None if res is None else res[3],
                        scale=None if res is None else res[4], err=None if res is None else float(np.hypot(res[0] - lab[0], res[1] - lab[1])),
                        off=float(d)))
        far = [c for c in pk if np.hypot(*(c - lab)) >= r + 600.0][:3]
        for rank, c in enumerate(far):
            res = c16.register_raw(M, ph, alt[k], head[k], cal["hfov"], gm, c[0], c[1], r, pitch[k], roll[k])
            rec.append(dict(k=k, r=r, kind="null", rank=rank, inl=None if res is None else res[2], rot=None if res is None else res[3],
                            scale=None if res is None else res[4], dist=float(np.hypot(*(c - lab)))))
    s = Qn[pool_k] @ Qn[k]
    partners = [int(pool_k[j]) for j in np.argsort(s)[::-1] if np.hypot(*(pool_xy[j] - lab)) > 1000.0][:4]
    for j in partners:
        res = pair_raw(k, j)
        rec.append(dict(k=k, kind="d2d_null", j=j, inl=None if res is None else res[0], rot=None if res is None else res[1],
                        scale=None if res is None else res[2]))
    _ph.clear()
    if i % 10 == 0:
        print(f"{i}/{len(sel)} photos, {len(rec)} registrations, {time.time()-t0:.0f}s", flush=True)

json.dump(dict(flight=FL, n_dev=int(len(sel)), pool=int(len(pool)), photos=[int(x) for x in sel], records=rec,
               seconds=time.time() - t0), open(f"c16_dev_{FL}.json", "w"))
print("wrote", f"c16_dev_{FL}.json", f"{time.time()-t0:.0f}s")
