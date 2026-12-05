import sys, time, os
sys.path.insert(0, "../nbdev")
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
import numpy as np, cv2, torch
import uavloc_utils as U
torch.set_num_threads(4)
t0 = time.time()
gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
print(f"map {gm.img.shape} gsd {gm.gsd} -> {gm.width_m/1000:.2f} x {gm.height_m/1000:.2f} km in {time.time()-t0:.0f}s", flush=True)
t0 = time.time()
df, imgs = U.load_visloc_frames("../visloc", "03", step=4, reduce=4)
print(f"{len(imgs)} frames {imgs[0].shape} in {time.time()-t0:.0f}s", flush=True)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
alts = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
D = [U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)]
idx = np.linspace(0, len(imgs) - 1, 12).astype(int)
t0 = time.time()
cal = U.calibrate_heading_fov(D, imgs, alts, yaw, gm, gt, idx, crop_m=200, img_px=224,
                              hfovs=(40, 50, 60, 70, 80), angle_step=15)
print(f"calibration {time.time()-t0:.0f}s:", {k: (np.round(v, 3) if isinstance(v, np.ndarray) else v) for k, v in cal.items() if k not in ("angle_scores", "angles")})
course = U.course_from_track(gt)
print("best angles - yaw:", np.round((cal["best_angles"] - yaw[idx] + 180) % 360 - 180))
print("course - yaw (deg):", np.round((course[idx] - yaw[idx] + 180) % 360 - 180))
np.save("cal.npy", cal, allow_pickle=True)
# sanity figure
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(3, 3, figsize=(10, 10))
for r, k in enumerate(idx[[1, 5, 9]]):
    head = cal["sign"] * yaw[k] + cal["offset"]
    ax[r, 0].imshow(imgs[k]); ax[r, 0].set_title(f"frame {k} raw, yaw {yaw[k]:.0f}")
    ax[r, 1].imshow(U.canonicalize_query(imgs[k], alts[k], head, 280, 280, cal["hfov"])); ax[r, 1].set_title("north-up (calibrated)")
    ax[r, 2].imshow(U.crop_north_up(gm, *gt[k], 280, 280)); ax[r, 2].set_title("satellite at GT")
for a in ax.ravel(): a.axis("off")
plt.tight_layout(); plt.savefig("calib_check.png", dpi=70)
