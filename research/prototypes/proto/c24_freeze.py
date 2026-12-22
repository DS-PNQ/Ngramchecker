"""C24: one inlier threshold per dataset from its mirrored photos (research/prereg_c24.md). No position, no label.

Every registration of a mirrored photo is wrong by construction; its statistic is the smaller of the two gated inlier counts
(0 when a stage fails). C16's tail rule turns the counts, pooled over the dataset's flights, into the smallest threshold at
which one registration passes with probability at most ALPHA / K (95 % upper bound), so that a photo with K pairs is wrongly
accepted with probability at most ALPHA; floor 30; with fewer than 5 passes there is no tail to fit and C15's rule applies:
max(40, 2 x the largest count).

usage: c24_freeze.py airlock 1001 1003 1004 1006 | c24_freeze.py visloc 03 04 01   (adds thr[dataset] to c24_params.json)"""
import sys, json
import c16, c24_data

ds, fls = sys.argv[1], sys.argv[2:]; P = json.load(open("c24_params.json")); ALPHA = 0.01; vals, per = [], {}
assert ds not in P["thr"], "already frozen"
for f in fls:
    d = c24_data.merged(f"null_{ds}_{f}"); v = [min(t["g1"], t["g2"]) for r in d["records"] for t in r["tried"]]; vals += v
    per[f] = dict(photos=len(d["records"]), registrations=len(v), stage1_passes=sum(t["g1"] > 0 for r in d["records"] for t in r["tried"]), passes=sum(x > 0 for x in v), largest=max(v))
thr, info = c16.tail_threshold(vals, ALPHA / P["k_cand"], None, "exp")
P["thr"][ds] = int(thr); P.setdefault("null", {})[ds] = dict(flights=per, alpha=ALPHA, n=len(vals), passes=info["m"], pass_rate_upper95=float(info["p_u"]), model=info["model"], tail_mean_upper95=info["shape"])
json.dump(P, open("c24_params.json", "w"), indent=1); print(json.dumps(P, indent=1))
