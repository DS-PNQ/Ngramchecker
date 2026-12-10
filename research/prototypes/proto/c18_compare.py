"""Pre-registered comparison of C18 (C17 with thresholds that also cover wrong headings near the true place) against
C17 (primary) and C16 (logged yaw), research/prereg_c18.md: per flight and split, paired on the same test photos
(map stage + fallback). Same rules as c17_compare.py:

  verdict   exact two-sided McNemar p < 0.05 -> "C18 worse" / "C18 better";
            otherwise, lower end of the 95% paired bootstrap interval of R@100(C18) - R@100(other) above -0.05
            -> "non-inferior (5 pp margin)"; otherwise "inconclusive".  (bootstrap: 10,000 resamples, seed 18)
  heading   |estimated - logged| for photos C18 accepted; the logged yaw is read here only.

usage: c18_compare.py FL [FL ...]   -> c18_results.json"""
import sys, os, json
import numpy as np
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
        verdict = f"C18 better than {name}" if b > c else f"C18 worse than {name}"
    else:
        verdict = "non-inferior (5 pp margin)" if lo > -MARGIN else "inconclusive"
    return dict(c18_only=b, other_only=c, mcnemar_p=p, diff=float(d.mean()), diff_ci95=[float(lo), float(hi)], verdict=verdict)


out = {}
rng = np.random.default_rng(18)
for fl in sys.argv[1:]:
    suf = "" if fl == "03" else f"_{fl}"
    for sp in ("same", "cross"):
        f18 = (f"cache/p_c18_single{suf}_{sp}.npy", f"cache/p_d2d_c17_p_c18_single{suf}_{sp}_hop2.npy")
        if not all(os.path.exists(x) for x in f18):
            print("missing", fl, sp); continue
        k16, e16, a16, v16, r16, _ = final(f"cache/p_c16_single{suf}_{sp}.npy", f"cache/p_d2d_c16_p_c16_single{suf}_{sp}_hop2.npy", 6)
        k17, e17, a17, v17, r17, _ = final(f"cache/p_c17_single{suf}_{sp}.npy", f"cache/p_d2d_c17_p_c17_single{suf}_{sp}_hop2.npy", 8)
        k18, e18, a18, v18, r18, h18 = final(*f18, 8)
        assert np.array_equal(k16, k18) and np.array_equal(k17, k18), "different test photos"
        o16, o17, o18 = e16 < 100, e17 < 100, e18 < 100
        h = np.abs(h18[a18])
        res = dict(c16=summ(e16, a16, v16, r16), c17=summ(e17, a17, v17, r17), c18=summ(e18, a18, v18, r18),
                   vs_c17=paired(o18, o17, rng, "C17"), vs_c16=paired(o18, o16, rng, "C16"),
                   decisions_changed=int(np.sum((a17 != a18) | (np.abs(e17 - e18) > 1e-6))),
                   false_accept_photos_c17=[int(x) for x in k17[a17 & ~o17]], false_accept_photos_c18=[int(x) for x in k18[a18 & ~o18]],
                   heading_accepted=dict(n=int(len(h)), median=float(np.median(h)) if len(h) else None,
                                         p95=float(np.percentile(h, 95)) if len(h) else None, max=float(h.max()) if len(h) else None,
                                         within5=float(np.mean(h <= 5)) if len(h) else None))
        if fl == "04":
            g, N = CL[sp]
            for name in ("c16", "c17", "c18"):
                ours = res[name]["r100"]; nn = res[name]["n"]
                se = float(np.sqrt(ours * (1 - ours) / nn + g * (1 - g) / N)); dd = ours - g
                res[name]["vs_continuloc"] = dict(diff=dd, two_se=2 * se, verdict="clearly above" if dd > 2 * se else ("clearly below" if dd < -2 * se else "no clear winner"))
        out[f"{fl}_{sp}"] = res
        print(fl, sp, json.dumps(res), flush=True)
json.dump(out, open("c18_results.json", "w"), indent=1)
