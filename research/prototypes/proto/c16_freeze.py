"""Turn C16 development data (c16_dev_FL.json, GT-free) into frozen acceptance parameters, by the rules fixed in
research/prereg_c16.md. Nothing here is tuned: every number follows mechanically from the development records.

usage: c16_freeze.py FL [FL ...]   -> c16_params.json"""
import sys, json, math
import numpy as np
import c16

K_CAND = 10                      # candidates per pass (C15: 5)
PASSES = (200.0, 280.0)
ALPHA_MAP = c16.ALPHA / (len(PASSES) * K_CAND)     # Bonferroni over the map registrations one photo may try
ALPHA_D2D = c16.ALPHA / 5                           # 5 photo-to-photo candidates per photo (as in C15)
POS_ERR = 50.0                   # a positive registration lands within 50 m of the self-label

flights = sys.argv[1:]
dev = {fl: json.load(open(f"c16_dev_{fl}.json")) for fl in flights}


def interval(v):
    lo, hi = np.percentile(v, [0.5, 99.5]); w = hi - lo
    return float(lo - 0.2 * w), float(hi + 0.2 * w)


def old_thr(vals):
    return int(max(40, 2 * max(vals)))


out = dict(alpha=c16.ALPHA, k_cand=K_CAND, passes=list(PASSES), alpha_map_reg=ALPHA_MAP, alpha_d2d_reg=ALPHA_D2D, flights={})
# pooled tail samples (used only when one radius has fewer than 5 passes)
gates, pooled_map, pooled_d2d = {}, [], []
for fl in flights:
    R = dev[fl]["records"]
    pos = [x for x in R if x["kind"] == "pos" and x["inl"] is not None and x["err"] < POS_ERR]
    low = [x for x in pos if c16.FLOOR <= x["inl"] < 100]              # amendment 3: only counts a threshold could accept
    use = low if len(low) >= 30 else [x for x in pos if x["inl"] >= c16.FLOOR]
    rlo, rhi = interval([x["rot"] for x in use]); slo, shi = interval([math.log(x["scale"]) for x in use])
    rot_max = min(c16.OLD_GATE["rot"], max(abs(rlo), abs(rhi)))
    gate = dict(rot=float(rot_max), lnscale=(max(c16.OLD_GATE["lnscale"][0], slo), min(c16.OLD_GATE["lnscale"][1], shi)))
    gates[fl] = gate
    for r in PASSES:
        pooled_map += [v for v in (c16.gated(x["inl"], x["rot"], x["scale"], gate) for x in R if x["kind"] == "null" and x["r"] == r) if v > 0]
    pooled_d2d += [v for v in (c16.gated(x["inl"], x["rot"], x["scale"], c16.OLD_GATE) for x in R if x["kind"] == "d2d_null") if v > 0]


def check(vals_by_photo, alpha_reg, model):
    """Fit point estimates on photos of one parity, count exceedances on the other (both ways)."""
    res = []
    for par in (0, 1):
        fit = [v for (p, v) in vals_by_photo if p % 2 == par]; ev = [v for (p, v) in vals_by_photo if p % 2 != par]
        th = c16.point_threshold(fit, alpha_reg, model)
        res.append(None if th is None else dict(thr=float(th), exceed=float(np.mean(np.array(ev) >= th)), n_eval=len(ev)))
    return res


for fl in flights:
    R = dev[fl]["records"]; gate = gates[fl]; photos = dev[fl]["photos"]; idx = {k: i for i, k in enumerate(photos)}
    pos = [x for x in R if x["kind"] == "pos" and x["inl"] is not None and x["err"] < POS_ERR]
    f = dict(gate=dict(rot=gate["rot"], lnscale=list(gate["lnscale"]), scale=[math.exp(gate["lnscale"][0]), math.exp(gate["lnscale"][1])]),
             positives=len(pos), positives_all=sum(x["kind"] == "pos" for x in R),
             gate_pass_positives=float(np.mean([c16.gated(x["inl"], x["rot"], x["scale"], gate) > 0 for x in pos])))
    model = "exp"
    checks = {}
    for r in PASSES:
        vp = [(idx[x["k"]], c16.gated(x["inl"], x["rot"], x["scale"], gate)) for x in R if x["kind"] == "null" and x["r"] == r]
        checks[str(int(r))] = check(vp, 0.01, "exp")
    vd = [(idx[x["k"]], c16.gated(x["inl"], x["rot"], x["scale"], c16.OLD_GATE)) for x in R if x["kind"] == "d2d_null"]
    checks["d2d"] = check(vd, 0.01, "exp")
    # pre-registered switch (amendment 2): a held-out exceedance above 0.03 at a 0.01 point threshold -> C15's rule
    bad = any(c is not None and c["exceed"] > 0.03 for v in checks.values() for c in v)
    model = "c15_rule" if bad else "exp"
    f.update(calibration_check=checks, tail_model=model, thr={}, tail={}, old_rule={}, pos_accept={})
    for r in PASSES:
        nul = [x for x in R if x["kind"] == "null" and x["r"] == r]
        vals = [c16.gated(x["inl"], x["rot"], x["scale"], gate) for x in nul]
        th, info = c16.tail_threshold(vals, ALPHA_MAP, pooled_map, model)
        f["thr"][str(int(r))] = th; f["tail"][str(int(r))] = info
        f["old_rule"][str(int(r))] = old_thr([c16.gated(x["inl"], x["rot"], x["scale"], c16.OLD_GATE) for x in nul])
        pr = [x for x in pos if x["r"] == r]
        f["pos_accept"][str(int(r))] = dict(
            n=len(pr), new=float(np.mean([c16.gated(x["inl"], x["rot"], x["scale"], gate) >= th for x in pr])),
            old_rule_same_null=float(np.mean([c16.gated(x["inl"], x["rot"], x["scale"], c16.OLD_GATE) >= f["old_rule"][str(int(r))] for x in pr])))
    vals = [c16.gated(x["inl"], x["rot"], x["scale"], c16.OLD_GATE) for x in R if x["kind"] == "d2d_null"]
    th, info = c16.tail_threshold(vals, ALPHA_D2D, pooled_d2d, model)
    f["thr"]["d2d"] = th; f["tail"]["d2d"] = info; f["old_rule"]["d2d"] = old_thr(vals)
    out["flights"][fl] = f
    print(fl, json.dumps({k: v for k, v in f.items() if k != "calibration_check"}), flush=True)
    print("   calibration check", json.dumps(checks))

OUT = __import__("os").environ.get("OUT", "c16_params.json")      # C23: OUT=c23_params.json
json.dump(out, open(OUT, "w"), indent=1)
print("wrote", OUT)
