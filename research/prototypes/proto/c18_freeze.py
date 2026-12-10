"""Turn C18 development data (c18_dev_FL.json, GT-free) into frozen parameters, by the rules of
research/prereg_c18.md. Nothing is tuned: every number follows from the records, c16_params.json and
c17_params.json.

  statistic  min(stage 1, stage 2) gated counts under C17's frozen gates (stage 1: C16's gate + tau; stage 2: C16's
             gate), as for C17's look-alike null (c17.stat_raw)
  threshold  per flight and radius: c16.tail_threshold(statistic of the wrong-heading null, C17's per-registration
             level alpha_map_reg, positive values pooled over both flights and both radii, the flight's frozen C16 tail
             model), then max(that, C17's frozen threshold). C18 is never looser than C17.
  unchanged  everything else in c17_params.json, including the fallback threshold.
  reported   pass counts and maxima overall, for hypotheses >= 135 deg off, and for hypotheses ranked in the top 3 at
             the label's cell; and the GT-free cost: C17's development positives (c17_dev_FL.json, kind "pos")
             accepted at C17's threshold and at C18's.

usage: c18_freeze.py FL [FL ...]   -> c18_params.json (+ c18_freeze.json, the summary)"""
import sys, json, copy
import numpy as np
import c16, c17

P17 = json.load(open("c17_params.json"))
ALPHA = P17["alpha_map_reg"]
PASSES = [float(x) for x in P17["passes"]]
flights = sys.argv[1:]
dev = {fl: json.load(open(f"c18_dev_{fl}.json")) for fl in flights}
dev17 = {fl: json.load(open(f"c17_dev_{fl}.json")) for fl in flights}


def gates(fl):
    f = P17["flights"][fl]
    return (dict(rot=f["gate_stage1"]["rot"], lnscale=tuple(f["gate_stage1"]["lnscale"])),
            dict(rot=f["gate"]["rot"], lnscale=tuple(f["gate"]["lnscale"])))


def st(x, fl):
    g1, g2 = gates(fl)
    return c17.stat_raw(x["r1"], x["r2"], g1, g2)


def g1_only(x, fl):
    g1, _ = gates(fl)
    return 0 if x["r1"] is None else c16.gated(x["r1"][2], x["r1"][3], x["r1"][4], g1)


def summ(xs, fl):
    v = [st(x, fl) for x in xs]
    return dict(n=len(xs), passes=int(sum(s > 0 for s in v)), max_stat=int(max(v) if v else 0),
                stage1_passes=int(sum(g1_only(x, fl) > 0 for x in xs)), max_g1=int(max([g1_only(x, fl) for x in xs] or [0])),
                at_least_40=int(sum(s >= 40 for s in v)))


pooled = [v for fl in flights for x in dev[fl]["records"] if x["kind"] == "rev_null" for v in [st(x, fl)] if v > 0]
out = copy.deepcopy(P17)
out["c18"] = dict(null="wrong headings near the label (>= %g deg off, offset within %g m)" % (dev[flights[0]]["min_off"], dev[flights[0]]["off_r"]),
                  pooled_passes=len(pooled), changed=False)
summary = {}
for fl in flights:
    R = [x for x in dev[fl]["records"] if x["kind"] == "rev_null"]
    f = out["flights"][fl]; model = f["tail_model_c16"]
    f["thr_c17"] = dict(P17["flights"][fl]["thr"]); f["rev_tail"] = {}; f["rev_null"] = {}
    s = dict(n_photos=dev[fl]["n_dev"], thr={}, null={}, null_far135={}, null_top3={}, pos={})
    for r in PASSES:
        key = str(int(r))
        nul = [x for x in R if x["r"] == r]
        vals = [st(x, fl) for x in nul]
        th, info = c16.tail_threshold(vals, ALPHA, pooled, model)
        new = int(max(th, P17["flights"][fl]["thr"][key]))
        f["thr"][key] = new
        f["rev_tail"][key] = dict(info, thr_null=int(th))
        f["rev_null"][key] = summ(nul, fl)
        if new != P17["flights"][fl]["thr"][key]:
            out["c18"]["changed"] = True
        s["thr"][key] = dict(c17=P17["flights"][fl]["thr"][key], rev_null=int(th), c18=new, tail=f["rev_tail"][key])
        s["null"][key] = f["rev_null"][key]
        s["null_far135"][key] = summ([x for x in nul if abs(x["herr_hyp"]) >= 135], fl)
        s["null_top3"][key] = summ([x for x in nul if x["rank"] < 3], fl)
        g1, g2 = gates(fl)
        pr = [x for x in dev17[fl]["records"] if x["kind"] == "pos" and x["r"] == r]
        ps = [c17.stat_raw(x["r1"], x["r2"], g1, g2) for x in pr]
        near = [x.get("err2", 1e9) < 50 for x in pr]
        s["pos"][key] = dict(n=len(pr), accepted_c17=int(sum(v >= P17["flights"][fl]["thr"][key] and o for v, o in zip(ps, near))),
                             accepted_c18=int(sum(v >= new and o for v, o in zip(ps, near))))
    summary[fl] = s
    print(fl, json.dumps(s), flush=True)

json.dump(out, open("c18_params.json", "w"), indent=1)
json.dump(dict(changed=out["c18"]["changed"], pooled_passes=len(pooled), flights=summary), open("c18_freeze.json", "w"), indent=1)
print("wrote c18_params.json; thresholds changed:", out["c18"]["changed"], "; pooled passes", len(pooled))
