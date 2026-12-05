import time, json
from common03 import *
import gate_variants as GV
t0 = time.time()
LOCAL = 21                          # 21 cells x 80 m = 1.7 km background scale
F = [GV.Frame(sim0[k], grid, ca0, LOCAL) for k in range(T)]
print(f"frames ready ({time.time()-t0:.0f}s); corr cell {ca0:.0f} cells; lambda global {np.median([f.lg for f in F]):.3f}, local {np.median([f.ll for f in F]):.3f}")
# Gaussian tail check on the robust z of the background (whole map minus 1 crop around the truth)
zz = np.concatenate([F[k].zg.ravel()[np.hypot(*(grid.centers - pc[k]).T) > 280] for k in range(T)])
zl = np.concatenate([F[k].zl.ravel()[np.hypot(*(grid.centers - pc[k]).T) > 280] for k in range(T)])
from scipy.stats import norm
for u in (2, 3, 4):
    print(f"tail P(z>{u}): global {np.mean(zz>u):.2e}, local {np.mean(zl>u):.2e}, Gaussian {norm.sf(u):.2e}")
# 1) calibration on target-absent windows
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
            P[s].append({k_: v[1] for k_, v in GV.tests(F[k], m).items()})
names = list(P[sizes[0]][0])
print(f"calibration done ({time.time()-t0:.0f}s)")
res = {"calibration": {}, "power": {}}
for a in (0.05, 0.01):
    print(f"\nfalse acceptance in target-absent windows at alpha = {a}")
    print(f"{'variant':34s}" + "".join(f"{s/1000:>7.1f} km" for s in sizes))
    for nm in names:
        row = [np.mean([p[nm] < a for p in P[s]]) for s in sizes]
        res["calibration"].setdefault(str(a), {})[nm] = row
        print(f"{nm:34s}" + "".join(f"{r:>10.1%}" for r in row))
# 2) power on the whole map
W = [GV.tests(F[k]) for k in range(T)]
print("\nwhole map: AUROC (right <100 m vs wrong peak) and acceptance")
for nm in names:
    ok = np.array([np.hypot(*(grid.centers[W[k][nm][0]] - pc[k])) < 100 for k in range(T)])
    p = np.array([W[k][nm][1] for k in range(T)])
    au = C.auroc(ok, -np.log(np.maximum(p, 1e-300)))
    line = f"{nm:34s} right peaks {ok.mean():.0%}  AUROC {au:.3f}"
    res["power"][nm] = {"right": float(ok.mean()), "auroc": au}
    for a in (0.05, 0.01):
        acc = p < a
        line += f" | a={a}: pass {acc.mean():.0%}, right passed {np.mean(acc[ok]):.0%}, wrong among passed {np.mean(~ok[acc]) if acc.any() else float('nan'):.0%}"
        res["power"][nm][str(a)] = dict(pass_=float(acc.mean()), right_passed=float(np.mean(acc[ok])), wrong_among=float(np.mean(~ok[acc])) if acc.any() else None)
    print(line)
json.dump(res, open("p_c11.json", "w"), indent=1)
print(f"done {time.time()-t0:.0f}s")
