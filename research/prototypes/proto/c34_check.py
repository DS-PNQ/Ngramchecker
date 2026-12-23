"""Second computation of C34's errors (after the fact), from the raw answers and without the scoring code or swiss.py: map metres -> LV95 -> WGS84 by
swisstopo's approximate formulas, then great-circle distances to the released latitude and longitude. The last line pairs each answer with the position of
another test photo of the scene. usage: python -I c34_check.py RUNDIR DATADIR same|cross"""
import csv, glob, json, math, sys
import numpy as np
X, S, SET = sys.argv[1:4]; Z = 2; ORIGIN = {"zurich": (2681000.0, 1246000.0), "zuchwil": (2607000.0, 1227000.0)}       # lower left corners, from the authors' map metadata


def wgs(E, N):
    y, x = (E - 2600000) / 1e6, (N - 1200000) / 1e6; l = 2.6779094 + 4.728982 * y + 0.791484 * y * x + 0.1306 * y * x * x - 0.0436 * y ** 3; p = 16.9023892 + 3.238272 * x - 0.270978 * y * y - 0.002528 * x * x - 0.0447 * y * y * x - 0.0140 * x ** 3
    return p * 100 / 36, l * 100 / 36


def hav(a, b):
    p, q = math.radians(a[0]), math.radians(b[0]); h = math.sin((p - q) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(a[1] - b[1]) / 2) ** 2; return 2 * 6371008.8 * math.asin(math.sqrt(h))


for sc, d in (("zurich", "Zurich"), ("zuchwil", "Zuchwil")):
    T = list(csv.DictReader(open(f"{S}/{d}/uavimgs_info/uavimgs_geo_corrected_gim_dkm.csv"))); first, second = {}, {}
    for p in glob.glob(f"{X}/c26_{sc}_*_{SET}_part*.json") + glob.glob(f"{X}/c26_{sc}_*_{SET}.json"):
        first.update({r["i"]: r["photo"]["answer"] for r in json.load(open(p))["records"]})
    for p in glob.glob(f"{X}/c27_*_{sc}_*_{SET}.json"):
        second.update({r["i"]: r["photo"]["answer"] for r in json.load(open(p))["records"]})
    best = {i: second[i] if i in second and second[i]["count"] >= a["count"] else a for i, a in first.items()}; k = sorted(first); at = lambda a: wgs(ORIGIN[sc][0] + a["e"] / Z, ORIGIN[sc][1] + a["n"] / Z); pos = lambda i: (float(T[i]["latitude"]), float(T[i]["longitude"]))
    sp = json.load(open(f"{S}/splits_wingtra_oldVersion/{sc}.json"))["samples"]; test = {x["filename"] for x in sp if x["profiles"]["april_2026_scale120m"][{"same": "split_interval91", "cross": "split_segment91"}[SET]] == "test"}; assert {T[i]["filename"] for i in k} == test
    for n, v in (("one pass", [hav(at(first[i]), pos(i)) for i in k]), ("two passes", [hav(at(best[i]), pos(i)) for i in k]), ("wrong photo", [hav(at(best[i]), pos(k[(j + len(k) // 2) % len(k)])) for j, i in enumerate(k)])):
        v = np.array(v); print(f"{sc:8s} {n:12s} n {len(v)}  <50 m {(v < 50).sum()} ({100 * (v < 50).mean():.2f}%)  <100 m {(v < 100).sum()}  <25 m {(v < 25).sum()}  median {np.median(v):.2f} m")
