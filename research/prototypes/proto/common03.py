"""Shared setup for the C11-C14 prototypes: UAV-VisLoc flight 03 at reduced scale (every 4th photo, ViT-S/14 at
224 px, 80 m grid), whitened descriptors, zero-shot similarity maps."""
import sys
sys.path.insert(0, "../nbdev")
import numpy as np
import uavloc_utils as U, uavloc_conn as C

gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
df, imgs = U.load_visloc_frames("../visloc", "03", step=4, reduce=4)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"]); alts = df["height"].to_numpy(float)
head = (df["Phi1"].to_numpy(float) + 356.0) % 360; lever = U.lever_offset(head, 18.3, 4.8); pc = gt + lever
grid = U.RefGrid(gm, 280.0, 80.0); G_raw = np.load("cache/grid_280_80.npy"); Q_raw = np.load("cache/q03_s4.npy")
T = len(Q_raw)
mu, W = U.fit_whitening(G_raw, 0.5); G = U.apply_whitening(G_raw, mu, W); Q = U.apply_whitening(Q_raw, mu, W)
S0 = Q @ G.T
sim0 = np.stack([grid.to_map(s) for s in S0])
ca0 = C.corr_cells(sim0)
true_cell = np.array([int(np.argmin(np.sum((grid.centers - pc[k]) ** 2, 1))) for k in range(T)])

def sensors(seed):
    return U.simulate_sensors(np.random.default_rng(1000 + seed), dict(e=gt[:, 0], n=gt[:, 1], heading=head, alt=alts))
