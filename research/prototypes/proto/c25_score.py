"""C25 scoring (research/prereg_c25.md). The only C25 script that reads positions; run after the runs it scores are complete.
usage: c25_score.py [sequence ...]   -> c25_results.json (all ten test sequences) or a printout (given sequences)"""
import sys, os, json
import numpy as np
from scipy import stats
import aerialvl as A, c25

DEV = "2023-03-16-16-58-43"; Q, NB, SEED, BLOCK, EDGE = 0.01, 10000, 25, 5, 100.0
gm, frame = A.load_map(cache="cache/aerialvl_map1_080.npz")


def load(seq):
    p = f"c25_{seq}.json"; return json.load(open(p)) if os.path.exists(p) else None


def rows(d):
    """per photo: index, error (m), best count, mirror's best count, stage of the answer, answerable, footprint width, seconds; and the places' errors"""
    k = [r["i"] for r in d["records"]]; gt = A.truth(d["sequence"], k, frame); out, pl = [], []
    for g, r in zip(gt, d["records"]):
        a, b = r["photo"]["answer"], r["mirror"]["answer"]; ok = EDGE <= g[0] <= gm.width_m - EDGE and EDGE <= g[1] <= gm.height_m - EDGE
        out.append((r["i"], np.hypot(a["e"] - g[0], a["n"] - g[1]), a["count"], b["count"], a["stage"], ok, a["width"], r["photo"]["total_s"], r["mirror"]["total_s"]))
        pl.append([np.hypot(c[0] - g[0], c[1] - g[1]) for c in r["photo"]["cands"]])
    return np.array(out, float), np.array(pl)


def boot(x, bl):
    """95 % block-bootstrap interval of the mean of x; bl: list of index arrays"""
    rng = np.random.default_rng(SEED); s = np.array([x[b].sum() for b in bl]); n = np.array([len(b) for b in bl]); i = rng.integers(0, len(bl), (NB, len(bl))); m = s[i].sum(1) / n[i].sum(1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def summary(a, pl, acc):
    """a: rows; acc: accepted (verified) photos. Recall is over the answerable photos, the false share over all accepted ones"""
    e, ok = a[:, 1], a[:, 5] == 1; w = e < 100; med = lambda x: float(np.median(x)) if len(x) else None; T, V = int(acc.sum()), int((acc & ~w).sum())
    return dict(n=len(a), answerable=int(ok.sum()), r100=float(w[ok].mean()), r50=float((e[ok] < 50).mean()), r25=float((e[ok] < 25).mean()), median=med(e[ok]), median_at_success=med(e[ok & w]),
                place160={str(n): float((pl[ok, :n] < 160).any(1).mean()) for n in (1, 3, 5)}, verified=T, coverage=float(acc[ok].mean()), false=V, false_share=V / max(T, 1), median_verified=med(e[acc]),
                largest_mirror=int(a[:, 3].max()), width_median_verified=med(a[acc, 6]), seconds=[med(a[:, 7]), med(a[:, 8])])


def fixed(a, t):
    acc = a[:, 2] >= t; return dict(threshold=t, verified=int(acc.sum()), false=int((acc & (a[:, 1] >= 100)).sum()))


seqs = sys.argv[1:] or [s for s in A.sequences() if s != DEV]; R = {s: rows(load(s)) for s in seqs if load(s) is not None}; assert R, "nothing to score"
a = np.concatenate([r[0] for r in R.values()]); pl = np.concatenate([r[1] for r in R.values()]); t, acc = c25.compete(a[:, 2], a[:, 3], Q); s = summary(a, pl, acc); o, bl, per = 0, [], {}
for q, (x, y) in R.items():
    idx = np.arange(o, o + len(x)); bl += [idx[i:i + BLOCK] for i in range(0, len(idx), BLOCK)]; per[q] = summary(x, y, acc[idx]); o += len(x)
ok = a[:, 5] == 1; bk = [b[ok[b]] for b in bl]; ci = boot((a[:, 1] < 100).astype(float), [b for b in bk if len(b)]); T, V = s["verified"], s["false"]
P = json.load(open("c24_params.json"))["thr"] if os.path.exists("c24_params.json") else {}
out = dict(sequences=len(R), complete=len(R) == 10, q=Q, threshold=t, decoy_wins=int(((a[:, 2] <= a[:, 3]) & (a[:, 3] >= (t or 1e9))).sum()), all=s, r100_ci95=ci, false_share_upper95=float(stats.beta.ppf(0.95, V + 1, T - V)) if T > V else None, per_sequence=per,
           fixed_threshold={k: fixed(a, v) for k, v in {"C15's floor": 40, **{f"C24, {d}": v for d, v in P.items()}}.items()}, other_q={str(q): (lambda r: dict(threshold=r[0], verified=int(r[1].sum()), false=int((r[1] & (a[:, 1] >= 100)).sum())))(c25.compete(a[:, 2], a[:, 3], q)) for q in (0.02, 0.05, 0.1)},
           H1=dict(ci95=ci, holds=bool(len(R) == 10 and ci[0] > 0.80)), H2=dict(verified=T, false=V, share=s["false_share"], holds=bool(len(R) == 10 and T >= 100 and V <= Q * T)))
if not sys.argv[1:]:
    json.dump(out, open("c25_results.json", "w"), indent=1)
print(json.dumps(out, indent=1))
