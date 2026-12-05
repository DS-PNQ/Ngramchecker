import sys, time, math
sys.path.insert(0, "../nbdev")
import numpy as np
from scipy import ndimage, stats
import uavloc_utils as U, uavloc_conn as C
gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
df, imgs = U.load_visloc_frames("../visloc", "03", step=4, reduce=4)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
head = (df["Phi1"].to_numpy(float) + 356.0) % 360; pc = gt + U.lever_offset(head, 18.3, 4.8)
grid = U.RefGrid(gm, 280.0, 80.0); sim = np.load("cache/sim_80.npy"); T = len(sim)
E, N = grid.E, grid.N

def local_max(S, rad):
    fp = np.hypot(*np.mgrid[-rad:rad+1, -rad:rad+1]) <= rad
    return (S == ndimage.maximum_filter(S, footprint=fp, mode="nearest"))

def test(S, mask, method, rad_cells=3, excl=280.0):
    vals = np.where(mask, S, -np.inf)
    j = np.unravel_index(np.argmax(vals), S.shape); r = S[j]
    far = np.hypot(E - E[j], N - N[j]) > excl
    if method == "exp":            # exponential tail fitted on all background cells of the whole map
        bg = S[far]; q = 0.9; u = np.quantile(bg, q); sig = (bg[bg > u] - u).mean()
        p = (1 - q) * math.exp(-max(r - u, 0) / sig); n = mask.sum() / 15.0
    elif method == "lmgauss":      # gaussian on local maxima of the whole map (background), n = local maxima in window
        lm = local_max(S, rad_cells)
        bg = S[lm & far]; mu, sd = bg.mean(), bg.std() + 1e-9
        p = stats.norm.sf((r - mu) / sd); n = max(1, (lm & mask).sum())
    elif method == "lmexp":        # exponential tail on local maxima
        lm = local_max(S, rad_cells)
        bg = np.sort(S[lm & far]); u = np.quantile(bg, 0.5); sig = (bg[bg > u] - u).mean()
        p = 0.5 * math.exp(-max(r - u, 0) / sig); n = max(1, (lm & mask).sum())
    return -math.expm1(n * math.log1p(-min(p, 1 - 1e-12))), j

rng = np.random.default_rng(0)
sizes = [500, 1000, 2000, 4000, 7000]
res = {m: {s: [] for s in sizes} for m in ["exp", "lmgauss", "lmexp"]}
t0 = time.time()
for k in range(0, T, 2):
    far_t = np.hypot(E - pc[k, 0], N - pc[k, 1]) > 280
    for s in sizes:
        for _ in range(2):
            for _t in range(30):
                ce = rng.uniform(E.min() + s/2, E.max() - s/2) if E.max() - E.min() > s else E.mean()
                cn = rng.uniform(N.min() + s/2, N.max() - s/2) if N.max() - N.min() > s else N.mean()
                win = (np.abs(E - ce) <= s/2) & (np.abs(N - cn) <= s/2); m = win & far_t
                if m.sum() >= max(9, 0.5 * win.sum()): break
            for meth in res:
                res[meth][s].append(test(sim[k], m, meth)[0])
print(f"{time.time()-t0:.0f}s")
for meth in res:
    print(meth, " ".join(f"{s}m: {np.mean(np.array(v) < 0.05):.0%}/{np.mean(np.array(v) < 0.01):.0%}" for s, v in res[meth].items()))
# whole map, target present: power & ranking
full = np.ones_like(sim[0], bool)
for meth in res:
    out = [test(sim[k], full, meth) for k in range(T)]
    p = np.array([o[0] for o in out]); ok = np.array([np.hypot(E[o[1]] - pc[k, 0], N[o[1]] - pc[k, 1]) < 100 for k, o in enumerate(out)])
    print(f"{meth}: AUROC {C.auroc(ok, -np.log(p + 1e-300)):.3f}; pass@0.05 {np.mean(p < .05):.0%} wrong-among-passed {np.mean(~ok[p < .05]):.0%}; pass@0.01 {np.mean(p<.01):.0%} wrong {np.mean(~ok[p<.01]) if (p<.01).any() else float('nan'):.0%}")
