import sys
sys.path.insert(0, "../nbdev")
import numpy as np, torch, itertools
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
np.save("cache/sim_80.npy", sim)
res = {}
for floor, inj, temper in itertools.product([0.0, 1e-3, 1e-2, 5e-2], [0.25, 0.1, 0.03], [True]):
    meds, bad = [], []
    for seed in range(4):
        sens = U.simulate_sensors(np.random.default_rng(100 + seed), dict(e=gt[:, 0], n=gt[:, 1], heading=head, alt=alts))
        out = U.run_particle_filter(grid, sim, sens, np.random.default_rng(seed), n_particles=2000, beta=40.0,
                                    entropy_temper=temper, outlier_floor=floor, max_inject=inj)
        e = np.linalg.norm(out["est"] - gt, axis=1)
        meds.append(np.median(e[20:])); bad.append(np.mean(e[20:] > 500))
    print(f"floor {floor:6.3f} inject<={inj:4.2f}: median after 20 = {np.median(meds):6.1f} m (seeds {np.round(meds).astype(int)}), >500 m: {np.mean(bad):.0%}", flush=True)
for seed in range(4):
    sens = U.simulate_sensors(np.random.default_rng(100 + seed), dict(e=gt[:, 0], n=gt[:, 1], heading=head, alt=alts))
    out = U.run_particle_filter(grid, sim, sens, np.random.default_rng(seed), n_particles=2000, beta=40.0, entropy_temper=False, recovery=False)
    e = np.linalg.norm(out["est"] - gt, axis=1); print(f"plain seed {seed}: median after 20 {np.median(e[20:]):.0f} m, >500 m {np.mean(e[20:] > 500):.0%}")
