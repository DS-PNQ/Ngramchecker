"""After the fact, descriptive: are the confident answers that count as wrong on UAV-VisLoc wrong, or are the logged positions?

For every photo that registered in C26 (count >= 8) and every confident self-fix of C22 on flight 06, the row of the flight's table is
sought, within 15 rows of the photo's own, whose logged position lies nearest to the place found. If the table is right the best row is
the photo's own. A stretch of photos whose best row is always the same number of rows away is a stretch of shifted labels.
Reads the committed outputs; needs UAV-VisLoc's tables and maps (VISLOC_ZERO). Run inside proto/c26/   -> c26_labels.json"""
import json, glob, os
import numpy as np
import visloc_zero as V

W, FLOOR, N = 15, 8, 100.0
BLOCK, SHIFT = (98, 183), 6                                     # flight 06: the photos taken 10:43:23 to 10:48:25, between two pauses; read off the rows below


def load(f):
    if os.path.exists(f"c26_{f}.json"):
        return json.load(open(f"c26_{f}.json"))["records"]
    return sorted((r for p in sorted(glob.glob(f"c26_{f}_part*of*.json")) for r in json.load(open(p))["records"]), key=lambda r: r["i"])


def best(P, i, x):
    """(rows from the photo's own row to the one logged nearest to x, distance to the own row's position, distance to the best row's)"""
    d = np.hypot(P[:, 0] - x[0], P[:, 1] - x[1]); w = np.arange(max(0, i - W), min(len(P), i + W + 1)); j = int(w[d[w].argmin()]); return j - i, round(float(d[i]), 1), round(float(d[j]), 1)


out = dict(registered={}, wrong_as_logged=[], shifted={}); num = den = up = 0
for fl in V.FLIGHTS:
    gm, b = V.load_map(fl); t = V.table(fl); P = np.asarray(V.truth(fl, range(len(t)), gm, b), float); rec = load(fl); rows = []
    for r in rec:
        a = r["photo"]["answer"]; g = P[r["i"]]; inside = 100 <= g[0] <= gm.width_m - 100 and 100 <= g[1] <= gm.height_m - 100; e = float(np.hypot(a["e"] - g[0], a["n"] - g[1]))
        if a["count"] >= FLOOR:
            rows.append(dict(row=r["i"], count=a["count"], **dict(zip(("shift", "error_own_row", "error_best_row"), best(P, r["i"], (a["e"], a["n"]))))))
        if inside:
            den += 1; num += e < N; i = r["i"]
            if fl == "06" and BLOCK[0] <= i <= BLOCK[1] - SHIFT:
                e = float(np.hypot(a["e"] - P[i + SHIFT][0], a["n"] - P[i + SHIFT][1])); out["shifted"][str(i)] = dict(count=a["count"], error_as_logged=round(float(np.hypot(a["e"] - g[0], a["n"] - g[1])), 1), error_six_rows_on=round(e, 1))
            up += e < N
    out["registered"][fl] = rows; out["wrong_as_logged"] += [dict(flight=fl, **x) for x in rows if x["error_own_row"] >= N]
    if fl == "06":
        s = json.load(open("../c22/c22_selfcal_06.json"))["selffixes"]; out["c22_selffixes_06"] = [dict(row=int(k), inliers=v[2], **dict(zip(("shift", "error_own_row", "error_best_row"), best(P, int(k), v[:2])))) for k, v in s.items()]
        out["block_06"] = dict(rows=BLOCK, shift=SHIFT, time=[t[i]["date"] for i in BLOCK], of=len(t), metres=[round(float(np.hypot(*(P[i + SHIFT] - P[i]))), 1) for i in range(BLOCK[0], BLOCK[1] - SHIFT + 1)])
f = [x for x in out["registered"]["06"] + out["c22_selffixes_06"]]; ib = [x for x in f if BLOCK[0] <= x["row"] <= BLOCK[1]]; ob = [x for x in f if x not in ib]
out["summary"] = dict(answerable=den, right_as_logged=int(num), right_with_shifted_rows=int(up), registered=sum(len(v) for v in out["registered"].values()), wrong_as_logged=len(out["wrong_as_logged"]), wrong_with_best_row=sum(x["error_best_row"] >= N for v in out["registered"].values() for x in v),
                      c22_within_50_as_logged=sum(x["error_own_row"] <= 50 for x in out["c22_selffixes_06"]), c22_within_50_best_row=sum(x["error_best_row"] <= 50 for x in out["c22_selffixes_06"]), c22=len(out["c22_selffixes_06"]),
                      in_block=dict(n=len(ib), rows=sorted({x["row"] for x in ib}), shifts=sorted({x["shift"] for x in ib}), error_best_row_max=max(x["error_best_row"] for x in ib), error_own_row=[min(x["error_own_row"] for x in ib), max(x["error_own_row"] for x in ib)]),
                      outside_block=dict(n=len(ob), rows_before=max(x["row"] for x in ob if x["row"] < BLOCK[0]), rows_after=min(x["row"] for x in ob if x["row"] > BLOCK[1]), shifts=sorted({x["shift"] for x in ob}), error_own_row_max=max(x["error_own_row"] for x in ob)),
                      other_flights={k: dict(n=len(v), nonzero_shifts=[x["shift"] for x in v if x["shift"]], error_own_row_max=max(x["error_own_row"] for x in v)) for k, v in out["registered"].items() if k != "06"})
json.dump(out, open("c26_labels.json", "w"), indent=1); print(json.dumps(dict(out["summary"], shifted=out["shifted"], c22=out["c22_selffixes_06"]), indent=1)); m = out["block_06"]["metres"]; print("six rows are", min(m), "to", max(m), "m, median", np.median(m))
