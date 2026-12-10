"""C21 scoring (research/prereg_c21.md); reads ground truth.
H: with real frame-to-frame VO (VO_REAL=1) the filter's R@100 over all photos is within 5 pp of the same filter
with simulated VIO (same seed, same settings) on each of flights 04, 03 and 01.
Secondary (descriptive): VO step error against the GT step, dropout rate, and open-loop drift of the chained VO
(final error / path length).  -> c21_results.json"""
import json
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U

BASE = {"03": "p_v2_cold_s0_tb2.json", "04": "p_v2_04_cold_s0_tb2.json", "01": "p_v2_01_cold_s0_tb2.json"}
NEW = {"03": "p_v2_cold_s0_c21.json", "04": "p_v2_04_cold_s0_c21.json", "01": "p_v2_01_cold_s0_c21.json"}
res = {}
for FL in ["04", "03", "01"]:
    r = {}
    try:
        a, c = json.load(open(BASE[FL]))["all"], json.load(open(NEW[FL]))["all"]
        r.update(sim=a, real=c, d_r100=c["r100"] - a["r100"], noninferior=bool(c["r100"] - a["r100"] >= -0.05))
    except FileNotFoundError as e:
        r["missing"] = str(e)
    RT = F.ROOTS[FL]
    gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
    df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [x.strip() for x in df.columns]
    gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
    vo = np.load(f"cache/vo_{FL}.npz"); v = vo["valid"][1:] > 0
    step = np.diff(gt, axis=0); meas = np.stack([vo["de"][1:], vo["dn"][1:]], 1)
    err = np.linalg.norm(meas[v] - step[v], axis=1)
    # open loop: chain valid steps, hold the last valid step on a dropout (as the filter does)
    pos = [gt[0].copy()]; last = np.zeros(2)
    for k in range(len(step)):
        if v[k]:
            last = meas[k]
        pos.append(pos[-1] + last)
    pos = np.array(pos); L = float(np.linalg.norm(step, axis=1).sum())
    r["vo"] = dict(steps=int(len(v)), valid=int(v.sum()), dropout=float(1 - v.mean()), step_err_med=float(np.median(err)),
                   step_err_p90=float(np.percentile(err, 90)), step_len_med=float(np.median(np.linalg.norm(step, axis=1))),
                   open_loop_final_m=float(np.linalg.norm(pos[-1] - gt[-1])), path_m=L,
                   open_loop_drift_pct=float(100 * np.linalg.norm(pos[-1] - gt[-1]) / L),
                   open_loop_max_m=float(np.linalg.norm(pos - gt, axis=1).max()))
    res[FL] = r; print(FL, {k: v for k, v in r.items() if k not in ("sim", "real")})
res["H"] = bool(all(res[f].get("noninferior", False) for f in ("04", "03", "01")))
print("H", res["H"])
json.dump(res, open("c21_results.json", "w"), indent=1)
