import time, json
from common03 import *
import gate_variants as GV
t0 = time.time()
F = [GV.GFrame(sim0[k], grid, ca0) for k in range(T)]
print(f"frames ready ({time.time()-t0:.0f}s); lambda Gaussianised {np.median([f.lG for f in F]):.3f}")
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
            P[s].append({k_: v[1] for k_, v in GV.tests2(F[k], m).items()})
names = [n for n in P[sizes[0]][0] if "local" not in n and "Bonf" not in n]
for a in (0.05, 0.01):
    print(f"\nfalse acceptance in target-absent windows at alpha = {a}")
    for nm in names:
        print(f"{nm:34s}" + "".join(f"{np.mean([p[nm] < a for p in P[s]]):>10.1%}" for s in sizes))
W = [GV.tests2(F[k]) for k in range(T)]
for nm in names:
    ok = np.array([np.hypot(*(grid.centers[W[k][nm][0]] - pc[k])) < 100 for k in range(T)])
    p = np.array([W[k][nm][1] for k in range(T)])
    line = f"{nm:34s} AUROC {C.auroc(ok, -np.log(np.maximum(p, 1e-300))):.3f}"
    for a in (0.05, 0.01):
        acc = p < a
        line += f" | a={a}: pass {acc.mean():.0%}, right passed {np.mean(acc[ok]):.0%}, wrong among passed {np.mean(~ok[acc]) if acc.any() else float('nan'):.0%}"
    print(line)
