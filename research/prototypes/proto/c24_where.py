"""C24, after the fact (not registered): where do the flipped and the unflipped development photos of AirLock+ register? For every
registration that passes stage 1, and for those that pass both, the distance of the searched place from the photo's true place.
Reads the positions; run in proto/ next to the outputs of `p_c24.py null` and `p_c24.py control`.   -> c24_where.json"""
import json
import numpy as np
import airlock as A

frame = A.load_map(cache="cache/airlock_mapbox_080.npy")[1]; out = {}
for name in ("null", "control"):
    s1, s2, first, among, n, far = [], [], 0, 0, 0, 0
    for f in ("1001", "1003", "1004", "1006"):
        rec = json.load(open(f"c24_{name}_airlock_{f}.json"))["records"]; gt = A.truth(f, np.asarray([r["k"] for r in rec]), frame)
        for r, g in zip(rec, gt):
            e = [float(np.hypot(p[0] - g[0], p[1] - g[1])) for p in r["pairs"]]; n += 1; first += e[0] < 160; among += min(e) < 160; far += sum(e[t["rank"]] > 600 for t in r["tried"])
            for t in r["tried"]:
                if t["g1"] >= 8:
                    s1.append((round(e[t["rank"]]), t["g1"])); s2 += [(round(e[t["rank"]]), min(t["g1"], t["g2"]))] if min(t["g1"], t["g2"]) >= 8 else []
    cnt = lambda v: dict(passing=len(v), within_160=sum(d < 160 for d, _ in v), from_160_to_600=[x for x in v if 160 <= x[0] <= 600], beyond_600=[x for x in v if x[0] > 600])
    out["flipped" if name == "null" else "unflipped"] = dict(photos=n, own_place_first=int(first), own_place_among_ten=int(among), registrations_beyond_600=int(far), stage1=cnt(s1), both_stages=cnt(s2))
json.dump(out, open("c24_where.json", "w"), indent=1); print(json.dumps(out))
