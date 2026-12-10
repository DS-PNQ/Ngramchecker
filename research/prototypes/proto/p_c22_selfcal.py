"""C22, in-flight camera self-calibration without positioned photos (research/prereg_c22.md). Env FL.

The GT calibration (p_v2_prep*.py) registers 24 photos at their ground-truth positions. Here no position is read:
each photo is first placed by ViT-S retrieval over the whole map (top-3 peaks 400 m apart), then registered with
SuperPoint+LightGlue inside +-200 m of each peak (fine.register). A registration is CONFIDENT when it has >= 60
inliers, |rot| <= 30 deg and scale 0.7-1.4; the best-inlier confident peak is the photo's self-fix.

Stage 1 (search): 12 evenly spaced photos, every (offset, field of view) on the grid OFFSETS x FOVS; the setting
with the most confident photos wins (ties: higher median inliers, then the earlier grid entry).
Stage 2 (refine): 24 evenly spaced photos, two rounds of the GT procedure's update from the confident self-fixes
(offset += median rot; tan(f'/2) = median scale * tan(f/2)), then a final pass that records the self-fixes.
The lever is not estimated (0): it needs a positioned reference. The field of view is an EFFECTIVE one: it also
absorbs any error in the logged height (flights 06 and 10 appear to log height above sea level).
Ground truth (lat/lon) is NOT read here; c22_score.py scores the output afterwards.
  -> c22_selfcal_FL.json"""
import os, json, time, math
import torch
if os.environ.get("THREADS"):
    torch.set_num_threads(int(os.environ["THREADS"]))
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U, c17

OFFSETS = [0.0, 90.0, 180.0, 270.0]
FOVS = [20.0, 25.0, 30.0, 36.0, 43.0, 52.0, 62.0, 75.0]
N_SEARCH, N_REFINE, N_PEAKS, SEARCH_M = 12, 24, 3, 200.0
MIN_INL, MAX_ROT, SCALE_LO, SCALE_HI = 60, 30.0, 0.7, 1.4
LIMIT = int(os.environ.get("LIMIT", "0"))       # smoke test: fewer grid settings / photos

FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df)
alt = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
grid = U.RefGrid(gm, 280.0, 80.0)
gp = "cache/grid_280_80.npy" if FL == "03" else f"cache/grid{FL}_280_80.npy"
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
if not os.path.exists(gp):
    t0 = time.time(); np.save(gp, grid.embed([D], 224, 32)); print(f"grid {len(grid)} crops {time.time()-t0:.0f}s", flush=True)
G = np.load(gp); G = G / np.linalg.norm(G, axis=1, keepdims=True)
M = F.Matcher("lightglue")
idx_s = np.linspace(0, T - 1, N_SEARCH).astype(int); idx_r = np.linspace(0, T - 1, N_REFINE).astype(int)
if LIMIT:
    idx_s, idx_r = idx_s[:LIMIT], idx_r[:LIMIT]
photos = {int(k): F.load_photo(FL, df["filename"][k], 2) for k in set(idx_s) | set(idx_r)}
small = {k: F.load_photo(FL, df["filename"][k], 4) for k in photos}


def selffix(k, off, fov):
    """Best confident registration of photo k over its top retrieval peaks, or None; also the best raw inliers."""
    head = (yaw[k] + off) % 360
    q = D(np.stack([U.canonicalize_query(small[k], alt[k], head, 280.0, 224, fov, pitch[k], roll[k])]))[0]
    q = q / np.linalg.norm(q)
    best, raw = None, 0
    for j in c17.peaks(G @ q, grid.centers, N_PEAKS):
        e, n = grid.centers[j]
        r = F.register(M, photos[k], alt[k], head, fov, gm, e, n, search_m=SEARCH_M, pitch=pitch[k], roll=roll[k], min_inliers=8)
        if r is None:
            continue
        raw = max(raw, r[2])
        if r[2] >= MIN_INL and abs(r[3]) <= MAX_ROT and SCALE_LO <= r[4] <= SCALE_HI and (best is None or r[2] > best[2]):
            best = (float(r[0]), float(r[1]), int(r[2]), float(r[3]), float(r[4]))
    return best, raw


t0 = time.time(); out = dict(flight=FL, grid=[], rounds=[])
settings = [(o, f) for o in OFFSETS for f in FOVS]
if LIMIT:
    settings = settings[:LIMIT]
for o, f in settings:
    fx = [selffix(int(k), o, f) for k in idx_s]
    conf = [x[0] for x in fx if x[0] is not None]
    rec = dict(offset=o, hfov=f, confident=len(conf), inl_med=float(np.median([c[2] for c in conf])) if conf else 0.0,
               raw_med=float(np.median([x[1] for x in fx])))
    out["grid"].append(rec); print(rec, f"{time.time()-t0:.0f}s", flush=True)
best = max(range(len(out["grid"])), key=lambda i: (out["grid"][i]["confident"], out["grid"][i]["inl_med"], -i))
cal = dict(offset=out["grid"][best]["offset"], hfov=out["grid"][best]["hfov"])
for it in range(3):
    fixes = {}
    for k in idx_r:
        x, _ = selffix(int(k), cal["offset"], cal["hfov"])
        if x is not None:
            fixes[int(k)] = x
    rows = np.array(list(fixes.values())) if fixes else np.zeros((0, 5))
    rec = dict(round=it, offset=cal["offset"], hfov=cal["hfov"], confident=len(fixes),
               rot_med=float(np.median(rows[:, 3])) if len(rows) else None, scale_med=float(np.median(rows[:, 4])) if len(rows) else None)
    out["rounds"].append(rec); print(rec, f"{time.time()-t0:.0f}s", flush=True)
    if it < 2 and len(rows):
        cal["offset"] = (cal["offset"] + rec["rot_med"]) % 360
        cal["hfov"] = math.degrees(2 * math.atan(rec["scale_med"] * math.tan(math.radians(cal["hfov"]) / 2)))
out["calibration"] = dict(cal, fwd=0.0, right=0.0, confident_final=len(fixes))
out["selffixes"] = {str(k): v for k, v in fixes.items()}       # nadir (e, n, inliers, rot, scale) at the final calibration
out["seconds"] = time.time() - t0; out["limit"] = LIMIT
tag = f"c22_selfcal_{FL}" + (f"_lim{LIMIT}" if LIMIT else "")
json.dump(out, open(f"{tag}.json", "w"), indent=1)
print("calibration", out["calibration"])
