"""C31, checks on development photos: C25's numbers are the same with the plain registrations recorded beside them, the plain LightGlue result is
stage 1 of C25, and p_c31_more.py's SuperPoint gives the same `mnn` and `sift` as `Both`.
usage: AERIALVL=... test_c31.py"""
import json, os
import cv2, numpy as np, torch
torch.set_num_threads(int(os.environ.get("THREADS", "2"))); torch.set_grad_enabled(False)
import aerialvl as A, c25, fine as F, fastnms
fastnms.install(); P = os.path.dirname(os.path.abspath(__file__)); K = "2023-03-16-16-58-43"
gm, _ = A.load_map(cache="cache/aerialvl_map1_080.npz"); R = {r["i"]: r for r in json.load(open(f"{P}/c25/c25_dev_{K}.json"))["records"]}
import c31
c31.install(); M = F.Matcher("lightglue"); assert isinstance(M, c31.Both)
os.environ.update(SET="none", KEY="none"); src = open(f"{P}/p_c31_more.py").read(); ns = {}; exec("import c31\n" + src[src.index("class Points"):src.index("SET, KEY")], ns); N = ns["Points"]()
for i in (21, 0):
    for copy, ph in (("photo", A.photo(K, i, 2)), ("mirror", cv2.flip(A.photo(K, i, 2), 1))):
        r = R[i][copy]; e, n, h, L = r["cands"][0][:4]; t = r["tried"][0]; o = c25.two_stage(M, ph, L, h, gm, e, n); p = o["plain"]
        assert (o["g1"], o["g2"], o["count"]) == (t["g1"], t["g2"], t["count"]) and (t["r1"] is None) == (o["r1"] is None) and (t["r1"] is None or np.allclose(o["r1"], t["r1"], atol=1e-3)), (i, copy, o, t)
        assert (p["lightglue"] is None) == (o["r1"] is None) and (o["r1"] is None or np.allclose(p["lightglue"], o["r1"], atol=1e-6)), (p, o["r1"])
        c25.register(N, ph, L, h, gm, e, n); q = c31.plain(N, L, e, n); assert (p["mnn"], p["sift"]) == (q["mnn"], q["sift"]), (p, q); print(i, copy, {k: v and [round(x, 2) for x in v] for k, v in p.items()}, flush=True)
print("ok")
