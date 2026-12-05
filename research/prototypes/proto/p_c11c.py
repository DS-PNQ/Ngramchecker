import time, json, pickle
from common03 import *
import gate_variants as GV
t0 = time.time()
F = [GV.GFrame(sim0[k], grid, ca0) for k in range(T)]
full = np.ones(sim0.shape[1:], bool); hp_map, n_map = GV.half_perimeter(full), full.sum()
coef, ecs = GV.fit_vitells_gross([f.zG for f in F])
print(f"VG coefficients (whole map): a={coef[0]:.1f}, b={coef[1]:.1f}; mean EC at u0: {np.round(ecs,1)}; "
      f"implied whole-map trials at u=4: {(coef[1]*GV.ec_densities(4.0)[2] + coef[0]*GV.ec_densities(4.0)[1]) / GV.ec_densities(4.0)[0]:.0f} (C8 n_eff {n_map/ca0:.0f})")
# check: predicted vs observed EC at higher thresholds (2.5, 3, 3.5)
for u in (2.5, 3.0, 3.5):
    r0, r1, r2 = GV.ec_densities(u)
    obs = np.mean([GV.euler_char(f.zG > u) for f in F])
    print(f"  EC at u={u}: observed {obs:.2f}, VG predicted {r0 + coef[0]*r1 + coef[1]*r2:.2f}")
rng = np.random.default_rng(0)
sizes = [500, 1000, 2000, 4000, 7000]
E, N = grid.E, grid.N; e0, e1, n0, n1 = grid.e_coords[0], grid.e_coords[-1], grid.n_coords[0], grid.n_coords[-1]
P = {s: [] for s in sizes}
for k in range(T):
    far = np.hypot(E - pc[k, 0], N - pc[k, 1]) > 280
    for s in sizes:
        for _ in range(3):
            for _t in range(30):
                ce = rng.uniform(e0 + s / 2, e1 - s / 2) if e1 - e0 > s else (e0 + e1) / 2
                cn = rng.uniform(n0 + s / 2, n1 - s / 2) if n1 - n0 > s else (n0 + n1) / 2
                win = (np.abs(E - ce) <= s / 2) & (np.abs(N - cn) <= s / 2); m = win & far
                if m.sum() >= max(9, 0.5 * win.sum()): break
            else: continue
            P[s].append({k_: v[1] for k_, v in GV.tests3(F[k], coef, hp_map, n_map, m).items()})
names = ["C8: exp tail, whole-map null", "C11: random field, Vitells-Gross"]
for a in (0.05, 0.01):
    print(f"\nfalse acceptance in target-absent windows at alpha = {a}")
    for nm in names:
        print(f"{nm:34s}" + "".join(f"{np.mean([p[nm] < a for p in P[s]]):>10.1%}" for s in sizes))
W = [GV.tests3(F[k], coef, hp_map, n_map) for k in range(T)]
for nm in names:
    ok = np.array([np.hypot(*(grid.centers[W[k][nm][0]] - pc[k])) < 100 for k in range(T)])
    p = np.array([W[k][nm][1] for k in range(T)])
    line = f"{nm:34s} AUROC {C.auroc(ok, -np.log(np.maximum(p, 1e-300))):.3f}"
    for a in (0.05, 0.01):
        acc = p < a
        line += f" | a={a}: pass {acc.mean():.0%}, right passed {np.mean(acc[ok]):.0%}, wrong among passed {np.mean(~ok[acc]) if acc.any() else float('nan'):.0%}"
    print(line)
pickle.dump(dict(P=P, sizes=sizes, coef=coef), open("cache/p_c11c.pkl", "wb"))
