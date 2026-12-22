"""C32 scoring (research/prereg_c32.md): every photo of the seven UAV-VisLoc flights after one and two passes. Run once with the table as published and
once with the repaired one (LABELS=repaired, VISLOC_ZERO=directory of fix_labels_06.py).   -> c32_results[_repaired_labels].json"""
import glob, json, os
import numpy as np
import c25, c27, visloc_full as V

LABELS = os.environ.get("LABELS", "published"); P = os.path.dirname(os.path.abspath(__file__)); NB, SEED, EDGE, NEAR = 10000, 32, 100.0, 100.0; load = lambda f: json.load(open(f)); rng = np.random.default_rng(SEED); rows, widths = [], {}
for fl in V.FLIGHTS:
    f = sorted(glob.glob(f"c26_{fl}_part*of*.json")) or [f"c26_{fl}.json"]; d = [load(p) for p in f]; assert all(x["complete"] for x in d) and (len(f) == 1 or len(f) == d[0]["part"][1]), fl
    R = sorted((r for x in d for r in x["records"]), key=lambda r: r["i"]); i = [r["i"] for r in R]; assert i == V.frames(fl), fl; s = load(f"c27_visloc_{fl}.json"); assert s["complete"]; r2 = {r["i"]: r for r in s["records"]}; widths[fl] = [s["width"], s["group"], s["voters"], len(r2)]
    gm, b = V.load_map(fl); G = np.asarray(V.truth(fl, i, gm, b), float); inside = (G[:, 0] >= EDGE) & (G[:, 0] <= gm.width_m - EDGE) & (G[:, 1] >= EDGE) & (G[:, 1] <= gm.height_m - EDGE); size = max(1, round(5 * len(i) / 36))
    for j, r in enumerate(R):
        a, e = c27.final(r, r2.get(r["i"])), {}
        for k, x in (("one", r["photo"]["answer"]), ("two", a["photo"])):
            e[k] = float(np.hypot(x["e"] - G[j, 0], x["n"] - G[j, 1]))
        rows.append(dict(flight=fl, i=r["i"], inside=bool(inside[j]), block=f"{fl}:{j // size}", one=e["one"], two=e["two"], count=a["photo"]["count"], mirror=a["mirror"]["count"], count_one=r["photo"]["answer"]["count"], mirror_one=r["mirror"]["answer"]["count"]))


def interval(stat, R):
    """stat(rows) with its 95 % interval; blocks of consecutive photos are drawn within each flight"""
    B = {}
    for r in R:
        B.setdefault(r["flight"], {}).setdefault(r["block"], []).append(r)
    B = {f: list(b.values()) for f, b in B.items()}; s = []
    for _ in range(NB if len(R) < 1000 else 2000):
        s.append(stat([r for b in B.values() for k in rng.integers(0, len(b), len(b)) for r in b[k]]))
    return [float(stat(R)), *(float(v) for v in np.nanpercentile(s, [2.5, 97.5]))]


def average(value):
    """the mean over flights of the mean of value over the flight's photos"""
    def f(R):
        g = {}
        for r in R:
            g.setdefault(r["flight"], []).append(value(r))
        return np.mean([np.mean(v) for v in g.values()])
    return f


IN = [r for r in rows if r["inside"]]; near = lambda k: (lambda r: float(r[k] < NEAR)); share, first, gain = interval(average(near("two")), IN), interval(average(near("one")), IN), interval(average(lambda r: (r["two"] < NEAR) - float(r["one"] < NEAR)), IN)
Q = {}
for q in (0.01, 0.05):
    t, acc = c25.compete([r["count"] for r in rows], [r["mirror"] for r in rows], q); A = [r for r, a in zip(rows, acc) if a]; Q[str(q)] = dict(threshold=t, accepted=len(A), wrong=sum(r["two"] >= NEAR for r in A), decoy_wins=sum(r["mirror"] >= max(r["count"], t or 1e9) for r in rows), share=interval(lambda R: np.mean([r["two"] >= NEAR for r in R]), A) if A else None, by_flight={f: [sum(r["flight"] == f for r in A), sum(r["flight"] == f and r["two"] >= NEAR for r in A)] for f in V.FLIGHTS})
t, acc = c25.compete([r["count"] for r in rows], [r["mirror"] for r in rows], 0.01); stretch = [r for r, a in zip(rows, acc) if a and r["flight"] == "06" and 98 <= r["i"] < 178]      # rows 178 to 183 have no true position in the table
new = [r for r in stretch if r["i"] not in V.pick(344)]; old = {(r["flight"], r["i"]): r for r in rows if r["i"] in V.pick(len(V.table(r["flight"])))}; ref = {(p["flight"], p["i"]): p for p in load(f"{P}/c27/c27_visloc_results{'_repaired_labels' if LABELS == 'repaired' else ''}.json")["per_photo"]}; both = [k for k in old if k in ref and ref[k]["error"] is not None]
wrong = [r for r in rows if r["two"] >= NEAR]; W1 = [r for r in rows if r["one"] >= NEAR and max(r["count_one"], r["mirror_one"]) >= 8]; a = Q["0.01"]
out = dict(labels=LABELS, photos=len(rows), answerable=len(IN), widths=widths, one_pass=first, two_passes=share, gain=gain, pooled=interval(lambda R: np.mean([r["two"] < NEAR for r in R]), IN), per_flight={f: dict(photos=len(S), one=float(np.mean([r["one"] < NEAR for r in S])), two=float(np.mean([r["two"] < NEAR for r in S])), median=float(np.median([r["two"] for r in S]))) for f in V.FLIGHTS for S in [[r for r in IN if r["flight"] == f]]},
           H1=dict(holds=bool(share[1] > 0.60)), H2=dict(holds=bool(gain[1] > 0)), H3=dict(holds=bool(a["accepted"] >= 1000 and a["wrong"] <= 0.01 * a["accepted"])), competition=Q,
           H4=dict(accepted=len(new), within_100=sum(r["two"] < NEAR for r in new), holds=bool(len(new) >= 20 and sum(r["two"] < NEAR for r in new) >= 0.95 * len(new)), whole_stretch=[len(stretch), sum(r["two"] < NEAR for r in stretch)]),
           registrations_wrong_in_pass_one=dict(n=len(W1), photo_wins=sum(r["count_one"] > r["mirror_one"] for r in W1)), largest_wrong=max([r["count"] for r in wrong] + [0]), largest_mirror=max(r["mirror"] for r in rows), same_photos_as_c27=dict(n=len(both), now=sum(old[k]["two"] < NEAR for k in both), then=sum(ref[k]["error"] < NEAR for k in both)), per_photo=rows)
f = "c32_results" + ("_repaired_labels" if LABELS == "repaired" else "") + ".json"; json.dump(out, open(f, "w"), indent=1); print(json.dumps({k: v for k, v in out.items() if k != "per_photo"}, indent=1))
