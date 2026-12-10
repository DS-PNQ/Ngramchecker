"""C17 fallback: C16's photo-to-photo fallback (p_c16_d2d.py, HOPS=2) without the test photo's logged yaw.

Candidates: the 5 training photos most similar to the test photo, the similarity being the best of the test photo's
12 heading hypotheses; that best hypothesis is the heading tried for the pair. A pair is accepted when both stages of
c17.two_stage_pair reach the frozen fallback threshold (c17_params.json); the best stage-2 count wins.
Label propagation between training photos (HOPS=2) is C16's, with logged headings (training photos keep their logs)
and the same threshold. The test photo's yaw is read only to score the heading.

usage: FL=04 p_c17_d2d.py SPLIT RUN_NPY   (RUN_NPY = per-photo rows of p_c17_single.py)"""
import sys, json, time, math, os
import torch
if os.environ.get("THREADS"):
    torch.set_num_threads(int(os.environ["THREADS"]))
import numpy as np, pandas as pd, cv2
import fine as F, uavloc_utils as U, c16, c17

split, run_npy = sys.argv[1], sys.argv[2]
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
P = json.load(open(os.environ.get("C17_PARAMS", "c17_params.json"))); SIGN = float(P["sign"])
thr = int(P["flights"][FL]["thr"]["d2d"])
G1D = dict(rot=P["flights"][FL]["gate_stage1_d2d"]["rot"], lnscale=tuple(P["flights"][FL]["gate_stage1_d2d"]["lnscale"]))  # amendment 1
prep = json.load(open(f"p_v2_prep{SUF}.json")); cal = prep["calibration"]
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])               # scoring only
alt = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
head = (yaw + cal["offset"]) % 360               # training photos; test photos: scoring only
lever = U.lever_offset(head, cal["fwd"], cal["right"])
PRIOR = os.environ.get("C19_PRIOR", "") == "1"                       # C19 (prereg_c19.md): coarse heading prior; default off
if PRIOR:
    import c19
    prior, prior_e = c19.prior_headings(head)


def lever_h(h):
    return U.lever_offset(np.array([h]), cal["fwd"], cal["right"])[0]


test = np.arange(2, T, 5) if split == "same" else np.arange(int(0.8 * T), T)
train = np.setdiff1d(np.arange(T), test)
z = np.load("cache/p_v2_cold_s0.npz" if FL == "03" else f"cache/p_v2_{FL}_cold_s0_tb2.npz")
fk, fp = z["fix_k"], z["fix_pos"]
use = np.isin(fk, train)
lab_k = fk[use]; lab_nadir = fp[use] + lever[lab_k]
G_raw = np.load("cache/grid_280_80.npy" if FL == "03" else f"cache/grid{FL}_280_80.npy"); Q_raw = np.load(f"cache/q{FL}_v2.npy")
mu, W = U.fit_whitening(G_raw, 0.5); Q = U.apply_whitening(Q_raw, mu, W)
Q = Q / np.linalg.norm(Q, axis=1, keepdims=True)
QR = c17.load_rot(FL, mu, W); QR = QR / np.linalg.norm(QR, axis=2, keepdims=True)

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
    """C16's training-to-training registration (logged headings, C15 fallback gate): (de, dn, inliers) or None."""
    r = c17.pair_raw(M, photo(k), alt[k], head[k], photo(j), alt[j], head[j], cal["hfov"], pitch[k], roll[k], pitch[j], roll[j])
    if r is None or c16.gated(r[2], r[3], r[4], c16.OLD_GATE) == 0:
        return None
    return r[0], r[1], r[2]


def cands(k, n=5):
    s = Q[lab_k] @ Q[k]
    return list(np.argsort(s)[::-1][:n])


rows_run = np.load(run_npy)
t0 = time.time()
print(f"C17 fallback threshold {thr}, sign {SIGN}, stage-1 gate {G1D}", flush=True)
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
n_reg = 0
for r in unv:
    k = int(r[0]); best = None
    sim = QR[k] @ Q[train_set].T                                   # (12, train)
    if PRIOR:
        sim = c19.mask_rows(sim, prior[k])                             # only hypotheses within the prior's window
    sbest = sim.max(0)
    pool = []
    for q in np.argsort(sbest)[::-1][:5]:
        j = int(train_set[q]); nj = lab_pos.get(j)
        if nj is None:
            nj = propagated(j)
        if nj is not None:
            pool.append((j, nj, int(np.argmax(sim[:, q]))))
    for j, nj, hj in pool:
        res = c17.two_stage_pair(M, (photo(k), alt[k], pitch[k], roll[k]), (photo(j), alt[j], head[j], pitch[j], roll[j]),
                                 c17.HYP[hj], cal["hfov"], SIGN, thr=thr, gate1=G1D)
        n_reg += 1 + (res["h1"] is not None)
        if res["g1"] >= thr and res["g2"] >= thr and (best is None or res["g2"] > best[2]):
            best = (j, nj + np.array(res["r2"][:2]), res["g2"], res["h2"])
    if best is not None:
        pos = best[1] - lever_h(best[3])
        e = float(np.hypot(*(pos - gt[k])))
        out.append((k, r[2], e, 1, best[2], best[0], best[3], float(c17.wrap(best[3] - head[k]))))
    else:
        out.append((k, r[2], r[2], 0, 0, -1, r[7], r[8]))
    print(k, "map-stage err %.0f" % r[2], "-> d2d" if best else "-> no d2d",
          ("err %.1f inl %d via %d herr %.1f" % (out[-1][2], best[2], best[0], out[-1][7])) if best else "", flush=True)
    _photo.clear()
out = np.array(out, float).reshape(-1, 8)
res = dict(split=split, run=run_npy, thr=thr, sign=SIGN, n_unverified=int(len(unv)),
           n_d2d=int(out[:, 3].sum()), err_d2d=[float(x) for x in out[out[:, 3] == 1, 2]],
           herr_d2d=[float(x) for x in out[out[:, 3] == 1, 7]],
           before_r100=float(np.mean(rows_run[:, 2] < 100)), registrations=n_reg, seconds=time.time() - t0)
final = rows_run[:, 2].copy()
for row in out:
    final[rows_run[:, 0] == row[0]] = row[2]
res.update(after_r100=float(np.mean(final < 100)), after_median=float(np.median(final)),
           after_mas=float(np.median(final[final < 100])), after_r25=float(np.mean(final < 25)), after_r10=float(np.mean(final < 10)),
           prior=PRIOR, hops=2, n_propagated=int(sum(v is not None for v in _prop.values())), n_prop_tried=len(_prop))
print(json.dumps(res))
tag = "c17_" + os.path.basename(run_npy).replace(".npy", "") + "_hop2"
json.dump(res, open(f"p_d2d_{tag}.json", "w"), indent=1)
np.save(f"cache/p_d2d_{tag}.npy", out)
