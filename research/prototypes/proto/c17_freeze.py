"""Turn C17 development data (c17_dev_FL.json, GT-free) into frozen parameters, by the rules of
research/prereg_c17.md (with amendment 1). Nothing is tuned: every number follows from the records and from
c16_params.json.

  sign       rot ~ sign x (h_hyp - h_true), pooled over flights (median of rot / delta, 0 < |delta| <= 45,
             >= 30 inliers, within 50 m of the label); -1 if fewer than 10 such registrations
  tau        largest delta in {15, 30, 45, 60, 90} whose D1 success share (>= 40 inliers within the scale gate,
             within 50 m of the label; pooled over flights and signs) is >= 90% of the share at delta = 0; else 15
  gates      stage 1: C16's gate (map) or C15's fallback gate with the rotation bound widened by tau;
             stage 2: unchanged
  m          smallest of {1, 2, 3} with >= 95% of development photos having one of their m best hypotheses at the
             label's cell within tau of the logged heading; else 3
  thresholds per flight and radius (and for the fallback): the C16 procedure (c16.tail_threshold with the flight's
             frozen C16 tail model, same levels, same pooling) applied to the C17 null statistic min(stage 1, stage 2)
             under the frozen stage-1 gate, then max(that, C16's frozen threshold).

usage: c17_freeze.py FL [FL ...]   -> c17_params.json"""
import sys, json
import numpy as np
import c16, c17

P16 = json.load(open("c16_params.json"))
ALPHA_MAP, ALPHA_D2D = P16["alpha_map_reg"], P16["alpha_d2d_reg"]
PASSES = [float(x) for x in P16["passes"]]
flights = sys.argv[1:]
dev = {fl: json.load(open(f"c17_dev_{fl}.json")) for fl in flights}
TOL = [x for fl in flights for x in dev[fl]["records"] if x["kind"] == "tol"]

# sign
use = [x for x in TOL if x["r"] is not None and x["delta"] != 0 and abs(x["delta"]) <= 45 and x["r"][2] >= 30 and x["err"] < 50]
ratios = [x["r"][3] / x["delta"] for x in use]
SIGN = (float(np.sign(np.median(ratios))) if len(use) >= 10 else -1.0) or -1.0


# tolerance
def success(x, fl):
    g = dict(rot=180.0, lnscale=P16["flights"][fl]["gate"]["lnscale"])
    return x["r"] is not None and c16.gated(x["r"][2], x["r"][3], x["r"][4], g) >= 40 and x["err"] < 50


succ = {}
for fl in flights:
    for x in dev[fl]["records"]:
        if x["kind"] == "tol":
            succ.setdefault(abs(x["delta"]), []).append(success(x, fl))
share = {d: float(np.mean(v)) for d, v in sorted(succ.items())}
TAU = 15.0
for d in (15, 30, 45, 60, 90):
    if d in share and share[d] >= 0.9 * share[0]:
        TAU = float(d)

# hypotheses per place
H = [x for fl in flights for x in dev[fl]["records"] if x["kind"] == "hrank"]
cover = {m: float(np.mean([any(abs(e) <= TAU for e in x["herr_order"][:m]) for x in H])) for m in (1, 2, 3)}
M_HYP = next((m for m in (1, 2, 3) if cover[m] >= 0.95), 3)

out = dict(sign=SIGN, sign_n=len(use), sign_ratio_median=float(np.median(ratios)) if ratios else None,
           tau=TAU, tol_share=share, m_hyp=M_HYP, m_cover=cover,
           k_cand=P16["k_cand"], passes=PASSES, alpha_map_reg=ALPHA_MAP, alpha_d2d_reg=ALPHA_D2D,
           hyp_spacing=30.0, n_peaks=c17.N_PEAKS, flights={})
for fl in flights:
    if dev[fl]["sign"] != SIGN:
        print(f"NOTE: flight {fl} collected stage 2 with sign {dev[fl]['sign']}, pooled sign is {SIGN}")


def gates(fl):
    g = P16["flights"][fl]["gate"]
    g2 = dict(rot=g["rot"], lnscale=tuple(g["lnscale"]))
    return dict(rot=g["rot"] + TAU, lnscale=tuple(g["lnscale"])), g2, dict(rot=c16.OLD_GATE["rot"] + TAU, lnscale=c16.OLD_GATE["lnscale"]), c16.OLD_GATE


def st(x, fl):
    g1, g2, d1, d2 = gates(fl)
    if x["kind"] == "d2d_null":
        return c17.stat_raw(x["r1"], x["r2"], d1, d2)
    return c17.stat_raw(x["r1"], x["r2"], g1, g2)


pooled_map = [v for fl in flights for x in dev[fl]["records"] if x["kind"] == "null" for v in [st(x, fl)] if v > 0]
pooled_d2d = [v for fl in flights for x in dev[fl]["records"] if x["kind"] == "d2d_null" for v in [st(x, fl)] if v > 0]
for fl in flights:
    R = dev[fl]["records"]; p16 = P16["flights"][fl]; model = p16["tail_model"]
    g1, g2, d1, d2 = gates(fl)
    f = dict(gate=p16["gate"], gate_stage1=dict(rot=g1["rot"], lnscale=list(g1["lnscale"])),
             gate_stage1_d2d=dict(rot=d1["rot"], lnscale=list(d1["lnscale"])),
             tail_model_c16=model, thr={}, thr_c16=p16["thr"], tail={}, null={}, pos={}, tol={}, hrank={})
    for r in PASSES:
        nul = [x for x in R if x["kind"] == "null" and x["r"] == r]
        vals = [st(x, fl) for x in nul]
        th, info = c16.tail_threshold(vals, ALPHA_MAP, pooled_map, model)
        f["thr"][str(int(r))] = int(max(th, p16["thr"][str(int(r))])); f["tail"][str(int(r))] = dict(info, thr_null=int(th))
        f["null"][str(int(r))] = dict(n=len(vals), max_stat=int(max(vals) if vals else 0),
                                      stage1_gate_pass=int(sum(x["r1"] is not None and c16.gated(x["r1"][2], x["r1"][3], x["r1"][4], g1) > 0 for x in nul)),
                                      max_g1=int(max([c16.gated(x["r1"][2], x["r1"][3], x["r1"][4], g1) for x in nul if x["r1"] is not None] or [0])))
        thr = f["thr"][str(int(r))]
        pr = [x for x in R if x["kind"] == "pos" and x["r"] == r]
        acc = [x for x in pr if st(x, fl) >= thr]
        f["pos"][str(int(r))] = dict(n=len(pr), accepted=int(sum(x.get("err2", 1e9) < 50 for x in acc)),
                                     accepted_far=int(sum(x.get("err2", 1e9) >= 50 for x in acc)),
                                     herr2_abs_med=float(np.median([abs(x["herr2"]) for x in acc if "herr2" in x])) if acc else None,
                                     hyp_within_tau=float(np.mean([abs(x["herr_hyp"]) <= TAU for x in pr])) if pr else None)
    nul = [x for x in R if x["kind"] == "d2d_null"]
    vals = [st(x, fl) for x in nul]
    th, info = c16.tail_threshold(vals, ALPHA_D2D, pooled_d2d, model)
    f["thr"]["d2d"] = int(max(th, p16["thr"]["d2d"])); f["tail"]["d2d"] = dict(info, thr_null=int(th))
    f["null"]["d2d"] = dict(n=len(vals), max_stat=int(max(vals) if vals else 0))
    for dl in dev[fl]["deltas"]:
        t = [x for x in R if x["kind"] == "tol" and x["delta"] == dl]
        ok = [success(x, fl) for x in t]
        rots = [x["r"][3] for x, o in zip(t, ok) if o]
        f["tol"][str(dl)] = dict(n=len(t), success=float(np.mean(ok)) if t else None, rot_med=float(np.median(rots)) if rots else None)
    hr = [x for x in R if x["kind"] == "hrank"]
    f["hrank"] = {f"top{m}_within_tau": float(np.mean([any(abs(e) <= TAU for e in x["herr_order"][:m]) for x in hr])) for m in (1, 2, 3)}
    f["hrank"]["top1_nearest"] = float(np.mean([x["rank"] == 0 for x in hr]))
    out["flights"][fl] = f
    print(fl, json.dumps(f), flush=True)

json.dump(out, open("c17_params.json", "w"), indent=1)
print("wrote c17_params.json: sign", SIGN, "from", len(use), "tau", TAU, "m", M_HYP, "cover", cover, "tol share", share)
