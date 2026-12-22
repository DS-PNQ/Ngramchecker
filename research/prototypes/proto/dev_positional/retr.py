"""Development of C24's zero-shot retrieval on UAV-VisLoc flights 04 and 01 (positions known; no AirLock+ data).
Variants: global (CLS+mean, whitened), VLAD of patch tokens (vocabulary from the map), dense differential-token matching.
usage: FL=01 MODEL=dinov2 PX=224 retr.py global vlad64 dtf ..."""
import sys, os, json, time
P = os.environ["PROTO"]; os.chdir(P); sys.path.insert(0, P); sys.path.insert(0, os.path.join(P, "../nbdev"))
import numpy as np, pandas as pd, torch, uavloc_utils as U, c17, fine as F
torch.set_num_threads(int(os.environ.get("THREADS", "4"))); torch.set_grad_enabled(False)
OUT = os.environ["OUT"]; FL = os.environ["FL"]; MODEL = os.environ.get("MODEL", "dinov2"); PX = int(os.environ.get("PX", "224")); SUB = int(os.environ.get("SUB", "1"))
tag = f"{OUT}/tok_{FL}_{MODEL}_{PX}"
RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
cal = json.load(open(f"p_v2_prep{SUF}.json"))["calibration"]
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"]); head = (df["Phi1"].to_numpy(float) + cal["offset"]) % 360
lev = U.lever_offset(head, cal["fwd"], cal["right"]); grid = U.RefGrid(gm, 280.0, 80.0)
ks = np.load(tag + "_ks.npy")[::SUB]
Mt = np.load(tag + "_map.npy", mmap_mode="r"); Mc = np.load(tag + "_mapcls.npy").astype(np.float32)
Qt = np.load(tag + "_q.npy", mmap_mode="r"); Qc = np.load(tag + "_qcls.npy").astype(np.float32)
N, L, D = Mt.shape; g = int(round(L ** 0.5))


def l2(x, ax=-1):
    return x / np.maximum(np.linalg.norm(x, axis=ax, keepdims=True), 1e-9)


def report(name, score, t):
    """score(i) -> (12, cells) for the i-th photo"""
    ns = (1, 3, 5, 10, 20, 50); pr = dict.fromkeys(ns, 0); pl = dict.fromkeys(ns, 0); t0 = time.time()
    for i, k in enumerate(ks):
        c, _ = c17.pairs(score(i * SUB), grid.centers, 50, n_peaks=50, top_rot=3)
        d = np.array([np.hypot(*(grid.centers[x] - (gt[k] + lev[k]))) for x, _ in c]); h = np.abs(c17.wrap(c17.HYP[[j for _, j in c]] - head[k]))
        for n in ns:
            pr[n] += bool(np.any((d[:n] < 160) & (h[:n] <= 20))); pl[n] += bool(np.any(d[:n] < 160))
    m = len(ks)
    print(f"{FL} {MODEL}{PX} {name:22s} n={m} pair " + " ".join(f"@{n}:{pr[n]/m:.3f}" for n in ns) + " | place " + " ".join(f"@{n}:{pl[n]/m:.3f}" for n in ns) + f" | {time.time()-t0+t:.0f}s", flush=True)
    return pr


def glob(tok, cls):
    p = l2(tok.astype(np.float32)).mean(-2)
    return l2(np.concatenate([l2(cls), l2(p)], -1))


def desc_global():
    G = np.concatenate([glob(np.asarray(Mt[i:i + 512]), Mc[i:i + 512]) for i in range(0, N, 512)])
    Q = glob(np.asarray(Qt).reshape(-1, L, D), Qc.reshape(-1, D)).reshape(len(Qt), 12, -1)
    return G, Q


def white(G, Q, dim=None):
    if dim:
        m = G.mean(0); u, s, vt = np.linalg.svd(G[np.random.default_rng(0).permutation(N)[:4000]] - m, full_matrices=False); V = vt[:dim].T
        G, Q = (G - m) @ V, (Q - m) @ V
    mu, W = U.fit_whitening(l2(G) if dim else G, 0.5); f = lambda x: U.apply_whitening(l2(x) if dim else x, mu, W)
    return f(G), f(Q.reshape(-1, Q.shape[-1])).reshape(Q.shape[0], 12, -1)


def vocab(K, seed=0):
    rng = np.random.default_rng(seed); X = l2(np.asarray(Mt[np.sort(rng.choice(N, min(N, 1200), replace=False))]).reshape(-1, D)[rng.permutation(min(N, 1200) * L)[:120000]].astype(np.float32))
    X = torch.from_numpy(X); C = X[torch.randperm(len(X), generator=torch.Generator().manual_seed(seed))[:K]].clone()
    for _ in range(20):
        a = (X @ C.T).argmax(1); C = torch.stack([X[a == j].mean(0) if (a == j).any() else C[j] for j in range(K)]); C = C / C.norm(dim=1, keepdim=True)
    return C


def vlad(tok, C):
    out = []
    for i in range(0, len(tok), 256):
        x = torch.from_numpy(l2(np.asarray(tok[i:i + 256]).astype(np.float32))); a = (x @ C.T).argmax(-1); K = len(C)
        o = torch.nn.functional.one_hot(a, K).float(); v = torch.einsum("nlk,nld->nkd", o, x) - o.sum(1)[..., None] * C[None]
        v = torch.nn.functional.normalize(v, dim=-1); out.append(torch.nn.functional.normalize(v.flatten(1), dim=-1).half())
    return torch.cat(out).numpy()


rr = {}
for var in sys.argv[1:]:
    t0 = time.time()
    if var == "global":
        G, Q = white(*desc_global()); report(var, lambda i: Q[i] @ G.T, time.time() - t0)
    elif var.startswith("vlad"):
        K = int(var[4:].split("w")[0]); dim = int(var.split("w")[1]) if "w" in var else 512
        C = vocab(K); A = vlad(Mt, C); B = vlad(np.asarray(Qt).reshape(-1, L, D), C)
        rng = np.random.default_rng(0); sub = np.sort(rng.permutation(N)[:3000]); X = A[sub].astype(np.float32); m = X.mean(0); X = X - m
        w, v = np.linalg.eigh(X @ X.T); o = np.argsort(w)[::-1][:dim]; V = (X.T @ v[:, o]) / np.sqrt(np.maximum(w[o], 1e-9)); V = V.astype(np.float32)
        pg = np.concatenate([(A[i:i + 1024].astype(np.float32) - m) @ V for i in range(0, N, 1024)]); pq = np.concatenate([(B[i:i + 1024].astype(np.float32) - m) @ V for i in range(0, len(B), 1024)])
        lam = np.sqrt(np.maximum(w[o], 1e-9) / len(sub)).astype(np.float32); pw = float(os.environ.get("VPOW", "0.5"))
        G = l2(pg / lam ** pw); Q = l2(pq / lam ** pw).reshape(len(Qt), 12, -1)
        np.savez(f"{tag}_{var}.npz", G=G, Q=Q); report(var, lambda i: Q[i] @ G.T, time.time() - t0)
