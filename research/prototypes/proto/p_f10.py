import sys, time
sys.path.insert(0, "../nbdev")
import numpy as np, torch, cv2
import uavloc_utils as U
torch.set_num_threads(4)
root = U.find_visloc_root(["../visloc_full"], "10")
gm, b = U.load_visloc_map(root, "10", 0.8, cache_dir="cache")
df, imgs = U.load_visloc_frames(root, "10", 2)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"]); alt = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
print("map", gm.width_m, gm.height_m, "heights", np.percentile(alt, [0, 50, 100]), "gt range", gt.min(0), gt.max(0))
c = U.course_from_track(gt)
for col in ("Phi1", "Phi2"):
    d = (df[col].to_numpy(float) - c + 180) % 360 - 180; print(col, "- course median", np.median(d), "IQR", np.subtract(*np.percentile(d, [75, 25])))
print("Omega/Kappa abs max", np.abs(df["Omega"]).max(), np.abs(df["Kappa"]).max())
cv2.imwrite("f10_photo.jpg", cv2.cvtColor(imgs[10], cv2.COLOR_RGB2BGR))
cv2.imwrite("f10_map.jpg", cv2.cvtColor(U.crop_north_up(gm, *gt[10], 600, 600), cv2.COLOR_RGB2BGR))
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
t0 = time.time()
cal = U.calibrate_camera(D, imgs, alt, yaw, gm, gt, np.linspace(0, len(imgs) - 1, 12).astype(int), hfovs=(15.0, 22.0, 30.0, 45.0, 60.0, 75.0))
print({k: v for k, v in cal.items() if k != "per_frame"}, f"{time.time()-t0:.0f}s")
