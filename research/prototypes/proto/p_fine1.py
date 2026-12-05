"""Oracle-window registration study on flight 03: how precise can fine registration be, and how much of
the residual is attitude (camera tilt) rather than matching error?"""
import sys, json, time, math
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U

gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
df = pd.read_csv("../visloc/03/03.csv"); df.columns = [c.strip() for c in df.columns]
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
alt = df["height"].to_numpy(float); head = (df["Phi1"].to_numpy(float) + 356.0) % 360
om, ka = df["Omega"].to_numpy(float), df["Kappa"].to_numpy(float)
HFOV = 52.8
which = sys.argv[1] if len(sys.argv) > 1 else "lightglue"
mode = sys.argv[2] if len(sys.argv) > 2 else "attitude"
M = F.Matcher(which)
rng = np.random.default_rng(0)
cal_idx = np.linspace(0, len(df) - 1, 24).astype(int)

def run(idx, pitch_fn, roll_fn, jitter=100.0):
    out = []
    for k in idx:
        ph = F.load_photo("03", df["filename"][k], 2)
        d = rng.uniform(-jitter, jitter, 2)
        t0 = time.time()
        r = F.register(M, ph, alt[k], head[k], HFOV, gm, gt[k, 0] + d[0], gt[k, 1] + d[1], search_m=150.0,
                       pitch=pitch_fn(k), roll=roll_fn(k))
        dt = time.time() - t0
        if r is None:
            out.append([k, np.nan, np.nan, 0, np.nan, np.nan, dt]); continue
        e, n, ni, rot, sc = r
        h = math.radians(head[k]); de, dn = e - gt[k, 0], n - gt[k, 1]
        out.append([k, de * math.sin(h) + dn * math.cos(h), de * math.cos(h) - dn * math.sin(h), ni, rot, sc, dt])
    return np.array(out, float)

def summ(a, bias=None):
    ok = ~np.isnan(a[:, 1])
    fr = a[ok, 1:3]
    if bias is None:
        bias = np.median(fr, 0)
    res = np.linalg.norm(fr - bias, axis=1)
    raw = np.linalg.norm(fr, axis=1)
    return dict(n=len(a), ok=int(ok.sum()), bias_fwd=float(bias[0]), bias_right=float(bias[1]),
                raw_med=float(np.median(raw)), res_med=float(np.median(res)), res_p90=float(np.percentile(res, 90)),
                res_max=float(res.max()), inl_med=float(np.median(a[ok, 3])), rot_med=float(np.median(np.abs(a[ok, 4]))),
                sec=float(np.mean(a[:, 6])))

R = {}
if mode == "attitude":
    variants = {"none": (lambda k: 0.0, lambda k: 0.0)}
    for s1 in (1, -1):
        for s2 in (1, -1):
            variants[f"p={'+' if s1>0 else '-'}O r={'+' if s2>0 else '-'}K"] = (lambda k, s=s1: s * om[k], lambda k, s=s2: s * ka[k])
            variants[f"p={'+' if s1>0 else '-'}K r={'+' if s2>0 else '-'}O"] = (lambda k, s=s1: s * ka[k], lambda k, s=s2: s * om[k])
    for name, (pf, rf) in variants.items():
        a = run(cal_idx, pf, rf)
        R[name] = summ(a)
        print(f"{which:9s} {name:12s} " + " ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in R[name].items()), flush=True)
json.dump(R, open(f"p_fine1_{which}_{mode}.json", "w"), indent=1)
