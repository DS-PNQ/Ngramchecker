"""Do better query descriptors raise top-K coverage on the single-photo splits? V0: current (old calibration, no attitude).
V1: calibrated heading offset and field of view, logged attitude. V2: V1 averaged over three crop sides."""
import sys, json, time; sys.path.insert(0, "../nbdev")
import numpy as np, pandas as pd, torch, uavloc_utils as U, uavloc_conn as C
torch.set_num_threads(1)
gm, b = U.load_visloc_map('../visloc', '03', gsd=0.8, cache_dir='cache')
df = pd.read_csv('../visloc/03/03.csv'); df.columns = [c.strip() for c in df.columns]; T = len(df)
gt = U.visloc_latlon_to_en(gm, b, df['lat'], df['lon'])
cal = json.load(open('p_v2_prep.json'))['calibration']
alt = df['height'].to_numpy(float); yaw = df['Phi1'].to_numpy(float)
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
head = (yaw + cal['offset']) % 360; lever = U.lever_offset(head, cal['fwd'], cal['right'])
grid = U.RefGrid(gm, 280.0, 80.0); G_raw = np.load('cache/grid_280_80.npy')
mu, W = U.fit_whitening(G_raw, 0.5); G = U.apply_whitening(G_raw, mu, W)
z = np.load('cache/p_v2_cold_s0.npz'); fix = dict(zip(z['fix_k'].tolist(), z['fix_pos']))
V = {"V0": np.load('cache/q03_s1.npy')}
if not __import__("os").path.exists("cache/q03_v1.npy"):
    D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
    _, imgs = U.load_visloc_frames("../visloc", "03", step=1, reduce=4)
    t0 = time.time()
    for side in (250.0, 280.0, 320.0):
        Qs = U.embed_sharded([D], lambda ii: np.stack([U.canonicalize_query(imgs[k], alt[k], head[k], side, 224, cal["hfov"], pitch[k], roll[k]) for k in ii]), T, 32)
        np.save(f"cache/q03_v1_{int(side)}.npy", Qs); print("side", side, f"{time.time()-t0:.0f}s", flush=True)
    np.save("cache/q03_v1.npy", np.load("cache/q03_v1_280.npy"))
V["V1"] = np.load("cache/q03_v1.npy")
m = sum(np.load(f"cache/q03_v1_{s}.npy") for s in (250, 280, 320)); V["V2"] = m / np.linalg.norm(m, axis=1, keepdims=True)
def nms(cands, K, sep=400):
    out = []
    for c in cands:
        if all(np.hypot(*(c - o)) > sep for o in out): out.append(c)
        if len(out) == K: break
    return np.array(out)
for name, Qr in V.items():
    Q = U.apply_whitening(Qr, mu, W)
    for split, test in [("same", np.arange(2, T, 5)), ("cross", np.arange(int(0.8 * T), T))]:
        train = np.setdiff1d(np.arange(T), test); keys = np.array([k for k in train if k in fix])
        lab = {int(k): int(np.argmin(np.sum((grid.centers - (fix[k] + lever[k])) ** 2, 1))) for k in keys}
        torch.manual_seed(0)
        f = C.fit_adapter(Q[keys], G[[lab[k] for k in keys]], "nce", G_all=G, steps=150, tau=0.05, lr=2e-3, lam=1.0)
        S = f(Q[test]) @ G.T
        for KK in (5, 10):
            D_ = np.array([np.min(np.linalg.norm(nms([grid.centers[j] for j in np.argsort(S[i])[::-1][:600]], KK) - (gt[k] + lever[k]), axis=1)) for i, k in enumerate(test)])
            top1 = np.array([np.hypot(*(grid.centers[np.argmax(S[i])] - (gt[k] + lever[k]))) for i, k in enumerate(test)])
            print(name, split, f"top{KK}", {r: round(float(np.mean(D_ < r)), 3) for r in [200, 250, 300, 350, 400]}, "top1<100", round(float(np.mean(top1 < 100)), 3),
                  "far:", [int(k) for k, d in zip(test, D_) if d >= 350], flush=True)
