import sys
sys.path.insert(0, "../nbdev")
import numpy as np, torch
import uavloc_utils as U
torch.set_num_threads(4)
gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
df, imgs = U.load_visloc_frames("../visloc", "03", step=4, reduce=4)
T = len(imgs); gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
alts = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float); head = (yaw + 356.0) % 360
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
Q = U.embed_sharded([D], lambda ii: np.stack([U.canonicalize_query(imgs[k], alts[k], head[k], 280, 224, 52.5) for k in ii]), T, 32)
grid = U.RefGrid(gm, 280.0, 80.0); G = np.load("cache/grid_280_80.npy")
mu, W = U.fit_whitening(G, 0.5); S = U.apply_whitening(Q, mu, W) @ U.apply_whitening(G, mu, W).T
sim = np.stack([grid.to_map(s) for s in S])
rerr = np.linalg.norm(grid.centers[S.argmax(1)] - gt, axis=1)
sens = U.simulate_sensors(np.random.default_rng(7), dict(e=gt[:, 0], n=gt[:, 1], heading=head, alt=alts))
out = U.run_particle_filter(grid, sim, sens, np.random.default_rng(1), n_particles=2000, beta=40.0)
err = np.linalg.norm(out["est"] - gt, axis=1)
vo_step = np.hypot(sens["vo_de"], sens["vo_dn"]); gt_step = np.linalg.norm(np.diff(gt, axis=0), axis=1)
for k in range(16, 34):
    print(f"{k:3d} err {err[k]:6.0f} spread {out['spread'][k]:6.0f} conf {out['conf'][k]:.3f} injected {int(out['injected'][k]):4d} "
          f"retr_err {rerr[k]:6.0f} step gt {gt_step[k-1]:4.0f} vo {vo_step[k-1]:4.0f} gt=({gt[k,0]:.0f},{gt[k,1]:.0f})")
