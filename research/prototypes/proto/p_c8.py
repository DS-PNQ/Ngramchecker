import sys, time
sys.path.insert(0, "../nbdev")
import numpy as np
import uavloc_utils as U, uavloc_conn as C
gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
import pandas as pd
df = pd.read_csv("../visloc/" + [p for p in __import__("os").listdir("../visloc") if p.startswith("UAV")][0] + "/03/03.csv") if False else None
df, imgs = U.load_visloc_frames("../visloc", "03", step=4, reduce=4)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"]); alts = df["height"].to_numpy(float)
head = (df["Phi1"].to_numpy(float) + 356.0) % 360; lever = U.lever_offset(head, 18.3, 4.8)
pc = gt + lever                                     # photo centres: what the map grid sees
grid = U.RefGrid(gm, 280.0, 80.0); sim = np.load("cache/sim_80.npy"); T = len(sim)
t0 = time.time(); ca = C.corr_cells(sim); print(f"correlation cell: {ca:.0f} grid cells = {ca*80*80/1e4:.0f} ha ({time.time()-t0:.1f}s)")
tests = [C.peak_test(sim[k], grid, ca) for k in range(T)]
ok = np.array([np.hypot(*(grid.centers[t["peak"]] - pc[k])) < 100 for k, t in enumerate(tests)])
roc_auc_score = C.auroc
H = np.array([U.softmax_entropy(sim[k], 40.0)[0] for k in range(T)])
for name, v in [("raw peak score", [t["score"] for t in tests]), ("PSR", [t["psr"] for t in tests]),
                ("-log p_post", [-np.log(max(t["p_post"], 1e-300)) for t in tests]), ("-entropy", -H)]:
    print(f"AUROC correct-vs-wrong peak, {name:14s}: {roc_auc_score(ok, v):.3f}")
pp = np.array([t["p_post"] for t in tests])
for a in (1e-3, 1e-2, 5e-2, 0.2):
    acc = pp < a
    print(f"alpha {a:6.3f}: frames passing {acc.mean():.0%}, of which wrong {np.mean(~ok[acc]) if acc.any() else float('nan'):.0%}  (wrong overall {np.mean(~ok):.0%})")
print("n_eff whole map:", tests[0]["n_eff"])
# target-absent windows
rng = np.random.default_rng(0)
t0 = time.time()
cal = C.window_calibration(sim, grid, pc, [500, 1000, 2000, 4000, 7000], ca, rng, n_windows=2)
print(f"window calibration {time.time()-t0:.1f}s")
s0 = cal[500]; a = 0.05
fa_lee0 = np.mean(s0[:, 2] < a)
thr_raw = np.quantile(s0[:, 0], 1 - max(fa_lee0, 1e-3)); thr_psr = np.quantile(s0[:, 1], 1 - max(fa_lee0, 1e-3))
for s, r in cal.items():
    print(f"window {s:5d} m (n_eff {np.median(r[:,3]):6.1f}, n={len(r)}): false accepts  raw {np.mean(r[:,0] > thr_raw):.1%}  PSR {np.mean(r[:,1] > thr_psr):.1%}  LEE {np.mean(r[:,2] < a):.1%}")
