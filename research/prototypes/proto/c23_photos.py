"""After the fact, descriptive: which of C23's 67 false accepts are wrong places? Reads C23's outputs per photo (c23/per_photo, from the second Kaggle session).

An accepted photo counts as false when the position it gives lies 100 m or more from the logged one. Two things other than a wrong place can put it there:
  height   a height logged above sea level (c23_after.py). For a photo registered at its right place the error of C16's position is then known in advance:
               -(H - h) tan(tilt) + c0 - lever,   in the photo's own axes, ahead and to the right,
           with the logged height H, the height above ground h and the constant c0 fitted to the photos of C26 on the flight (up to 36 per flight), and the
           lever of C23's calibration. No output of C23 enters this prediction.
  labels   rows 98 to 183 of flight 06, whose photos show the places logged six rows further on (c26_labels.py)
C23 stores the size of a test photo's error and not its direction. The self-labels (positions that the sequential system accepted, no ground truth) hold the
position itself, for most of the same photos, so the prediction is also compared as a vector there.
Reads the logged positions. Needs UAV-VisLoc's tables and maps (VISLOC_ZERO). Run inside proto/c23/   -> c23_photos.json"""
import json, math, os, sys
sys.path[:0] = [os.path.abspath("..")]
import numpy as np
from c23_after import SHIFTED, ahead, fit, table, tilt

NEW, FAR, STEP = ("02", "06", "09", "11"), 100.0, 6
R = json.load(open("c23_results.json")); PR = json.load(open("c23_printed.json")); up = lambda k, n: float(__import__("scipy.stats").stats.beta.ppf(0.95, k + 1, n - k))


def final(fl, sp):
    """as c23_score.final: (row, error, accepted)"""
    a = np.load(f"per_photo/p_c23_single_{fl}_{sp}.npy"); e, acc = a[:, 2].copy(), a[:, 3] == 1
    for r in np.load(f"per_photo/p_d2d_c16_p_c23_single_{fl}_{sp}_hop2.npy").reshape(-1, 6):
        m = a[:, 0] == r[0]; e[m] = r[2]; acc[m] |= r[3] == 1
    return a[:, 0].astype(int), e, acc


def east_north(h, b):
    a = math.radians(h); return np.array([b[0] * math.sin(a) + b[1] * math.cos(a), b[0] * math.cos(a) - b[1] * math.sin(a)])


q = lambda x: dict(n=len(x), median=round(float(np.median(x)), 1), p90=round(float(np.percentile(x, 90)), 1), largest=round(float(np.max(x)), 1))
out = dict(flights={}, false_accepts=[]); tot = dict(accepted=0, false=0, height=0, labels=0, unexplained=0); right = 0
for fl in NEW:
    P, A = table(fl); c = fit(fl)["coef"]; cal = json.load(open(f"dev/p_v2_prep_{fl}.json"))["calibration"]; assert cal == R["flights"][fl]["calibration"]
    h = (A[:, 1] + cal["offset"]) % 360; G = np.array([tilt(h[i], A[i, 2], A[i, 3]) for i in range(len(P))]); lev = np.array([cal["fwd"], cal["right"]]); pred = c[0] * G - A[:, :1] * G + c[1:] - lev
    z = np.load(f"self_labels/p_v2_{fl}_cold_s0_tb2.npz"); fix = {int(i): ahead(h[int(i)], p - P[int(i)]) for i, p in zip(z["fix_k"], z["fix_pos"])}; sound = [i for i in fix if not (fl == "06" and i in SHIFTED)]
    before = np.array([np.hypot(*fix[i]) for i in sound]); after = np.array([np.hypot(*(fix[i] - pred[i])) for i in sound]); F = np.array([fix[i] for i in sound]); g = G[sound]; n = len(g)
    X = np.r_[np.c_[g[:, 0], np.ones(n), np.zeros(n)], np.c_[g[:, 1], np.zeros(n), np.ones(n)]]; y = F + A[sound][:, :1] * g; b, *_ = np.linalg.lstsq(X, np.r_[y[:, 0], y[:, 1]], rcond=None)
    r = out["flights"][fl] = dict(height_above_ground=round(float(c[0]), 1), height_from_self_labels=round(float(b[0]), 1), self_labels=dict(error=q(before), after_prediction=q(after), beyond100=int((before >= FAR).sum()), beyond50=int((before >= 50).sum()), within25_after=int((after < 25).sum()), r=[round(float(np.corrcoef(F[:, j], pred[sound, j])[0, 1]), 2) for j in (0, 1)]))
    for sp in ("same", "cross"):
        k, e, acc = final(fl, sp); s = R["flights"][fl][sp]; assert (len(k), int(acc.sum()), int((acc & (e >= FAR)).sum()), int((e < FAR).sum())) == (s["n"], s["n_accepted"], s["false_accepts"], s["n_within100"])
        size = np.hypot(*pred[k].T); st = np.array([fl == "06" and i in SHIFTED for i in k]); use = acc & ~st; tot["accepted"] += int(acc.sum())
        r[sp] = dict(accepted=int(acc.sum()), false_accepts=int((acc & (e >= FAR)).sum()), size_against_prediction=q(np.abs(e - size)[use]), r=round(float(np.corrcoef(e[use], size[use])[0, 1]), 2), not_accepted_beyond100=int((~acc & (e >= FAR)).sum()))
        for i, x in zip(k[acc & (e >= FAR)], e[acc & (e >= FAR)]):
            v = fix.get(int(i)); f = dict(flight=fl, split=sp, row=int(i), error=round(float(x), 1))
            if fl == "06" and i in SHIFTED:                                       # the whole row is taken from six rows on: position and attitude
                j = i + STEP; w = P[j] - P[i] + east_north(h[i], c[0] * G[j] - A[i, 0] * G[i] + c[1:] - lev); f.update(cause="labels", predicted=round(float(np.hypot(*w)), 1), vector_residual=None if v is None else round(float(np.hypot(*(east_north(h[i], v) - w))), 1))
            else:
                f.update(cause="height", predicted=round(float(np.hypot(*pred[i])), 1), vector_residual=None if v is None else round(float(np.hypot(*(v - pred[i]))), 1))
            if abs(f["error"] - f["predicted"]) >= 50:
                f["cause"] = "unexplained"
            tot["false"] += 1; tot[f["cause"]] += 1; right += sp == "same" and f["cause"] != "unexplained"; out["false_accepts"].append(f)
    if fl == "06":                                                                # the self-labels of the stretch, against the row six on, with the attitude of the own row and of that row
        own, six = [np.array([np.hypot(*(east_north(h[i], fix[i]) - (P[i + STEP] - P[i]) - east_north(h[i], c[0] * G[i + s] - A[i, 0] * G[i] + c[1:] - lev))) for i in fix if i in SHIFTED and i + STEP in SHIFTED]) for s in (0, STEP)]
        k, e, acc = final(fl, "same"); st = np.isin(k, list(SHIFTED)); r["stretch"] = dict(same_area=int(st.sum()), accepted=int((st & acc).sum()), false_accepts=int((st & acc & (e >= FAR)).sum()), within100=int((st & (e < FAR)).sum()), self_labels_own_attitude=q(own), self_labels_attitude_six_on=q(six))
fa = out["false_accepts"]; d = lambda c: np.array([abs(f["error"] - f["predicted"]) for f in fa if f["cause"] == c]); v = lambda c: np.array([f["vector_residual"] for f in fa if f["cause"] == c and f["vector_residual"] is not None]); s = out["flights"]["06"]["stretch"]
H1, H2 = R["H1"], R["H2"]["pooled_same"]; assert (tot["accepted"], tot["false"]) == (H1["accepted"], H1["false_accepts"]) == (PR["H1"]["accepted"], PR["H1"]["false_accepts"]) and (H2["within100"], H2["n"]) == (PR["H2"]["within100"], PR["H2"]["n"])
a1, f1, k2, n2 = H1["accepted"] - s["accepted"], H1["false_accepts"] - s["false_accepts"], H2["within100"] - s["within100"], H2["n"] - s["same_area"]
out.update(total=tot, distinct_photos=len({(f["flight"], f["row"]) for f in fa}), size_against_prediction={c: q(d(c)) for c in ("height", "labels")}, vector_residual={c: q(v(c)) for c in ("height", "labels")}, without_stretch=dict(H1=dict(false_accepts=f1, accepted=a1, rate=f1 / a1, upper95=up(f1, a1)), H2=dict(within100=k2, n=n2, share=k2 / n2)),
           by_place=dict(same_area_right=H2["within100"] + right, n=H2["n"], share=(H2["within100"] + right) / H2["n"]))
json.dump(out, open("c23_photos.json", "w"), indent=1); print(json.dumps({k: v for k, v in out.items() if k != "false_accepts"}, indent=1))
