"""C20 development data for one flight (env FL), research/prereg_c20.md: ground-truth-free and test-photo-free.
Photos: every second of C16's 80 development photos (training photos in both splits, seed 16; 40 photos); self-labels
give the reference place. Each photo is registered at its label plus an offset drawn uniformly in a disc of 0.6 x 200 m
(seed 20), searched at +-200 m, with its logged pitch and roll shifted by delta degrees in a random direction (same
direction for every delta of a photo), delta in DELTAS. Correct: C16's gate and +-200 m threshold pass and the position
is within 50 m of the label.  -> c20_dev_FL.json"""
import os, json, math, time
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U, c16

DELTAS = (0.0, 1.0, 2.0, 3.0, 5.0, 8.0)
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
cal = json.load(open(f"p_v2_prep{SUF}.json"))["calibration"]
P16 = json.load(open("c16_params.json"))["flights"][FL]
GATE = dict(rot=P16["gate"]["rot"], lnscale=tuple(P16["gate"]["lnscale"])); THR = int(P16["thr"]["200"])
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df)
alt = df["height"].to_numpy(float); head = (df["Phi1"].to_numpy(float) + cal["offset"]) % 360
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
lever = U.lever_offset(head, cal["fwd"], cal["right"])
z = np.load("cache/p_v2_cold_s0.npz" if FL == "03" else f"cache/p_v2_{FL}_cold_s0_tb2.npz")
fk, fp = z["fix_k"], z["fix_pos"]
pool = c16.dev_pool(fk, T)
nadir = {int(k): fp[i] + lever[k] for i, k in enumerate(fk) if k in set(pool)}
sel = np.sort(np.random.default_rng(16).choice(pool, min(80, len(pool)), replace=False))[::2]
LIMIT = int(os.environ.get("LIMIT", "0"))
if LIMIT:
    sel = sel[:LIMIT]
rng = np.random.default_rng(20)
M = F.Matcher("lightglue")
rec, t0 = [], time.time()
for i, k in enumerate(sel):
    k = int(k); lab = nadir[k]; ph = F.load_photo(FL, df["filename"][k], 2)
    a = rng.uniform(0, 2 * np.pi); d = 0.6 * 200.0 * math.sqrt(rng.uniform()); phi = rng.uniform(0, 2 * np.pi)
    ce, cn = lab[0] + d * math.sin(a), lab[1] + d * math.cos(a)
    for dl in DELTAS:
        p_, r_ = pitch[k] + dl * math.cos(phi), roll[k] + dl * math.sin(phi)
        r = c16.register_raw(M, ph, alt[k], head[k], cal["hfov"], gm, ce, cn, 200.0, p_, r_)
        g = 0 if r is None else c16.gated(r[2], r[3], r[4], GATE)
        err = None if r is None else float(np.hypot(r[0] - lab[0], r[1] - lab[1]))
        rec.append(dict(k=k, delta=dl, inl=None if r is None else int(r[2]), gated=int(g), err=err,
                        correct=bool(g >= THR and err is not None and err < 50.0)))
    if i % 10 == 0:
        print(f"{i}/{len(sel)} {time.time()-t0:.0f}s", flush=True)
summ = {str(dl): dict(correct=float(np.mean([x["correct"] for x in rec if x["delta"] == dl])),
                      gated_median=float(np.median([x["gated"] for x in rec if x["delta"] == dl]))) for dl in DELTAS}
print(FL, json.dumps(summ))
json.dump(dict(flight=FL, photos=[int(x) for x in sel], thr=THR, gate=P16["gate"], summary=summ, records=rec, seconds=time.time() - t0),
          open(f"c20_dev_{FL}" + (f"_lim{LIMIT}" if LIMIT else "") + ".json", "w"), indent=1)
