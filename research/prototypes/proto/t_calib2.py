import sys, time, os
sys.path.insert(0, "../nbdev")
import numpy as np, torch
import uavloc_utils as U
torch.set_num_threads(4)
gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
df, imgs = U.load_visloc_frames("../visloc", "03", step=4, reduce=4)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
alts = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
for seed_idx in [np.linspace(0, len(imgs) - 1, 16).astype(int), np.linspace(0, len(imgs) - 1, 12).astype(int), np.linspace(3, len(imgs) - 4, 12).astype(int)]:
    t0 = time.time()
    cal = U.calibrate_camera(D, imgs, alts, yaw, gm, gt, seed_idx)
    print(f"{time.time()-t0:.0f}s", {k: v for k, v in cal.items() if k != "per_frame"})

