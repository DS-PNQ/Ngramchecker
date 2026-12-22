"""C25, descriptive analysis after the fact (no hypothesis; written after the scores and c25_after.py's output were seen): which way
the errors of the photos registered in both stages point, relative to the direction of flight. The velocity at a photo comes from the
logged positions and times of the stored frames before and after it, and only straight stretches count (both steps within 14 degrees).
usage: c25_axis.py  -> c25_axis.json"""
import json
import numpy as np
import aerialvl as A

DEV = "2023-03-16-16-58-43"; frame = A.load_map(cache="cache/aerialvl_map1_080.npz")[1]; T = json.load(open(A.ROOT + "/truth.json")); R, H, per = [], [], {}
med = lambda v: float(np.median(v))
for s in [s for s in A.sequences() if s != DEV]:
    idx = A.frames(s); P = A.truth(s, idx, frame); name = dict(zip(T[s]["idx"], T[s]["names"])); t = np.array([float(name[i].split("@")[1]) / 1000 for i in idx]); v = np.diff(P, axis=0) / np.diff(t)[:, None]; row = []
    for r in json.load(open(f"c25_{s}.json"))["records"]:
        a = r["photo"]["answer"]; k = idx.index(r["i"]); d = np.array([a["e"], a["n"]]) - P[k]
        if a["count"] == 0 or np.hypot(*d) >= 100:
            continue
        H.append(a["heading"])
        if 0 < k < len(idx) - 1 and v[k - 1] @ v[k] > 0.97 * np.hypot(*v[k - 1]) * np.hypot(*v[k]):
            u = (P[k + 1] - P[k - 1]) / (t[k + 1] - t[k - 1]); q = np.hypot(*u); u = u / q; row.append((d @ u, d @ np.array([u[1], -u[0]]), q, u[0], u[1]))
    row = np.array(row); R.append(row); per[s] = dict(n=len(row), along=med(row[:, 0]), across=med(row[:, 1]), speed=med(row[:, 2]), delay=med(-row[:, 0] / row[:, 2]))
al, ac, q, ue, un = np.concatenate(R).T; lag = med(-al / q); east, west = ue > 0.7, ue < -0.7; H = np.array(H)
out = dict(registered=len(H), heading=[float(H.min()), float(H.max())], straight=len(al), behind=int((al < 0).sum()), along=med(al), across_abs=med(np.abs(ac)), speed=[float(q.min()), med(q), float(q.max())], flying_east=dict(n=int(east.sum()), along=med(al[east])), flying_west=dict(n=int(west.sum()), along=med(al[west])),
           delay_s=lag, median_error=med(np.hypot(al, ac)), median_error_one_delay_removed=med(np.hypot(al + lag * q, ac)), per_sequence=per)
json.dump(out, open("c25_axis.json", "w"), indent=1); print(json.dumps(out, indent=1))
