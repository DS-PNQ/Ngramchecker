"""C26 scoring (research/prereg_c26.md). The only C26 script that reads positions; run once, after all seven flights are complete.
Same measures as c25_score.py: success over the answerable photos (true position at least 100 m inside the map), accepted photos from
the competition over all flights together, block bootstrap with blocks of five consecutive photos.
usage: c26_score.py   -> c26_results.json          c26_score.py FILE.json ...   prints the scores of the given runs, writes nothing"""
import sys, os, json, glob
import numpy as np
from scipy import stats
import visloc_zero as V, c25

Q, NB, SEED, BLOCK, EDGE = 0.01, 10000, 26, 5, 100.0


def rows(d):
    """per photo: index, error (m), count, mirror's count, stage of the answer, answerable, width found, seconds (photo, mirror), logged height; and the errors of its five places"""
    gm, b = V.load_map(d["flight"]); k = [r["i"] for r in d["records"]]; gt = V.truth(d["flight"], k, gm, b); t = V.table(d["flight"]); out, pl = [], []
    for g, r in zip(gt, d["records"]):
        a, m = r["photo"]["answer"], r["mirror"]["answer"]; ok = EDGE <= g[0] <= gm.width_m - EDGE and EDGE <= g[1] <= gm.height_m - EDGE; c = [np.hypot(x[0] - g[0], x[1] - g[1]) for x in r["photo"]["cands"]]
        out.append((r["i"], np.hypot(a["e"] - g[0], a["n"] - g[1]), a["count"], m["count"], a["stage"], ok, a["width"], r["photo"]["total_s"], r["mirror"]["total_s"], float(t[r["i"]]["height"]))); pl.append(c + [np.inf] * (c25.K_CAND - len(c)))
    return np.array(out, float), np.array(pl), gm.width_m * gm.height_m / 1e6


def boot(x, bl):
    """95 % block-bootstrap interval of the mean of x; bl: list of index arrays"""
    rng = np.random.default_rng(SEED); s = np.array([x[b].sum() for b in bl]); n = np.array([len(b) for b in bl]); i = rng.integers(0, len(bl), (NB, len(bl))); m = s[i].sum(1) / n[i].sum(1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def summary(a, pl, acc):
    e, ok = a[:, 1], a[:, 5] == 1; w = e < 100; med = lambda x: float(np.median(x)) if len(x) else None; mean = lambda x: float(np.mean(x)) if len(x) else None; T, W = int(acc.sum()), int((acc & ~w).sum()); fov = 2 * np.degrees(np.arctan(a[:, 6] / 2 / a[:, 9]))
    return dict(n=len(a), answerable=int(ok.sum()), r100=mean(w[ok]), r50=mean(e[ok] < 50), r25=mean(e[ok] < 25), median=med(e[ok]), median_at_success=med(e[ok & w]), place160={str(n): mean((pl[ok, :n] < 160).any(1)) for n in (1, 3, 5)},
                verified=T, coverage=mean(acc[ok]), false=W, false_share=W / max(T, 1), median_verified=med(e[acc]), errors_false=sorted(round(float(x)) for x in e[acc & ~w]), largest_mirror=int(a[:, 3].max()),
                width_median_verified=med(a[acc, 6]), nominal_fov_verified=[float(x) for x in np.percentile(fov[acc], (5, 50, 95))] if T else None, seconds=[med(a[:, 7]), med(a[:, 8])])


def load(f):
    """the run of flight f: one file, or all its parts joined in photo order"""
    if os.path.exists(f"c26_{f}.json"):
        return json.load(open(f"c26_{f}.json"))
    d = [json.load(open(p)) for p in sorted(glob.glob(f"c26_{f}_part*of*.json"))]; assert d and sorted(x["part"][0] for x in d) == list(range(d[0]["part"][1])) and len({x["part"][1] for x in d}) == 1, f"flight {f} is not complete"
    return dict(d[0], complete=all(x["complete"] for x in d), records=sorted((r for x in d for r in x["records"]), key=lambda r: r["i"]))


full = not sys.argv[1:]; D = [json.load(open(p)) for p in sys.argv[1:]] or [load(f) for f in V.FLIGHTS]; assert all(d["complete"] for d in D); R = {d["flight"]: rows(d) for d in D}
if full:
    assert all(d["every"] == 1 and [r["i"] for r in d["records"]] == V.frames(d["flight"]) for d in D)
a = np.concatenate([r[0] for r in R.values()]); pl = np.concatenate([r[1] for r in R.values()]); t, acc = c25.compete(a[:, 2], a[:, 3], Q); s = summary(a, pl, acc); o, bl, per, ok = 0, [], {}, a[:, 5] == 1
for f, (x, y, km2) in R.items():
    idx = np.arange(o, o + len(x)); bk = [b[ok[b]] for b in (idx[i:i + BLOCK] for i in range(0, len(idx), BLOCK))]; bk = [b for b in bk if len(b)]; bl += bk; per[f] = dict(summary(x, y, acc[idx]), r100_ci95=boot((a[:, 1] < 100).astype(float), bk) if bk else None, map_km2=round(km2, 1)); o += len(x)
ci = boot((a[:, 1] < 100).astype(float), bl); T, W = s["verified"], s["false"]; right = lambda f: per[f]["r100"] is not None and per[f]["r100"] > 0.5
fixed = lambda v: (lambda g: dict(threshold=v, verified=int(g.sum()), false=int((g & (a[:, 1] >= 100)).sum())))(a[:, 2] >= v); other = lambda q: (lambda r: dict(threshold=r[0], verified=int(r[1].sum()), false=int((r[1] & (a[:, 1] >= 100)).sum())))(c25.compete(a[:, 2], a[:, 3], q))
out = dict(flights=len(R), q=Q, threshold=t, decoy_wins=int(((a[:, 2] <= a[:, 3]) & (a[:, 3] >= (t or 1e9))).sum()), all=s, r100_ci95=ci, false_share_upper95=float(stats.beta.ppf(0.95, W + 1, T - W)) if T > W else None, per_flight=per, fixed_threshold={"C15's floor": fixed(40), "C24, airlock": fixed(80)},
           other_q={str(q): other(q) for q in (0.02, 0.05, 0.1)}, H1=dict(ci95=ci, holds=bool(full and ci[0] > 0.50)), H2=dict(verified=T, false=W, share=s["false_share"], holds=bool(full and T >= 100 and W <= Q * T)), H3=dict(r100={f: per[f]["r100"] for f in ("06", "10") if f in per}, holds=bool(full and right("06") and right("10"))),
           per_photo=[dict(flight=f, i=int(x[0]), error=round(float(x[1]), 1), count=int(x[2]), mirror=int(x[3]), stage=int(x[4]), answerable=bool(x[5]), width=round(float(x[6]), 1), height=x[9], accepted=bool(g)) for f, x, g in zip(np.repeat(list(R), [len(r[0]) for r in R.values()]), a, acc)])
if full:
    json.dump(out, open("c26_results.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "per_photo" or not full}, indent=1))
