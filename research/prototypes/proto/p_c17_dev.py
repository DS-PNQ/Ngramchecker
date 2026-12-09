"""C17 development data for one flight (env FL): ground-truth-free and test-photo-free, on the same 80 development
photos as C16 (training photos in both splits, drawn with seed 16; labels are self-labels). The logged yaw of these
TRAINING photos is the heading reference here; no test photo is touched.

  tol      D1: 40 photos (every second one), one window at label + uniform offset within 0.6 x 200 m, searched at
           +-200 m with the photo warped at logged heading + delta, delta in DELTAS. Gives the matcher's heading
           tolerance and the sign of the measured rotation (rot ~ sign x delta).
  (amendment 1) stage 2 runs whenever stage 1 has >= 8 inliers within the scale gate, any rotation; the stage-1
           gate is applied at freezing. hrank records the full hypothesis order at the label's cell.
  pos      the same 40 photos, both radii: two-stage check at label + offset, hypothesis = best of the 12 rotations
           at the label's cell (raw descriptors, no adapter).
  null     all 80 photos, both radii: the 3 best look-alike places (best-of-12 raw score, >= 400 m apart, >= r + 600 m
           from the label), each with its 2 best rotations: two-stage check, recorded raw.
  d2d_null all 80 photos: the 4 most similar pool photos (best-of-12 similarity) whose labels are >= 1 km away, at the
           best rotation for that pair: two-stage photo-to-photo check, recorded raw.
  hrank    all 80 photos: rank of the hypothesis nearest the logged heading among the 12, at the label's cell.

usage: FL=04 p_c17_dev.py   -> c17_dev_FL.json"""
import os, sys, json, time, math
import torch
if os.environ.get("THREADS"):
    torch.set_num_threads(int(os.environ["THREADS"]))
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U, c16, c17

N_DEV = int(os.environ.get("N_DEV", "80")); LIMIT = int(os.environ.get("LIMIT", "0"))
DELTAS = (-60, -45, -30, -15, 0, 15, 30, 45, 60, 90, 180)
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
cal = json.load(open(f"p_v2_prep{SUF}.json"))["calibration"]
P16 = json.load(open("c16_params.json"))["flights"][FL]
GATE = dict(rot=P16["gate"]["rot"], lnscale=tuple(P16["gate"]["lnscale"]))
G1, G1D = c17.collect_gate(GATE), c17.collect_gate(c16.OLD_GATE)          # amendment 1
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df)
alt = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)       # training photos only (reference)
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
head = (yaw + cal["offset"]) % 360
lever = U.lever_offset(head, cal["fwd"], cal["right"])
z = np.load("cache/p_v2_cold_s0.npz" if FL == "03" else f"cache/p_v2_{FL}_cold_s0_tb2.npz")
fk, fp = z["fix_k"], z["fix_pos"]
pool = c16.dev_pool(fk, T)
nadir = {int(k): fp[i] + lever[k] for i, k in enumerate(fk) if k in set(pool)}
rng = np.random.default_rng(16)
sel = np.sort(rng.choice(pool, min(N_DEV, len(pool)), replace=False))     # = C16's development photos
rng = np.random.default_rng(17)
if LIMIT:
    sel = sel[:LIMIT]
tol_set = set(int(x) for x in sel[::2])

grid = U.RefGrid(gm, 280.0, 80.0)
G_raw = np.load("cache/grid_280_80.npy" if FL == "03" else f"cache/grid{FL}_280_80.npy")
Q_raw = np.load(f"cache/q{FL}_v2.npy")
mu, W = U.fit_whitening(G_raw, 0.5)
G = U.apply_whitening(G_raw, mu, W); Q = U.apply_whitening(Q_raw, mu, W)
Qn = Q / np.linalg.norm(Q, axis=1, keepdims=True)
QR = c17.load_rot(FL, mu, W)                                  # (T, 12, D)
QRn = QR / np.linalg.norm(QR, axis=2, keepdims=True)
M = F.Matcher("lightglue")
_ph = {}


def photo(k):
    if k not in _ph:
        _ph[k] = F.load_photo(FL, df["filename"][k], 2)
    return _ph[k]


def nearest_cell(p):
    return int(np.argmin(np.sum((grid.centers - p) ** 2, 1)))


def rr(r):
    return None if r is None else [float(r[0]), float(r[1]), int(r[2]), float(r[3]), float(r[4])]


def pack(res, lab=None, href=None):
    d = dict(g1=int(res["g1"]), g2=int(res["g2"]), r1=rr(res["r1"]), r2=rr(res["r2"]), h1=res["h1"], h2=res["h2"], stat=c17.stat(res))
    if lab is not None and res["r2"] is not None:
        d["err2"] = float(np.hypot(res["r2"][0] - lab[0], res["r2"][1] - lab[1]))
    if lab is not None and res["r1"] is not None:
        d["err1"] = float(np.hypot(res["r1"][0] - lab[0], res["r1"][1] - lab[1]))
    if href is not None and res["h2"] is not None:
        d["herr2"] = float(c17.wrap(res["h2"] - href))
    return d


rec = []
t0 = time.time()
# D1 first: the sign is needed for stage 2 of everything else
for k in sorted(tol_set):
    lab = nadir[k]; ph = photo(k)
    a = rng.uniform(0, 2 * np.pi); d = 0.6 * 200.0 * math.sqrt(rng.uniform())
    ce, cn = lab[0] + d * math.sin(a), lab[1] + d * math.cos(a)
    for dl in DELTAS:
        r = c16.register_raw(M, ph, alt[k], (head[k] + dl) % 360, cal["hfov"], gm, ce, cn, 200.0, pitch[k], roll[k])
        rec.append(dict(k=k, kind="tol", delta=dl, r=rr(r), err=None if r is None else float(np.hypot(r[0] - lab[0], r[1] - lab[1]))))
    _ph.clear()
print(f"D1 done: {len(rec)} registrations, {time.time()-t0:.0f}s", flush=True)
use = [x for x in rec if x["kind"] == "tol" and x["r"] is not None and x["delta"] != 0 and abs(x["delta"]) <= 45
       and x["r"][2] >= 30 and x["err"] < 50]
SIGN = (float(np.sign(np.median([x["r"][3] / x["delta"] for x in use]))) if len(use) >= 10 else -1.0) or -1.0
print("sign", SIGN, "from", len(use), "registrations", flush=True)

for i, k in enumerate(sel):
    k = int(k); lab = nadir[k]; ph = photo(k)
    Sraw = QR[k] @ G.T                                        # (12, cells), raw (no adapter)
    lc = nearest_cell(lab)
    order = np.argsort(Sraw[:, lc])[::-1]
    j_ref = int(np.argmin(np.abs(c17.wrap(c17.HYP - head[k]))))
    rec.append(dict(k=k, kind="hrank", rank=int(np.where(order == j_ref)[0][0]), top=int(order[0]), ref=j_ref,
                    herr_top=float(c17.wrap(c17.HYP[order[0]] - head[k])), order=[int(x) for x in order],
                    herr_order=[float(c17.wrap(c17.HYP[x] - head[k])) for x in order]))
    pk = c17.peaks(Sraw.max(0), grid.centers, 40)
    for r in (200.0, 280.0):
        if k in tol_set:
            a = rng.uniform(0, 2 * np.pi); d = 0.6 * r * math.sqrt(rng.uniform())
            ce, cn = lab[0] + d * math.sin(a), lab[1] + d * math.cos(a)
            j = int(order[0])
            res = c17.two_stage_map(M, ph, alt[k], c17.HYP[j], cal["hfov"], gm, ce, cn, r, pitch[k], roll[k], GATE, SIGN, gate1=G1)
            rec.append(dict(k=k, kind="pos", r=r, hyp=j, off=float(d), herr_hyp=float(c17.wrap(c17.HYP[j] - head[k])), **pack(res, lab, head[k])))
        far = [c for c in pk if np.hypot(*(grid.centers[c] - lab)) >= r + 600.0][:3]
        for rank, c in enumerate(far):
            for j in np.argsort(Sraw[:, c])[::-1][:2]:
                res = c17.two_stage_map(M, ph, alt[k], c17.HYP[j], cal["hfov"], gm, grid.centers[c][0], grid.centers[c][1], r,
                                        pitch[k], roll[k], GATE, SIGN, gate1=G1)
                rec.append(dict(k=k, kind="null", r=r, rank=rank, hyp=int(j), dist=float(np.hypot(*(grid.centers[c] - lab))), **pack(res)))
    pool_k = np.array(sorted(nadir)); pool_xy = np.array([nadir[q] for q in pool_k])
    sim = QRn[k] @ Qn[pool_k].T                                # (12, pool)
    best = sim.max(0)
    partners = [int(q) for q in np.argsort(best)[::-1] if np.hypot(*(pool_xy[q] - lab)) > 1000.0][:4]
    for q in partners:
        j = int(np.argmax(sim[:, q])); kj = int(pool_k[q])
        res = c17.two_stage_pair(M, (ph, alt[k], pitch[k], roll[k]), (photo(kj), alt[kj], head[kj], pitch[kj], roll[kj]),
                                 c17.HYP[j], cal["hfov"], SIGN, gate1=G1D)
        rec.append(dict(k=k, kind="d2d_null", j=kj, hyp=j, **pack(res)))
    _ph.clear()
    if i % 10 == 0:
        print(f"{i}/{len(sel)} photos, {len(rec)} records, {time.time()-t0:.0f}s", flush=True)

json.dump(dict(flight=FL, n_dev=int(len(sel)), pool=int(len(pool)), photos=[int(x) for x in sel], sign=SIGN, deltas=list(DELTAS),
               gate=dict(rot=GATE["rot"], lnscale=list(GATE["lnscale"])), records=rec, seconds=time.time() - t0, limit=LIMIT),
          open(f"c17_dev_{FL}" + (f"_lim{LIMIT}" if LIMIT else "") + ".json", "w"))
print("wrote", f"c17_dev_{FL}.json", f"{time.time()-t0:.0f}s")
