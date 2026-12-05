"""Replay the fixes accepted by a v2 run through the particle filter alone (no registration), to compare motion models
(with / without VIO drift tracking) and fix weights in seconds. usage: p_v2_replay.py RUN_NPZ"""
import sys, json, math, os
import numpy as np, pandas as pd
sys.path.insert(0, "../nbdev")
import uavloc_utils as U, uavloc_conn as C

run = sys.argv[1] if len(sys.argv) > 1 else "cache/p_v2_cold_s0.npz"
z = np.load(run)
fixes = {int(k): p for k, p in zip(z["fix_k"], z["fix_pos"])}
srcs = {int(k): s for k, s in zip(z["fix_k"], z["fix_src"])}
gm, b = U.load_visloc_map("../visloc", "03", gsd=0.8, cache_dir="cache")
df = pd.read_csv("../visloc/03/03.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df)
gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
alt = df["height"].to_numpy(float); head = (df["Phi1"].to_numpy(float) + 355.0) % 360
grid = U.RefGrid(gm, 280.0, 80.0)
G_raw = np.load("cache/grid_280_80.npy"); Q_raw = np.load("cache/q03_s1.npy")
mu, W = U.fit_whitening(G_raw, 0.5)
sim = np.stack([grid.to_map(s) for s in U.apply_whitening(Q_raw, mu, W) @ U.apply_whitening(G_raw, mu, W).T])
fe = np.array([np.hypot(*(fixes[k] - gt[k])) for k in sorted(fixes)])
print(f"{len(fixes)} fixes, error median {np.median(fe):.2f} m, p90 {np.percentile(fe, 90):.2f}, max {fe.max():.1f}")


def replay(seed, track_bias, fix_sd=8.0, NP=2000, BETA=40.0):
    sens = U.simulate_sensors(np.random.default_rng(1000 + seed), dict(e=gt[:, 0], n=gt[:, 1], heading=head, alt=alt))
    rng = np.random.default_rng(seed)
    lo = np.array([grid.e_coords[0], grid.n_coords[0]]); hi = np.array([grid.e_coords[-1], grid.n_coords[-1]])
    P = rng.uniform(lo, hi, (NP, 2)); TH = rng.normal(0, np.radians(1.0), NP); SC = 1 + rng.normal(0, 0.04, NP)
    logw = np.zeros(NP); est = np.zeros((T, 2)); conf = np.zeros(T); H_max = math.log(grid.Nn * grid.Ne)
    for k in range(T):
        if k > 0:
            d = np.array([sens["vo_de"][k - 1], sens["vo_dn"][k - 1]])
            if track_bias:
                TH += rng.normal(0, np.radians(0.5), NP); SC += rng.normal(0, 0.003, NP)
                s = SC * (1 + rng.normal(0, 0.02, NP)); r = TH + np.radians(rng.normal(0, 1.0, NP)); xy = 3.0
            else:
                s = 1 + rng.normal(0, 0.04, NP); r = np.radians(rng.normal(0, 3.0, NP)); xy = 6.0
            c_, s_ = np.cos(r), np.sin(r)
            P[:, 0] += s * (c_ * d[0] - s_ * d[1]); P[:, 1] += s * (s_ * d[0] + c_ * d[1])
            P += rng.normal(0, xy, P.shape); P = np.clip(P, lo, hi)
        S = sim[k]
        Hs, _ = U.softmax_entropy(S, BETA); conf[k] = 1 - Hs / H_max
        c_k = float(np.clip(conf[k] / (np.median(conf[:k + 1]) + 1e-9), 0.1, 1.5))
        logw += BETA * c_k * (grid.interp(S, P[:, 0], P[:, 1]) - S.max()); logw -= logw.max()
        if k in fixes:
            if srcs[k] == "verified":
                m_ = NP // 2; repl = rng.choice(NP, m_, replace=False)
                P[repl] = fixes[k] + rng.normal(0, 10.0, (m_, 2)); logw[repl] = logw.max()
                src_ = rng.choice(NP, m_); TH[repl] = TH[src_]; SC[repl] = SC[src_]
            logw += -0.5 * np.sum((P - fixes[k]) ** 2, 1) / fix_sd ** 2; logw -= logw.max()
        w = np.exp(logw); w /= w.sum()
        est[k] = (P * w[:, None]).sum(0)
        if 1.0 / np.sum(w ** 2) < NP / 2:
            u = (rng.random() + np.arange(NP)) / NP
            idx = np.minimum(np.searchsorted(np.cumsum(w), u), NP - 1)
            P, TH, SC = P[idx], TH[idx], SC[idx]; logw = np.zeros(NP)
    return np.linalg.norm(est - gt, axis=1)


out = {}
for tb in (False, True):
    for fsd in (8.0, 5.0):
        E = [replay(s, tb, fsd) for s in range(4)]
        e = np.concatenate(E)
        key = f"track_bias={tb} fix_sd={fsd}"
        out[key] = dict(median=float(np.median(e)), p90=float(np.percentile(e, 90)), r25=float(np.mean(e < 25)),
                        r100=float(np.mean(e < 100)), per_seed=[float(np.median(x)) for x in E])
        print(key, {k: (round(v, 3) if isinstance(v, float) else [round(x, 1) for x in v]) for k, v in out[key].items()}, flush=True)
json.dump(out, open("p_v2_replay.json", "w"), indent=1)
