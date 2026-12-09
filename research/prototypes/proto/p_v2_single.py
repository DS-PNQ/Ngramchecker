"""Single-photo protocol on flight 03, as close to ContinuLoc's as we can get:
80/20 splits, each test photo localized on its own (no sequence, no VIO), top-5 candidates verified by
registration (ContinuLoc refines its top-5 with GIM; we use SuperPoint+LightGlue).
ContinuLoc trains on the training photos with ground truth; we train only the linear InfoNCE adapter, on
self-labels: the fixes that the sequential system accepted on training photos (no ground truth).

usage: p_v2_single.py SPLIT(same|cross) [adapter(self|none)] [seq_run_npz]"""
import sys, json, time, math
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U, uavloc_conn as C

split = sys.argv[1] if len(sys.argv) > 1 else "same"
adapt = sys.argv[2] if len(sys.argv) > 2 else "self"
import os
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
run = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "-" else ("cache/p_v2_cold_s0.npz" if FL == "03" else f"cache/p_v2_{FL}_cold_s0_tb2.npz")
SEARCH_ARG = sys.argv[4] if len(sys.argv) > 4 else "200"
CASCADE = "+" in SEARCH_ARG                                     # e.g. "200+280": all candidates at 200, then all at 280
PASSES = [float(x) for x in SEARCH_ARG.split("+")]
SEARCH = PASSES[-1]                                             # registration search radius around each candidate
REFINE = len(sys.argv) > 5 and sys.argv[5] == "refine"         # second, fine registration around a wide-window result
prep = json.load(open(f"p_v2_prep{SUF}.json")); cal = prep["calibration"]
K = 5
def thr_for(sr):
    """Twice the largest inlier count at known-wrong places for this search radius, floor 40 (p_null.py RADIUS)."""
    import os
    f = f"p_null{int(sr)}{SUF}.json"
    if not os.path.exists(f):
        assert sr <= 150, f"run p_null.py {int(sr)} first"
        f = f"p_v2_prep{SUF}.json"
        return int(max(40, 2 * json.load(open(f))["null_inliers"]["max"]))
    return int(max(40, 2 * json.load(open(f))["max"]))


THR = thr_for(SEARCH)
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
alt = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
head = (yaw + cal["offset"]) % 360
lever = U.lever_offset(head, cal["fwd"], cal["right"])
grid = U.RefGrid(gm, 280.0, 80.0)
import os
QFILE = os.environ.get("QFILE", "cache/q03_s1.npy")      # query descriptors; q03_v2.npy = calibrated camera + attitude, 3 crop sides
QTAG = os.environ.get("QTAG", "")
G_raw = np.load("cache/grid_280_80.npy" if FL == "03" else f"cache/grid{FL}_280_80.npy"); Q_raw = np.load(QFILE)
mu, W = U.fit_whitening(G_raw, 0.5)
G = U.apply_whitening(G_raw, mu, W); Q = U.apply_whitening(Q_raw, mu, W)

if split == "same":
    test = np.arange(2, T, 5)
else:
    test = np.arange(int(0.8 * T), T)
train = np.setdiff1d(np.arange(T), test)
LIMIT = int(os.environ.get("LIMIT", "0"))                    # >0: only the first LIMIT test photos (smoke tests)
if LIMIT:
    test = test[:LIMIT]

info = {}
if adapt == "self":
    z = np.load(run)
    fk, fp = z["fix_k"], z["fix_pos"]
    use = np.isin(fk, train)
    labels = {int(k): int(np.argmin(np.sum((grid.centers - (p + lever[k])) ** 2, 1))) for k, p in zip(fk[use], fp[use])}
    keys = np.array(sorted(labels))
    lab_err = np.array([np.hypot(*(fp[list(fk).index(k)] - gt[k])) for k in keys])
    info = dict(labels=int(len(keys)), label_err_median=float(np.median(lab_err)), label_err_max=float(lab_err.max()))
    f = C.fit_adapter(Q[keys], G[[labels[k] for k in keys]], "nce", G_all=G, steps=150, tau=0.05, lr=2e-3, lam=1.0)
    Qt = f(Q[test])
else:
    Qt = Q[test]
S = Qt @ G.T
print(split, adapt, info, flush=True)

M = F.Matcher("lightglue")


def peaks(s, k_max, sep=400.0):
    out = []
    for j in np.argsort(s)[::-1]:
        c = grid.centers[j]
        if all(np.hypot(*(c - o)) > sep for o in out):
            out.append(c)
        if len(out) == k_max:
            break
    return out


rows = []
t0 = time.time()
for i, k in enumerate(test):
    cands = peaks(S[i], K)
    top1 = cands[0] - lever[k]
    pos, src, n_reg, inl_acc, r_acc = top1, "top1", 0, 0, 0.0
    ph = F.load_photo(FL, df["filename"][k], 2)
    for sr in PASSES:
        thr = thr_for(sr)
        for c in cands:
            n_reg += 1
            r = F.register(M, ph, alt[k], head[k], cal["hfov"], gm, c[0], c[1], search_m=sr, pitch=pitch[k], roll=roll[k], min_inliers=8)
            if r is not None and r[2] >= thr:
                inl_acc = r[2]                           # inliers of the accepting registration (before refinement)
                if REFINE:
                    n_reg += 1
                    r2 = F.register(M, ph, alt[k], head[k], cal["hfov"], gm, r[0], r[1], search_m=100.0, pitch=pitch[k], roll=roll[k], min_inliers=8)
                    if r2 is not None and r2[2] >= 40:
                        r = r2
                pos, src, r_acc = np.array([r[0], r[1]]) - lever[k], "verified", sr
                break
        if src == "verified":
            break
    e_top1 = float(np.hypot(*(top1 - gt[k]))); e = float(np.hypot(*(pos - gt[k])))
    rows.append((k, e_top1, e, src == "verified", n_reg, inl_acc, r_acc))
    if i % 25 == 0:
        a = np.array(rows, float)
        print(f"{i:4d}/{len(test)}  R@100 {np.mean(a[:,2]<100):.3f}  med {np.median(a[:,2]):.1f}  verified {a[:,3].mean():.2f}  {time.time()-t0:.0f}s", flush=True)

a = np.array(rows, float)


def metr(e):
    ok = e < 100
    return dict(n=int(len(e)), r100=float(np.mean(ok)), r50=float(np.mean(e < 50)), r25=float(np.mean(e < 25)), r10=float(np.mean(e < 10)),
                median=float(np.median(e)), median_at_success=float(np.median(e[ok])) if ok.any() else None, p90=float(np.percentile(e, 90)))


res = dict(split=split, adapter=adapt, **info, n_test=int(len(test)), retrieval_top1=metr(a[:, 1]), verified_top5=metr(a[:, 2]),
           verified_share=float(a[:, 3].mean()), registrations=int(a[:, 4].sum()), seconds=time.time() - t0)
print(json.dumps(res))
res.update(search_m=SEARCH, passes=PASSES, refine=REFINE, thr=THR, thr_per_pass=[thr_for(x) for x in PASSES])
suf = "" if SEARCH == 200 and not REFINE and not CASCADE else f"_r{'c'.join(str(int(x)) for x in PASSES)}{'f' if REFINE else ''}"
res.update(qfile=QFILE)
suf += QTAG
json.dump(res, open(f"p_v2_single{SUF}_{split}_{adapt}{suf}.json", "w"), indent=1)
np.save(f"cache/p_v2_single{SUF}_{split}_{adapt}{suf}.npy", a)
