import sys, time, math, os
sys.path.insert(0, "../nbdev")
import numpy as np, torch
import uavloc_utils as U, uavloc_conn as C
torch.set_num_threads(4)
gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
df, imgs = U.load_visloc_frames("../visloc", "03", step=4, reduce=4)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"]); alts = df["height"].to_numpy(float)
head = (df["Phi1"].to_numpy(float) + 356.0) % 360; lever = U.lever_offset(head, 18.3, 4.8); pc = gt + lever
grid = U.RefGrid(gm, 280.0, 80.0); G_raw = np.load("cache/grid_280_80.npy"); T = len(imgs)
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
if os.path.exists("cache/q03_s4.npy"):
    Q_raw = np.load("cache/q03_s4.npy")
else:
    Q_raw = U.embed_sharded([D], lambda ii: np.stack([U.canonicalize_query(imgs[k], alts[k], head[k], 280, 224, 52.3) for k in ii]), T, 32)
    np.save("cache/q03_s4.npy", Q_raw)
mu, W = U.fit_whitening(G_raw, 0.5); G = U.apply_whitening(G_raw, mu, W); Q = U.apply_whitening(Q_raw, mu, W)
S0 = Q @ G.T; sim0 = np.stack([grid.to_map(s) for s in S0])
ca = C.corr_cells(sim0)
def fix(k, e, n):
    if k % 3: return None
    r = U.refine_position_dense(D, imgs[k], alts[k], head[k], gm, e, n, search_m=150.0, crop_m=280.0, hfov_deg=52.3)
    return None if r is None else (r[0], r[1], r[2])
sens = U.simulate_sensors(np.random.default_rng(100), dict(e=gt[:, 0], n=gt[:, 1], heading=head, alt=alts))
props, _ = C.gated_proposals(sim0, grid, 40.0, 0.05, ca)
t0 = time.time()
o = U.run_particle_filter(grid, sim0, sens, np.random.default_rng(0), n_particles=2000, beta=40.0, fix_fn=fix, proposals=props)
fx = o["fixes"]; fe = np.array([np.hypot(*(np.array(v[:2]) - pc[k])) for k, v in fx.items()])
print(f"pass 1 ({time.time()-t0:.0f}s): {len(fx)} fixes, fix error median {np.median(fe):.1f} m, >100 m: {np.mean(fe>100):.0%}; PF median {np.median(np.linalg.norm(o['est']-pc,axis=1)):.0f} m")
labels = C.fixes_to_labels(fx, grid)
oracle = {k: int(np.argmin(np.sum((grid.centers - pc[k]) ** 2, 1))) for k in fx}
err0 = np.linalg.norm(grid.centers[S0.argmax(1)] - pc, axis=1)
for lab_name, lab in [("fix labels", labels), ("oracle labels", oracle)]:
    for kind, kw in [("mean", {}), ("ridge", dict(lam=1.0)), ("ridge", dict(lam=0.1)), ("nce", dict(lam=1.0, steps=100))]:
        t0 = time.time()
        S1, ad = C.online_adapted_sims(Q, G, lab, kind, refit_every=12, min_labels=10, **kw)
        e1 = np.linalg.norm(grid.centers[S1.argmax(1)] - pc, axis=1)
        print(f"{lab_name:13s} {kind:5s} {str(kw):24s}: adapted {ad.sum():3d} frames | retrieval median {np.median(err0[ad]):5.0f} -> {np.median(e1[ad]):5.0f} m, "
              f"<100 m {np.mean(err0[ad]<100):.0%} -> {np.mean(e1[ad]<100):.0%} ({time.time()-t0:.0f}s)", flush=True)
