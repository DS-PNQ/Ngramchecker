import sys, time
sys.path.insert(0, "../nbdev")
import numpy as np, torch
import uavloc_utils as U
torch.set_num_threads(4)
fl = sys.argv[1]
t0 = time.time()
root = U.find_visloc_root(["../visloc_full"], fl) or U.visloc_fetch("../visloc_full", fl, "full")
print("fetched", root, f"{time.time()-t0:.0f}s", flush=True)
gm, b = U.load_visloc_map(root, fl, 0.8, cache_dir="cache")
df, imgs = U.load_visloc_frames(root, fl, 1)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"]); alt = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
km = np.linalg.norm(np.diff(gt, axis=0), axis=1).sum() / 1000
print(f"flight {fl}: {len(imgs)} photos, {km:.1f} km, map {gm.width_m:.0f} x {gm.height_m:.0f} m, height {np.percentile(alt, [0, 50, 100])}, date {df['date'].iloc[0]}")
c = U.course_from_track(gt)
for col in ("Phi1", "Phi2"):
    d = (df[col].to_numpy(float) - c + 180) % 360 - 180; print(col, "- course median %.1f IQR %.1f" % (np.median(d), np.subtract(*np.percentile(d, [75, 25]))))
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
t0 = time.time()
cal = U.calibrate_camera(D, imgs, alt, yaw, gm, gt, np.linspace(0, len(imgs) - 1, 12).astype(int), hfovs=(22.0, 30.0, 45.0, 60.0, 75.0))
print({k: v for k, v in cal.items() if k != "per_frame"}, f"{time.time()-t0:.0f}s")
