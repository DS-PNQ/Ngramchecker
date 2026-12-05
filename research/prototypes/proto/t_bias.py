import sys
sys.path.insert(0, "../nbdev")
import numpy as np, torch
import uavloc_utils as U
torch.set_num_threads(4)
gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
df, imgs = U.load_visloc_frames("../visloc", "03", step=2, reduce=4)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
alts = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
head = (yaw + 356.0) % 360
course = U.course_from_track(gt)
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
rng = np.random.default_rng(0)
rows = []
for k in range(0, len(imgs), 3):
    off = rng.normal(0, 20, 2)
    r = U.refine_position_dense(D, imgs[k], alts[k], head[k], gm, *(gt[k] + off), search_m=150, crop_m=280, hfov_deg=52.5)
    if r is None: continue
    d = np.array([r[0] - gt[k, 0], r[1] - gt[k, 1]])
    c = np.radians(course[k]); fwd = np.array([np.sin(c), np.cos(c)]); right = np.array([np.cos(c), -np.sin(c)])
    rows.append((k, d[0], d[1], d @ fwd, d @ right, r[2], course[k]))
R = np.array(rows)
print(f"{len(R)} registered of {len(range(0, len(imgs), 3))}")
print(f"east/north error: mean {R[:,1].mean():+.1f} / {R[:,2].mean():+.1f} m, median |err| {np.median(np.hypot(R[:,1], R[:,2])):.1f} m")
print(f"along-track: mean {R[:,3].mean():+.1f} m, median {np.median(R[:,3]):+.1f} m, sd {R[:,3].std():.1f}")
print(f"cross-track: mean {R[:,4].mean():+.1f} m, median {np.median(R[:,4]):+.1f} m, sd {R[:,4].std():.1f}")
for lo, hi in [(90, 180), (270, 360)]:
    m = (R[:, 6] >= lo) & (R[:, 6] < hi)
    print(f"course {lo}-{hi}: n={m.sum()} east {np.median(R[m,1]):+.1f} north {np.median(R[m,2]):+.1f} along {np.median(R[m,3]):+.1f} cross {np.median(R[m,4]):+.1f}")
dt = np.diff(pd_t := np.array([np.datetime64(t) for t in df["date"]]).astype("datetime64[s]").astype(float))
sp = np.linalg.norm(np.diff(gt, axis=0), axis=1) / dt
print(f"speed median {np.median(sp):.1f} m/s; photo interval median {np.median(dt):.1f} s")
np.save("bias_rows.npy", R)
