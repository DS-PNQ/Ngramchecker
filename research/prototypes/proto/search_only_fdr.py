"""After the fact, no hypothesis: does the competition with the mirror image tell the share of wrong answers where there are many of them?

The registration of C25-C28 hardly ever fails, so its accepted photos say little about the estimate itself. The search alone fails often. Here
the registrations are ignored: every photo is answered by the first place of its last search (pass 2's where there is one, as in C30), and
competes with its mirror image by the margin between the first and the second place (C30's statistic) or by the score of the first place.

Fixed before any number of this script was seen: all photos of the three sets; an answer is wrong if the first place is 160 m or more from
the logged position (the criterion of "right place" everywhere else); targets q = 1, 2, 5, 10, 15, 20, 30, 40, 50 %; for each accepted set the estimate
(1 + decoy wins) / accepted and the true share; and over all thresholds the pairs (estimate, true share) with at least 20 photos accepted.
Of flight 06 of UAV-VisLoc the positions are read from the directory given (run once on the published table, once on the repaired one).

usage, in a directory with the runs of the set (as for c30_score.py): search_only_fdr.py aerialvl|visloc|xian OUT.json"""
import glob, json, sys
import numpy as np

SET, OUT = sys.argv[1:3]; RIGHT, QS = 160.0, (0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5); KIND = "aerialvl" if SET == "aerialvl" else "visloc"
if SET == "aerialvl":
    import aerialvl as A
    gm, frame = A.load_map(cache="cache/aerialvl_map1_080.npz"); keys = [s for s in A.sequences() if s != "2023-03-16-16-58-43"]; truth = lambda k, i: A.truth(k, i, frame); first = lambda k: [f"c25_{k}.json"]
else:
    if SET == "xian":
        import xian; sys.modules["visloc_zero"] = xian
    import visloc_zero as V
    keys = list(V.FLIGHTS); first = lambda k: sorted(glob.glob(f"c26_{k}_part*of*.json")) or [f"c26_{k}.json"]; truth = lambda k, i: V.truth(k, i, *V.load_map(k))

rows = []
for k in keys:
    r = {x["i"]: x for p in first(k) for x in json.load(open(p))["records"]}; d = json.load(open(f"c27_{KIND}_{k}.json")); assert d["complete"]; r.update({x["i"]: x for x in d["records"]}); i = sorted(r)
    for j, g in zip(i, np.asarray(truth(k, i), float)):
        c, m = r[j]["photo"]["cands"], r[j]["mirror"]["cands"]; mar = lambda c: float(c[0][4] - c[1][4]) if len(c) > 1 else 0.0
        rows.append(dict(set=SET, flight=k, i=j, error=round(float(np.hypot(c[0][0] - g[0], c[0][1] - g[1])), 1), margin=mar(c), mirror_margin=mar(m), score=float(c[0][4]), mirror_score=float(m[0][4])))


def curve(x, d, w):
    win = x > d; o = []
    for t in np.unique(np.maximum(x, d)):
        acc = win & (x >= t)
        if t > 0 and acc.any():
            o.append((float(t), int(acc.sum()), int((~win & (d >= t)).sum()), int((acc & w).sum())))
    return o


def summary(rows):
    w = np.array([r["error"] >= RIGHT for r in rows]); out = dict(photos=len(rows), wrong=int(w.sum()))
    for s in ("margin", "score"):
        x, d = (np.array([r[p + s] for r in rows]) for p in ("", "mirror_")); c = curve(x, d, w); at = {}
        for q in QS:
            ok = [v for v in c if (1 + v[2]) <= q * v[1]]; at[str(q)] = None if not ok else dict(accepted=ok[0][1], decoy_wins=ok[0][2], wrong=ok[0][3], estimate=(1 + ok[0][2]) / ok[0][1], true=ok[0][3] / ok[0][1])
        out[s] = dict(wrong_that_beat_their_mirror=int((w & (x > d)).sum()), right_that_beat_their_mirror=int((~w & (x > d)).sum()), at=at)
    return out


if __name__ == "__main__":
    out = dict(set=SET, summary=summary(rows), rows=rows); json.dump(out, open(OUT, "w"), indent=1); print(SET, json.dumps(out["summary"]))
