"""Pre-registered comparison of C20 (C16 with the test photos' pitch and roll perturbed by N(0, 2 deg) per axis) against
C16 (logged attitude), research/prereg_c20.md: per flight and split, paired on the same test photos (map stage +
fallback). Same rules as c16/c17/c18_compare.py:

  verdict   exact two-sided McNemar p < 0.05 -> "C20 worse" / "C20 better";
            otherwise, lower end of the 95% paired bootstrap interval of R@100(C20) - R@100(C16) above -0.05
            -> "non-inferior (5 pp margin)"; otherwise "inconclusive".  (bootstrap: 10,000 resamples, seed 20)
  H         C20 non-inferior to C16 (verdict "non-inferior" or "better") on all four splits.

usage: c20_compare.py FL [FL ...]   -> c20_results.json"""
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
        verdict = f"C20 better than {name}" if b > c else f"C20 worse than {name}"
    else:
        verdict = "non-inferior (5 pp margin)" if lo > -MARGIN else "inconclusive"
    return dict(c20_only=b, other_only=c, mcnemar_p=p, diff=float(d.mean()), diff_ci95=[float(lo), float(hi)], verdict=verdict)


out = {}
rng = np.random.default_rng(20)
for fl in sys.argv[1:]:
    suf = "" if fl == "03" else f"_{fl}"
    for sp in ("same", "cross"):
        f20 = (f"cache/p_c20_single{suf}_{sp}.npy", f"cache/p_d2d_c16_p_c20_single{suf}_{sp}_hop2.npy")
        if not all(os.path.exists(x) for x in f20):
            print("missing", fl, sp); continue
        k16, e16, a16, v16, r16, _ = final(f"cache/p_c16_single{suf}_{sp}.npy", f"cache/p_d2d_c16_p_c16_single{suf}_{sp}_hop2.npy", 6)
        k20, e20, a20, v20, r20, _ = final(*f20, 6)
        assert np.array_equal(k16, k20), "different test photos"
        o16, o20 = e16 < 100, e20 < 100
        res = dict(c16=summ(e16, a16, v16, r16), c20=summ(e20, a20, v20, r20), vs_c16=paired(o20, o16, rng, "C16"),
                   decisions_changed=int(np.sum((a16 != a20) | (np.abs(e16 - e20) > 1e-6))),
                   false_accept_photos_c16=[int(x) for x in k16[a16 & ~o16]], false_accept_photos_c20=[int(x) for x in k20[a20 & ~o20]])
        if fl == "04":
            g, N = CL[sp]
            for name in ("c16", "c20"):
                ours = res[name]["r100"]; nn = res[name]["n"]
                se = float(np.sqrt(ours * (1 - ours) / nn + g * (1 - g) / N)); dd = ours - g
                res[name]["vs_continuloc"] = dict(diff=dd, two_se=2 * se, verdict="clearly above" if dd > 2 * se else ("clearly below" if dd < -2 * se else "no clear winner"))
        out[f"{fl}_{sp}"] = res
        print(fl, sp, json.dumps(res), flush=True)
if all(f"{fl}_{sp}" in out for fl in ("04", "01") for sp in ("same", "cross")):
    out["H"] = bool(all(v["vs_c16"]["verdict"] in ("non-inferior (5 pp margin)", "C20 better than C16") for v in out.values()))
    print("H", out["H"])
json.dump(out, open("c20_results.json", "w"), indent=1)
