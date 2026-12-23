"""C34 scoring (research/prereg_c34.md). The only script of C34 that reads positions of test photos; run once per test set, when all its runs are complete.
usage, in the run directory: ZOOM=2 SWISS=DIR c34_score.py same|cross [frozen DIR]   -> c34_{set}_results.json
frozen DIR: the first passes at ZOOM=1 of the photos that were also run there (paired comparison)"""
import glob, json, os, sys
import numpy as np
from scipy import stats
import swiss as W, c25, c27

SET = sys.argv[1]; FROZEN = sys.argv[3] if len(sys.argv) > 3 else None; NB, SEED, BLOCK, Q, R = 10000, 34, 10, 0.01, 50.0
# published recall within 50 m; with heading within 10 deg; with heading and scale within a factor of 1.2 (Tables 3, 4, 10 and 11 of ContinuLoc)
PUB = {"same": dict(zurich=dict(alone=(89.92, 81.93, 70.59), gim=(91.60, 91.18, 81.93)), zuchwil=dict(alone=(76.12, 61.94, 61.25), gim=(81.31, 78.55, 77.16))),
       "cross": dict(zurich=dict(alone=(84.94, 65.27, 62.76), gim=(89.12, 89.12, 83.26)), zuchwil=dict(alone=(45.86, 33.45, 33.45), gim=(60.69, 59.31, 57.59)))}[SET]
RETRIEVAL = {"same": dict(zurich=48.74, zuchwil=50.87), "cross": dict(zurich=56.90, zuchwil=48.62)}[SET]             # the better of QDFL and SeLaVPR with GIM


def load(fl, where="."):
    d = [json.load(open(p)) for p in sorted(glob.glob(f"{where}/c26_{fl}_part*of*.json")) or [f"{where}/c26_{fl}.json"]]; assert all(x["complete"] for x in d) and len(d) == (d[0]["part"][1] if len(d) > 1 else 1), fl
    return sorted((r for x in d for r in x["records"]), key=lambda r: r["i"])


def errors(fl, i, a, zoom):
    """(distance m, heading error deg, scale ratio >= 1) of an answer against the released position, heading and width"""
    r = W.row(fl, i); o = W.load_map(fl)[1]; de = a["e"] / zoom + o[0] - float(r["geo_col_proj2056"]); dn = a["n"] / zoom + o[1] - float(r["geo_row_proj2056"])
    w = float(r[next(k for k in r if k.startswith("w_c"))]); h = (a["heading"] + float(r["rotdeg_fm_north_anticlock"]) + 180) % 360 - 180; s = a["width"] / zoom / w
    return float(np.hypot(de, dn)), abs(h), max(s, 1 / s)


def exact(k, n):
    c = stats.binomtest(int(k), int(n)).proportion_ci(0.95, "exact"); return [float(c.low), float(c.high)]


def boot(x, g):
    """95 % interval of the mean of x; blocks of ten consecutive test photos of a flight"""
    b = [j for f in dict.fromkeys(g) for k in [np.flatnonzero(g == f)] for j in (k[i:i + BLOCK] for i in range(0, len(k), BLOCK))]; rng = np.random.default_rng(SEED)
    s = np.array([x[j].sum() for j in b]); n = np.array([len(j) for j in b]); k = rng.integers(0, len(b), (NB, len(b))); m = s[k].sum(1) / n[k].sum(1); return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


P, G = [], []; width = {}
for fl in W.GROUPS[SET]:
    r1 = load(fl); D2 = [json.load(open(p)) for p in glob.glob(f"c27_p*of*_{fl}.json")]; r2 = {r["i"]: r for q in D2 for r in q["records"]}; L, group, voters = c27.consensus(r1)
    assert D2 and [r["i"] for r in r1] == W.frames(fl) and all(q["complete"] and q["width"] == L for q in D2) and set(r2) == ({r["i"] for r in r1 if c27.again(r)} if L else set()), fl
    width[fl] = dict(width_m=L and L / W.ZOOM, agree=group, vote=voters, again=len(r2), photos=len(r1))
    for r in r1:
        f = c27.final(r, r2.get(r["i"])); a, b, m = r["photo"]["answer"], f["photo"], f["mirror"]; e1, e = errors(fl, r["i"], a, W.ZOOM), errors(fl, r["i"], b, W.ZOOM); t = W.truth(fl, [r["i"]], *W.load_map(fl))[0]
        P.append(dict(flight=fl, i=r["i"], file=W.row(fl, r["i"])["filename"], first_error=e1[0], first_count=a["count"], first_mirror=r["mirror"]["answer"]["count"], error=e[0], heading=e[1], scale=e[2], count=b["count"], mirror=m["count"], in_pass=b["in_pass"],
                      place1=bool(np.hypot(r["photo"]["cands"][0][0] - t[0], r["photo"]["cands"][0][1] - t[1]) < 100 * W.ZOOM), place5=bool(min(np.hypot(c[0] - t[0], c[1] - t[1]) for c in r["photo"]["cands"]) < 100 * W.ZOOM)))
g = np.array([p["flight"] for p in P]); col = lambda k: np.array([p[k] for p in P], float); e1, e, h, s, x, d = map(col, ("first_error", "error", "heading", "scale", "count", "mirror")); t, acc = c25.compete(x, d, Q); t1, acc1 = c25.compete(col("first_count"), col("first_mirror"), Q)
for p, a in zip(P, acc):
    p["accepted"] = bool(a)
out = dict(set=SET, zoom=W.ZOOM, photos=len(P), scenes={}, flights=width)
for sc in W.SCENES:
    m = np.array([f.startswith(sc) for f in g]); n = int(m.sum()); hit = e[m] < R; hh = hit & (h[m] < 10); hs = hh & (s[m] < 1.2); q = dict(photos=n)
    for k, v in (("D", hit), ("D&H", hh), ("D&H&S", hs), ("first pass D", e1[m] < R), ("within 100 m", e[m] < 100), ("within 25 m", e[m] < 25)):
        q[k] = dict(count=int(v.sum()), share=float(v.mean()), exact95=exact(v.sum(), n), block95=boot(v.astype(float), g[m]))
    q.update(median_at_success=float(np.median(e[m][hit])), median=float(np.median(e[m])), search_first=float(col("place1")[m].mean()), search_five=float(col("place5")[m].mean()), registered=float((x[m] > 0).mean()), accepted=int(acc[m].sum()), false=int((acc[m] & (e[m] >= R)).sum()))
    for k, j in (("alone", 0), ("gim", 0)):
        p0 = PUB[sc][k][j] / 100; p1 = q["D"]["share"]; se = float(np.sqrt(p0 * (1 - p0) / n + p1 * (1 - p1) / n)); q["against " + k] = dict(published=p0, difference=p1 - p0, two_se=2 * se, verdict="better" if p1 - p0 > 2 * se else "worse" if p0 - p1 > 2 * se else "level")
    q["published"] = PUB[sc]; q["retrieval_gim"] = RETRIEVAL[sc]; out["scenes"][sc] = q
out["competition"] = dict(q=Q, threshold=t, accepted=int(acc.sum()), false=int((acc & (e >= R)).sum()), false_100m=int((acc & (e >= 100)).sum()), mirrors_registered=int((d > 0).sum()), mirrors_win=int(((d >= x) & (d > 0)).sum()), first_pass=dict(threshold=t1, accepted=int(acc1.sum()), false=int((acc1 & (e1 >= R)).sum())))
gain = (e < R).astype(float) - (e1 < R); out["second pass"] = dict(gained=int((gain > 0).sum()), lost=int((gain < 0).sum()), difference=float(gain.mean()), block95=boot(gain, g))
if FROZEN:
    A, B, F = [], [], []
    for fl in W.GROUPS[SET]:
        if glob.glob(f"{FROZEN}/c26_{fl}*.json"):
            for p in glob.glob(f"{FROZEN}/c26_{fl}*.json"):
                for r in json.load(open(p))["records"]:
                    A.append(errors(fl, r["i"], r["photo"]["answer"], 1)[0]); B.append(next(q["first_error"] for q in P if q["flight"] == fl and q["i"] == r["i"])); F.append(fl)
    A, B, F = np.array(A), np.array(B), np.array(F); df = (B < R).astype(float) - (A < R); out["frozen"] = {"photos": len(A), "zoom 1": float((A < R).mean()), "zoom 2": float((B < R).mean()), "gained": int((df > 0).sum()), "lost": int((df < 0).sum()), "difference": float(df.mean()), "block95": boot(df, F),
                                                                                             "per scene": {sc: dict(photos=int(k.sum()), zoom1=float((A[k] < R).mean()), zoom2=float((B[k] < R).mean())) for sc in W.SCENES for k in [np.array([f.startswith(sc) for f in F])] if k.any()}}
out["per_photo"] = P; json.dump(out, open(f"c34_{SET}_results.json", "w"), indent=1); print(json.dumps({k: v for k, v in out.items() if k != "per_photo"}, indent=1))
