"""C22 scoring (research/prereg_c22.md); reads ground truth, run only after every p_c22_selfcal.py output exists.
Primary (flights 03, 01, 04): the self-calibration agrees with the GT calibration, |d offset| <= 3 deg and the
footprint ratio tan(hfov_self/2) / tan(hfov_GT/2) within 2.5 %, on all three.
Secondary (flights 06, 10): >= 6 of 24 photos confidently self-fixed, and >= 90 % of them within 50 m of the
logged position (lever not removed).  -> c22_results.json"""
import json, math, sys
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U

res = {}
for FL in ["03", "01", "04", "06", "10"]:
    try:
        s = json.load(open(f"c22_selfcal_{FL}.json"))
    except FileNotFoundError:
        continue
    c = s["calibration"]; r = dict(offset=c["offset"], hfov=c["hfov"], confident=c["confident_final"])
    if FL in ("03", "01", "04"):
        g = json.load(open("p_v2_prep.json" if FL == "03" else f"p_v2_prep_{FL}.json"))["calibration"]
        d = (c["offset"] - g["offset"] + 180) % 360 - 180
        ratio = math.tan(math.radians(c["hfov"]) / 2) / math.tan(math.radians(g["hfov"]) / 2)
        r.update(gt_offset=g["offset"], gt_hfov=g["hfov"], d_offset=d, footprint_ratio=ratio,
                 agree=bool(abs(d) <= 3 and abs(ratio - 1) <= 0.025))
    RT = F.ROOTS[FL]
    gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
    df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [x.strip() for x in df.columns]
    gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
    err = [float(np.hypot(v[0] - gt[int(k), 0], v[1] - gt[int(k), 1])) for k, v in s["selffixes"].items()]
    r.update(fix_err=err, fix_within50=int(sum(e <= 50 for e in err)),
             fix_precision=float(np.mean([e <= 50 for e in err])) if err else None)
    if FL in ("06", "10"):
        r["secondary_pass"] = bool(len(err) >= 6 and r["fix_precision"] >= 0.9)
    res[FL] = r; print(FL, {k: v for k, v in r.items() if k != "fix_err"})
prim = [res[f]["agree"] for f in ("03", "01", "04") if f in res]
res["H_primary"] = bool(len(prim) == 3 and all(prim))
res["H_secondary"] = bool(all(res[f]["secondary_pass"] for f in ("06", "10") if f in res) and all(f in res for f in ("06", "10")))
print("H primary", res["H_primary"], "H secondary", res["H_secondary"])
json.dump(res, open("c22_results.json", "w"), indent=1)
