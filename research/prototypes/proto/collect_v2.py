"""Collect the v2 results into research/paper/data/v2_results.json (tables) and v2_errors.npz (figures)."""
import json, glob, os
import numpy as np

OUT = os.environ.get("PAPER_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../paper/data"))
os.makedirs(OUT, exist_ok=True)


def metr(e):
    e = np.asarray(e, float); ok = e < 100
    return dict(n=int(len(e)), r100=float(np.mean(ok)), r50=float(np.mean(e < 50)), r25=float(np.mean(e < 25)),
                r10=float(np.mean(e < 10)), median=float(np.median(e)),
                median_at_success=float(np.median(e[ok])) if ok.any() else None, mean=float(np.mean(e)),
                p90=float(np.percentile(e, 90)), max=float(e.max()))


R = {"prep": json.load(open("p_v2_prep.json"))}
R["prep"]["null_inliers"].pop("values", None)
R["attitude_variants"] = json.load(open("p_fine1_lightglue_attitude.json"))
for f in ["p_null280.json", "p_v2_replay.json", "q_select.json", "p_null200.json"]:
    if os.path.exists(f):
        d = json.load(open(f)); d.pop("values", None); R[f[:-5]] = d
arrays = {}
for tag, pat in [("tb2", "cache/p_v2_cold_s?_tb2.npz"), ("tb", "cache/p_v2_cold_s?_tb.npz"), ("notb", "cache/p_v2_cold_s?.npz")]:
    runs = sorted(glob.glob(pat))
    if not runs:
        continue
    errs, per = [], []
    for r in runs:
        z = np.load(r); e = z["err"]; errs.append(e)
        js = r.replace("cache/", "").replace(".npz", ".json")
        meta = json.load(open(js)) if os.path.exists(js) else {}
        per.append(dict(run=os.path.basename(r), all=metr(e), every5=metr(e[2::5]), last20=metr(e[int(0.8 * len(e)):]),
                        n_fixes=meta.get("n_fixes"), n_verified=meta.get("n_verified"), first_fix=meta.get("first_fix"),
                        fix_err_median=meta.get("fix_err_median"), fix_err_max=meta.get("fix_err_max"),
                        n_registrations=meta.get("n_registrations"), seconds=meta.get("seconds"),
                        n_reanchor=meta.get("n_reanchor"), worst_frames=[int(i) for i in np.argsort(e)[::-1][:5]]))
        arrays[f"seq_{tag}_{os.path.basename(r)[:-4]}"] = e
    E = np.stack(errs)
    T = E.shape[1]
    R[f"sequential_{tag}"] = dict(seeds=len(runs), all=metr(E.ravel()), every5=metr(E[:, 2::5].ravel()),
                                  last20=metr(E[:, int(0.8 * T):].ravel()), per_seed=per)
for f in sorted(glob.glob("p_v2_single_*.json")):
    R[f[:-5]] = json.load(open(f))
for f in sorted(glob.glob("cache/p_v2_single_*.npy")):
    arrays[os.path.basename(f)[:-4]] = np.load(f)
# photo-to-photo fallback (p_d2d.py) on top of a single-photo run: final per-photo errors and metrics
for f in sorted(glob.glob("p_d2d_*.json")):
    d = json.load(open(f)); tag = f[len("p_d2d_"):-5]
    run = np.load(d["run"]); fb = np.load(f"cache/p_d2d_{tag}.npy")
    final = run[:, 2].copy(); ver = run[:, 3].copy()
    for row in fb:
        i = np.where(run[:, 0] == row[0])[0][0]; final[i] = row[2]; ver[i] = max(ver[i], row[3])
    d.update(final=metr(final), verified_share=float(ver.mean()), n_test=int(len(run)),
             misses=[int(k) for k in run[final >= 100, 0]])
    R[f[:-5]] = d; arrays[f[:-5]] = final
for f in sorted(glob.glob("p_v2_01_*.json")) + sorted(glob.glob("p_v2_prep_01.json")):
    R[f[:-5]] = json.load(open(f))
    if isinstance(R[f[:-5]].get("null_inliers"), dict):
        R[f[:-5]]["null_inliers"].pop("values", None)
for f in sorted(glob.glob("cache/p_v2_01_*.npz")):
    arrays["fl01_" + os.path.basename(f)[:-4]] = np.load(f)["err"]
json.dump(R, open(f"{OUT}/v2_results.json", "w"), indent=1)
np.savez_compressed(f"{OUT}/v2_errors.npz", **arrays)
print("keys:", list(R)); print("arrays:", list(arrays))
for k in [k for k in R if k.startswith("sequential")]:
    print(k, R[k]["seeds"], "seeds | all", {a: round(b, 3) for a, b in R[k]["all"].items() if b is not None})
