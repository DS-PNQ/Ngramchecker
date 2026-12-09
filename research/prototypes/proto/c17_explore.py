"""Post-hoc analysis of C17 against C16 (NOT pre-registered; uses ground truth on test photos): where does heading
search lose photos that C16 places?

For each flight and split, the candidate lists of both systems are rebuilt exactly as p_c16_single.py and
p_c17_single.py build them (same adapter, same scores; checked against C17's registration log), and the "right place"
of a test photo is a candidate cell whose centre is within 200 m of the photo's true nadir. Each photo that C16 places
within 100 m and C17 does not is put in the first class that applies:

  not_in_peaks      the right place is not among C17's 10 best places (best of 12 headings)
  heading_crowded   it is among the 10 places, but none of its 3 best headings is among the 10 (place, heading) pairs tried
  wrong_heading     it was tried, but only at hypotheses more than tau from the true heading, and stage 1 failed
  stage1_failed     it was tried at a hypothesis within tau and stage 1 still failed
  stage2_failed     stage 1 passed at the right place and stage 2 failed
  other             (e.g. accepted elsewhere first)

usage: c17_explore.py FL [FL ...]  -> c17_explore.json"""
import sys, os, json
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U, uavloc_conn as C, c17

P = json.load(open("c17_params.json")); TAU = float(P["tau"]); M_HYP = int(P["m_hyp"]); K = int(P["k_cand"])
RIGHT = 200.0
out = {}
for FL in sys.argv[1:]:
    RT = F.ROOTS[FL]; SUF = f"_{FL}"
    cal = json.load(open(f"p_v2_prep{SUF}.json"))["calibration"]
    gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
    df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]; T = len(df)
    gt = U.visloc_latlon_to_en(gm, b, df["lat"], df["lon"])
    head = (df["Phi1"].to_numpy(float) + cal["offset"]) % 360
    lever = U.lever_offset(head, cal["fwd"], cal["right"])
    nadir = gt + lever
    grid = U.RefGrid(gm, 280.0, 80.0)
    G_raw = np.load(f"cache/grid{FL}_280_80.npy"); Q_raw = np.load(f"cache/q{FL}_v2.npy")
    mu, W = U.fit_whitening(G_raw, 0.5)
    G = U.apply_whitening(G_raw, mu, W); Q = U.apply_whitening(Q_raw, mu, W); QR = c17.load_rot(FL, mu, W)
    z = np.load(f"cache/p_v2_{FL}_cold_s0_tb2.npz"); fk, fp = z["fix_k"], z["fix_pos"]
    for split in ("same", "cross"):
        test = np.arange(2, T, 5) if split == "same" else np.arange(int(0.8 * T), T)
        train = np.setdiff1d(np.arange(T), test)
        use = np.isin(fk, train)
        labels = {int(k): int(np.argmin(np.sum((grid.centers - (p + lever[k])) ** 2, 1))) for k, p in zip(fk[use], fp[use])}
        keys = np.array(sorted(labels))
        f = C.fit_adapter(Q[keys], G[[labels[k] for k in keys]], "nce", G_all=G, steps=150, tau=0.05, lr=2e-3, lam=1.0)
        S16 = f(Q[test]) @ G.T
        a16 = np.load(f"cache/p_c16_single{SUF}_{split}.npy"); a17 = np.load(f"cache/p_c17_single{SUF}_{split}.npy")
        log17 = np.load(f"cache/p_c17_single{SUF}_{split}_log.npy")

        def final(a, d2d, ncol):
            e = a[:, 2].copy()
            for row in np.load(d2d).reshape(-1, ncol):
                e[a[:, 0] == row[0]] = row[2]
            return e
        e16 = final(a16, f"cache/p_d2d_c16_p_c16_single{SUF}_{split}_hop2.npy", 6)
        e17 = final(a17, f"cache/p_d2d_c17_p_c17_single{SUF}_{split}_hop2.npy", 8)
        cls, rec, mism = {}, [], 0
        places16, places17, right16, right17_peak, right17_tried = [], [], [], [], []
        for i, k in enumerate(test):
            k = int(k)
            pk16 = c17.peaks(S16[i], grid.centers, K)
            S = np.stack([f(QR[k:k + 1, j]) @ G.T for j in range(12)])[:, 0]
            cands, pk17 = c17.pairs(S, grid.centers, K, top_rot=M_HYP)
            lg = log17[log17[:, 0] == k]
            # consistency with the run: the hypotheses of the first pass's registrations, in order
            first = lg[lg[:, 1] == lg[0, 1]] if len(lg) else lg
            if len(first) and not np.array_equal(first[:, 3].astype(int), np.array([j for _, j in cands])[first[:, 2].astype(int)]):
                mism += 1
            d = lambda c: float(np.hypot(*(grid.centers[c] - nadir[k])))
            r16 = [c for c in pk16 if d(c) < RIGHT]; r17p = [c for c in pk17 if d(c) < RIGHT]
            tried = [(ci, c, j) for ci, (c, j) in enumerate(cands) if d(c) < RIGHT]
            places16.append(len(pk16)); places17.append(len({c for c, _ in cands}))
            right16.append(bool(r16)); right17_peak.append(bool(r17p)); right17_tried.append(bool(tried))
            if not (e16[i] < 100 and not e17[i] < 100):
                continue
            herr = [abs(float(c17.wrap(c17.HYP[j] - head[k]))) for _, _, j in tried]
            reg = [row for row in lg if int(row[2]) in {ci for ci, _, _ in tried}]
            g1 = max([row[7] for row in reg], default=0); g2 = max([row[11] for row in reg], default=0)
            if not r17p:
                c_ = "not_in_peaks"
            elif not tried:
                c_ = "heading_crowded"
            elif g1 < 40 and min(herr) > TAU:
                c_ = "wrong_heading"
            elif g1 < 40:
                c_ = "stage1_failed"
            elif g2 < 40:
                c_ = "stage2_failed"
            else:
                c_ = "other"
            cls[c_] = cls.get(c_, 0) + 1
            rec.append(dict(k=k, cls=c_, c16_right_in_peaks=bool(r16), hyp_err_tried=[round(h, 1) for h in herr],
                            best_raw_inliers_right=int(max([row[4] for row in reg], default=0)),
                            best_rot_right=None if not reg else float(reg[int(np.argmax([row[4] for row in reg]))][5])))
        out[f"{FL}_{split}"] = dict(lost=len(rec), classes=cls, photos=rec, log_mismatch=mism,
                                    distinct_places_per_pass_c16=float(np.mean(places16)),
                                    distinct_places_per_pass_c17=float(np.mean(places17)),
                                    right_place_in_c16_list=float(np.mean(right16)),
                                    right_place_in_c17_peaks=float(np.mean(right17_peak)),
                                    right_place_in_c17_tried=float(np.mean(right17_tried)))
        print(FL, split, json.dumps({kk: v for kk, v in out[f"{FL}_{split}"].items() if kk != "photos"}), flush=True)
json.dump(out, open("c17_explore.json", "w"), indent=1)
