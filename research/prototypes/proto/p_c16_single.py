"""C16 single-photo protocol: C15 (p_v2_single.py with V2 queries, 200+280 cascade, refine) with the acceptance rule
replaced by the frozen C16 rule (c16_params.json): calibrated geometric gate, tail-model threshold per search radius,
10 candidates per pass. Retrieval, adapter, self-labels, registration and refinement are unchanged.
Every registration is logged. Ground truth is read only to score the result.

usage: FL=04 p_c16_single.py SPLIT(same|cross)"""
import sys, os, json, time, math
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U, uavloc_conn as C, c16

split = sys.argv[1]
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
P = json.load(open(os.environ.get("C16_PARAMS", "c16_params.json")))
PF = P["flights"][FL]
K = int(P["k_cand"]); PASSES = [float(x) for x in P["passes"]]
GATE = dict(rot=PF["gate"]["rot"], lnscale=tuple(PF["gate"]["lnscale"]))
THR = {r: int(PF["thr"][str(int(r))]) for r in PASSES}
LIMIT = int(os.environ.get("LIMIT", "0"))

prep = json.load(open(f"p_v2_prep{SUF}.json")); cal = prep["calibration"]
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])               # scoring only
alt = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
C20 = os.environ.get("C20_TILT", "") == "1"                           # C20 (prereg_c20.md): test photos' pitch/roll
if C20:                                                               # perturbed; default off
    import c20
    pitch, roll = c20.perturb(pitch, roll, c20.test_union(T))
head = (yaw + cal["offset"]) % 360
lever = U.lever_offset(head, cal["fwd"], cal["right"])
grid = U.RefGrid(gm, 280.0, 80.0)
G_raw = np.load("cache/grid_280_80.npy" if FL == "03" else f"cache/grid{FL}_280_80.npy"); Q_raw = np.load(f"cache/q{FL}_v2_c20.npy" if C20 else f"cache/q{FL}_v2.npy")
mu, W = U.fit_whitening(G_raw, 0.5)
G = U.apply_whitening(G_raw, mu, W); Q = U.apply_whitening(Q_raw, mu, W)

test = np.arange(2, T, 5) if split == "same" else np.arange(int(0.8 * T), T)
train = np.setdiff1d(np.arange(T), test)
if LIMIT:
    test = test[:LIMIT]

# retrieval adapter on self-labels of training photos (identical to p_v2_single.py)
z = np.load("cache/p_v2_cold_s0.npz" if FL == "03" else f"cache/p_v2_{FL}_cold_s0_tb2.npz")
fk, fp = z["fix_k"], z["fix_pos"]
use = np.isin(fk, train)
labels = {int(k): int(np.argmin(np.sum((grid.centers - (p + lever[k])) ** 2, 1))) for k, p in zip(fk[use], fp[use])}
keys = np.array(sorted(labels))
f = C.fit_adapter(Q[keys], G[[labels[k] for k in keys]], "nce", G_all=G, steps=150, tau=0.05, lr=2e-3, lam=1.0)
S = f(Q[test]) @ G.T
print(split, FL, "labels", len(keys), "K", K, "gate", GATE, "thr", THR, flush=True)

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


rows, log = [], []
t0 = time.time()
for i, k in enumerate(test):
    k = int(k)
    cands = peaks(S[i], K)
    top1 = cands[0] - lever[k]
    pos, src, n_reg, inl_acc, r_acc = top1, "top1", 0, 0, 0.0
    ph = F.load_photo(FL, df["filename"][k], 2)
    for sr in PASSES:
        for ci, c in enumerate(cands):
            n_reg += 1
            r = c16.register_raw(M, ph, alt[k], head[k], cal["hfov"], gm, c[0], c[1], sr, pitch[k], roll[k])
            g = 0 if r is None else c16.gated(r[2], r[3], r[4], GATE)
            ok = g >= THR[sr]
            log.append((k, sr, ci, -1 if r is None else r[2], np.nan if r is None else r[3], np.nan if r is None else r[4], int(ok),
                        np.nan if r is None else float(np.hypot(r[0] - lever[k][0] - gt[k, 0], r[1] - lever[k][1] - gt[k, 1]))))
            if ok:
                inl_acc = r[2]; rr = (r[0], r[1])
                n_reg += 1                                  # refinement, unchanged from C15
                r2 = F.register(M, ph, alt[k], head[k], cal["hfov"], gm, r[0], r[1], search_m=100.0, pitch=pitch[k], roll=roll[k], min_inliers=8)
                if r2 is not None and r2[2] >= 40:
                    rr = (r2[0], r2[1])
                pos, src, r_acc = np.array(rr) - lever[k], "verified", sr
                break
        if src == "verified":
            break
    e_top1 = float(np.hypot(*(top1 - gt[k]))); e = float(np.hypot(*(pos - gt[k])))
    rows.append((k, e_top1, e, src == "verified", n_reg, inl_acc, r_acc))
    if i % 25 == 0:
        a = np.array(rows, float)
        print(f"{i:4d}/{len(test)}  R@100 {np.mean(a[:,2]<100):.3f}  verified {a[:,3].mean():.2f}  {time.time()-t0:.0f}s", flush=True)

a = np.array(rows, float)


def metr(e):
    ok = e < 100
    return dict(n=int(len(e)), r100=float(np.mean(ok)), r50=float(np.mean(e < 50)), r25=float(np.mean(e < 25)), r10=float(np.mean(e < 10)),
                median=float(np.median(e)), median_at_success=float(np.median(e[ok])) if ok.any() else None, p90=float(np.percentile(e, 90)))


res = dict(split=split, flight=FL, n_test=int(len(test)), labels=int(len(keys)), k_cand=K, gate=PF["gate"], thr={str(int(k)): v for k, v in THR.items()},
           retrieval_top1=metr(a[:, 1]), verified=metr(a[:, 2]), verified_share=float(a[:, 3].mean()),
           false_accepts=int(np.sum((a[:, 3] == 1) & (a[:, 2] >= 100))), registrations=int(a[:, 4].sum()), seconds=time.time() - t0, limit=LIMIT)
print(json.dumps(res))
tag = f"{os.environ.get('TAG', 'p_c16_single')}{SUF}_{split}" + (f"_lim{LIMIT}" if LIMIT else "")
json.dump(res, open(f"{tag}.json", "w"), indent=1)
np.save(f"cache/{tag}.npy", a)
np.save(f"cache/{tag}_log.npy", np.array(log, float))
