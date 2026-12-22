"""C28's own measures and hypotheses (research/prereg_c28.md); run once, in the run directory, after `c28.py c27_score.py visloc`.
Distances are between the answer and the logged position, over all test photos. Their mean is what the literature reports on these two
flights as Dis@1, there for the centre of the first retrieved tile. Intervals: block bootstrap, blocks of ten consecutive test photos
of a flight, about 450-500 m of flight or the width of one photo.
usage, in the run directory: c28_score.py   -> c28_results.json"""
import glob, json
import numpy as np
import xian as X

NB, SEED, BLOCK, UCVL, STRUCTGEO = 10000, 28, 10, 632.05, 285.42          # m; Table 2 of StructGeo (arXiv 2612.11223), cross-area
R = json.load(open("c27_visloc_results.json")); P = R["per_photo"]; fl = np.array([p["flight"] for p in P]); ok = np.array([p["answerable"] for p in P]); assert len(P) == X.N_PHOTOS * len(X.FLIGHTS)
gm, b = X.load_map("01"); first_place = []
for f in X.FLIGHTS:
    r = sorted((r for p in glob.glob(f"c26_{f}_part*of*.json") for r in json.load(open(p))["records"]), key=lambda r: r["i"]); assert [x["i"] for x in r] == [p["i"] for p in P if p["flight"] == f]
    first_place += [float(np.hypot(x["photo"]["cands"][0][0] - g[0], x["photo"]["cands"][0][1] - g[1])) for x, g in zip(r, X.truth(f, [x["i"] for x in r], gm, b))]


def boot(x, use):
    """mean of x over the photos in `use` and its 95 % interval"""
    bl = [i for f in X.FLIGHTS for a in [np.flatnonzero((fl == f) & use)] for i in (a[j:j + BLOCK] for j in range(0, len(a), BLOCK))]; rng = np.random.default_rng(SEED); s = np.array([x[i].sum() for i in bl]); n = np.array([len(i) for i in bl])
    k = rng.integers(0, len(bl), (NB, len(bl))); m = s[k].sum(1) / n[k].sum(1); return dict(mean=float(x[use].mean()), ci95=[float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))], blocks=len(bl))


every = np.ones(len(P), bool); e1, e = (np.array([p[k] for p in P], float) for k in ("first_error", "error")); d = np.array(first_place); acc = np.array([p["accepted"] for p in P])
answers = {"first place of the search": d, "first pass": e1, "final": e}
out = dict(photos=len(P), answerable=int(ok.sum()), distance={k: dict(boot(v, every), median=float(np.median(v))) for k, v in answers.items()}, within100={k: boot((v < 100).astype(float), ok) for k, v in answers.items()}, within160={k: boot((v < 160).astype(float), ok) for k, v in answers.items()},
           per_flight={f: dict(distance={k: float(v[fl == f].mean()) for k, v in answers.items()}, within100={k: float((v < 100)[(fl == f) & ok].mean()) for k, v in answers.items()}, accepted=int(acc[fl == f].sum()), width=R["per_flight"][f]["width"], altitude=float(np.median([float(t["height"]) for t in X.table(f)]))) for f in X.FLIGHTS},
           accepted=int(acc.sum()), false=int((acc & (e >= 100)).sum()), published=dict(UCVL=UCVL, StructGeo=STRUCTGEO))
out["H1"] = dict(ci95=out["within100"]["final"]["ci95"], holds=bool(out["within100"]["final"]["ci95"][0] > 0.5)); out["H2"] = dict(ci95=out["distance"]["final"]["ci95"], holds=bool(out["distance"]["final"]["ci95"][1] < UCVL)); out["H3"] = dict(accepted=out["accepted"], false=out["false"], holds=bool(out["accepted"] >= 100 and out["false"] <= 0.01 * out["accepted"]))
json.dump(out, open("c28_results.json", "w"), indent=1); print(json.dumps(out, indent=1))
