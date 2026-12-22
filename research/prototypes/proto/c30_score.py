"""C30, a second statistic for the photos without a registration (research/prereg_c30.md). It reads finished runs only: the per-photo
results of c27_score.py (errors, counts, mirror counts) and the candidate lists of the two passes. No photo is processed.

C27 accepts a photo only when it has a registration, that is, at least 8 inliers in both stages. Many photos without one are placed
right all the same, by the first place of the search. Here each photo has one score, and so has its mirror image:

  with a registration in either copy    the inlier count, at least 8 for one of the two
  without one                           m / (1 + m) < 1, where m is the margin of the copy's last search: the score of its best place minus
                                        that of its second best, at least 400 m away, both in units of the search's own spread (z)

The competition is C25's: a photo wins if its score is above its mirror image's, and the accepted photos are the winners with a score of at
least t, the smallest t for which one plus the mirror images that win at t or above are at most q times the photos that do. Photos with a
registration rank above all others, so the margin only decides how far down the list one can go beyond them. Swapping a photo with its
mirror image swaps the two scores and changes nothing else.

usage, where the runs of the set are: c30_score.py aerialvl|visloc|xian   -> c30_{set}_results.json   (aerialvl: development)"""
import glob, json, sys
import numpy as np
from scipy import stats
import c16

SET = sys.argv[1]; Q, NB, SEED = 0.01, 10000, 30; BLOCK = {"aerialvl": 5, "visloc": 5, "xian": 10}[SET]; KIND = "aerialvl" if SET == "aerialvl" else "visloc"
STAT = {"margin": lambda c: c[0][4] - c[1][4] if len(c) > 1 else 0.0, "raw margin": lambda c: c[0][5] - c[1][5] if len(c) > 1 else 0.0, "score": lambda c: c[0][4], "raw score": lambda c: c[0][5]}


def compete(x, d, q):
    """c25.compete for real scores: (threshold or None, accepted)"""
    win = x > d
    for t in np.unique(np.maximum(x, d)):
        acc = win & (x >= t)
        if t > 0 and acc.any() and 1 + int((~win & (d >= t)).sum()) <= q * acc.sum():
            return float(t), acc
    return None, np.zeros(len(x), bool)


def last(k):
    """{photo: record of its last search}: pass 2's where there is one"""
    p1 = [f"c25_{k}.json"] if SET == "aerialvl" else sorted(glob.glob(f"c26_{k}_part*of*.json")) or [f"c26_{k}.json"]
    r = {x["i"]: x for p in p1 for x in json.load(open(p))["records"]}; d = json.load(open(f"c27_{KIND}_{k}.json")); assert d["complete"]; r.update({x["i"]: x for x in d["records"]}); return r


def boot(x, bl):
    rng = np.random.default_rng(SEED); s = np.array([x[b].sum() for b in bl]); n = np.array([len(b) for b in bl]); i = rng.integers(0, len(bl), (NB, len(bl))); m = s[i].sum(1) / n[i].sum(1); u = np.concatenate(bl); return dict(mean=float(x[u].mean()), ci95=[float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))])


P = json.load(open(f"c27_{KIND}_results.json"))["per_photo"]; fl = np.array([p["flight"] for p in P]); keys = list(dict.fromkeys(fl)); L = {k: last(k) for k in keys}; assert all(len(L[k]) == (fl == k).sum() for k in keys)
rec = [L[p["flight"]][p["i"]] for p in P]; ok, e, x, d = (np.array([p[k] for p in P]) for k in ("answerable", "error", "count", "mirror")); w = e >= 100; reg = np.maximum(x, d) >= c16.MIN_MATCH; acc27 = np.array([p["accepted"] for p in P])
S = {n: (np.array([f(r["photo"]["cands"]) for r in rec]), np.array([f(r["mirror"]["cands"]) for r in rec])) for n, f in STAT.items()}; sq = lambda v: v / (1 + v); bl = [b for k in keys for a in [np.flatnonzero((fl == k) & ok)] for b in (a[i:i + BLOCK] for i in range(0, len(a), BLOCK))]


def result(n, q):
    X, D = np.where(reg, x, sq(S[n][0])), np.where(reg, d, sq(S[n][1])); t, acc = compete(X, D, q); T, F = int(acc.sum()), int((acc & w).sum())
    return dict(threshold=t, accepted=T, false=F, right=int((acc & ~w).sum()), without_registration=int((acc & ~reg).sum()), false_without_registration=int((acc & ~reg & w).sum()), decoy_wins=int(((X <= D) & (D >= (t if t is not None else 1e9))).sum()), false_share_upper95=float(stats.beta.ppf(0.95, F + 1, T - F)) if T > F else None), acc


R, acc = result("margin", Q); good0, good = (acc27 & ~w).astype(float), (acc & ~w).astype(float); D = boot(good - good0, bl); b0, b1 = int((acc27 & ~acc).sum()), int((acc & ~acc27).sum())
fair = {n: dict(wrong=int((~reg & w).sum()), wins=int((~reg & w & (a > b)).sum()), right=int((~reg & ~w).sum()), right_wins=int((~reg & ~w & (a > b)).sum())) for n, (a, b) in S.items()}
out = dict(set=SET, photos=len(P), answerable=int(ok.sum()), blocks=len(bl), q=Q, registered=int(reg.sum()), without_registration=int((~reg).sum()), right_without_registration=int((~reg & ~w).sum()), counts_only=dict(accepted=int(acc27.sum()), false=int((acc27 & w).sum()), right=int((acc27 & ~w).sum())), with_margin=R, newly_accepted=b1, no_longer_accepted=b0,
           right_and_accepted=dict(before=boot(good0, bl), after=boot(good, bl), difference=D), holds=bool(D["ci95"][0] > 0 and R["false"] <= Q * R["accepted"]), other_q={str(q): result("margin", q)[0] for q in (0.02, 0.05, 0.1)}, other_statistics={n: {str(q): result(n, q)[0] for q in (Q, 0.05)} for n in STAT if n != "margin"},
           wrong_answers_against_their_mirror=fair, per_flight={k: dict(photos=int((fl == k).sum()), before=int(acc27[fl == k].sum()), after=int(acc[fl == k].sum()), false=int((acc & w)[fl == k].sum())) for k in keys},
           per_photo=[dict(flight=str(f), i=p["i"], registered=bool(r), margin=round(float(m), 3), mirror_margin=round(float(n), 3), error=p["error"], accepted=bool(a)) for f, p, r, m, n, a in zip(fl, P, reg, *S["margin"], acc)])
json.dump(out, open(f"c30_{SET}_results.json", "w"), indent=1); print(json.dumps({k: v for k, v in out.items() if k != "per_photo"}, indent=1))
