import sys
sys.path.insert(0, "../nbdev")
import numpy as np, torch, time
import uavloc_utils as U
torch.set_num_threads(4)
gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
df, imgs = U.load_visloc_frames("../visloc", "03", step=4, reduce=4)
T = len(imgs); gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
alts = df["height"].to_numpy(float); head = (df["Phi1"].to_numpy(float) + 356.0) % 360
lever = U.lever_offset(head, 18.3, 4.8)
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
grid = U.RefGrid(gm, 280.0, 80.0); sim = np.load("cache/sim_80.npy")
def fix(k, e, n):
    if k % 3: return None
    r = U.refine_position_dense(D, imgs[k], alts[k], head[k], gm, e, n, search_m=150.0, crop_m=280.0, hfov_deg=52.3)
    return None if r is None else (r[0], r[1], r[2])
for name, kw in [("default", {}), ("robust", dict(outlier_floor=0.01, max_inject=0.1))]:
    for seed in range(3):
        t0 = time.time()
        sens = U.simulate_sensors(np.random.default_rng(100 + seed), dict(e=gt[:, 0], n=gt[:, 1], heading=head, alt=alts))
        out = U.run_particle_filter(grid, sim, sens, np.random.default_rng(seed), n_particles=2000, beta=40.0, fix_fn=fix, **kw)
        e = np.linalg.norm(out["est"] - lever - gt, axis=1)
        print(f"{name:8s} seed {seed}: refined median {np.median(e):6.1f} m, after 20 {np.median(e[20:]):6.1f} m, "
              f">500 m {np.mean(e > 500):.0%}, <50 m {np.mean(e < 50):.0%}, fixes {len(out['fixes'])} ({time.time()-t0:.0f}s)", flush=True)
