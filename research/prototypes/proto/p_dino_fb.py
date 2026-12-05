"""Can DINOv2 patch matching verify the photos SuperPoint+LightGlue cannot (season change, construction, water)?
Right place: window centred up to 200 m from the truth. Null: windows centred 680-1580 m away (as p_null.py 280)."""
import sys, json, math, time
sys.path.insert(0, "../nbdev")
import numpy as np, pandas as pd, cv2, torch
import fine as F, uavloc_utils as U
torch.set_num_threads(1)
MODEL = sys.argv[1] if len(sys.argv) > 1 else "vit_small_patch14_reg4_dinov2.lvd142m"
MPP = float(sys.argv[2]) if len(sys.argv) > 2 else 1.6
SEARCH = 280.0; FOOT = 480.0
cal = json.load(open("p_v2_prep.json"))["calibration"]
gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
df = pd.read_csv("../visloc/03/03.csv"); df.columns = [c.strip() for c in df.columns]
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
alt = df["height"].to_numpy(float); head = (df["Phi1"].to_numpy(float) + cal["offset"]) % 360
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
lever = U.lever_offset(head, cal["fwd"], cal["right"])
D = U.DinoDescriptor(MODEL, "cpu", 224)


def dino_reg(k, e_c, n_c):
    """Window centred (e_c, n_c) (nadir coordinates). Returns (e, n, inliers) of the nadir or None."""
    ph = F.load_photo("03", df["filename"][k], 4)
    oq = int(round(FOOT / MPP / 14)) * 14; orr = int(round((FOOT + 2 * SEARCH) / MPP / 14)) * 14
    q = F.warp_ground(ph, alt[k], head[k], cal["hfov"], oq * MPP, MPP, pitch[k], roll[k])
    r = U.crop_north_up(gm, e_c, n_c, orr * MPP, orr)
    res = U.dense_similarity(D, q, r, 8)
    if res is None:
        return None
    M, n_in, *_ = res
    scale = math.hypot(M[0, 0], M[1, 0]); rot = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    if not (0.85 < scale < 1.18) or abs(rot) > 15:
        return None
    u, v = M @ np.array([oq / 2, oq / 2, 1.0])
    return e_c + (u - orr / 2) * MPP, n_c - (v - orr / 2) * MPP, n_in


rng = np.random.default_rng(0)
t0 = time.time()
fails = [52, 97, 147, 187, 242, 277, 287, 442, 487, 517, 98, 99, 148, 186, 288, 516, 518, 3, 4, 53]
right = []
for k in fails:
    nad = gt[k] + lever[k]; o = rng.uniform(-200, 200, 2)
    r = dino_reg(k, nad[0] + o[0], nad[1] + o[1])
    right.append((k, 0 if r is None else r[2], np.nan if r is None else float(np.hypot(r[0] - nad[0], r[1] - nad[1]))))
print("right place (photos SuperPoint cannot register): k, inliers, error m")
print([(k, i, round(e, 1)) for k, i, e in right], f"{time.time()-t0:.0f}s", flush=True)
null = []
for k in np.linspace(0, len(df) - 1, 24).astype(int):
    for _ in range(4):
        for _t in range(50):
            a = rng.uniform(0, 2 * np.pi); d = rng.uniform(SEARCH + 400, SEARCH + 1300)
            e, n = gt[k, 0] + d * math.sin(a), gt[k, 1] + d * math.cos(a)
            if 700 < e < gm.width_m - 700 and 700 < n < gm.height_m - 700:
                break
        r = dino_reg(k, e, n)
        null.append(0 if r is None else r[2])
null = np.array(null)
print("null: max", null.max(), "p99", np.percentile(null, 99), "p95", np.percentile(null, 95), "median", np.median(null), f"{time.time()-t0:.0f}s")
inl = np.array([x[1] for x in right]); err = np.array([x[2] for x in right])
thr = max(12, 2 * null.max())
print("threshold", thr, "right passing", int((inl >= thr).sum()), "/", len(inl), "errors of passing", np.round(err[inl >= thr], 1).tolist())
json.dump(dict(model=MODEL, mpp=MPP, right=right, null=null.tolist(), thr=int(thr)), open(f"p_dino_fb_{MODEL.split('_')[1]}_{MPP}.json", "w"))
