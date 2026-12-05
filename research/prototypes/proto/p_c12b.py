"""C12 at window level: conformal calibration of the C8 statistic for each window size, from windows around
the filter's own fixes (target-absent by construction), checked on target-absent windows of later frames."""
import time, json, pickle
from common03 import *
p1 = pickle.load(open("cache/pass1_03.pkl", "rb")); fix_pos = {k: np.array(v[:2]) for k, v in p1["fixes"].items()}
rng = np.random.default_rng(0)
sizes = [500, 1000, 2000, 4000, 7000]
E, N = grid.E, grid.N; e0, e1, n0, n1 = grid.e_coords[0], grid.e_coords[-1], grid.n_coords[0], grid.n_coords[-1]
def windows(k, centre_xy, s, n=3):
    far = np.hypot(E - centre_xy[0], N - centre_xy[1]) > grid.crop_m
    out = []
    for _ in range(n):
        for _t in range(30):
            ce = rng.uniform(e0 + s / 2, e1 - s / 2) if e1 - e0 > s else (e0 + e1) / 2
            cn = rng.uniform(n0 + s / 2, n1 - s / 2) if n1 - n0 > s else (n0 + n1) / 2
            win = (np.abs(E - ce) <= s / 2) & (np.abs(N - cn) <= s / 2); m = win & far
            if m.sum() >= max(9, 0.5 * win.sum()): break
        else: continue
        t = C.peak_test(sim0[k], grid, ca0, mask=m); out.append(-np.log(max(t["p_post"], 1e-300)))
    return out
cal = {s: {} for s in sizes}; test = {s: {} for s in sizes}
for k in range(T):
    for s in sizes:
        if k in fix_pos: cal[s][k] = windows(k, fix_pos[k], s)
        test[s][k] = windows(k, pc[k], s)
res = {}
for a in (0.05, 0.1):
    print(f"\nfalse acceptance in target-absent windows of later frames, alpha {a} (calibration from earlier fixes, at least 10)")
    rc, r8 = [], []
    for s in sizes:
        fa_c, fa_8 = [], []
        for k in range(T):
            cs = np.concatenate([cal[s][j] for j in cal[s] if j < k] or [np.array([])])
            if sum(1 for j in cal[s] if j < k) < 10: continue
            for v in test[s][k]:
                fa_c.append((1 + np.sum(cs >= v)) / (len(cs) + 1) <= a); fa_8.append(np.exp(-v) < a)
        rc.append(np.mean(fa_c)); r8.append(np.mean(fa_8))
    print(f"{'C8 test':28s}" + "".join(f"{x:>9.1%}" for x in r8))
    print(f"{'C12 conformal from fixes':28s}" + "".join(f"{x:>9.1%}" for x in rc))
    res[str(a)] = dict(sizes=sizes, c8=r8, c12=rc)
json.dump(res, open("p_c12b.json", "w"), indent=1)
