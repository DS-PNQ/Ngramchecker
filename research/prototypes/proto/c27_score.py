"""C27 scoring (research/prereg_c27.md). The only C27 script that reads positions; run once per set, after all its runs are complete.
C27's final answers are compared with those of its first pass (C25 on AerialVL, C26 on UAV-VisLoc) on the same photos. Measures as in
c25_score.py: success over the answerable photos (true position at least 100 m inside the map), accepted photos from the competition over
the whole set, block bootstrap with blocks of five consecutive answerable photos of a flight.
usage: c27_score.py aerialvl|visloc                        -> c27_{set}_results.json
       c27_score.py SET KEY PASS1.json PASS2.json [KEY ...]  prints the scores of the given runs, writes nothing"""
import sys, os, json, glob
import numpy as np
from scipy import stats
import c25, c27

Q, NB, SEED, BLOCK, EDGE = 0.01, 10000, 27, 5, 100.0; SET, ARGS = sys.argv[1], sys.argv[2:]; assert SET in ("aerialvl", "visloc")
if SET == "aerialvl":
    import aerialvl as A
    DEV = "2023-03-16-16-58-43"; gm, frame = A.load_map(cache="cache/aerialvl_map1_080.npz"); KEYS = [s for s in A.sequences() if s != DEV]
    first = lambda k: [f"c25_{k}.json"]; place = lambda k, i: (gm, A.truth(k, i, frame)); expected = lambda k: A.frames(k)[::2]; heights = lambda k, i: None
else:
    import visloc_zero as V
    KEYS = list(V.FLIGHTS); first = lambda k: sorted(glob.glob(f"c26_{k}_part*of*.json")) or [f"c26_{k}.json"]; expected = V.frames; heights = lambda k, i: [float(V.table(k)[j]["height"]) for j in i]

    def place(k, i):
        g, b = V.load_map(k); return g, V.truth(k, i, g, b)


def boot(x, bl):
    """95 % block-bootstrap interval of the mean of x; bl: list of index arrays"""
    rng = np.random.default_rng(SEED); s = np.array([x[b].sum() for b in bl]); n = np.array([len(b) for b in bl]); i = rng.integers(0, len(bl), (NB, len(bl))); m = s[i].sum(1) / n[i].sum(1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def rows(k, p1, p2):
    """per photo: index, answerable, processed again, then error, count, mirror's count and width of pass 1 and of the final answer, and the pass that gave it"""
    r1 = sorted((r for p in p1 for r in json.load(open(p))["records"]), key=lambda r: r["i"]); d2 = json.load(open(p2)); assert d2["complete"]; r2 = {r["i"]: r for r in d2["records"]}; L, group, voters = c27.consensus(r1); assert L == d2["width"] and set(r2) == ({r["i"] for r in r1 if c27.again(r)} if L else set())
    g, gt = place(k, [r["i"] for r in r1]); out, cand = [], []; e = lambda a, t: float(np.hypot(a["e"] - t[0], a["n"] - t[1]))
    for r, t in zip(r1, gt):
        a, m = r["photo"]["answer"], r["mirror"]["answer"]; f = c27.final(r, r2.get(r["i"])); b, n = f["photo"], f["mirror"]; ok = EDGE <= t[0] <= g.width_m - EDGE and EDGE <= t[1] <= g.height_m - EDGE
        out.append((r["i"], ok, r["i"] in r2, e(a, t), a["count"], m["count"], a["width"], e(b, t), b["count"], n["count"], b["width"], b["in_pass"])); hit = lambda q: [any(np.hypot(c[0] - t[0], c[1] - t[1]) < 160 for c in q["photo"]["cands"][:j]) for j in (1, 5)]; cand.append(hit(r) + hit(r2.get(r["i"], r)))
    return np.array(out, float), np.array(cand, float), dict(width=L, group=group, voters=voters, again=len(r2), seconds=d2.get("seconds"))


def summary(e, x, d, ok, acc):
    w = e < 100; med = lambda v: float(np.median(v)) if len(v) else None; T, F = int(acc.sum()), int((acc & ~w).sum())
    return dict(r100=float(w[ok].mean()), r50=float((e[ok] < 50).mean()), r25=float((e[ok] < 25).mean()), median=med(e[ok]), median_at_success=med(e[ok & w]), accepted=T, coverage=float(acc[ok].mean()), false=F, false_share=F / max(T, 1), median_accepted=med(e[acc]), errors_false=sorted(round(float(v)) for v in e[acc & ~w]), largest_mirror=int(d.max()))


full = not ARGS; runs = {k: (first(k), f"c27_{SET}_{k}.json") for k in KEYS} if full else {ARGS[i]: ([ARGS[i + 1]], ARGS[i + 2]) for i in range(0, len(ARGS), 3)}; R = {k: rows(k, *v) for k, v in runs.items()}
if full:
    assert all(list(r[0][:, 0].astype(int)) == list(expected(k)) for k, r in R.items())
a = np.concatenate([r[0] for r in R.values()]); cand = np.concatenate([r[1] for r in R.values()]); fl = np.repeat(list(R), [len(r[0]) for r in R.values()]); ok, again = a[:, 1] == 1, a[:, 2] == 1; e1, x1, d1, w1, e, x, d, w, src = a[:, 3:].T; t1, acc1 = c25.compete(x1, d1, Q); t, acc = c25.compete(x, d, Q)
bl = {k: [b for b in (idx[i:i + BLOCK] for idx in [np.flatnonzero((fl == k) & ok)] for i in range(0, len(idx), BLOCK)) if len(b)] for k in R}; allb = sum(bl.values(), []); s1, s = (e1 < 100).astype(float), (e < 100).astype(float); ci = lambda v, b: boot(v, b) if b else None
gain, loss = int(((s > s1) & ok).sum()), int(((s < s1) & ok).sum()); diff = float((s - s1)[ok].mean()); dci = ci(s - s1, allb); other = lambda q: (lambda r: dict(threshold=r[0], accepted=int(r[1].sum()), false=int((r[1] & (e >= 100)).sum())))(c25.compete(x, d, q)); fixed = lambda v: dict(accepted=int((x >= v).sum()), false=int(((x >= v) & (e >= 100)).sum()))
place_ = {"pass 1": cand[ok, :2].mean(0).tolist(), "final": cand[ok, 2:].mean(0).tolist()}; S, S1 = summary(e, x, d, ok, acc), summary(e1, x1, d1, ok, acc1); H = [k for k in R if R[k][2]["width"] and heights(k, [0])]
out = dict(set=SET, flights=len(R), photos=len(a), answerable=int(ok.sum()), again=int(again.sum()), q=Q, first_pass=dict(S1, threshold=t1, r100_ci95=ci(s1, allb)), final=dict(S, threshold=t, r100_ci95=ci(s, allb), decoy_wins=int(((x <= d) & (d >= (t or 1e9))).sum()), false_share_upper95=float(stats.beta.ppf(0.95, S["false"] + 1, S["accepted"] - S["false"])) if S["accepted"] > S["false"] else None),
           place160_top1_top5=place_, difference=diff, difference_ci95=dci, gained=gain, lost=loss, mcnemar_p=1.0 if gain + loss == 0 else float(min(1.0, 2 * stats.binom.cdf(min(gain, loss), gain + loss, 0.5))), other_q={str(q): other(q) for q in (0.02, 0.05, 0.1)}, fixed_threshold={"40": fixed(40), "80": fixed(80)},
           per_flight={k: dict(R[k][2], photos=int(m.sum()), answerable=int((m & ok).sum()), first_r100=float(s1[m & ok].mean()) if (m & ok).any() else None, r100=float(s[m & ok].mean()) if (m & ok).any() else None, r100_ci95=ci(s, bl[k]), median=float(np.median(e[m & ok])) if (m & ok).any() else None, accepted=int(acc[m].sum()), false=int((acc & (e >= 100))[m].sum()), first_accepted=int(acc1[m].sum()),
                               nominal_fov=None if k not in H else float(2 * np.degrees(np.arctan(R[k][2]["width"] / 2 / np.median(heights(k, R[k][0][:, 0].astype(int))))))) for k in R for m in [fl == k]},
           improves=bool(full and dci and dci[0] > 0), error_control=dict(accepted=S["accepted"], false=S["false"], holds=bool(full and S["accepted"] >= 100 and S["false"] <= Q * S["accepted"])),
           per_photo=[dict(flight=str(f), i=int(r[0]), answerable=bool(r[1]), again=bool(r[2]), first_error=round(float(r[3]), 1), first_count=int(r[4]), first_mirror=int(r[5]), error=round(float(r[7]), 1), count=int(r[8]), mirror=int(r[9]), width=round(float(r[10]), 1), in_pass=int(r[11]), accepted=bool(g)) for f, r, g in zip(fl, a, acc)])
if full:
    json.dump(out, open(f"c27_{SET}_results.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "per_photo"}, indent=1))
