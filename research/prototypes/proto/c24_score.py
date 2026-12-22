"""C24 scoring (research/prereg_c24.md). The only C24 script that reads the ground truth; run after the runs it scores are complete.
usage: c24_score.py  -> c24_results.json"""
import os, json, math
import numpy as np, pandas as pd
from scipy import stats
import uavloc_utils as U, fine as F, c24_data

HIGH = ("1001", "1003", "1004", "1006"); NB, SEED = 10000, 24
SOTA = {"03": {"same": (0.9933, 150), "cross": (0.9800, 150)}, "04": {"same": (0.8803, 142), "cross": (0.8112, 143)}}      # ContinuLoc+GIM, R@100 (trained with the flight's positions)
P = json.load(open("c24_params.json")); out = {}


def truth(key, k):
    """(positions of the drone, lever-arm function of the heading, true headings or None)"""
    ds, fl = key.split("_"); k = np.asarray(k)
    if ds == "airlock":
        import airlock as A
        return A.truth(fl, k, A.load_map(cache="cache/airlock_mapbox_080.npy")[1]), lambda h: np.zeros(2), None
    RT = F.ROOTS[fl]; gm, b = U.load_visloc_map(RT, fl, gsd=0.8, cache_dir="cache"); df = pd.read_csv(f"{RT}/{fl}/{fl}.csv"); df.columns = [c.strip() for c in df.columns]
    cal = json.load(open("p_v2_prep.json" if fl == "03" else f"p_v2_prep_{fl}.json"))["calibration"]; k = k.astype(int)
    return np.asarray(U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"]))[k], lambda h: U.lever_offset(np.array([h]), cal["fwd"], cal["right"])[0], (df["Phi1"].to_numpy(float)[k] + cal["offset"]) % 360


def place_errors(d, key):
    """(photos, pairs) distance of each searched place from the truth"""
    gt, lev, _ = truth(key, [r["k"] for r in d["records"]])
    return np.array([[np.hypot(*(np.array(p[:2]) - lev(p[2]) - gt[i])) for p in r["pairs"]] for i, r in enumerate(d["records"])])


def table(key):
    """per test photo: k, error (m), verified, registrations' pair rank, heading error, seconds; and the place errors"""
    d = c24_data.merged(f"eval_{key}_token")
    if d is None:
        return None, None
    k = [r["k"] for r in d["records"]]; gt, lev, head = truth(key, k); rows = []
    for i, r in enumerate(d["records"]):
        a = r["answer"]; e = np.hypot(*(np.array([a["e"], a["n"]]) - lev(a["heading"]) - gt[i])); dh = math.nan if head is None else (a["heading"] - head[i] + 180) % 360 - 180
        rows.append((k[i], e, a["verified"], a["rank"], dh, r["total_s"], len(r["tried"]), a["inliers"]))
    return np.array(rows, float), place_errors(d, key)


def summary(a, pe):
    e, v = a[:, 1], a[:, 2] == 1; ok = e < 100; q = lambda x, f: float(f(x)) if len(x) else None
    return dict(n=len(a), r100=float(ok.mean()), r50=float((e < 50).mean()), r25=float((e < 25).mean()), r10=float((e < 10).mean()), median=float(np.median(e)), median_at_success=q(e[ok], np.median),
                verified=float(v.mean()), false_accepts=int((v & ~ok).sum()), unverified_right=int((~v & ok).sum()), median_verified=q(e[v], np.median), p90_verified=q(e[v], lambda x: np.percentile(x, 90)), max_verified=q(e[v], np.max),
                top1_100=float((pe[:, 0] < 100).mean()), place160={str(n): float((pe[:, :n] < 160).any(1).mean()) for n in (1, 3, 5, 10)}, heading_abs_median_verified=None if np.isnan(a[:, 4]).all() else q(np.abs(a[v, 4]), np.median),
                registrations_per_photo=float(a[:, 6].mean()), seconds_per_photo=float(np.median(a[:, 5])))


def boot(x, bl):
    """95 % block-bootstrap interval of the mean of x; bl: list of index arrays"""
    rng = np.random.default_rng(SEED); s = np.array([x[b].sum() for b in bl]); n = np.array([len(b) for b in bl]); i = rng.integers(0, len(bl), (NB, len(bl))); m = s[i].sum(1) / n[i].sum(1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def blocks(tabs, size=6):
    """blocks of `size` consecutive test photos (60 s on AirLock+) within each flight, as rows of the concatenated table"""
    b, o = [], 0
    for t in tabs:
        b += [np.arange(o + i, min(o + i + size, o + len(t))) for i in range(0, len(t), size)]; o += len(t)
    return b


# AirLock+: H1, H2
T = {f: table(f"airlock_{f}") for f in HIGH + ("1007",)}; T = {f: t for f, t in T.items() if t[0] is not None}; out["airlock_token"] = {f: summary(*t) for f, t in T.items()}
hi = [f for f in HIGH if f in T]
if hi:
    A = np.concatenate([T[f][0] for f in hi]); PE = np.concatenate([T[f][1] for f in hi]); bl = blocks([T[f][0] for f in hi]); s = out["airlock_test"] = summary(A, PE); s["r100_ci95"] = boot((A[:, 1] < 100).astype(float), bl)
    out["H1"] = dict(complete=len(hi) == 4, r100=s["r100"], ci95=s["r100_ci95"], false_accepts=s["false_accepts"], allowed=0.01 * s["n"], holds=bool(len(hi) == 4 and s["r100_ci95"][0] > 0.80 and s["false_accepts"] <= 0.01 * s["n"]))
    G = {f: c24_data.merged(f"pairs_airlock_{f}_global") for f in hi}
    if all(v is not None for v in G.values()):
        B = np.concatenate([place_errors(G[f], f"airlock_{f}") for f in hi]); rec = lambda q: {str(n): float((q[:, :n] < 160).any(1).mean()) for n in (1, 3, 5, 10)}
        d = (A[:, 1] < 100).astype(float) - (B < 160).any(1); ci = boot(d, bl); d1 = (PE[:, 0] < 160).astype(float) - (B[:, 0] < 160)
        out["H2"] = dict(complete=len(hi) == 4, global_place160=rec(B), token_place160=rec(PE), difference=float(d.mean()), ci95=ci, top1_difference=float(d1.mean()), top1_ci95=boot(d1, bl), global_per_flight={f: rec(place_errors(G[f], f"airlock_{f}")) for f in hi}, holds=bool(len(hi) == 4 and ci[0] > 0))

# S1: the false-discovery proportion read off the mirrored test photos, without a label, against the true one
for ds, fls in (("airlock", HIGH), ("visloc", ("03", "04", "01"))):
    r = [(c24_data.merged(f"decoy_{ds}_{f}_token"), table(f"{ds}_{f}")[0]) for f in fls]; r = [x for x in r if x[0] is not None and x[1] is not None]
    if r:
        D_ = sum(x["answer"]["verified"] for d, _ in r for x in d["records"]); T_ = int(sum(a[:, 2].sum() for _, a in r)); V_ = int(sum(((a[:, 2] == 1) & (a[:, 1] >= 100)).sum() for _, a in r))
        out[f"S1_{ds}"] = dict(flights=len(r), photos=sum(len(a) for _, a in r), decoys_verified=int(D_), photos_verified=T_, estimate=(D_ + 1) / max(T_, 1), true_false=V_, true_proportion=V_ / max(T_, 1), largest_decoy_count=int(max(min(t["g1"], t["g2"]) for d, _ in r for x in d["records"] for t in x["tried"])))

# H3: the same photos mirrored and not mirrored, no threshold; "wrong" pairs share no ground with the photo
for ds, fls in (("airlock", HIGH), ("visloc", ("03", "04", "01"))):
    M_, W_, Rr, unit = [], [], [], []
    for f in fls:
        m, c = c24_data.merged(f"null_{ds}_{f}"), c24_data.merged(f"control_{ds}_{f}")
        if m is None or c is None:
            continue
        pe = place_errors(c, f"{ds}_{f}"); st = lambda t: (t["g1"], min(t["g1"], t["g2"]))
        for i, (rm, rc) in enumerate(zip(m["records"], c["records"])):
            assert rm["k"] == rc["k"]; M_.append([st(t) for t in rm["tried"]]); W_.append([st(t) for t in rc["tried"] if pe[i, t["rank"]] > 600]); Rr.append([st(t) for t in rc["tried"] if pe[i, t["rank"]] < 160]); unit.append((f, i // 2))
    if not M_:
        continue
    ub = sorted(set(unit)); ix = [[i for i, u in enumerate(unit) if u == b] for b in ub]; rng = np.random.default_rng(SEED); full = range(len(M_)); big = lambda L: int(max([x[1] for r in L for x in r] + [0]))

    def rate(L, idx, t=8):
        v = [x[0] >= t for i in idx for x in L[i]]; return float(np.mean(v)) if v else math.nan
    df = [rate(W_, p) - rate(M_, p) for p in (sum((ix[j] for j in rng.integers(0, len(ix), len(ix))), []) for _ in range(2000))]; up = float(np.nanpercentile(df, 95)); thr = P["thr"][ds]
    out[f"H3_{ds}"] = dict(photos=len(M_), mirrored=dict(pairs=sum(map(len, M_)), g1_8=rate(M_, full), largest=big(M_)), wrong=dict(pairs=sum(map(len, W_)), g1_8=rate(W_, full), largest=big(W_)), right=dict(pairs=sum(map(len, Rr)), g1_8=rate(Rr, full), reach_thr=float(np.mean([x[1] >= thr for r in Rr for x in r])) if any(Rr) else None),
                           thr=thr, difference=rate(W_, full) - rate(M_, full), upper95=up, holds=bool(up <= 0.01 and big(W_) < thr))


def final(a, d2d):
    """earlier rounds' per-photo error: map stage with the fallback's rows put in"""
    a = np.load(a, allow_pickle=False); e = a[:, 2].copy(); stage = e.copy()
    for r in np.load(d2d, allow_pickle=False):
        e[a[:, 0] == r[0]] = r[2]
    return a[:, 0].astype(int), stage, e


# UAV-VisLoc: H4 on flight 03; flights 04 and 01 descriptive (the search was chosen on them)
C = "cache/"
for fl in ("03", "04", "01"):
    a, pe = table(f"visloc_{fl}")
    if a is None:
        continue
    n = int(a[:, 0].max()) + 1
    for sp, ks in (("same", np.arange(2, n, 5)), ("cross", np.arange(int(0.8 * n), n))):
        m = np.isin(a[:, 0], ks); t = a[m]; assert np.array_equal(t[:, 0], ks); r = out[f"visloc_{fl}_{sp}"] = summary(t, pe[m]); r["versus"] = {}
        old = {"c15": (f"p_v2_single_{sp}_self_r200c280f_qv2.npy", f"p_d2d_p_v2_single_{sp}_self_r200c280f_qv2_hop2.npy")} if fl == "03" else {c: (f"p_{c}_single_{fl}_{sp}.npy", f"p_d2d_{c}_p_{c}_single_{fl}_{sp}_hop2.npy") for c in ("c16", "c17")}
        for c, (x, y) in old.items():
            ko, stage, e = final(C + x, C + y); o = np.argsort(ko); assert np.array_equal(ko[o], ks); w = t[:, 1] < 100
            for nm, eo in (("map stage", stage[o]), ("with fallback", e[o])):
                v = eo < 100; d = w.astype(float) - v; b, q = int((w & ~v).sum()), int((v & ~w).sum()); pv = 1.0 if b + q == 0 else float(min(1.0, 2 * stats.binom.cdf(min(b, q), b + q, 0.5)))
                rng = np.random.default_rng(SEED); bs = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(NB)]); lo, hi_ = np.percentile(bs, [2.5, 97.5])
                r["versus"][f"{c}, {nm}"] = dict(r100=float(v.mean()), difference=float(d.mean()), ci95=[float(lo), float(hi_)], only_c24=b, only_other=q, mcnemar_p=pv, non_inferior=bool(lo > -0.05))
        if fl in SOTA:
            g, N = SOTA[fl][sp]; se = math.sqrt(r["r100"] * (1 - r["r100"]) / r["n"] + g * (1 - g) / N); dd = r["r100"] - g; r["vs_continuloc_gim"] = dict(theirs=g, difference=dd, two_se=2 * se, verdict="clearly above" if dd > 2 * se else "clearly below" if dd < -2 * se else "no clear winner")
if "visloc_03_same" in out:
    r = [out["visloc_03_same"], out["visloc_03_cross"]]; out["H4"] = dict(holds=bool(all(x["versus"]["c15, with fallback"]["non_inferior"] and x["false_accepts"] == 0 for x in r)))
json.dump(out, open("c24_results.json", "w"), indent=1); print(json.dumps(out, indent=1))
