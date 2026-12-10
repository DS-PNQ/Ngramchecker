"""Pre-registered comparison of C19 (C17 searching only the hypotheses within a coarse heading prior's window) against
C17 (primary, H1) and C16 (logged yaw, H2), research/prereg_c19.md: per flight and split, paired on the same test
photos (map stage + fallback). Same rules as c17_compare.py and c18_compare.py:

  verdict   exact two-sided McNemar p < 0.05 -> "C19 worse" / "C19 better";
            otherwise, lower end of the 95% paired bootstrap interval of R@100(C19) - R@100(other) above -0.05
            -> "non-inferior (5 pp margin)"; otherwise "inconclusive".  (bootstrap: 10,000 resamples, seed 19)
  gap       (R@100(C19) - R@100(C17)) / (R@100(C16) - R@100(C17)): the share of C17's loss that the prior recovers.
  heading   |estimated - logged| for photos C19 accepted; the logged yaw is read here only.
  window    implementation check: every hypothesis C19 tried at the map stage lies in its photo's window.

usage: c19_compare.py FL [FL ...]   -> c19_results.json"""
import sys, os, json
import numpy as np, pandas as pd
import fine as F, c17, c19
from scipy import stats

CL = {"same": (0.8803, 142), "cross": (0.8112, 143)}          # ContinuLoc+GIM on Taizhou04 (= flight 04)
MARGIN = 0.05


def final(single_npy, d2d_npy, ncol):
    a = np.load(single_npy); err = a[:, 2].copy(); acc = a[:, 3] == 1; via = np.where(acc, 1, 0)
    herr = a[:, 8].copy() if a.shape[1] > 8 else None
    for row in np.load(d2d_npy).reshape(-1, ncol):
        m = a[:, 0] == row[0]
        err[m] = row[2]
        if row[3] == 1:
            acc[m] = True; via[m] = 2
            if herr is not None:
                herr[m] = row[7]
    return a[:, 0].astype(int), err, acc, via, a, herr


def summ(err, acc, via, a):
    ok = err < 100
    return dict(n=int(len(err)), r100=float(ok.mean()), r50=float(np.mean(err < 50)), r25=float(np.mean(err < 25)), r10=float(np.mean(err < 10)),
                median_at_success=float(np.median(err[ok])) if ok.any() else None, accepted=float(acc.mean()),
                map_verified=float(np.mean(via == 1)), fallback=int(np.sum(via == 2)),
                false_accepts=int(np.sum(acc & ~ok)), registrations_map=int(a[:, 4].sum()),
                retrieval_top1_r100=float(np.mean(a[:, 1] < 100)))


def paired(o_new, o_old, rng, name):
    b, c = int(np.sum(o_new & ~o_old)), int(np.sum(o_old & ~o_new))
    p = 1.0 if b + c == 0 else float(min(1.0, 2 * stats.binom.cdf(min(b, c), b + c, 0.5)))
    n = len(o_new); d = o_new.astype(float) - o_old.astype(float)
    boot = np.array([d[rng.integers(0, n, n)].mean() for _ in range(10000)])
    lo, hi = np.percentile(boot, [2.5, 97.5])
    if p < 0.05:
        verdict = f"C19 better than {name}" if b > c else f"C19 worse than {name}"
    else:
        verdict = "non-inferior (5 pp margin)" if lo > -MARGIN else "inconclusive"
    return dict(c19_only=b, other_only=c, mcnemar_p=p, diff=float(d.mean()), diff_ci95=[float(lo), float(hi)], verdict=verdict)


out = {}
rng = np.random.default_rng(19)
for fl in sys.argv[1:]:
    suf = "" if fl == "03" else f"_{fl}"
    for sp in ("same", "cross"):
        f19 = (f"cache/p_c19_single{suf}_{sp}.npy", f"cache/p_d2d_c17_p_c19_single{suf}_{sp}_hop2.npy")
        if not all(os.path.exists(x) for x in f19):
            print("missing", fl, sp); continue
        k16, e16, a16, v16, r16, _ = final(f"cache/p_c16_single{suf}_{sp}.npy", f"cache/p_d2d_c16_p_c16_single{suf}_{sp}_hop2.npy", 6)
        k17, e17, a17, v17, r17, _ = final(f"cache/p_c17_single{suf}_{sp}.npy", f"cache/p_d2d_c17_p_c17_single{suf}_{sp}_hop2.npy", 8)
        k19, e19, a19, v19, r19, h19 = final(*f19, 8)
        assert np.array_equal(k16, k19) and np.array_equal(k17, k19), "different test photos"
        o16, o17, o19 = e16 < 100, e17 < 100, e19 < 100
        h = np.abs(h19[a19])
        # window check: every map-stage hypothesis tried (log column 3) is in the photo's window
        df = pd.read_csv(f"{F.ROOTS[fl]}/{fl}/{fl}.csv"); df.columns = [c.strip() for c in df.columns]
        cal = json.load(open(f"p_v2_prep{suf}.json"))["calibration"]
        prior, prior_e = c19.prior_headings((df["Phi1"].to_numpy(float) + cal["offset"]) % 360)
        lg = np.load(f"cache/p_c19_single{suf}_{sp}_log.npy")
        outside = int(sum(not c19.allowed(prior[int(r[0])])[int(r[3])] for r in lg))
        g17, g19 = o16.mean() - o17.mean(), o19.mean() - o17.mean()
        res = dict(c16=summ(e16, a16, v16, r16), c17=summ(e17, a17, v17, r17), c19=summ(e19, a19, v19, r19),
                   vs_c17=paired(o19, o17, rng, "C17"), vs_c16=paired(o19, o16, rng, "C16"),
                   gap_closed=float(g19 / g17) if g17 > 0 else None,
                   decisions_changed=int(np.sum((a17 != a19) | (np.abs(e17 - e19) > 1e-6))),
                   false_accept_photos_c17=[int(x) for x in k17[a17 & ~o17]], false_accept_photos_c19=[int(x) for x in k19[a19 & ~o19]],
                   heading_accepted=dict(n=int(len(h)), median=float(np.median(h)) if len(h) else None,
                                         p95=float(np.percentile(h, 95)) if len(h) else None, max=float(h.max()) if len(h) else None,
                                         within5=float(np.mean(h <= 5)) if len(h) else None),
                   window_check=dict(map_registrations=int(len(lg)), outside_window=outside,
                                     abs_prior_error_max=float(np.max(np.abs(prior_e[k19])))))
        if fl == "04":
            g, N = CL[sp]
            for name in ("c16", "c17", "c19"):
                ours = res[name]["r100"]; nn = res[name]["n"]
                se = float(np.sqrt(ours * (1 - ours) / nn + g * (1 - g) / N)); dd = ours - g
                res[name]["vs_continuloc"] = dict(diff=dd, two_se=2 * se, verdict="clearly above" if dd > 2 * se else ("clearly below" if dd < -2 * se else "no clear winner"))
        out[f"{fl}_{sp}"] = res
        print(fl, sp, json.dumps(res), flush=True)
# H1: C19 better than C17 on both cross-area splits and not worse on either same-area split.
# H2: C19 non-inferior to C16 (not "worse", bootstrap lower end above -5 points) on every split.
if all(f"{fl}_{sp}" in out for fl in ("04", "01") for sp in ("same", "cross")):
    v17 = {k: v["vs_c17"]["verdict"] for k, v in out.items()}; v16 = {k: v["vs_c16"]["verdict"] for k, v in out.items()}
    out["H1"] = bool(all(v17[f"{fl}_cross"] == "C19 better than C17" for fl in ("04", "01"))
                     and all(v17[f"{fl}_same"] != "C19 worse than C17" for fl in ("04", "01")))
    out["H2"] = bool(all(v == "non-inferior (5 pp margin)" or v == "C19 better than C16" for v in v16.values()))
    print("H1", out["H1"], "H2", out["H2"])
json.dump(out, open("c19_results.json", "w"), indent=1)
