"""LaTeX tables and in-text numbers for C15, generated from data/v2_results.json (written by proto/collect_v2.py).
Writes data/v2_numbers.tex (macros) and data/v2_tab_*.tex (table bodies). Run from research/paper."""
import json

R = json.load(open("data/v2_results.json"))
NA = "--"


def pct(x):
    if x is None:
        return NA
    v = 100 * x
    return "100" if v >= 99.995 else f"{v:.1f}"


def m(x):
    return NA if x is None else f"{x:.1f}"


def get(d, *ks):
    for k in ks:
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


macros = {}


def mac(name, val):
    macros[name] = val


def single(split, suf):
    return R.get(f"p_v2_single_{split}_self{suf}") or None


def d2d(split, suf):
    """single-photo run plus the photo-to-photo fallback (p_d2d.py)"""
    return R.get(f"p_d2d_p_v2_single_{split}_self{suf}") or None


# ---- sequential (C15 in the filter)
rows = []
KEYS = {"notb": "Nb", "tb": "Tb", "tb2": "Fn"}
for tag, label in (("notb", "position only"), ("tb", "+ VIO drift tracking"), ("tb2", "+ AMCL only when lost, re-anchoring")):
    S = R.get(f"sequential_{tag}")
    if not S:
        continue
    label = f"{label} ({S['seeds']} seed{'s' if S['seeds'] > 1 else ''})"
    for sub, sl in (("all", "all 768"), ("every5", "every 5th"), ("last20", "last 20\\%")):
        x = S[sub]
        rows.append(f"{label} & {sl} & {pct(x['r100'])} & {pct(x['r25'])} & "
                    f"{pct(x['r10'])} & {m(x['median'])} & {m(x['p90'])} & {m(x['max'])} \\\\")
        label = ""
    rows.append("\\midrule")
    key = KEYS[tag]
    mac(f"Seq{key}Seeds", str(S["seeds"]))
    for sub, sk in (("all", "All"), ("every5", "Ev"), ("last20", "La")):
        x = S[sub]
        mac(f"Seq{key}{sk}Rh", pct(x["r100"])); mac(f"Seq{key}{sk}Rf", pct(x["r50"]))
        mac(f"Seq{key}{sk}Rt", pct(x["r25"])); mac(f"Seq{key}{sk}Rx", pct(x["r10"]))
        mac(f"Seq{key}{sk}Med", m(x["median"])); mac(f"Seq{key}{sk}Pn", m(x["p90"])); mac(f"Seq{key}{sk}Max", m(x["max"]))
        mac(f"Seq{key}{sk}Mas", m(x["median_at_success"]))
    per = S["per_seed"]
    mac(f"Seq{key}MedLo", m(min(p["all"]["median"] for p in per))); mac(f"Seq{key}MedHi", m(max(p["all"]["median"] for p in per)))
    mac(f"Seq{key}RhLo", pct(min(p["all"]["r100"] for p in per)))
    mac(f"Seq{key}Fixes", f"{sum(p['n_fixes'] or 0 for p in per) / len(per) / 768 * 100:.0f}")
    mac(f"Seq{key}FirstFix", str(max((p["first_fix"] or 0) for p in per)))
    mac(f"Seq{key}FixMed", m(sum(p["fix_err_median"] or 0 for p in per) / len(per)))
    mac(f"Seq{key}FixMax", m(max(p["fix_err_max"] or 0 for p in per)))
    mac(f"Seq{key}Sec", f"{sum(p['seconds'] or 0 for p in per) / len(per) / 768:.1f}")
    mac(f"Seq{key}Over", str(sum(int(round((1 - p["all"]["r100"]) * 768)) for p in per)))
    mac(f"Seq{key}Reanchor", str(sum(p.get("n_reanchor") or 0 for p in per)))
if rows and rows[-1] == "\\midrule":
    rows.pop()
open("data/v2_tab_seq.tex", "w").write("\n".join(rows) + "\n\\bottomrule\n")

# ---- single photo. Query descriptors: V0 = first calibration guess, no attitude; V2 = calibrated camera, logged
# attitude, three crop sides (chosen by cross-validation on self-labels, see q_select.json)
rows = []
for split, sname in (("same", "same-area"), ("cross", "cross-area")):
    first = True
    variants = [("V0", "retrieval top-1", single(split, ""), "retrieval_top1"),
                ("V0", "top-5 verified, $\\pm$200\\,m", single(split, ""), "verified_top5"),
                ("V0", "top-5 verified, $\\pm$280\\,m, refined", single(split, "_r280f"), "verified_top5"),
                ("V0", "top-5 verified, cascade, refined", single(split, "_r200c280f"), "verified_top5"),
                ("V2", "retrieval top-1", single(split, "_r200c280f_qv2"), "retrieval_top1"),
                ("V2", "top-5 verified, cascade, refined", single(split, "_r200c280f_qv2"), "verified_top5"),
                ("V0", "$\\pm$280\\,m + photo-to-photo fallback", d2d(split, "_r280f"), "final"),
                ("V2", "cascade + photo-to-photo fallback", d2d(split, "_r200c280f_qv2"), "final"),
                ("V2", "\\quad + label propagation (final)", d2d(split, "_r200c280f_qv2_hop2"), "final")]
    for q, vname, d, key in variants:
        if d is None:
            continue
        x = d[key]
        rows.append(f"{sname if first else ''} & {q} & {vname} & {pct(x['r100'])} & {pct(x['r25'])} & {pct(x['r10'])} & "
                    f"{m(x['median'])} & {m(x['median_at_success'])} \\\\")
        first = False
    rows.append("\\midrule")
    Sp = "Same" if split == "same" else "Cross"
    for suf, sk in (("", "N"), ("_r280f", "W"), ("_r200c280f", "Z"), ("_r200c280f_qv2", "C")):
        d = single(split, suf)
        if d:
            x = d["verified_top5"]
            mac(f"Sing{Sp}{sk}Rh", pct(x["r100"])); mac(f"Sing{Sp}{sk}Rt", pct(x["r25"])); mac(f"Sing{Sp}{sk}Rx", pct(x["r10"]))
            mac(f"Sing{Sp}{sk}Med", m(x["median"])); mac(f"Sing{Sp}{sk}Mas", m(x["median_at_success"]))
            mac(f"Sing{Sp}{sk}Ver", pct(d["verified_share"]))
            mac(f"Sing{Sp}{sk}Sec", f"{d['seconds'] / d['n_test']:.0f}")
            mac(f"Sing{Sp}{sk}Miss", str(int(round((1 - x["r100"]) * d["n_test"]))))
            t = d["retrieval_top1"]
            mac(f"Sing{Sp}{sk}TopRh", pct(t["r100"])); mac(f"Sing{Sp}{sk}TopMed", m(t["median"]))
            mac(f"Sing{Sp}Labels", str(d.get("labels", NA)))
    for suf, sk in (("_r280f", "Dw"), ("_r200c280f_qv2", "Do"), ("_r200c280f_qv2_hop2", "D")):
        d = d2d(split, suf)
        if d:
            x = d["final"]
            mac(f"Sing{Sp}{sk}Rh", pct(x["r100"])); mac(f"Sing{Sp}{sk}Rt", pct(x["r25"])); mac(f"Sing{Sp}{sk}Rx", pct(x["r10"]))
            mac(f"Sing{Sp}{sk}Med", m(x["median"])); mac(f"Sing{Sp}{sk}Mas", m(x["median_at_success"]))
            mac(f"Sing{Sp}{sk}Ver", pct(d["verified_share"])); mac(f"Sing{Sp}{sk}Miss", str(len(d["misses"])))
            mac(f"Sing{Sp}{sk}Unv", str(d["n_unverified"])); mac(f"Sing{Sp}{sk}Fb", str(d["n_d2d"]))
            mac(f"Sing{Sp}{sk}FbMax", m(max(d["err_d2d"]) if d["err_d2d"] else None))
            mac(f"Sing{Sp}{sk}NullMax", str(d["null_max"])); mac(f"Sing{Sp}{sk}Thr", str(d["thr"]))
            if d.get("hops", 1) > 1:
                mac(f"Sing{Sp}{sk}Prop", str(d["n_propagated"])); mac(f"Sing{Sp}{sk}PropTried", str(d["n_prop_tried"]))
if rows and rows[-1] == "\\midrule":
    rows.pop()
none = R.get("p_v2_single_same_none")
if none:
    mac("SingSameNoneTopRh", pct(none["retrieval_top1"]["r100"])); mac("SingSameNoneRh", pct(none["verified_top5"]["r100"]))
qs = R.get("q_select")
if qs:
    for sp in ("same", "cross"):
        Sp = "Same" if sp == "same" else "Cross"
        for v in ("V0", "V1", "V2"):
            mac(f"Qs{Sp}{v[1]}".replace("0", "Zero").replace("1", "One").replace("2", "Two"), pct(qs[f"{sp} {v}"]["top1_within_100m"]))
            mac(f"Qs{Sp}{v[1]}Cov".replace("0", "Zero").replace("1", "One").replace("2", "Two"), pct(qs[f"{sp} {v}"]["top5_within_250m"]))
open("data/v2_tab_single.tex", "w").write("\n".join(rows) + "\n\\bottomrule\n")

# ---- replay ablation
rp = R.get("p_v2_replay", {})
for k, v in rp.items():
    tb = "Tb" if "track_bias=True" in k else "Nb"
    fs = "Five" if "fix_sd=5.0" in k else "Eight"
    mac(f"Rep{tb}{fs}Med", m(v["median"])); mac(f"Rep{tb}{fs}Pn", m(v["p90"])); mac(f"Rep{tb}{fs}Rh", pct(v["r100"]))

# ---- registration components
p = R["prep"]
mac("CalRes", m(p["calibration"]["residual_med"])); mac("CalReg", str(p["calibration"]["registered"]))
mac("NullN", str(p["null_inliers"]["n"])); mac("NullMax", str(p["null_inliers"]["max"]))
h = p["heldout"]
mac("HoN", str(h["n"])); mac("HoOk", str(h["ok40"])); mac("HoMed", m(h["err_med"])); mac("HoPn", m(h["err_p90"]))
mac("HoMax", m(h["err_max"])); mac("HoInl", f"{h['inl_med']:.0f}"); mac("HoInlMin", f"{h['inl_min']:.0f}")
av = R.get("attitude_variants", {})
if av:
    mac("AttNone", m(av["none"]["res_med"])); mac("AttBest", m(av["p=+K r=-O"]["res_med"]))
    mac("AttNonePn", m(av["none"]["res_p90"])); mac("AttBestPn", m(av["p=+K r=-O"]["res_p90"]))
n200 = R.get("p_null200")
if n200:
    mac("NullMidN", str(n200["n"])); mac("NullMidMax", str(n200["max"])); mac("NullMidAcc", str(n200["accepted"]))
    mac("NullMidThr", str(int(max(40, 2 * n200["max"]))))
n280 = R.get("p_null280")
if n280:
    mac("NullWideN", str(n280["n"])); mac("NullWideMax", str(n280["max"]))

# ---- flight 01
for k, v in R.items():
    if k.startswith("p_v2_01_cold") and isinstance(v, dict) and "all" in v:
        x = v["all"]
        mac("FlOneRh", pct(x.get("r100"))); mac("FlOneMed", m(x.get("median"))); mac("FlOnePn", m(x.get("p90")))
pf = R.get("p_v2_prep_01")
if pf:
    mac("FlOneCalReg", str(get(pf, "calibration", "registered")))
    h = pf.get("heldout", {})
    if h:
        mac("FlOneHoN", str(h["n"])); mac("FlOneHoOk", str(h["ok40"])); mac("FlOneHoMed", m(h["err_med"]))

# placeholders for numbers whose runs have not finished, so a draft still compiles (shown as ??)
expected = [f"Seq{t}{sk}{f}" for t in ("Tb", "Nb", "Fn") for sk in ("All", "Ev", "La") for f in ("Rh", "Rf", "Rt", "Rx", "Med", "Pn", "Max", "Mas")]
expected += [f"Seq{t}{f}" for t in ("Tb", "Nb", "Fn") for f in ("Seeds", "MedLo", "MedHi", "RhLo", "Fixes", "FirstFix", "FixMed", "FixMax", "Sec", "Over", "Reanchor")]
expected += [f"Sing{sp}{sk}{f}" for sp in ("Same", "Cross") for sk in ("N", "W", "Z", "C") for f in ("Rh", "Rt", "Rx", "Med", "Mas", "Ver", "Sec", "Miss", "TopRh", "TopMed")]
expected += [f"Sing{sp}Labels" for sp in ("Same", "Cross")]
expected += [f"Sing{sp}{sk}{f}" for sp in ("Same", "Cross") for sk in ("D", "Do", "Dw") for f in ("Rh", "Rt", "Rx", "Med", "Mas", "Ver", "Miss", "Unv", "Fb", "FbMax", "NullMax", "Thr")]
expected += [f"Sing{sp}D{f}" for sp in ("Same", "Cross") for f in ("Prop", "PropTried")]
expected += ["NullMidN", "NullMidMax", "NullMidAcc", "NullMidThr", "SingSameNoneTopRh", "SingSameNoneRh", "FlOneRh", "FlOneMed", "FlOnePn", "FlOneCalReg", "FlOneHoN", "FlOneHoOk", "FlOneHoMed"]
missing = [k for k in expected if k not in macros]
for k in missing:
    macros[k] = "??"
if missing:
    print("placeholders:", len(missing))
with open("data/v2_numbers.tex", "w") as f:
    f.write("% generated by figures/make_v2_tables.py from data/v2_results.json\n")
    for k, v in sorted(macros.items()):
        f.write(f"\\newcommand{{\\v{k}}}{{{v}}}\n")
print(len(macros), "macros;", open("data/v2_tab_seq.tex").read(), open("data/v2_tab_single.tex").read())
