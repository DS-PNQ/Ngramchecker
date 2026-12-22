"""C29 scoring (research/prereg_c29.md), run once per set after its searches are complete. On the same photos: is the right place (within
160 m) first, or among the first five, for the pooled descriptor and for the token search? Both are told the footprint width: the token
search enters with its candidates from C27's second pass, and with those of the first pass for photos that were not processed again.
Reported beside it: the token search's first pass alone, which does not know the width. Photos: the answerable ones. Intervals: paired
block bootstrap with the blocks of the set's own scoring script.
usage: c29_score.py aerialvl|visloc|xian   -> c29_{set}_results.json"""
import glob, json, os, sys
import numpy as np
from scipy import stats

SET = sys.argv[1]; NB, SEED, EDGE, RIGHT, MAIN = 10000, 29, 100.0, 160.0, "own"; BLOCK = {"aerialvl": 5, "visloc": 5, "xian": 10}[SET]
if SET == "aerialvl":
    import aerialvl as A
    gm, frame = A.load_map(cache="cache/aerialvl_map1_080.npz"); keys = [s for s in A.sequences() if s != "2023-03-16-16-58-43"]; frames = lambda k: A.frames(k)[::2]; place = lambda k, i: (gm, A.truth(k, i, frame)); first = lambda k: [f"c25_{k}.json"]
else:
    if SET == "xian":
        import xian; sys.modules["visloc_zero"] = xian
    import visloc_zero as V
    keys = list(V.FLIGHTS); frames = V.frames; first = lambda k: sorted(glob.glob(f"c26_{k}_part*of*.json")) or [f"c26_{k}.json"]

    def place(k, i):
        g, b = V.load_map(k); return g, V.truth(k, i, g, b)


def boot(x, bl):
    """mean of x and its 95 % interval; bl: list of index arrays"""
    rng = np.random.default_rng(SEED); s = np.array([x[b].sum() for b in bl]); n = np.array([len(b) for b in bl]); i = rng.integers(0, len(bl), (NB, len(bl))); m = s[i].sum(1) / n[i].sum(1); u = np.concatenate(bl)
    return dict(mean=float(x[u].mean()), ci95=[float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))])


def paired(t, p, bl):
    """t against p, both 0/1 per photo"""
    u = np.concatenate(bl); a, b = int((t & ~p)[u].sum()), int((p & ~t)[u].sum()); return dict(difference=boot(t.astype(float) - p, bl), only_token=a, only_pooled=b, either=float((t | p)[u].mean()), p=float(stats.binomtest(a, a + b).pvalue) if a + b else 1.0)


def split(j, y):
    """blocks of the answerable photos of one flight; j: indices, y: answerable. C25 and C26 cut the photos into fives and drop the unanswerable ones, C28 cuts the answerable ones into tens"""
    b = [j[y][s:s + BLOCK] for s in range(0, y.sum(), BLOCK)] if SET == "xian" else [j[s:s + BLOCK][y[s:s + BLOCK]] for s in range(0, len(j), BLOCK)]; return [x for x in b if len(x)]


E, ok, info, blocks, per, o = {}, [], {}, [], {}, 0          # E[method]: photos x 5 distances of the candidates from the truth
for k in keys:
    d = json.load(open(f"c29_{SET}_{k}.json")); r1 = sorted((r for p in first(k) for r in json.load(open(p))["records"]), key=lambda r: r["i"]); d2 = json.load(open(f"c27_{'aerialvl' if SET == 'aerialvl' else 'visloc'}_{k}.json")); r2 = {r["i"]: r for r in d2["records"]}
    i = [r["i"] for r in r1]; assert i == [r["i"] for r in d["records"]] == list(frames(k)), (k, "not the same photos"); assert d["width"] == d2["width"] and d2["complete"], (k, "another width")
    m, g = place(k, i); g = np.asarray(g, float); err = lambda c, q: ([float(np.hypot(x[0] - q[0], x[1] - q[1])) for x in c] + [np.inf] * 5)[:5]
    C = {"token, scale unknown": [r["photo"]["cands"] for r in r1], "token, scale given": [r2.get(r["i"], r)["photo"]["cands"] for r in r1], **{f"pooled, {v}": [r["cands"][v] for r in d["records"]] for v in d["records"][0]["cands"]}}
    for a, c in C.items():
        E.setdefault(a, []).append(np.array([err(x, q) for x, q in zip(c, g)]))
    y = (g[:, 0] >= EDGE) & (g[:, 0] <= m.width_m - EDGE) & (g[:, 1] >= EDGE) & (g[:, 1] <= m.height_m - EDGE); ok.append(y); per[k] = split(np.arange(o, o + len(i)), y); blocks += per[k]; o += len(i)
    info[k] = dict(width=d["width"], tiles=d["tiles"], again=len(r2))
E = {a: np.concatenate(x) for a, x in E.items()}; ok = np.concatenate(ok); hit = lambda a, n: (E[a][:, :n] < RIGHT).any(1); P = f"pooled, {MAIN}"
share = {a: {str(n): boot(hit(a, n).astype(float), blocks) for n in (1, 3, 5)} for a in E}
comp = {a: {str(n): paired(hit(a, n), hit(P, n), blocks) for n in (1, 3, 5)} for a in E if a.startswith("token")}; H = comp["token, scale given"]["1"]["difference"]["ci95"]
out = dict(set=SET, photos=len(ok), answerable=int(ok.sum()), blocks=len(blocks), baseline=P, right_place=share, token_minus_pooled=comp, H=dict(ci95=H, holds=bool(H[0] > 0)),
           per_flight={k: dict(info[k], n=int(sum(map(len, bl))), **{a: [float(hit(a, n)[np.concatenate(bl)].mean()) for n in (1, 5)] for a in E}) for k, bl in per.items() if bl})
json.dump(out, open(f"c29_{SET}_results.json", "w"), indent=1); print(json.dumps(out, indent=1))
