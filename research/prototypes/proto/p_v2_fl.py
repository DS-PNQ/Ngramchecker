"""v2 system on UAV-VisLoc flight 03, every photo (768), CPU.

Coarse: zero-shot ViT-S retrieval (80 m grid), particle filter with simulated VIO, entropy tempering,
        look-elsewhere-gated AMCL recovery (C8, alpha 0.05).
Fine:   every frame, SuperPoint+LightGlue registration of the attitude-corrected photo against the map window
        at the filter estimate; accepted if inliers >= a threshold set from the null distribution of inliers at
        wrong places (p_v2_prep); fused as a Gaussian fix.
Lost:   when the spread is large or local registration failed twice in a row, the top-K retrieval peaks are
        verified geometrically; a verified peak re-seeds the filter (verified recovery).
Output: causal estimate of the logged GPS position per frame; errors against the raw logged GPS.

usage: p_v2.py SEED [cold|known] [tag]"""
import sys, json, time, math
import numpy as np, pandas as pd
import os
import fine as F, uavloc_utils as U, uavloc_conn as C

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0
start = sys.argv[2] if len(sys.argv) > 2 else "cold"
tag = sys.argv[3] if len(sys.argv) > 3 else ""
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]
prep = json.load(open(f"p_v2_prep_{FL}.json"))
cal = prep["calibration"]
THR = int(sys.argv[4]) if len(sys.argv) > 4 else int(max(40, 2 * prep["null_inliers"]["max"]))
NULLS = {150.0: prep["null_inliers"]["max"]}                 # largest inlier count at known-wrong places, per search radius
for _r in (200, 280):
    _f = f"p_null{_r}.json" if FL == "03" else f"p_null{_r}_{FL}.json"
    if os.path.exists(_f):
        NULLS[float(_r)] = json.load(open(_f))["max"]


def thr_r(r):
    """Acceptance threshold for search radius r: twice the null maximum (floor 40) of the smallest studied radius that
    covers r, and never lower than that of a smaller radius."""
    if len(sys.argv) > 4:
        return THR
    top = min([s for s in NULLS if s >= r - 1e-6] or [max(NULLS)])
    return int(max(40, max(2 * v for s, v in NULLS.items() if s <= top)))


K_VERIFY, FIX_SD, NP, BETA, ALPHA = 5, 8.0, 2000, 40.0, 0.05

FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]
INIT = {"03": (356.0, 52.8), "01": (353.9, 49.3), "04": (356.0, 52.8)}.get(FL)   # 04: same camera as 03, no separate guess
if os.environ.get("INIT_OFFSET"):     # C23 (research/prereg_c23.md): other flights pass their initial guess
    INIT = (float(os.environ["INIT_OFFSET"]), float(os.environ["INIT_HFOV"]))
assert INIT is not None, f"flight {FL}: set INIT_OFFSET and INIT_HFOV"
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
alt = df["height"].to_numpy(float); yaw = df["Phi1"].to_numpy(float)
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
head = (yaw + cal["offset"]) % 360
lever = U.lever_offset(head, cal["fwd"], cal["right"])      # GPS -> camera nadir

grid = U.RefGrid(gm, 280.0, 80.0)
G_raw = np.load(f"cache/grid_280_80.npy" if FL == "03" else f"cache/grid{FL}_280_80.npy"); Q_raw = np.load(f"cache/q{FL}_s1.npy")
mu, W = U.fit_whitening(G_raw, 0.5)
G = U.apply_whitening(G_raw, mu, W); Q = U.apply_whitening(Q_raw, mu, W)
sim = np.stack([grid.to_map(s) for s in Q @ G.T])
ca = C.corr_cells(sim)
props, tests = C.gated_proposals(sim, grid, BETA, ALPHA, ca)
sens = U.simulate_sensors(np.random.default_rng(1000 + seed), dict(e=gt[:, 0], n=gt[:, 1], heading=head, alt=alt))
M = F.Matcher("lightglue")
rng = np.random.default_rng(seed)
n_reg = 0


def register(k, e_gps, n_gps, search=150.0):
    """Fix of the GPS position from registering photo k in a window around a GPS-position hypothesis."""
    global n_reg
    n_reg += 1
    ph = F.load_photo(FL, df["filename"][k], 2)
    r = F.register(M, ph, alt[k], head[k], cal["hfov"], gm, e_gps + lever[k, 0], n_gps + lever[k, 1], search_m=search,
                   pitch=pitch[k], roll=roll[k], min_inliers=8)
    if r is None:
        return None
    return r[0] - lever[k, 0], r[1] - lever[k, 1], r[2]


def top_peaks(S, k_max, sep_m=400.0):
    order = np.argsort(S.ravel())[::-1]
    out = []
    for j in order:
        c = grid.centers[j]
        if all(np.hypot(*(c - o)) > sep_m for o in out):
            out.append(c)
        if len(out) == k_max:
            break
    return out


lo = np.array([grid.e_coords[0], grid.n_coords[0]]); hi = np.array([grid.e_coords[-1], grid.n_coords[-1]])
if start == "cold":
    P = rng.uniform(lo, hi, (NP, 2))
else:
    P = gt[0] + rng.normal(0, 30.0, (NP, 2))
TRACK_BIAS = os.environ.get("TRACK_BIAS", "1") == "1"
VO_REAL = os.environ.get("VO_REAL", "0") == "1"   # C21 (research/prereg_c21.md): real frame-to-frame VO, cache/vo_FL.npz
VO_DROP_SD = 30.0                                 # m per step added on a VO dropout (pre-registered)
if VO_REAL:
    VO = np.load(f"cache/vo_{FL}.npz"); vo_last = np.zeros(2)
LOST_N = int(os.environ.get("LOST_N", "0"))        # C8-gated AMCL only after LOST_N photos in a row without a fix (0: always)
REANCHOR = os.environ.get("REANCHOR", "0") == "1"
SKIP_SAME = os.environ.get("SKIP_SAME", "0") == "1"   # skip the same-area test photos (k % 5 == 2): labels free of them  # re-seed around a verified local fix that lands far from the particle cloud
TH = rng.normal(0, np.radians(1.0), NP); SC = 1 + rng.normal(0, 0.04, NP)
logw = np.zeros(NP)
H_max = math.log(grid.Nn * grid.Ne)
est = np.zeros((T, 2)); spread = np.zeros(T); conf = np.zeros(T)
fix_k, fix_src, fix_inl = {}, {}, {}
w_slow = w_fast = None
fails = 0
n_reanchor = 0
t0 = time.time()


def estimate(P, w, mode_radius=150.0):
    be = np.floor(P[:, 0] / 100); bn = np.floor(P[:, 1] / 100)
    keys = be * 100000 + bn
    uk, inv = np.unique(keys, return_inverse=True)
    best = uk[np.argmax(np.bincount(inv, weights=w))]
    c = np.array([(best // 100000 + 0.5) * 100, (best % 100000 + 0.5) * 100])
    near = np.sum((P - c) ** 2, 1) < (mode_radius + 70) ** 2
    m = (P[near] * w[near][:, None]).sum(0) / w[near].sum()
    return m, math.sqrt(float((w * np.sum((P - m) ** 2, 1)).sum()))


def fuse(fx):
    global logw
    logw += -0.5 * ((P[:, 0] - fx[0]) ** 2 + (P[:, 1] - fx[1]) ** 2) / FIX_SD ** 2
    logw -= logw.max()


for k in range(T):
    if k > 0:
        d = np.array([sens["vo_de"][k - 1], sens["vo_dn"][k - 1]]); xy_extra = 0.0
        if VO_REAL:        # C21: measured photo-to-photo step; on a dropout, hold the last valid step with wide noise
            if VO["valid"][k] > 0:
                d = np.array([VO["de"][k], VO["dn"][k]]); vo_last = d
            else:
                d = vo_last; xy_extra = VO_DROP_SD
        if TRACK_BIAS:     # particles carry the VIO heading drift and scale error (random walks)
            TH += rng.normal(0, np.radians(0.5), NP); SC += rng.normal(0, 0.003, NP)
            s = SC * (1 + rng.normal(0, 0.02, NP)); r = TH + np.radians(rng.normal(0, 1.0, NP)); xy = 3.0
        else:
            s = 1 + rng.normal(0, 0.04, NP); r = np.radians(rng.normal(0, 3.0, NP)); xy = 6.0
        c_, s_ = np.cos(r), np.sin(r)
        P[:, 0] += s * (c_ * d[0] - s_ * d[1]); P[:, 1] += s * (s_ * d[0] + c_ * d[1])
        P += rng.normal(0, np.hypot(xy, xy_extra), P.shape); P = np.clip(P, lo, hi)
    if SKIP_SAME and k % 5 == 2:                       # same-area test photo: never looked at (motion prediction only)
        w = np.exp(logw); w /= w.sum(); est[k], spread[k] = estimate(P, w)
        continue
    S = sim[k]
    Hs, post = U.softmax_entropy(S, BETA)
    conf[k] = 1 - Hs / H_max
    c_k = float(np.clip(conf[k] / (np.median(conf[:k + 1]) + 1e-9), 0.1, 1.5))
    sp = grid.interp(S, P[:, 0], P[:, 1])
    logw += BETA * c_k * (sp - S.max()); logw -= logw.max()
    w = np.exp(logw); w /= w.sum()
    m, sd = estimate(P, w)
    got = None
    if sd < 250.0:                                     # local registration at the estimate
        rr = min(250.0, max(150.0, 2 * sd))
        fx = register(k, m[0], m[1], search=rr)
        if fx is not None and fx[2] >= thr_r(rr):
            got = fx; fix_src[k] = "local"
    if got is None and (sd >= 250.0 or fails >= 1):    # verified recovery: check the top retrieval peaks
        best = None
        for c in top_peaks(S, K_VERIFY):
            if sd < 250.0 and np.hypot(*(c - m)) < 200:
                continue
            fx = register(k, c[0], c[1], search=200.0)
            if fx is not None and fx[2] >= thr_r(200.0) and (best is None or fx[2] > best[2]):
                best = fx
        if best is not None:
            got = best; fix_src[k] = "verified"
            m_ = int(0.5 * NP); repl = rng.choice(NP, m_, replace=False)
            P[repl] = np.array(best[:2]) + rng.normal(0, 10.0, (m_, 2))
            src_ = rng.choice(NP, m_); TH[repl] = TH[src_]; SC[repl] = SC[src_]
            logw[repl] = logw.max()
    if got is not None and REANCHOR and fix_src[k] == "local" and np.hypot(got[0] - m[0], got[1] - m[1]) > max(25.0, 3 * sd):
        m_ = int(0.5 * NP); repl = rng.choice(NP, m_, replace=False)
        P[repl] = np.array(got[:2]) + rng.normal(0, 10.0, (m_, 2))
        src_ = rng.choice(NP, m_); TH[repl] = TH[src_]; SC[repl] = SC[src_]
        logw[repl] = logw.max(); n_reanchor += 1
    if got is not None:
        fix_k[k] = got[:2]; fix_inl[k] = got[2]
        fuse(got); fails = 0
    else:
        fails += 1
    w = np.exp(logw); w /= w.sum()
    est[k], spread[k] = estimate(P, w)
    w_avg = float(np.mean(np.exp(BETA * (sp - S.max()))))
    w_slow = w_avg if w_slow is None else w_slow + 0.05 * (w_avg - w_slow)
    w_fast = w_avg if w_fast is None else w_fast + 0.4 * (w_avg - w_fast)
    if 1.0 / np.sum(w ** 2) < NP / 2:
        u = (rng.random() + np.arange(NP)) / NP
        idx = np.minimum(np.searchsorted(np.cumsum(w), u), NP - 1)
        P = P[idx]; TH = TH[idx]; SC = SC[idx]; logw = np.zeros(NP)
    if props[k] is not None and got is None and (fails >= LOST_N or spread[k] >= 250.0):   # C8-gated AMCL, only once lost
        rho = max(0.005, float(np.clip(1 - w_fast / max(w_slow, 1e-12), 0.0, 0.25)))
        m_ = int(rho * NP)
        if m_ > 0:
            pr = props[k].ravel(); cells = rng.choice(pr.size, size=m_, p=pr / pr.sum())
            repl = rng.choice(NP, size=m_, replace=False)
            P[repl] = grid.centers[cells] + rng.uniform(-40, 40, (m_, 2))
            src_ = rng.choice(NP, m_); TH[repl] = TH[src_]; SC[repl] = SC[src_]
            logw[repl] = np.log(np.mean(np.exp(logw - logw.max())) + 1e-300) + logw.max()
    if k % 50 == 0 or k == T - 1:
        e = np.linalg.norm(est[:k + 1] - gt[:k + 1], axis=1)
        print(f"k {k:4d}  err {e[-1]:7.1f}  med so far {np.median(e):6.1f}  fixes {len(fix_k)}  regs {n_reg}  "
              f"{time.time()-t0:.0f}s", flush=True)

err = np.linalg.norm(est - gt, axis=1)
fe = np.array([np.hypot(fix_k[k][0] - gt[k, 0], fix_k[k][1] - gt[k, 1]) for k in sorted(fix_k)])


def metr(e):
    return dict(n=int(len(e)), r100=float(np.mean(e < 100)), r50=float(np.mean(e < 50)), r25=float(np.mean(e < 25)),
                r10=float(np.mean(e < 10)), median=float(np.median(e)), mean=float(np.mean(e)), p90=float(np.percentile(e, 90)),
                max=float(e.max()))


res = dict(seed=seed, start=start, thr=THR, thr_by_radius={str(r): thr_r(r) for r in (150.0, 200.0, 250.0)}, n_fixes=len(fix_k), n_verified=sum(v == "verified" for v in fix_src.values()),
           n_registrations=n_reg, fix_err_median=float(np.median(fe)), fix_err_max=float(fe.max()),
           fix_over_50m=int((fe > 50).sum()),
           first_fix=int(min(fix_k)) if fix_k else None,
           all=metr(err), every5=metr(err[::5]), last20=metr(err[int(0.8 * T):]), after_first_fix=metr(err[min(fix_k):]) if fix_k else None,
           seconds=time.time() - t0, lost_n=LOST_N, reanchor=REANCHOR, n_reanchor=n_reanchor)
print(json.dumps({k: v for k, v in res.items()}, indent=None))
json.dump(res, open(f"p_v2_{FL}_{start}_s{seed}{tag}.json", "w"), indent=1)
np.savez(f"cache/p_v2_{FL}_{start}_s{seed}{tag}.npz", est=est, spread=spread, err=err,
         fix_k=np.array(sorted(fix_k)), fix_pos=np.array([fix_k[k] for k in sorted(fix_k)]),
         fix_inl=np.array([fix_inl[k] for k in sorted(fix_k)]),
         fix_src=np.array([fix_src[k] for k in sorted(fix_k)]))
