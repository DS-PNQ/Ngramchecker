"""C12: conformal calibration of the recovery gate from the filter's own fixes.
For each frame with an accepted fix (known position, about 15 m error), the best place farther than one crop from
the fix is a sample of what a false peak scores on this flight. A new frame's peak passes only if it beats the
(1 - alpha) conformal quantile of those samples from earlier frames."""
import time, json, pickle
from common03 import *
import gate_variants as GV
p1 = pickle.load(open("cache/pass1_03.pkl", "rb")); fixes = p1["fixes"]
fix_pos = {k: np.array(v[:2]) for k, v in fixes.items()}
t0 = time.time()
def scores(S, excl_xy=None):
    """Statistics of the best place of S (optionally excluding one crop around excl_xy): raw score, PSR, C8 -log p."""
    m = np.ones(S.shape, bool) if excl_xy is None else (np.hypot(grid.E - excl_xy[0], grid.N - excl_xy[1]) > grid.crop_m)
    t = C.peak_test(S, grid, ca0, mask=m)
    return t["peak"], dict(raw=t["score"], psr=t["psr"], c8=-np.log(max(t["p_post"], 1e-300)))
peak, sc, null = [], [], {}
for k in range(T):
    j, s = scores(sim0[k]); peak.append(j); sc.append(s)
    if k in fix_pos: null[k] = scores(sim0[k], fix_pos[k])[1]
ok = np.array([np.hypot(*(grid.centers[peak[k]] - pc[k])) < 100 for k in range(T)])
# oracle best-wrong-place score of every frame (exclusion around the TRUE position): the false-peak statistic
bw = [scores(sim0[k], pc[k])[1] for k in range(T)]
print(f"scores ready ({time.time()-t0:.0f}s); {len(null)} fixed frames; right peaks {ok.mean():.0%}")
res = {}
MIN = 10
for stat in ("raw", "psr", "c8"):
    for a in (0.05, 0.1):
        acc, fa, ev = [], [], []
        for k in range(T):
            cal = np.array([null[j][stat] for j in null if j < k])
            if len(cal) < MIN: continue
            pv = lambda s: (1 + np.sum(cal >= s)) / (len(cal) + 1)
            ev.append(k); acc.append(pv(sc[k][stat]) <= a); fa.append(pv(bw[k][stat]) <= a)
        ev, acc, fa = np.array(ev), np.array(acc), np.array(fa)
        okk = ok[ev]
        r = dict(frames=len(ev), false_peak_pass=float(fa.mean()), passed=float(acc.mean()), right_passed=float(acc[okk].mean()),
                 wrong_among_passed=float(np.mean(~okk[acc])) if acc.any() else None)
        res[f"conformal {stat} a={a}"] = r
        print(f"conformal on {stat:3s}, alpha {a}: frames {len(ev)} | best wrong place passes {fa.mean():.1%} | peaks passing {acc.mean():.0%}, "
              f"right passed {acc[okk].mean():.0%}, wrong among passed {r['wrong_among_passed'] if r['wrong_among_passed'] is None else round(100*r['wrong_among_passed'])}%")
# reference: the C8 test itself, on the same frames
ev = np.array([k for k in range(T) if sum(1 for j in null if j < k) >= MIN])
for a in (0.05, 0.01):
    pp = np.array([np.exp(-sc[k]["c8"]) for k in ev]); pb = np.array([np.exp(-bw[k]["c8"]) for k in ev])
    acc = pp < a; okk = ok[ev]
    print(f"C8 test alone, alpha {a}: best wrong place passes {np.mean(pb < a):.1%} | peaks passing {acc.mean():.0%}, right passed {acc[okk].mean():.0%}, "
          f"wrong among passed {np.mean(~okk[acc]):.0%}")
    res[f"C8 a={a}"] = dict(false_peak_pass=float(np.mean(pb < a)), passed=float(acc.mean()), right_passed=float(acc[okk].mean()), wrong_among_passed=float(np.mean(~okk[acc])))
json.dump(res, open("p_c12.json", "w"), indent=1)
pickle.dump(dict(sc=sc, bw=bw, null=null, peak=peak, ok=ok), open("cache/p_c12.pkl", "wb"))
