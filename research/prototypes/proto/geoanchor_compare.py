"""Our filter against GeoAnchor (Gunel, arXiv 2612.00042, Table I) on the flights both report (03, 04, 01).

GeoAnchor calibrates each flight on its first 20 % and reports errors on the remaining 80 %, with real frame-to-frame
odometry. So: our filter runs (C15 in the filter, cold start), errors over the last 80 % of each flight's photos, with
the simulated VIO (*_tb2.npz) and with real odometry (C21, *_c21.npz). No new run: this re-reads saved per-photo errors.
Our calibration uses 24 positioned photos spread over the whole flight, GeoAnchor's its first 20 %; both read the logged
heading and height.   -> geoanchor_compare.json and ../../paper/data/v2_geo.tex (with PAPER=1)"""
import json, os
import numpy as np

GEO = {"03": (8.35, 20.03), "04": (15.44, 54.64), "01": (22.51, 114.60)}      # median, p90 (m)
RUNS = {"03": dict(sim=[f"p_v2_cold_s{s}_tb2" for s in range(4)], real=["p_v2_cold_s0_c21"]),
        "04": dict(sim=["p_v2_04_cold_s0_tb2"], real=["p_v2_04_cold_s0_c21"]),
        "01": dict(sim=["p_v2_01_cold_s0_tb2"], real=["p_v2_01_cold_s0_c21"])}


def last80(f):
    e = np.load(f"cache/{f}.npz", allow_pickle=False)["err"]
    return e[int(np.ceil(0.2 * len(e))):]


out = {}
for fl, r in RUNS.items():
    out[fl] = dict(geoanchor=dict(median=GEO[fl][0], p90=GEO[fl][1]))
    for k, fs in r.items():
        es = [last80(f) for f in fs]; e = np.concatenate(es)
        out[fl][k] = dict(runs=len(fs), photos=int(len(es[0])), median=float(np.median(e)), p90=float(np.percentile(e, 90)),
                          r100=float(np.mean(e < 100)), max=float(e.max()))
    print(fl, json.dumps(out[fl]))
json.dump(out, open("geoanchor_compare.json", "w"), indent=1)
if os.environ.get("PAPER"):
    names = {"03": "Three", "04": "Four", "01": "One"}
    with open(os.environ["PAPER"], "w") as f:
        f.write("% written by research/prototypes/proto/geoanchor_compare.py\n")
        for fl, n in names.items():
            for k, K in (("geoanchor", "Ref"), ("real", "Real"), ("sim", "Sim")):
                d = out[fl][k]; q = 2 if K == "Ref" else 1            # GeoAnchor's numbers as published (two decimals)
                f.write(f"\\newcommand{{\\vGeo{n}{K}Med}}{{{d['median']:.{q}f}}}\n\\newcommand{{\\vGeo{n}{K}Pn}}{{{d['p90']:.{q}f}}}\n")
                if "r100" in d:
                    f.write(f"\\newcommand{{\\vGeo{n}{K}Rh}}{{{100 * d['r100']:.1f}}}\n")
