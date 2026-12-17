"""Prep for the v2 system on flight 03:
 1. camera calibration with LightGlue on the same 24 known-position frames (heading offset, field of view,
    photo-centre lever), using the logged attitude (pitch = Kappa, roll = -Omega);
 2. null distribution of LightGlue inliers when the window is centred at a wrong place (600-1500 m off);
 3. registration precision on held-out frames with an oracle window (prior error up to 100 m);
 4. ViT-S query descriptors for every photo (coarse retrieval)."""
import sys, json, time, math, os
import numpy as np, pandas as pd
import os
import fine as F, uavloc_utils as U

FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]
INIT = {"03": (356.0, 52.8), "01": (353.9, 49.3), "04": (356.0, 52.8)}.get(FL)   # 04: same camera as 03, no separate guess
if os.environ.get("INIT_OFFSET"):     # C23 (research/prereg_c23.md): other flights pass their initial guess
    INIT = (float(os.environ["INIT_OFFSET"]), float(os.environ["INIT_HFOV"]))
assert INIT is not None, f"flight {FL}: set INIT_OFFSET and INIT_HFOV"
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
alt = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
M = F.Matcher("lightglue")
cal_idx = np.linspace(0, T - 1, 24).astype(int)
rng = np.random.default_rng(0)
cal = dict(offset=INIT[0], hfov=INIT[1], fwd=0.0, right=0.0)

def reg(k, ec, nc, search=150.0, c=cal):
    ph = F.load_photo(FL, df["filename"][k], 2)
    return F.register(M, ph, alt[k], (yaw[k] + c["offset"]) % 360, c["hfov"], gm, ec, nc, search_m=search,
                      pitch=pitch[k], roll=roll[k], min_inliers=8)

def to_fr(k, e, n, c=cal):
    h = math.radians((yaw[k] + c["offset"]) % 360); de, dn = e - gt[k, 0], n - gt[k, 1]
    return de * math.sin(h) + dn * math.cos(h), de * math.cos(h) - dn * math.sin(h)

out = {}
# 1. calibration (two rounds of offset / fov update, then the lever)
for it in range(3):
    rows = []
    for k in cal_idx:
        r = reg(k, gt[k, 0], gt[k, 1])
        if r is not None and r[2] >= 40:
            rows.append((k, r[3], r[4]) + to_fr(k, r[0], r[1]))
    if len(rows) < 6:                  # C23 (research/prereg_c23.md): calibration failed; nothing else is computed
        json.dump(dict(failed=True, round=it, registered=len(rows), init=INIT), open(f"p_v2_prep_{FL}_failed.json", "w"), indent=1)
        print(f"CALIBRATION FAILED: round {it}, {len(rows)}/24 photos registered with >= 40 inliers", flush=True)
        sys.exit(3)
    rows = np.array(rows)
    print(f"cal round {it}: {len(rows)}/24 registered, rot med {np.median(rows[:,1]):+.2f} deg, scale med {np.median(rows[:,2]):.4f}, "
          f"lever fwd {np.median(rows[:,3]):.1f} right {np.median(rows[:,4]):.1f}", flush=True)
    if it < 2:
        cal["offset"] = (cal["offset"] + float(np.median(rows[:, 1]))) % 360
        cal["hfov"] = math.degrees(2 * math.atan(float(np.median(rows[:, 2])) * math.tan(math.radians(cal["hfov"]) / 2)))
cal["fwd"], cal["right"] = float(np.median(rows[:, 3])), float(np.median(rows[:, 4]))
res = np.linalg.norm(rows[:, 3:5] - [cal["fwd"], cal["right"]], axis=1)
out["calibration"] = dict(cal, registered=int(len(rows)), residual_med=float(np.median(res)), residual_p90=float(np.percentile(res, 90)))
print("calibration", out["calibration"], flush=True)

# 2. null inliers at wrong places
null = []
for k in cal_idx:
    for _ in range(4):
        for _try in range(20):
            ang = rng.uniform(0, 2 * np.pi); d = rng.uniform(600, 1500)
            ec, nc = gt[k, 0] + d * math.sin(ang), gt[k, 1] + d * math.cos(ang)
            if 500 < ec < gm.width_m - 500 and 500 < nc < gm.height_m - 500:
                break
        r = reg(k, ec, nc)
        null.append(0 if r is None else r[2])
null = np.array(null)
out["null_inliers"] = dict(n=len(null), accepted=int((null > 0).sum()), max=int(null.max()),
                           p99=float(np.percentile(null, 99)), p95=float(np.percentile(null, 95)), values=null.tolist())
print("null inliers", {k: v for k, v in out["null_inliers"].items() if k != "values"}, flush=True)

# 3. held-out precision, oracle window with up to 100 m prior error
test_idx = [k for k in range(6, T, 12) if k not in set(cal_idx)]
rows = []
for k in test_idx:
    d = rng.uniform(-100, 100, 2)
    r = reg(k, gt[k, 0] + d[0], gt[k, 1] + d[1])
    if r is None:
        rows.append((k, 0, np.nan)); continue
    lev = U.lever_offset([(yaw[k] + cal["offset"]) % 360], cal["fwd"], cal["right"])[0]
    rows.append((k, r[2], float(np.hypot(r[0] - lev[0] - gt[k, 0], r[1] - lev[1] - gt[k, 1]))))
rows = np.array(rows, float)
ok = rows[:, 1] >= 40
out["heldout"] = dict(n=len(rows), ok40=int(ok.sum()), err_med=float(np.median(rows[ok, 2])), err_p90=float(np.percentile(rows[ok, 2], 90)),
                      err_max=float(rows[ok, 2].max()), within10=float(np.mean(rows[ok, 2] < 10)), within20=float(np.mean(rows[ok, 2] < 20)),
                      inl_med=float(np.median(rows[ok, 1])), inl_min=float(rows[ok, 1].min()))
print("held-out", out["heldout"], flush=True)
json.dump(out, open(f"p_v2_prep_{FL}.json", "w"), indent=1)

# 4. ViT-S descriptors of every photo
if not os.path.exists(f"cache/q{FL}_s1.npy"):
    import torch
    D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
    _, imgs = U.load_visloc_frames(RT, FL, step=1, reduce=4)
    head = (yaw + INIT[0]) % 360
    t0 = time.time()
    Q = U.embed_sharded([D], lambda ii: np.stack([U.canonicalize_query(imgs[k], alt[k], head[k], 280.0, 224, INIT[1]) for k in ii]), T, 32)
    np.save(f"cache/q{FL}_s1.npy", Q)
    print(f"query descriptors {Q.shape} in {time.time()-t0:.0f}s", flush=True)
gp = "cache/grid_280_80.npy" if FL == "03" else f"cache/grid{FL}_280_80.npy"
if not os.path.exists(gp):
    D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
    grid = U.RefGrid(gm, 280.0, 80.0); t0 = time.time()
    np.save(gp, grid.embed([D], 224, 32))
    print(f"grid {len(grid)} crops in {time.time()-t0:.0f}s", flush=True)
