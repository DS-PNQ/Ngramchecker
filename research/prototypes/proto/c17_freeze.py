"""Turn C17 development data (c17_dev_FL.json, GT-free) into frozen parameters, by the rules of
research/prereg_c17.md. Nothing is tuned: every number follows from the records and from c16_params.json.

  sign       rot ~ sign x (h_hyp - h_true), pooled over flights (median of rot / delta, 0 < |delta| <= 45,
             >= 30 inliers, within 50 m of the label)
  gates      stage 1: C16's gate with the rotation bound widened by 15 deg; stage 2: C16's gate unchanged
  thresholds per flight and radius (and for the fallback): the C16 procedure (c16.tail_threshold with the flight's
             frozen C16 tail model, same levels, same pooling) applied to the C17 null statistic min(stage 1, stage 2),
             then max(that, C16's frozen threshold): C17 is never looser than C16.

usage: c17_freeze.py FL [FL ...]   -> c17_params.json"""
import sys, json
import numpy as np
import c16, c17

P16 = json.load(open("c16_params.json"))
ALPHA_MAP, ALPHA_D2D = P16["alpha_map_reg"], P16["alpha_d2d_reg"]
PASSES = [float(x) for x in P16["passes"]]
flights = sys.argv[1:]
dev = {fl: json.load(open(f"c17_dev_{fl}.json")) for fl in flights}

use = [x for fl in flights for x in dev[fl]["records"] if x["kind"] == "tol" and x["r"] is not None and x["delta"] != 0
       and abs(x["delta"]) <= 45 and x["r"][2] >= 30 and x["err"] < 50]
ratios = [x["r"][3] / x["delta"] for x in use]
SIGN = float(np.sign(np.median(ratios))) if len(use) >= 10 else -1.0
SIGN = SIGN or -1.0
out = dict(sign=SIGN, sign_n=len(use), sign_ratio_median=float(np.median(ratios)) if ratios else None,
           k_cand=P16["k_cand"], passes=PASSES, alpha_map_reg=ALPHA_MAP, alpha_d2d_reg=ALPHA_D2D,
           hyp_spacing=30.0, top_rot=c17.TOP_ROT, n_peaks=c17.N_PEAKS, flights={})
for fl in flights:
    if dev[fl]["sign"] != SIGN:
        print(f"NOTE: flight {fl} collected stage 2 with sign {dev[fl]['sign']}, pooled sign is {SIGN}")

pooled_map = [x["stat"] for fl in flights for x in dev[fl]["records"] if x["kind"] == "null" and x["stat"] > 0]
pooled_d2d = [x["stat"] for fl in flights for x in dev[fl]["records"] if x["kind"] == "d2d_null" and x["stat"] > 0]
for fl in flights:
    R = dev[fl]["records"]; p16 = P16["flights"][fl]; model = p16["tail_model"]
    f = dict(gate=p16["gate"], gate_stage1=dict(rot=p16["gate"]["rot"] + c17.HALF_SPACING, lnscale=p16["gate"]["lnscale"]),
             tail_model_c16=model, thr={}, thr_c16=p16["thr"], tail={}, null={}, pos={}, tol={}, hrank={})
    for r in PASSES:
        vals = [x["stat"] for x in R if x["kind"] == "null" and x["r"] == r]
        th, info = c16.tail_threshold(vals, ALPHA_MAP, pooled_map, model)
        f["thr"][str(int(r))] = int(max(th, p16["thr"][str(int(r))])); f["tail"][str(int(r))] = dict(info, thr_null=int(th))
        f["null"][str(int(r))] = dict(n=len(vals), stage1_pass=int(sum(x["g1"] > 0 for x in R if x["kind"] == "null" and x["r"] == r)),
                                      max_stat=int(max(vals) if vals else 0),
                                      max_g1=int(max([x["g1"] for x in R if x["kind"] == "null" and x["r"] == r] or [0])))
        pr = [x for x in R if x["kind"] == "pos" and x["r"] == r]
        thr = f["thr"][str(int(r))]
        f["pos"][str(int(r))] = dict(n=len(pr), accepted=int(sum(x["stat"] >= thr and x.get("err2", 1e9) < 50 for x in pr)),
                                     accepted_far=int(sum(x["stat"] >= thr and x.get("err2", 1e9) >= 50 for x in pr)),
                                     herr2_med=float(np.median([abs(x["herr2"]) for x in pr if "herr2" in x and x["stat"] >= thr])) if any(
                                         "herr2" in x and x["stat"] >= thr for x in pr) else None)
    vals = [x["stat"] for x in R if x["kind"] == "d2d_null"]
    th, info = c16.tail_threshold(vals, ALPHA_D2D, pooled_d2d, model)
    f["thr"]["d2d"] = int(max(th, p16["thr"]["d2d"])); f["tail"]["d2d"] = dict(info, thr_null=int(th))
    f["null"]["d2d"] = dict(n=len(vals), stage1_pass=int(sum(x["g1"] > 0 for x in R if x["kind"] == "d2d_null")), max_stat=int(max(vals) if vals else 0))
    for dl in dev[fl]["deltas"]:
        t = [x for x in R if x["kind"] == "tol" and x["delta"] == dl]
        ok = [x["r"] is not None and c16.gated(x["r"][2], x["r"][3], x["r"][4], dict(rot=180.0, lnscale=p16["gate"]["lnscale"])) >= 40 and x["err"] < 50 for x in t]
        rots = [x["r"][3] for x, o in zip(t, ok) if o]
        f["tol"][str(dl)] = dict(n=len(t), success=float(np.mean(ok)) if t else None, rot_med=float(np.median(rots)) if rots else None)
    hr = [x["rank"] for x in R if x["kind"] == "hrank"]
    f["hrank"] = {f"top{m}": float(np.mean(np.array(hr) < m)) for m in (1, 2, 3)}
    out["flights"][fl] = f
    print(fl, json.dumps(f), flush=True)

json.dump(out, open("c17_params.json", "w"), indent=1)
print("wrote c17_params.json, sign", SIGN, "from", len(use))
