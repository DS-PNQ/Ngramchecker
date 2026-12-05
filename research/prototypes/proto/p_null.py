"""Null inliers at known-wrong places for a given search radius (flight 03 calibration photos)."""
import sys, json, math, os
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U
SEARCH = float(sys.argv[1])
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
cal = json.load(open(f"p_v2_prep{SUF}.json"))["calibration"]
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
M = F.Matcher("lightglue"); rng = np.random.default_rng(1)
out = []
for k in np.linspace(0, len(df) - 1, 24).astype(int):
    ph = F.load_photo(FL, df["filename"][k], 2); h = (df["Phi1"][k] + cal["offset"]) % 360
    for _ in range(4):
        for _t in range(50):
            a = rng.uniform(0, 2 * np.pi); d = rng.uniform(SEARCH + 400, SEARCH + 1300)
            e, n = gt[k, 0] + d * math.sin(a), gt[k, 1] + d * math.cos(a)
            if 600 < e < gm.width_m - 600 and 600 < n < gm.height_m - 600:
                break
        r = F.register(M, ph, df["height"][k], h, cal["hfov"], gm, e, n, search_m=SEARCH, pitch=df["Kappa"][k], roll=-df["Omega"][k], min_inliers=8)
        out.append(0 if r is None else r[2])
out = np.array(out)
res = dict(search_m=SEARCH, n=len(out), accepted=int((out > 0).sum()), max=int(out.max()), values=out.tolist())
print({k: v for k, v in res.items() if k != "values"})
json.dump(res, open(f"p_null{int(SEARCH)}{SUF}.json", "w"))
