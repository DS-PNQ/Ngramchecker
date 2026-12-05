import sys, time, os, json
sys.path.insert(0, "../nbdev")
import numpy as np, torch
import uavloc_utils as U
torch.set_num_threads(4)
CROP = float(sys.argv[1]) if len(sys.argv) > 1 else 280.0
STRIDE = 80.0
gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
df, imgs = U.load_visloc_frames("../visloc", "03", step=4, reduce=4)
T = len(imgs)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
alts = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
cal = dict(sign=1, offset=356.0, hfov=52.5)          # from t_calib2 (re-run in the notebook)
head = (cal["sign"] * yaw + cal["offset"]) % 360
t0 = time.time()
Q = U.embed_sharded([D], lambda ii: np.stack([U.canonicalize_query(imgs[k], alts[k], head[k], CROP, 224, cal["hfov"]) for k in ii]), T, 32)
grid = U.RefGrid(gm, CROP, STRIDE)
cp = f"cache/grid_{int(CROP)}_{int(STRIDE)}.npy"
if os.path.exists(cp):
    G = np.load(cp)
else:
    G = grid.embed([D], 224, 32); np.save(cp, G)
print(f"grid {grid.Ne}x{grid.Nn}={len(grid)}; embed {time.time()-t0:.0f}s", flush=True)
mu, W = U.fit_whitening(G, 0.5)
for name, (q, g) in {"raw": (Q, G), "whitened": (U.apply_whitening(Q, mu, W), U.apply_whitening(G, mu, W))}.items():
    S = q @ g.T
    err = np.linalg.norm(grid.centers[S.argmax(1)] - gt, axis=1)
    print(f"retrieval {name:9s} median {np.median(err):6.0f} m  <50m {np.mean(err<50):.0%}  <100m {np.mean(err<100):.0%}  <250m {np.mean(err<250):.0%}")
Sw = U.apply_whitening(Q, mu, W) @ U.apply_whitening(G, mu, W).T
sim_maps = np.stack([grid.to_map(s) for s in Sw])
rng = np.random.default_rng(7)
flight = dict(e=gt[:, 0], n=gt[:, 1], heading=head, alt=alts)
sens = U.simulate_sensors(rng, flight)
vo = np.stack(U.dead_reckoning(*gt[0], sens), 1)
print(f"simulated VIO drift: max {np.linalg.norm(vo-gt,axis=1).max():.0f} m over {np.sum(np.linalg.norm(np.diff(gt,axis=0),axis=1))/1000:.1f} km")
def pf(**kw):
    out = U.run_particle_filter(grid, sim_maps, sens, np.random.default_rng(1), n_particles=2000, beta=40.0, **kw)
    e = np.linalg.norm(out["est"] - gt, axis=1)
    return out, e
def fix_fn(k, eh, nh):
    r = U.refine_position_dense(D, imgs[k], alts[k], head[k], gm, eh, nh, search_m=150.0, crop_m=CROP, hfov_deg=cal["hfov"])
    return None if r is None else (r[0], r[1], r[2])
for name, kw in [("plain", dict(entropy_temper=False, recovery=False)), ("temper+recovery", dict()),
                 ("temper+recovery+refine", dict(fix_fn=fix_fn))]:
    t0 = time.time(); out, e = pf(**kw)
    lock = next((k for k in range(T - 5) if np.all(e[k:k+5] < 50)), None)
    print(f"PF {name:24s} median {np.median(e):7.1f} m | after 20: {np.median(e[20:]):7.1f} m  <25m {np.mean(e<25):.0%}  <50m {np.mean(e<50):.0%} lock {lock} fixes {len(out['fixes'])} ({time.time()-t0:.0f}s)", flush=True)
    if out["fixes"]:
        fe = [np.hypot(v[0]-gt[k,0], v[1]-gt[k,1]) for k, v in out["fixes"].items()]
        print(f"   fix error median {np.median(fe):.1f} m, 90th pct {np.percentile(fe, 90):.1f} m")
