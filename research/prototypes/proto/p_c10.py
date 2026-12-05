import sys, time, math, os
sys.path.insert(0, "../nbdev")
import numpy as np, torch
from scipy.stats import spearmanr
import uavloc_utils as U, uavloc_conn as C
torch.set_num_threads(4)
CA = "../cache"; lat, lon, A = 47.0575, 7.6280, 4000
t0 = time.time()
ref = U.fetch_swissimage(lat, lon, A, "current", 17, CA); qry = U.fetch_swissimage(lat, lon, A, "2018", 17, CA)
arc = U.fetch_swissimage(lat, lon, A, "2021", 17, CA)
print(f"maps {time.time()-t0:.0f}s", flush=True)
rng = np.random.default_rng(7); T = 240
fl = U.simulate_flight(rng, ref, T, 30.0, margin_m=280 / 2 + 160, alt_range=(300.0, 380.0)); sens0 = U.simulate_sensors(rng, fl)
qs = []
for k in range(T):
    v = U.render_uav_view(qry, fl["e"][k], fl["n"][k], fl["alt"][k], fl["heading"][k], sens0["pitch"][k], sens0["roll"][k], 70.0, 448)
    v = U.appearance_shift(v, rng)
    qs.append(U.canonicalize_query(v, sens0["alt_est"][k], sens0["heading_est"][k], 280.0, 224, 70.0, sens0["pitch_est"][k], sens0["roll_est"][k]))
qs = np.stack(qs); gt = np.stack([fl["e"], fl["n"]], 1)
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
grid = U.RefGrid(ref, 280.0, 60.0)
f = "cache/swiss4k_60.npz"
if os.path.exists(f):
    z = np.load(f); Gc, Ga, Qr = z["Gc"], z["Ga"], z["Q"]
else:
    Gc = grid.embed([D], 224, 32); Ga = grid.embed([D], 224, 32, source_map=arc); Qr = U.embed_sharded([D], lambda ii: qs[ii], T, 32)
    np.savez(f, Gc=Gc, Ga=Ga, Q=Qr)
print(f"embedded {len(grid)} x2 + {T} in {time.time()-t0:.0f}s", flush=True)
mu, W = U.fit_whitening(Gc, 0.5)
Gcw, Gaw, Qw = U.apply_whitening(Gc, mu, W), U.apply_whitening(Ga, mu, W), U.apply_whitening(Qr, mu, W)
Sc = Qw @ Gcw.T; Sa = Qw @ Gaw.T
variants = {"current map": Sc, "max over epochs": np.maximum(Sc, Sa), "mean descriptor": Qw @ C.l2n(Gcw + Gaw).T}
for nm, S in variants.items():
    e = np.linalg.norm(grid.centers[S.argmax(1)] - gt, axis=1); print(f"retrieval {nm:16s} median {np.median(e):5.0f} m <50 m {np.mean(e<50):.0%}")
wmap, chmap = C.change_weight(Gcw, Gaw, grid, floor=0.3)
e = np.linalg.norm(grid.centers[Sc.argmax(1)] - gt, axis=1)
ch_true = grid.interp(chmap, gt[:, 0], gt[:, 1])
print("Spearman(retrieval error, archive change at true place):", spearmanr(e, ch_true))
sims = {nm: np.stack([grid.to_map(s) for s in S]) for nm, S in variants.items()}
for nm in ["current map", "max over epochs"]:
    sm = sims[nm]; ca = C.corr_cells(sm)
    for cw_name, cw in [("", None), (" + change weight", wmap)]:
        for rec in ["AMCL", "LEE"]:
            res = []
            for seed in range(4):
                sens = U.simulate_sensors(np.random.default_rng(200 + seed), fl)
                pr = None if rec == "AMCL" else C.gated_proposals(sm, grid, 40.0, 0.05, ca)[0]
                o = U.run_particle_filter(grid, sm, sens, np.random.default_rng(seed), n_particles=3000, beta=40.0, cell_weight=cw, proposals=pr)
                er = np.linalg.norm(o["est"] - gt, axis=1); res.append((np.median(er[30:]), np.mean(er[30:] > 500)))
            res = np.array(res)
            print(f"PF {nm}{cw_name:17s} {rec:4s}: median after 30 {np.round(res[:,0]).astype(int)} | >500 m {res[:,1].mean():.0%}", flush=True)
