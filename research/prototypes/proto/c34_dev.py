"""C34, development only: errors of the first pass on training photos of the Swiss scenes. usage: DEV=40 ZOOM=z SWISS=DIR c34_dev.py, in the run directory"""
import glob, json
import numpy as np
import swiss as W

for sc in W.SCENES:
    E, C, D, P5, P1, T = [], [], [], [], [], []
    for p in sorted(glob.glob(f"c26_{sc}_*.json") + glob.glob(f"c26_{sc}_*.part")):
        d = json.load(open(p)); fl = d["flight"]; gm, o = W.load_map(fl); r = d["records"]; t = W.truth(fl, [x["i"] for x in r], gm, o)
        for x, g in zip(r, t):
            a = x["photo"]["answer"]; dist = [float(np.hypot(c[0] - g[0], c[1] - g[1])) / W.ZOOM for c in x["photo"]["cands"]]
            E.append(float(np.hypot(a["e"] - g[0], a["n"] - g[1])) / W.ZOOM); C.append(a["count"]); D.append(x["mirror"]["answer"]["count"]); P1.append(dist[0] < 50 * 2); P5.append(min(dist) < 50 * 2); T.append(x["photo"]["total_s"] + x["mirror"]["total_s"])
    if E:
        E, C, D = map(np.array, (E, C, D)); print(f"{sc:8s} zoom {W.ZOOM} n {len(E):3d}  within 50 m {np.mean(E < 50):.2f}  100 m {np.mean(E < 100):.2f}  search first within 100 m {np.mean(P1):.2f}, of five {np.mean(P5):.2f}  registered {np.mean(C > 0):.2f}, right of these {np.mean(E[C > 0] < 50) if (C > 0).any() else 0:.2f}  mirror registered {np.mean(D > 0):.2f}  s/photo {np.mean(T):.0f}")
