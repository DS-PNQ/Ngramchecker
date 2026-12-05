import sys, time, math
sys.path.insert(0, "../nbdev")
import numpy as np
import uavloc_utils as U, uavloc_conn as C
gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
df, imgs = U.load_visloc_frames("../visloc", "03", step=4, reduce=4)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"]); alts = df["height"].to_numpy(float)
head = (df["Phi1"].to_numpy(float) + 356.0) % 360; lever = U.lever_offset(head, 18.3, 4.8); pc = gt + lever
grid = U.RefGrid(gm, 280.0, 80.0); sim = np.load("cache/sim_80.npy"); T = len(sim)
ca = C.corr_cells(sim)
rng = np.random.default_rng(0)
cal = C.window_calibration(sim, grid, pc, [500, 1000, 2000, 4000, 7000], ca, rng, n_windows=2)
a = 0.05; s0 = cal[500]; fa0 = np.mean(s0[:, 2] < a)
thr_raw = np.quantile(s0[:, 0], 1 - fa0); thr_psr = np.quantile(s0[:, 1], 1 - fa0)
for s, r in cal.items():
    print(f"absent window {s:5d} m (n_eff {np.median(r[:,3]):6.1f}): false accepts raw {np.mean(r[:,0] > thr_raw):.0%} PSR {np.mean(r[:,1] > thr_psr):.0%} LEE {np.mean(r[:,2] < a):.0%}")
res = {}
def run(name, **kw):
    out = []
    for seed in range(4):
        sens = U.simulate_sensors(np.random.default_rng(100 + seed), dict(e=gt[:, 0], n=gt[:, 1], heading=head, alt=alts))
        extra = {}
        if "props" in kw:
            extra["proposals"] = kw["props"](sens)
        o = U.run_particle_filter(grid, sim, sens, np.random.default_rng(seed), n_particles=2000, beta=40.0,
                                  **{k: v for k, v in kw.items() if k != "props"}, **extra)
        e = np.linalg.norm(o["est"] - pc, axis=1)
        out.append((np.median(e[20:]), np.mean(e[20:] > 500), o["injected"].sum()))
    out = np.array(out)
    print(f"{name:34s} median after 20: {np.round(out[:,0]).astype(int)} | >500 m {out[:,1].mean():.0%} | injected/run {out[:,2].mean():.0f}", flush=True)
t0 = time.time()
run("plain (no recovery)", entropy_temper=False, recovery=False)
run("tempered, no recovery", recovery=False)
run("AMCL recovery (default)")
run("robust floor 1% + cap 10%", outlier_floor=0.01, max_inject=0.10)
for a in (0.05, 0.01):
    props, _ = C.gated_proposals(sim, grid, 40.0, a, ca)
    run(f"LEE-gated recovery a={a}", props=lambda s, p=props: p)
def seqprops(sens, L, a):
    Z = C.sequence_maps(sim, sens, grid, L); caz = C.corr_cells(Z)
    return C.gated_proposals(Z, grid, 40.0, a, caz)[0]
for L in (3, 5):
    run(f"sequence(L={L}) + LEE a=0.05", props=lambda s, L=L: seqprops(s, L, 0.05))
print(f"{time.time()-t0:.0f}s")
