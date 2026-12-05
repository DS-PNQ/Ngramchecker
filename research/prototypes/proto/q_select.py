"""Ground-truth-free choice of the query descriptor: 5-fold cross-validation on each split's TRAINING photos, with the
seed-0 filter fixes as both labels and truth (no ground truth, no test photos)."""
import sys, json; sys.path.insert(0, "../nbdev")
import numpy as np, pandas as pd, torch, uavloc_utils as U, uavloc_conn as C
torch.set_num_threads(1)
gm, b = U.load_visloc_map('../visloc', '03', gsd=0.8, cache_dir='cache')
df = pd.read_csv('../visloc/03/03.csv'); df.columns = [c.strip() for c in df.columns]; T = len(df)
cal = json.load(open('p_v2_prep.json'))['calibration']
head = (df['Phi1'].to_numpy(float) + cal['offset']) % 360; lever = U.lever_offset(head, cal['fwd'], cal['right'])
grid = U.RefGrid(gm, 280.0, 80.0); G_raw = np.load('cache/grid_280_80.npy')
mu, W = U.fit_whitening(G_raw, 0.5); G = U.apply_whitening(G_raw, mu, W)
z = np.load('cache/p_v2_cold_s0.npz'); fix = dict(zip(z['fix_k'].tolist(), z['fix_pos']))
m = sum(np.load(f"cache/q03_v1_{s}.npy") for s in (250, 280, 320))
V = {"V0": np.load('cache/q03_s1.npy'), "V1": np.load("cache/q03_v1.npy"), "V2": m / np.linalg.norm(m, axis=1, keepdims=True)}
np.save("cache/q03_v2.npy", V["V2"])
def nms(cands, K, sep=400):
    out = []
    for c in cands:
        if all(np.hypot(*(c - o)) > sep for o in out): out.append(c)
        if len(out) == K: break
    return np.array(out)
res = {}
for split, test in [("same", np.arange(2, T, 5)), ("cross", np.arange(int(0.8 * T), T))]:
    train = np.setdiff1d(np.arange(T), test); keys = np.array([k for k in train if k in fix])
    folds = np.array_split(np.random.default_rng(0).permutation(keys), 5)
    for name, Qr in V.items():
        Q = U.apply_whitening(Qr, mu, W); t1, c5 = [], []
        for i in range(5):
            va = folds[i]; tr = np.concatenate([folds[j] for j in range(5) if j != i])
            lab = [int(np.argmin(np.sum((grid.centers - (fix[k] + lever[k])) ** 2, 1))) for k in tr]
            torch.manual_seed(0)
            f = C.fit_adapter(Q[tr], G[lab], "nce", G_all=G, steps=150, tau=0.05, lr=2e-3, lam=1.0)
            S = f(Q[va]) @ G.T
            for r, k in enumerate(va):
                p = fix[k] + lever[k]
                t1.append(np.hypot(*(grid.centers[np.argmax(S[r])] - p)) < 100)
                c5.append(np.min(np.linalg.norm(nms([grid.centers[j] for j in np.argsort(S[r])[::-1][:600]], 5) - p, axis=1)) < 250)
        res[f"{split} {name}"] = dict(top1_within_100m=float(np.mean(t1)), top5_within_250m=float(np.mean(c5)), n=len(t1))
        print(split, name, res[f"{split} {name}"], flush=True)
json.dump(res, open("q_select.json", "w"), indent=1)
