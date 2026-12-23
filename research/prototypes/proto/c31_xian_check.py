"""Second computation of the errors of C31's XIAN part (after the fact): great-circle distances from the raw answers, without the scoring code.
The last row compares each answer with the position of the photo 100 rows further on. usage: python -I c31_xian_check.py DIR XIAN, where DIR holds
c26_{01,02}.json, c27_visloc_{01,02}.json and cache/ and XIAN the flights' tables"""
import json, csv, math, sys
import numpy as np
X, S = sys.argv[1], sys.argv[2]; z = np.load(X + "/cache/visloc_01_map_0.80.npz"); hh, ww = z["img"].shape[:2]; top, left, bot, right = z["bounds"]; print("corners", top, left, bot, right, "size m", ww * .8, hh * .8)
def hav(a, b):
    p, q = math.radians(a[0]), math.radians(b[0]); h = math.sin((p - q) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(a[1] - b[1]) / 2) ** 2; return 2 * 6371008.8 * math.asin(math.sqrt(h))
print("size by haversine", hav((bot, left), (bot, right)), hav((bot, left), (top, left)))
out = {"one": [], "two": [], "wrong photo": []}
for fl in ("01", "02"):
    T = list(csv.DictReader(open(f"{S}/{fl}/{fl}.csv", encoding="utf-8-sig"))); a = {r["i"]: r["photo"]["answer"] for r in json.load(open(f"{X}/c26_{fl}.json"))["records"]}; b = {r["i"]: r["photo"]["answer"] for r in json.load(open(f"{X}/c27_visloc_{fl}.json"))["records"]}
    assert sorted(a) == list(range(len(T))); best = {i: (b[i] if i in b and b[i]["count"] >= a[i]["count"] else a[i]) for i in a}
    pos = [(float(t["latitude"]), float(t["longitude"])) for t in T]; at = lambda r: (bot + r["n"] / (hh * .8) * (top - bot), left + r["e"] / (ww * .8) * (right - left))
    for i in a:
        out["one"].append(hav(at(a[i]), pos[i])); out["two"].append(hav(at(best[i]), pos[i])); out["wrong photo"].append(hav(at(best[i]), pos[(i + 100) % len(T)]))
    print(fl, len(T), "photos; track", round(sum(hav(p, q) for p, q in zip(pos, pos[1:])) / 1000, 1), "km; distinct positions", len(set(pos)))
for k, v in out.items():
    v = np.array(v); print(f"{k:12s} n {len(v)}  <100 m {(v < 100).sum()}  <25 m {(v < 25).sum()}  mean {v.mean():.2f}  median {np.median(v):.2f}  max {v.max():.1f}")
