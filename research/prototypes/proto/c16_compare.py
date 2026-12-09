"""Pre-registered comparison of C16 against C15 (research/prereg_c16.md): per flight and split, paired on the same
test photos; exact two-sided McNemar; ContinuLoc+GIM on flight 04 by the two-sample standard-error rule.

usage: c16_compare.py FL [FL ...]   -> c16_results.json"""
import sys, os, json
import numpy as np
from scipy import stats

CL = {"same": (0.8803, 142), "cross": (0.8112, 143)}          # ContinuLoc+GIM on Taizhou04 (= flight 04)


def final(single_npy, d2d_npy):
    a = np.load(single_npy); err = a[:, 2].copy(); acc = a[:, 3] == 1; via = np.where(acc, 1, 0)
    if os.path.exists(d2d_npy):
        for row in np.load(d2d_npy).reshape(-1, 6):
            m = a[:, 0] == row[0]
            err[m] = row[2]
            if row[3] == 1:
                acc[m] = True; via[m] = 2
    else:
        raise FileNotFoundError(d2d_npy)
    return a[:, 0].astype(int), err, acc, via, a


def summ(err, acc, via, a):
    ok = err < 100
    return dict(n=int(len(err)), r100=float(ok.mean()), r50=float(np.mean(err < 50)), r25=float(np.mean(err < 25)), r10=float(np.mean(err < 10)),
                median_at_success=float(np.median(err[ok])) if ok.any() else None, accepted=float(acc.mean()),
                map_verified=float(np.mean(via == 1)), fallback=int(np.sum(via == 2)),
                false_accepts=int(np.sum(acc & ~ok)), registrations_map=int(a[:, 4].sum()))


out = {}
for fl in sys.argv[1:]:
    suf = "" if fl == "03" else f"_{fl}"
    for sp in ("same", "cross"):
        k15, e15, a15, v15, r15 = final(f"cache/p_v2_single{suf}_{sp}_self_r200c280f_qv2.npy",
                                        f"cache/p_d2d_p_v2_single{suf}_{sp}_self_r200c280f_qv2_hop2.npy")
        k16, e16, a16, v16, r16 = final(f"cache/p_c16_single{suf}_{sp}.npy", f"cache/p_d2d_c16_p_c16_single{suf}_{sp}_hop2.npy")
        assert np.array_equal(k15, k16), "different test photos"
        o15, o16 = e15 < 100, e16 < 100
        b, c = int(np.sum(o16 & ~o15)), int(np.sum(o15 & ~o16))
        p = 1.0 if b + c == 0 else float(min(1.0, 2 * stats.binom.cdf(min(b, c), b + c, 0.5)))
        verdict = "no detectable difference" if p >= 0.05 else ("C16 better" if b > c else "C16 worse")
        res = dict(c15=summ(e15, a15, v15, r15), c16=summ(e16, a16, v16, r16), c16_only=b, c15_only=c, mcnemar_p=p, verdict=verdict)
        if fl == "04":
            g, N = CL[sp]
            for name in ("c15", "c16"):
                ours = res[name]["r100"]; n = res[name]["n"]
                se = float(np.sqrt(ours * (1 - ours) / n + g * (1 - g) / N)); d = ours - g
                res[name]["vs_continuloc"] = dict(diff=d, two_se=2 * se, verdict="clearly above" if d > 2 * se else ("clearly below" if d < -2 * se else "no clear winner"))
        out[f"{fl}_{sp}"] = res
        print(fl, sp, json.dumps(res), flush=True)
json.dump(out, open("c16_results.json", "w"), indent=1)
