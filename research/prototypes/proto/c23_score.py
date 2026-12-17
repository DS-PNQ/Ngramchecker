"""C23 scoring (research/prereg_c23.md); reads ground truth. C16, frozen on the C23 flights (c23_params.json), on
every UAV-VisLoc flight it could be run on.

usage: c23_score.py [FL ...]   (default: 02 05 06 07 08 09 10 11 03)   -> c23_results.json
H1 (precision): over both splits of the new flights, false accepts / accepted <= 2 %, and the one-sided 95 %
    Clopper-Pearson upper bound <= 5 %.
H2 (coverage): over the same-area test photos of ALL new flights (a flight that could not be calibrated or
    developed counts with its photos, none localized), the share within 100 m is >= 50 %."""
import sys, os, json
import numpy as np, pandas as pd
from scipy import stats
import fine as F

NEW = ["02", "05", "06", "07", "08", "09", "10", "11"]
flights = sys.argv[1:] or NEW + ["03"]
P = json.load(open("c23_params.json")) if os.path.exists("c23_params.json") else {"flights": {}}
MIN_POS = 10


def final(single_npy, d2d_npy):
    a = np.load(single_npy); err = a[:, 2].copy(); acc = a[:, 3] == 1; via = np.where(acc, 1, 0)
    for row in np.load(d2d_npy).reshape(-1, 6):
        m = a[:, 0] == row[0]
        err[m] = row[2]
        if row[3] == 1:
            acc[m] = True; via[m] = 2
    return err, acc, via, a


def summ(err, acc, via, a):
    ok = err < 100
    return dict(n=int(len(err)), r100=float(ok.mean()), r50=float(np.mean(err < 50)), r25=float(np.mean(err < 25)),
                r10=float(np.mean(err < 10)), median_at_success=float(np.median(err[ok])) if ok.any() else None,
                accepted=float(acc.mean()), n_accepted=int(acc.sum()), map_verified=float(np.mean(via == 1)),
                fallback=int(np.sum(via == 2)), false_accepts=int(np.sum(acc & ~ok)), n_within100=int(ok.sum()))


def n_test(T, sp):
    return len(range(2, T, 5)) if sp == "same" else T - int(0.8 * T)


res = {}
for fl in flights:
    suf = "" if fl == "03" else f"_{fl}"
    T = len(pd.read_csv(f"{F.ROOTS[fl]}/{fl}/{fl}.csv"))
    r = dict(photos=T, n_test={sp: n_test(T, sp) for sp in ("same", "cross")})
    if os.path.exists(f"c23_init_{fl}.json"):
        r["init"] = json.load(open(f"c23_init_{fl}.json"))
    if os.path.exists(f"p_v2_prep{suf}_failed.json"):
        r.update(status="calibration failed", calibration=json.load(open(f"p_v2_prep{suf}_failed.json")))
    elif not os.path.exists(f"p_v2_prep{suf}.json"):
        r["status"] = "not run"
    else:
        cal = json.load(open(f"p_v2_prep{suf}.json"))["calibration"]; r["calibration"] = cal
        if os.path.exists(f"c22_selfcal_{fl}.json"):
            c = json.load(open(f"c22_selfcal_{fl}.json"))["calibration"]
            d = (c["offset"] - cal["offset"] + 180) % 360 - 180
            ratio = float(np.tan(np.radians(c["hfov"] / 2)) / np.tan(np.radians(cal["hfov"] / 2)))
            r["c22_vs_gt"] = dict(d_offset=float(d), footprint_ratio=ratio, agree=bool(abs(d) <= 3 and abs(ratio - 1) <= 0.025))
        if os.path.exists(f"c16_dev_{fl}.json"):
            R = json.load(open(f"c16_dev_{fl}.json"))["records"]
            r["dev_positives"] = sum(x["kind"] == "pos" and x["inl"] is not None and x["err"] < 50 for x in R)
        if fl not in P["flights"]:
            r["status"] = "development failed" if r.get("dev_positives", 0) < MIN_POS else "not run"
        else:
            r["status"] = "evaluated"
            for sp in ("same", "cross"):
                s, d2 = f"cache/p_c23_single{suf}_{sp}.npy", f"cache/p_d2d_c16_p_c23_single{suf}_{sp}_hop2.npy"
                if os.path.exists(s) and os.path.exists(d2):
                    r[sp] = summ(*final(s, d2))
                else:
                    r["status"] = "not run"
    res[fl] = r
    print(fl, r["status"], {sp: {k: r[sp][k] for k in ("n", "r100", "r25", "median_at_success", "false_accepts")} for sp in ("same", "cross") if sp in r}, flush=True)

new = [fl for fl in NEW if fl in res]
complete = all(res[fl]["status"] in ("evaluated", "calibration failed", "development failed") for fl in new) and len(new) == len(NEW)
acc = sum(res[fl][sp]["n_accepted"] for fl in new for sp in ("same", "cross") if sp in res[fl])
fa = sum(res[fl][sp]["false_accepts"] for fl in new for sp in ("same", "cross") if sp in res[fl])
ub = float(stats.beta.ppf(0.95, fa + 1, acc - fa)) if acc > fa else 1.0
pooled = {}
for sp in ("same", "cross"):
    n = sum(res[fl]["n_test"][sp] for fl in new); k = sum(res[fl][sp]["n_within100"] for fl in new if sp in res[fl])
    pooled[sp] = dict(n=n, within100=k, r100=k / n if n else None)
out = dict(flights=res, complete=complete,
           H1=dict(accepted=acc, false_accepts=fa, rate=fa / acc if acc else None, upper95=ub,
                   holds=bool(complete and acc > 0 and fa / acc <= 0.02 and ub <= 0.05)),
           H2=dict(pooled_same=pooled["same"], holds=bool(complete and pooled["same"]["r100"] is not None and pooled["same"]["r100"] >= 0.5)),
           pooled=pooled)
if not complete:
    print("NOTE: not every new flight has a final status; H1 and H2 are not decided")
print("H1", out["H1"]); print("H2", out["H2"]); print("pooled", pooled)
json.dump(out, open("c23_results.json", "w"), indent=1)
