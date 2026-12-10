"""C18 development data for one flight (env FL): a null of WRONG headings near the photo's own label.
See research/prereg_c18.md. Ground-truth-free and test-photo-free: C16's 80 development photos (training photos in
both splits, drawn with seed 16; labels are self-labels), whose logged yaw is the heading reference.

  rev_null  every development photo, both radii (200, 280 m): each of C17's 12 heading hypotheses that is at least
            MIN_OFF = 90 deg from the photo's logged heading (6 or 7 per photo), each in its own window centred at
            label + an offset drawn uniformly in a disc of radius 200 m (seed 18), searched at +-r. Two-stage check
            with C17's frozen sign, recorded raw: stage 2 runs whenever stage 1 has >= 8 inliers within the scale gate,
            at any rotation (as in C17's development); the frozen stage-1 gate is applied at freezing.
            A registration that passes the frozen gates here cannot be the true alignment: that would need a
            rotation of at least 90 - 28.6 deg in stage 1. So every pass is a wrong match near the true place.
            Also recorded: the hypothesis' heading error and its rank among the 12 at the label's cell (raw
            descriptors, no adapter), to report the subset C17 would try first.

usage: FL=04 p_c18_dev.py   -> c18_dev_FL.json"""
import os, json, time, math
import torch
if os.environ.get("THREADS"):
    torch.set_num_threads(int(os.environ["THREADS"]))
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U, c16, c17

N_DEV = int(os.environ.get("N_DEV", "80")); LIMIT = int(os.environ.get("LIMIT", "0"))
MIN_OFF = 90.0            # smallest heading error of a hypothesis in the null (deg)
OFF_R = 200.0             # window centre: label + offset uniform in a disc of this radius (m)
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
cal = json.load(open(f"p_v2_prep{SUF}.json"))["calibration"]
P16 = json.load(open("c16_params.json"))["flights"][FL]
P17 = json.load(open("c17_params.json"))
SIGN = float(P17["sign"])                                                 # frozen C17 sign
GATE = dict(rot=P16["gate"]["rot"], lnscale=tuple(P16["gate"]["lnscale"]))
G1 = c17.collect_gate(GATE)                                               # as in C17's development (amendment 1)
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
sel = np.sort(rng.choice(pool, min(N_DEV, len(pool)), replace=False))     # = C16's and C17's development photos
rng = np.random.default_rng(18)
if LIMIT:
    sel = sel[:LIMIT]

grid = U.RefGrid(gm, 280.0, 80.0)
G_raw = np.load("cache/grid_280_80.npy" if FL == "03" else f"cache/grid{FL}_280_80.npy")
mu, W = U.fit_whitening(G_raw, 0.5)
G = U.apply_whitening(G_raw, mu, W)
QR = c17.load_rot(FL, mu, W)                                  # (T, 12, D)
M = F.Matcher("lightglue")


def rr(r):
    return None if r is None else [float(r[0]), float(r[1]), int(r[2]), float(r[3]), float(r[4])]


rec = []
t0 = time.time()
for i, k in enumerate(sel):
    k = int(k); lab = nadir[k]
    ph = F.load_photo(FL, df["filename"][k], 2)
    lc = int(np.argmin(np.sum((grid.centers - lab) ** 2, 1)))
    s_lab = QR[k] @ G[lc]                                     # (12,) raw scores at the label's cell
    rank = np.empty(12, int); rank[np.argsort(s_lab)[::-1]] = np.arange(12)
    herr = c17.wrap(c17.HYP - head[k])
    wrong = [j for j in range(12) if abs(herr[j]) >= MIN_OFF]
    for r in (200.0, 280.0):
        for j in wrong:
            a = rng.uniform(0, 2 * np.pi); d = OFF_R * math.sqrt(rng.uniform())
            ce, cn = lab[0] + d * math.sin(a), lab[1] + d * math.cos(a)
            res = c17.two_stage_map(M, ph, alt[k], c17.HYP[j], cal["hfov"], gm, ce, cn, r, pitch[k], roll[k], GATE, SIGN, gate1=G1)
            x = dict(k=k, kind="rev_null", r=r, hyp=j, herr_hyp=float(herr[j]), rank=int(rank[j]), off=float(d),
                     g1=int(res["g1"]), g2=int(res["g2"]), r1=rr(res["r1"]), r2=rr(res["r2"]), h1=res["h1"], h2=res["h2"])
            if res["r2"] is not None:
                x["err2"] = float(np.hypot(res["r2"][0] - lab[0], res["r2"][1] - lab[1]))
            rec.append(x)
    if i % 10 == 0:
        print(f"{i}/{len(sel)} photos, {len(rec)} records, {time.time()-t0:.0f}s", flush=True)

json.dump(dict(flight=FL, n_dev=int(len(sel)), pool=int(len(pool)), photos=[int(x) for x in sel], sign=SIGN, min_off=MIN_OFF,
               off_r=OFF_R, gate=dict(rot=GATE["rot"], lnscale=list(GATE["lnscale"])), records=rec, seconds=time.time() - t0,
               limit=LIMIT),
          open(f"c18_dev_{FL}" + (f"_lim{LIMIT}" if LIMIT else "") + ".json", "w"))
print("wrote", f"c18_dev_{FL}.json", len(rec), "records", f"{time.time()-t0:.0f}s")
