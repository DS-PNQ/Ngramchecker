"""C29, the baseline's search (research/prereg_c29.md): for every photo of the first pass (C25, C26 or C28) the five best places of a pooled
frozen descriptor that is told the footprint width, taken from C27's output for the flight. No position is read here.
usage: SET=aerialvl|visloc|xian KEY=<sequence or flight> p_c29.py   -> c29_{set}_{key}.json     (xian: XIAN and the directory of C28's run)"""
import os, json, time
import numpy as np, torch
import plain, c25
torch.set_num_threads(int(os.environ.get("THREADS", "1"))); torch.set_grad_enabled(False)      # after the imports: fine.py sets it too

SET, KEY = os.environ["SET"], os.environ["KEY"]; name = f"c29_{SET}_{KEY}"; assert not os.path.exists(name + ".json"), "already run once"
if SET == "aerialvl":
    import aerialvl as A
    gm, _ = A.load_map(cache="cache/aerialvl_map1_080.npz"); photo = lambda i: A.photo(KEY, i, 2); frames = A.frames(KEY)[::2]
else:
    if SET == "xian":
        import sys, xian; sys.modules["visloc_zero"] = xian
    import visloc_zero as V
    gm, _ = V.load_map(KEY); photo = lambda i: V.photo(KEY, i, 2); frames = V.frames(KEY)
W = json.load(open(f"c27_{'aerialvl' if SET == 'aerialvl' else 'visloc'}_{KEY}.json"))["width"]; D = plain.Plain(); t0 = time.time(); Q, G, C, T = {}, {}, {}, {}
for L in [W] if W else plain.NO_WIDTH:
    T[L] = plain.tile_side(L, photo(frames[0]).shape); C[L], G[L] = plain.tiles(gm, T[L], D, f"cache/plain_{SET if SET == 'aerialvl' else SET + KEY}_{T[L]:.0f}.npy"); print(f"{name} width {L:.0f} m, {len(C[L])} tiles of {T[L]:.0f} m, {time.time()-t0:.0f}s", flush=True)
    Q[L] = np.stack([plain.describe(photo(i), L, T[L], D) for i in frames])
R = plain.rank(Q, G, C, c25.K_CAND)
json.dump(dict(set=SET, key=KEY, width=W, tiles={str(L): [T[L], len(C[L])] for L in T}, seconds=time.time() - t0, records=[dict(i=i, cands={v: R[v][j] for v in plain.VARIANTS}) for j, i in enumerate(frames)]), open(name + ".json", "w")); print("wrote", name, f"{time.time()-t0:.0f}s")
