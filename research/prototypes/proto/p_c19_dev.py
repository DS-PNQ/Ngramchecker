"""C19 development data for one flight (env FL), research/prereg_c19.md: retrieval only (no registration), ground-truth-
free and test-photo-free. Photos: C16's and C17's 80 development photos (training photos in both splits, seed 16).
Self-labels give the reference place, and the logged yaw of these TRAINING photos is the heading reference, as in
C17's development. Raw descriptors (no adapter), as in C17's development.

For each photo, the 10 candidate (place, heading) pairs of c17.pairs (10 peaks >= 400 m apart, 3 hypotheses per
place), as C17 ranks them (all 12 hypotheses) and as C19 ranks them (hypotheses within the prior's window only):

  top1     the first pair is right: place within 200 m of the label, hypothesis the one nearest the logged heading
  cover10  some pair among the 10 is right
  place10  some pair among the 10 is at the right place, at any hypothesis

usage: FL=04 p_c19_dev.py   -> c19_dev_FL.json"""
import os, json
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U, c16, c17, c19

FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
N_DEV, K, R_OK = 80, 10, 200.0
P = json.load(open("c17_params.json")); M_HYP = int(P["m_hyp"])
cal = json.load(open(f"p_v2_prep{SUF}.json"))["calibration"]
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df)
head = (df["Phi1"].to_numpy(float) + cal["offset"]) % 360                # training photos only (reference)
lever = U.lever_offset(head, cal["fwd"], cal["right"])
z = np.load("cache/p_v2_cold_s0.npz" if FL == "03" else f"cache/p_v2_{FL}_cold_s0_tb2.npz")
fk, fp = z["fix_k"], z["fix_pos"]
pool = c16.dev_pool(fk, T)
nadir = {int(k): fp[i] + lever[k] for i, k in enumerate(fk) if k in set(pool)}
sel = np.sort(np.random.default_rng(16).choice(pool, min(N_DEV, len(pool)), replace=False))   # = C16/C17's
prior, prior_e = c19.prior_headings(head)

grid = U.RefGrid(gm, 280.0, 80.0)
G_raw = np.load("cache/grid_280_80.npy" if FL == "03" else f"cache/grid{FL}_280_80.npy")
mu, W = U.fit_whitening(G_raw, 0.5)
G = U.apply_whitening(G_raw, mu, W)
QR = c17.load_rot(FL, mu, W)


def judge(cands, lab, j_ref):
    near = [np.hypot(*(grid.centers[c] - lab)) <= R_OK for c, _ in cands]
    right = [n and j == j_ref for n, (_, j) in zip(near, cands)]
    return dict(top1=bool(right[0]), cover10=bool(any(right)), place10=bool(any(near)))


rec = []
for k in sel:
    k = int(k); lab = nadir[k]
    S = QR[k] @ G.T                                                       # (12, cells), raw
    j_ref = int(np.argmin(np.abs(c17.wrap(c17.HYP - head[k]))))
    c_all, _ = c17.pairs(S, grid.centers, K, top_rot=M_HYP)
    c_pri, _ = c17.pairs(c19.mask_rows(S, prior[k]), grid.centers, K, top_rot=M_HYP)
    assert all(c19.allowed(prior[k])[j] for _, j in c_pri)
    rec.append(dict(k=k, e=float(prior_e[k]), n_allowed=int(c19.allowed(prior[k]).sum()),
                    ref_in_window=bool(c19.allowed(prior[k])[j_ref]),
                    c17=judge(c_all, lab, j_ref), c19=judge(c_pri, lab, j_ref)))

summary = {s: {m: float(np.mean([r[s][m] for r in rec])) for m in ("top1", "cover10", "place10")} for s in ("c17", "c19")}
summary["ref_in_window"] = float(np.mean([r["ref_in_window"] for r in rec]))
summary["n"] = len(rec)
print(FL, json.dumps(summary))
json.dump(dict(flight=FL, photos=[int(x) for x in sel], summary=summary, records=rec), open(f"c19_dev_{FL}.json", "w"), indent=1)
