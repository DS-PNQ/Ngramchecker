"""C17 single-photo protocol: C16 (p_c16_single.py) without the logged yaw of the test photo.

Retrieval scores every map cell with the test photo's descriptors at 12 heading hypotheses (adapter unchanged,
trained on self-labelled training photos as in C16) and ranks (place, heading) pairs; 10 pairs per pass, passes at
+-200 m then +-280 m; a pair is accepted when both stages of c17.two_stage_map reach the frozen threshold
(c17_params.json; stage-1 gate and hypotheses per place set by amendment 1). Position and heading come from stage 2. The test photo's yaw is read only to score the heading.

usage: FL=04 p_c17_single.py SPLIT(same|cross)"""
import sys, os, json, time, math
import torch
if os.environ.get("THREADS"):
    torch.set_num_threads(int(os.environ["THREADS"]))
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U, uavloc_conn as C, c16, c17

split = sys.argv[1]
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
P = json.load(open(os.environ.get("C17_PARAMS", "c17_params.json")))
PF = P["flights"][FL]; SIGN = float(P["sign"])
K = int(P["k_cand"]); PASSES = [float(x) for x in P["passes"]]
GATE = dict(rot=PF["gate"]["rot"], lnscale=tuple(PF["gate"]["lnscale"]))
GATE1 = dict(rot=PF["gate_stage1"]["rot"], lnscale=tuple(PF["gate_stage1"]["lnscale"]))     # amendment 1: + tau
M_HYP = int(P["m_hyp"])                                                                      # amendment 1
THR = {r: int(PF["thr"][str(int(r))]) for r in PASSES}
LIMIT = int(os.environ.get("LIMIT", "0"))
PRIOR = os.environ.get("C19_PRIOR", "") == "1"                       # C19 (prereg_c19.md): coarse heading prior; default off

prep = json.load(open(f"p_v2_prep{SUF}.json")); cal = prep["calibration"]
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])               # scoring only
alt = df["height"].to_numpy(float)
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
yaw = df["Phi1"].to_numpy(float)
head = (yaw + cal["offset"]) % 360               # TRAINING photos (labels, adapter); test photos: scoring only


def lever_h(h):
    return U.lever_offset(np.array([h]), cal["fwd"], cal["right"])[0]


lever = U.lever_offset(head, cal["fwd"], cal["right"])                 # training photos only
if PRIOR:
    import c19
    prior, prior_e = c19.prior_headings(head)                          # simulated coarse heading of every photo
grid = U.RefGrid(gm, 280.0, 80.0)
G_raw = np.load("cache/grid_280_80.npy" if FL == "03" else f"cache/grid{FL}_280_80.npy"); Q_raw = np.load(f"cache/q{FL}_v2.npy")
mu, W = U.fit_whitening(G_raw, 0.5)
G = U.apply_whitening(G_raw, mu, W); Q = U.apply_whitening(Q_raw, mu, W)
QR = c17.load_rot(FL, mu, W)

test = np.arange(2, T, 5) if split == "same" else np.arange(int(0.8 * T), T)
train = np.setdiff1d(np.arange(T), test)
if LIMIT:
    test = test[:LIMIT]

# retrieval adapter on self-labels of training photos (identical to C16)
z = np.load("cache/p_v2_cold_s0.npz" if FL == "03" else f"cache/p_v2_{FL}_cold_s0_tb2.npz")
fk, fp = z["fix_k"], z["fix_pos"]
use = np.isin(fk, train)
labels = {int(k): int(np.argmin(np.sum((grid.centers - (p + lever[k])) ** 2, 1))) for k, p in zip(fk[use], fp[use])}
keys = np.array(sorted(labels))
f = C.fit_adapter(Q[keys], G[[labels[k] for k in keys]], "nce", G_all=G, steps=150, tau=0.05, lr=2e-3, lam=1.0)
print(split, FL, "labels", len(keys), "K", K, "gate", GATE, "gate1", GATE1, "m", M_HYP, "thr", THR, "sign", SIGN, flush=True)

M = F.Matcher("lightglue")
rows, log = [], []
t0 = time.time()
for i, k in enumerate(test):
    k = int(k)
    S = np.stack([f(QR[k:k + 1, j]) @ G.T for j in range(12)])[:, 0]  # (12, cells)
    if PRIOR:
        S = c19.mask_rows(S, prior[k])                                 # only hypotheses within the prior's window
    cands, _ = c17.pairs(S, grid.centers, K, top_rot=M_HYP)
    c0, j0 = cands[0]
    h_top1 = float(c17.HYP[j0])
    top1 = grid.centers[c0] - lever_h(h_top1)
    pos, src, n_reg, inl_acc, r_acc, h_est = top1, "top1", 0, 0, 0.0, h_top1
    ph = F.load_photo(FL, df["filename"][k], 2)
    for sr in PASSES:
        for ci, (c, j) in enumerate(cands):
            ce, cn = grid.centers[c]
            res = c17.two_stage_map(M, ph, alt[k], c17.HYP[j], cal["hfov"], gm, ce, cn, sr, pitch[k], roll[k], GATE, SIGN, thr=THR[sr], gate1=GATE1)
            n_reg += 1 + (res["h1"] is not None)
            ok = res["g1"] >= THR[sr] and res["g2"] >= THR[sr]
            r1, r2 = res["r1"], res["r2"]
            hh = res["h2"] if r2 is not None else (res["h1"] if res["h1"] is not None else c17.HYP[j])
            pp = None if r1 is None else ((r2[0], r2[1]) if r2 is not None else (r1[0], r1[1]))
            log.append((k, sr, ci, j, -1 if r1 is None else r1[2], np.nan if r1 is None else r1[3], np.nan if r1 is None else r1[4], res["g1"],
                        -1 if r2 is None else r2[2], np.nan if r2 is None else r2[3], np.nan if r2 is None else r2[4], res["g2"], int(ok),
                        np.nan if pp is None else float(np.hypot(*(np.array(pp) - lever_h(hh) - gt[k]))),
                        float(c17.wrap(hh - head[k]))))
            if ok:
                h_est = res["h2"]; inl_acc = min(res["g1"], res["g2"])
                pos, src, r_acc = np.array([r2[0], r2[1]]) - lever_h(h_est), "verified", sr
                break
        if src == "verified":
            break
    e_top1 = float(np.hypot(*(top1 - gt[k]))); e = float(np.hypot(*(pos - gt[k])))
    rows.append((k, e_top1, e, src == "verified", n_reg, inl_acc, r_acc, h_est, float(c17.wrap(h_est - head[k])), float(c17.wrap(h_top1 - head[k]))))
    if i % 25 == 0:
        a = np.array(rows, float)
        print(f"{i:4d}/{len(test)}  R@100 {np.mean(a[:,2]<100):.3f}  verified {a[:,3].mean():.2f}  {time.time()-t0:.0f}s", flush=True)

a = np.array(rows, float)


def metr(e):
    ok = e < 100
    return dict(n=int(len(e)), r100=float(np.mean(ok)), r50=float(np.mean(e < 50)), r25=float(np.mean(e < 25)), r10=float(np.mean(e < 10)),
                median=float(np.median(e)), median_at_success=float(np.median(e[ok])) if ok.any() else None, p90=float(np.percentile(e, 90)))


v = a[:, 3] == 1
res = dict(split=split, flight=FL, n_test=int(len(test)), labels=int(len(keys)), k_cand=K, gate=PF["gate"], thr={str(int(k)): v_ for k, v_ in THR.items()},
           sign=SIGN, gate1=PF["gate_stage1"], m_hyp=M_HYP, retrieval_top1=metr(a[:, 1]), verified=metr(a[:, 2]), verified_share=float(v.mean()),
           false_accepts=int(np.sum(v & (a[:, 2] >= 100))), registrations=int(a[:, 4].sum()),
           heading_verified_abs_med=float(np.median(np.abs(a[v, 8]))) if v.any() else None,
           heading_verified_abs_p95=float(np.percentile(np.abs(a[v, 8]), 95)) if v.any() else None,
           heading_verified_abs_max=float(np.max(np.abs(a[v, 8]))) if v.any() else None,
           heading_top1_within15=float(np.mean(np.abs(a[:, 9]) <= 15.0)),
           seconds=time.time() - t0, limit=LIMIT)
if PRIOR:
    res.update(prior=dict(e_max=c19.E_PRIOR, window=c19.WINDOW, seed=c19.SEED,
                          abs_e_test_max=float(np.max(np.abs(prior_e[test]))),
                          n_allowed=[int(c19.allowed(prior[int(k)]).sum()) for k in test]))
print(json.dumps(res))
tag = f"{os.environ.get('TAG', 'p_c17_single')}{SUF}_{split}" + (f"_lim{LIMIT}" if LIMIT else "")   # TAG: C18 (prereg_c18.md)
json.dump(res, open(f"{tag}.json", "w"), indent=1)
np.save(f"cache/{tag}.npy", a)
np.save(f"cache/{tag}_log.npy", np.array(log, float))
