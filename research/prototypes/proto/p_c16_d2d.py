"""Fallback for test photos the map stage cannot verify (season change, construction, water): register the photo
to self-labelled TRAINING photos of the same flight instead of the satellite map. Same day, same season, so the
appearance gap is gone. Labels are the fixes the sequential system accepted on training photos (no ground truth),
the same labels that train the retrieval adapter.

Candidates: the 5 labelled training photos whose query descriptors are most similar to the test photo.
Verification: SuperPoint+LightGlue on both photos orthorectified north-up (attitude-aware), RANSAC similarity,
accepted if inliers >= max(40, 2 x the largest inlier count over known-wrong pairs of labelled training photos
whose labels are >= 1 km apart; no ground truth).

usage: p_d2d.py SPLIT RUN_NPY   (RUN_NPY = per-photo rows of p_v2_single.py; its unverified photos get the fallback)

C16 variant (p_c16_d2d.py): identical, except that the threshold is the frozen C16 tail-model threshold
(c16_params.json, fitted on 80 development photos x 4 known-wrong pairs, GT-free) instead of 2 x the largest of 96
known-wrong pairs computed here; HOPS defaults to 2 (as used for C15's reported results)."""
import sys, json, time, math, os
import numpy as np, pandas as pd, cv2
import fine as F, uavloc_utils as U

split, run_npy = sys.argv[1], sys.argv[2]
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
QFILE = f"cache/q{FL}_v2.npy"
prep = json.load(open(f"p_v2_prep{SUF}.json")); cal = prep["calibration"]
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
alt = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
C20 = os.environ.get("C20_TILT", "") == "1"                           # C20 (prereg_c20.md): test photos' pitch/roll
if C20:                                                               # perturbed; default off
    import c20
    pitch, roll = c20.perturb(pitch, roll, c20.test_union(T))
head = (yaw + cal["offset"]) % 360
lever = U.lever_offset(head, cal["fwd"], cal["right"])
test = np.arange(2, T, 5) if split == "same" else np.arange(int(0.8 * T), T)
train = np.setdiff1d(np.arange(T), test)

z = np.load("cache/p_v2_cold_s0.npz" if FL == "03" else f"cache/p_v2_{FL}_cold_s0_tb2.npz")
fk, fp = z["fix_k"], z["fix_pos"]
use = np.isin(fk, train)
lab_k = fk[use]; lab_nadir = fp[use] + lever[lab_k]           # labelled training photos: nadir position from the fix
G_raw = np.load("cache/grid_280_80.npy" if FL == "03" else f"cache/grid{FL}_280_80.npy"); Q_raw = np.load(f"cache/q{FL}_v2_c20.npy" if C20 else QFILE)
mu, W = U.fit_whitening(G_raw, 0.5); Q = U.apply_whitening(Q_raw, mu, W)
Q = Q / np.linalg.norm(Q, axis=1, keepdims=True)

M = F.Matcher("lightglue")
FOOT, SEARCH = 480.0, 200.0
SIDE = FOOT + 2 * SEARCH
GSD = SIDE / M.px
_photo = {}


def photo(k):
    if k not in _photo:
        _photo[k] = F.load_photo(FL, df["filename"][k], 2)
    return _photo[k]


def register_pair(k, j):
    """Nadir offset (east, north) of photo k relative to photo j, inliers; or None."""
    px = M.px
    q = F.warp_ground(photo(k), alt[k], head[k], cal["hfov"], FOOT, GSD, pitch[k], roll[k])
    canvas = np.zeros((px, px, 3), np.uint8); o = (px - q.shape[0]) // 2
    canvas[o:o + q.shape[0], o:o + q.shape[1]] = q
    r = F.warp_ground(photo(j), alt[j], head[j], cal["hfov"], SIDE, GSD, pitch[j], roll[j])[:px, :px]
    pa, pb, _ = M(canvas, r)
    if len(pa) < 8:
        return None
    A, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=4.0, maxIters=10000, confidence=0.9999)
    if A is None:
        return None
    n_in = int(inl.sum()); s = math.hypot(A[0, 0], A[1, 0]); rot = math.degrees(math.atan2(A[1, 0], A[0, 0]))
    if not (0.85 < s < 1.18) or abs(rot) > 15:
        return None
    c = (px - 1) / 2.0
    u, v = A @ np.array([o + (q.shape[1] - 1) / 2.0, o + (q.shape[0] - 1) / 2.0, 1.0])
    return (u - c) * GSD, -(v - c) * GSD, n_in


def cands(k, n=5, far=None):
    s = Q[lab_k] @ Q[k]
    order = np.argsort(s)[::-1]
    if far is not None:                                         # null: most similar labelled photos far from `far`
        order = [i for i in order if np.hypot(*(lab_nadir[i] - far)) > 1000.0]
    return list(order[:n])


rows_run = np.load(run_npy)
t0 = time.time()
thr = int(json.load(open(os.environ.get("C16_PARAMS", "c16_params.json")))["flights"][FL]["thr"]["d2d"])
null = np.array([0])
print(f"C16 threshold {thr}", flush=True)

HOPS = int(os.environ.get("HOPS", "2"))
# HOPS=2: candidates are the 5 most similar TRAINING photos, labelled or not. An unlabelled candidate first gets a label
# the same way a test photo would (registered to its 5 most similar labelled photos, same threshold): label propagation
# within the training set, no ground truth and no test photo involved.
train_set = np.array(sorted(train))
_prop = {}


def propagated(j):
    if j not in _prop:
        best = None
        for i in cands(j):
            rr = register_pair(j, int(lab_k[i]))
            if rr is not None and rr[2] >= thr and (best is None or rr[2] > best[1]):
                best = (lab_nadir[i] + np.array(rr[:2]), rr[2])
        _prop[j] = None if best is None else best[0]
    return _prop[j]


lab_pos = {int(k): p for k, p in zip(lab_k, lab_nadir)}
unv = rows_run[rows_run[:, 3] == 0]
out = []
for r in unv:
    k = int(r[0]); best = None
    if HOPS == 1:
        pool = [(int(lab_k[i]), lab_nadir[i]) for i in cands(k)]
    else:
        sim = Q[train_set] @ Q[k]
        pool = []
        for j in train_set[np.argsort(sim)[::-1][:5]]:
            j = int(j); nj = lab_pos.get(j)
            if nj is None:
                nj = propagated(j)
            if nj is not None:
                pool.append((j, nj))
    for j, nj in pool:
        rr = register_pair(k, j)
        if rr is not None and rr[2] >= thr and (best is None or rr[2] > best[2]):
            best = (j, nj + np.array(rr[:2]), rr[2])
    if best is not None:
        pos = best[1] - lever[k]
        e = float(np.hypot(*(pos - gt[k])))
        out.append((k, r[2], e, 1, best[2], best[0]))
    else:
        out.append((k, r[2], r[2], 0, 0, -1))
    print(k, "map-stage err %.0f" % r[2], "-> d2d" if best else "-> no d2d", ("err %.1f inl %d via %d" % (out[-1][2], best[2], best[0])) if best else "", flush=True)
out = np.array(out, float).reshape(-1, 6)                     # (no unverified photos: empty, still 2-D)
res = dict(split=split, run=run_npy, thr=thr, n_unverified=int(len(unv)),
           n_d2d=int(out[:, 3].sum()), err_d2d=[float(x) for x in out[out[:, 3] == 1, 2]],
           before_r100=float(np.mean(rows_run[:, 2] < 100)), seconds=time.time() - t0)
final = rows_run[:, 2].copy()
for row in out:
    final[rows_run[:, 0] == row[0]] = row[2]
res.update(after_r100=float(np.mean(final < 100)), after_median=float(np.median(final)),
           after_mas=float(np.median(final[final < 100])), after_r25=float(np.mean(final < 25)), after_r10=float(np.mean(final < 10)))
print(json.dumps(res))
tag = "c16_" + os.path.basename(run_npy).replace(".npy", "") + ("" if HOPS == 1 else f"_hop{HOPS}")
res.update(hops=HOPS, n_propagated=int(sum(v is not None for v in _prop.values())), n_prop_tried=len(_prop))
json.dump(res, open(f"p_d2d_{tag}.json", "w"), indent=1)
np.save(f"cache/p_d2d_{tag}.npy", out)
