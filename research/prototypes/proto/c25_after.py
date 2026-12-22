"""C25, descriptive analysis after the fact (no hypothesis; run after c25_score.py): how the flipped photos behave in the search,
where the misses come from, how much of the error is a constant offset, and the competition applied to C24's AirLock+ outputs.
usage: c25_after.py [sequence ...]  -> c25_after.json (all ten test sequences) or a printout (given sequences)"""
import sys, os, json
import numpy as np
import aerialvl as A, c25

DEV = "2023-03-16-16-58-43"; gm, frame = A.load_map(cache="cache/aerialvl_map1_080.npz"); seqs = sys.argv[1:] or [s for s in A.sequences() if s != DEV]; Q = 0.01
rec, seq, gt = [], [], []
for s in seqs:
    d = json.load(open(f"c25_{s}.json"))["records"]; rec += d; seq += [s] * len(d); gt.append(A.truth(s, [r["i"] for r in d], frame))
gt = np.concatenate(gt); seq = np.array(seq); ok = (gt[:, 0] >= 100) & (gt[:, 0] <= gm.width_m - 100) & (gt[:, 1] >= 100) & (gt[:, 1] <= gm.height_m - 100)
dist = lambda c, g: float(np.hypot(c[0] - g[0], c[1] - g[1])); own = lambda w, n: np.array([any(dist(c, g) < 160 for c in r[w]["cands"][:n]) for r, g in zip(rec, gt)])
x = np.array([r["photo"]["answer"]["count"] for r in rec]); d = np.array([r["mirror"]["answer"]["count"] for r in rec]); e = np.array([[r["photo"]["answer"]["e"] - g[0], r["photo"]["answer"]["n"] - g[1]] for r, g in zip(rec, gt)]); err = np.hypot(*e.T); thr, acc = c25.compete(x, d, Q)
out = dict(photos=len(rec), answerable=int(ok.sum()), own_place={w: {str(n): float(own(w, n)[ok].mean()) for n in (1, 5)} for w in ("photo", "mirror")})
# mirrored registrations: at the photo's own place against elsewhere
reg = [(dist(r["mirror"]["cands"][t["rank"]], g) < 160, t["count"]) for r, g in zip(rec, gt) for t in r["mirror"]["tried"]]; f = lambda v: dict(pairs=len(v), nonzero=int(sum(c > 0 for c in v)), largest=int(max(v + [0])))
out["mirror_registrations"] = dict(own_place=f([c for a, c in reg if a]), elsewhere=f([c for a, c in reg if not a])); wrong = [t["count"] for r, g in zip(rec, gt) for t in r["photo"]["tried"] if dist(r["photo"]["cands"][t["rank"]], g) > 600]; out["photo_registrations_far"] = f(wrong)
# misses of the answerable photos
m = ok & (err >= 100); out["misses"] = dict(total=int(m.sum()), right_place_not_found=int((m & ~own("photo", 5)).sum()), found_not_registered=int((m & own("photo", 5)).sum())); lo = ok & (err < 100) & ~acc; out["right_but_not_accepted"] = dict(total=int(lo.sum()), count_zero=int((lo & (x == 0)).sum()))
out["wrong_accepted"] = [dict(sequence=s, i=int(r["i"]), count=int(c), error=float(v)) for s, r, c, v, a in zip(seq, rec, x, err, acc) if a and v >= 100]; out["wrong_with_count"] = sorted((int(c), round(float(v))) for c, v, o in zip(x, err, ok) if o and v >= 100 and c > 0)
# a constant offset per sequence, from the accepted right answers
off = {}
for s in seqs:
    k = (seq == s) & acc & (err < 100)
    if k.sum() >= 3:
        c = np.median(e[k], 0); off[s] = dict(n=int(k.sum()), east=float(c[0]), north=float(c[1]), median_error=float(np.median(err[k])), median_residual=float(np.median(np.hypot(*(e[k] - c).T))), width=float(np.median([r["photo"]["answer"]["width"] for r, a in zip(rec, k) if a])))
out["offset"] = off; res = [v["median_residual"] for v in off.values()]; out["median_residual_range"] = [min(res), max(res)] if res else None; out["threshold"] = thr
out["per_photo"] = [dict(sequence=str(q), i=int(r["i"]), count=int(c), mirror=int(m), error=round(float(v), 1), answerable=bool(o), accepted=bool(k), own_rank=next((j for j, z in enumerate(r["photo"]["cands"]) if dist(z, g) < 160), -1), mirror_own_rank=next((j for j, z in enumerate(r["mirror"]["cands"]) if dist(z, g) < 160), -1))
                    for q, r, c, m, v, o, k, g in zip(seq, rec, x, d, err, ok, acc, gt)]
print(json.dumps({k: v for k, v in out.items() if k != "per_photo"}, indent=1))
if not sys.argv[1:]:
    json.dump(out, open("c25_after.json", "w"), indent=1)
