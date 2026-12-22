"""After the fact (not registered as a hypothesis): C25's competition applied to C24's outputs on AirLock+.
x is the count of a test photo's accepted registration in c24_eval_* (the smaller of its two stages). C24 runs stage 2 only when stage 1
reaches its threshold, which no flipped photo in c24_decoy_* did, so the final count of a flipped photo is not known. Its largest gated
stage-1 count is an upper bound and is used as d: the mirror image can only win more often than it would. The answer is the stage-2
position of the photo's registration. usage: c25_on_c24.py -> c25_on_c24.json"""
import json
import numpy as np
from scipy import stats
import airlock as A, c24_data, c25

HIGH = ("1001", "1003", "1004", "1006"); frame = A.load_map(cache="cache/airlock_mapbox_080.npy")[1]; best = lambda r: max(r["tried"], key=lambda t: min(t["g1"], t["g2"])); cnt = lambda t: min(t["g1"], t["g2"]); out = {}
X, D, E, F_, I = [], [], [], [], []
for f in HIGH:
    e, d = c24_data.merged(f"eval_airlock_{f}_token"), c24_data.merged(f"decoy_airlock_{f}_token"); gt = A.truth(f, np.array([r["k"] for r in e["records"]]), frame)
    for g, a, b in zip(gt, e["records"], d["records"]):
        assert a["k"] == b["k"]; t = best(a); X.append(cnt(t)); D.append(max(t["g1"] for t in b["tried"])); E.append(np.hypot(t["r2"][0] - g[0], t["r2"][1] - g[1]) if cnt(t) > 0 else np.inf); F_.append(f); I.append(int(a["k"]))
X, D, E = map(np.array, (X, D, E))
for q in (0.01, 0.02, 0.05, 0.1):
    t, acc = c25.compete(X, D, q); T, V = int(acc.sum()), int((acc & (E >= 100)).sum())
    out[str(q)] = dict(threshold=t, photos=len(X), accepted=T, wrong=V, share=V / max(T, 1), upper95=float(stats.beta.ppf(0.95, V + 1, T - V)) if T > V else None, decoy_wins=int(((X <= D) & (D >= (t or 1e9))).sum()), per_flight={f: [int(acc[np.array(F_) == f].sum()), int((np.array(F_) == f).sum())] for f in HIGH})
out["decoys_at_8_or_more"] = int((D >= 8).sum()); out["decoys_that_win_at_8_or_more"] = int(((D >= 8) & (X <= D)).sum()); out["largest_decoy_stage1"] = int(D.max()); out["smallest_photo"] = int(X.min()); out["decoy_stage1_passes"] = int((D > 0).sum())
P1 = c25.compete(X, D, 0.01)[1]
out["per_photo"] = [dict(flight=f, k=i, count=int(x), mirror=int(d), error=None if np.isinf(e) else round(float(e), 1), accepted=bool(a)) for f, i, x, d, e, a in zip(F_, I, X, D, E, P1)]
json.dump(out, open("c25_on_c24.json", "w"), indent=1); print(json.dumps({k: v for k, v in out.items() if k != "per_photo"}, indent=1))
