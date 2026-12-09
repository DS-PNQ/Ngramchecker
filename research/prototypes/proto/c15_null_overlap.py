"""Post-hoc check of C15's null (p_null.py), run after C16's parameters were frozen: replay the wrong-place windows
from the seed (no registration) and measure how much of the photo's true 480 m footprint each window still contains.
C15 places wrong windows SEARCH+400 to SEARCH+1300 m from the truth; the canvas reaches 240+SEARCH m from its centre
and the footprint 240 m from the truth, so windows closer than SEARCH+480 m (per axis) overlap the true place.
Uses ground truth, as C15's null itself does. -> c15_null_overlap.json"""
import json, math, sys
import numpy as np, pandas as pd
sys.path.insert(0, "../nbdev")
import fine as F, uavloc_utils as U
out = {}
for FL in ("01", "03", "04"):
    RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
    gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
    df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
    gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
    for SEARCH in (200.0, 280.0):
        vals = json.load(open(f"p_null{int(SEARCH)}{SUF}.json"))["values"]
        rng = np.random.default_rng(1); i = 0; rows = []
        for k in np.linspace(0, len(df) - 1, 24).astype(int):
            for _ in range(4):
                for _t in range(50):
                    a = rng.uniform(0, 2 * np.pi); d = rng.uniform(SEARCH + 400, SEARCH + 1300)
                    e, n = gt[k, 0] + d * math.sin(a), gt[k, 1] + d * math.cos(a)
                    if 600 < e < gm.width_m - 600 and 600 < n < gm.height_m - 600:
                        break
                h = 240 + SEARCH
                ox = max(0, min(e + h, gt[k, 0] + 240) - max(e - h, gt[k, 0] - 240))
                oy = max(0, min(n + h, gt[k, 1] + 240) - max(n - h, gt[k, 1] - 240))
                rows.append(dict(k=int(k), dist=float(d), overlap=float(ox * oy / 480 ** 2), inliers=int(vals[i]))); i += 1
        ov = [r for r in rows if r["overlap"] > 0]; ps = [r for r in rows if r["inliers"] > 0]
        out[f"{FL}_{int(SEARCH)}"] = dict(windows=len(rows), overlapping=len(ov), passes=len(ps),
                                          passes_overlapping=sum(r["overlap"] > 0 for r in ps), passes_detail=ps,
                                          max_inliers_nonoverlapping=max([r["inliers"] for r in rows if r["overlap"] == 0] + [0]))
        print(FL, int(SEARCH), {k: v for k, v in out[f"{FL}_{int(SEARCH)}"].items() if k != "passes_detail"})
json.dump(out, open("c15_null_overlap.json", "w"), indent=1)
