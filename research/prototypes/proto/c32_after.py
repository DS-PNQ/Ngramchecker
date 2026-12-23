"""C32, after the fact (research/prereg_c32.md): why the accepted photos that count as wrong do so. Made after the scoring had been read; nothing here
changes a registered result.

  shift     flight 06, rows 92 to 177: distance to the position logged six rows further on. Rows 92 to 97 are logged on the ground before take-off.
  no row    flight 06, rows 178 to 183: the table does not hold their positions; the steps between consecutive answers up to row 184 are given
  tilt      the logged tilt puts the photo's centre that far from the drone (height above the ground from the cruising height of C23's analysis)
  place     none of these: the photo was registered at a wrong place

usage, beside the outputs of p_c26.py and p_c27.py: VISLOC_ZERO=<published table> c32_after.py C32_RESULTS_DIR   -> c32_after.json"""
import glob, json, math, sys
import numpy as np
import c27, visloc_full as V

D = sys.argv[1]; P, R = (json.load(open(f"{D}/c32_results{s}.json")) for s in ("", "_repaired_labels")); acc = lambda r: r["count"] > r["mirror"] and r["count"] >= P["competition"]["0.01"]["threshold"]
GROUND_11 = 2573.5 - (739 + 784) / 2; out = dict(wrong=[], shift={}, mirror_wins=[]); cache = {}


def flight(fl):
    if fl not in cache:
        A = {r["i"]: r for p in glob.glob(f"c26_{fl}_part*of*.json") for r in json.load(open(p))["records"]}; B = {r["i"]: r for r in json.load(open(f"c27_visloc_{fl}.json"))["records"]}; gm, b = V.load_map(fl); T = V.table(fl)
        cache[fl] = ({i: c27.final(A[i], B.get(i)) for i in A}, np.asarray(V.truth(fl, list(range(len(T))), gm, b), float), T)
    return cache[fl]


F, G, T = flight("06"); at = lambda i, who="photo": np.array([F[i][who]["e"], F[i][who]["n"]]); far = lambda a, b: float(np.hypot(*(a - b)))
out["ground_rows"] = [dict(i=i, time=T[i]["date"][-8:], height=float(T[i]["height"])) for i in range(92, 98)]; out["air_height"] = float(np.median([float(T[i]["height"]) for i in range(98, 178)]))
sh = [(r["i"], far(at(r["i"]), G[r["i"] + 6])) for r in P["per_photo"] if r["flight"] == "06" and acc(r) and 92 <= r["i"] < 178]; own = [far(at(r["i"]), G[r["i"]]) for r in P["per_photo"] if r["flight"] == "06" and acc(r) and not 92 <= r["i"] < 184]
out["shift"] = dict(n=len(sh), max=max(x for _, x in sh), median=float(np.median([x for _, x in sh])), first=sh[0], others=len(own), others_max=max(own), steps_178_184=[far(at(i), at(i + 1)) for i in range(178, 184)], steps_logged=[float(np.median([far(G[i], G[i + 1]) for i in range(98, 177)]))])
for r in P["per_photo"]:
    if acc(r) and r["two"] >= 100:
        F, G, T = flight(r["flight"]); i = r["i"]; e = dict(flight=r["flight"], i=i, error=r["two"], count=r["count"], mirror=r["mirror"])
        if r["flight"] == "06" and 92 <= i < 178 and far(at(i), G[i + 6]) < 100:
            e["cause"] = "shift"
        elif r["flight"] == "06" and 178 <= i < 184:
            e["cause"] = "no row"
        elif r["flight"] == "11":
            tilt = math.radians(math.hypot(float(T[i]["Omega"]), float(T[i]["Kappa"]))); e["predicted"] = (float(T[i]["height"]) - GROUND_11) * math.tan(tilt); e["tilt"] = math.degrees(tilt); e["cause"] = "tilt" if abs(e["predicted"] - r["two"]) < 100 else "place"
        else:
            e["cause"] = "place"; e["offset"] = [float(v) for v in at(i) - G[i]]
        out["wrong"].append(e)
out["causes"] = {c: sum(e["cause"] == c for e in out["wrong"]) for c in ("shift", "no row", "tilt", "place")}; place = {(e["flight"], e["i"]) for e in out["wrong"] if e["cause"] == "place"}
for r in P["per_photo"]:
    if r["mirror"] >= max(r["count"], 8):
        F, G, T = flight(r["flight"]); out["mirror_wins"].append(dict(flight=r["flight"], i=r["i"], count=r["mirror"], from_own_place=far(at(r["i"], "mirror"), G[r["i"]])))
A = [r for r in P["per_photo"] if acc(r)]; B = {}
for r in A:
    B.setdefault(r["flight"], {}).setdefault(r["block"], []).append((r["flight"], r["i"]) in place)
rng = np.random.default_rng(32); B = {f: list(b.values()) for f, b in B.items()}; s = [np.mean([x for b in B.values() for k in rng.integers(0, len(b), len(b)) for x in b[k]]) for _ in range(2000)]
out["wrong_place_share"] = [len(place) / len(A), *(float(v) for v in np.percentile(s, [2.5, 97.5]))]; out["estimate"] = (1 + len(out["mirror_wins"])) / len(A); out["accepted"] = len(A)
out["registered_mirrors"] = sum(r["mirror"] > 0 for r in P["per_photo"]); json.dump(out, open("c32_after.json", "w"), indent=1); print(json.dumps({k: v for k, v in out.items() if k != "wrong"}, indent=1)); print([e for e in out["wrong"] if e["cause"] != "shift"])
