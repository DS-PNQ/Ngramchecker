"""C27, descriptive analysis after the fact (no hypothesis; run after c27_score.py): which photos the second pass gains and loses, where
the remaining misses come from, and whether a registration ever passed at a wrong place. Takes the errors and decisions from the scoring
script's output and reads the positions only to tell right candidates from wrong ones.
usage: c27_after.py aerialvl|visloc   -> c27_{set}_after.json   (XIAN-VisLoc: c28.py c27_after.py visloc, in C28's directory)"""
import sys, json, glob
import numpy as np
import c27

SET = sys.argv[1]; S = json.load(open(f"c27_{SET}_results.json")); P = S["per_photo"]; near = 160.0
if SET == "aerialvl":
    import aerialvl as A
    gm, frame = A.load_map(cache="cache/aerialvl_map1_080.npz"); first = lambda k: [f"c25_{k}.json"]; truth = lambda k, i: A.truth(k, i, frame)
else:
    import visloc_zero as V
    first = lambda k: sorted(glob.glob(f"c26_{k}_part*of*.json")) or [f"c26_{k}.json"]

    def truth(k, i):
        g, b = V.load_map(k); return V.truth(k, i, g, b)


row = {(p["flight"], p["i"]): p for p in P}; five, reg = {}, {(w, a): [] for w in ("photo", "mirror") for a in ("own place", "elsewhere")}; votes = []
for k in dict.fromkeys(p["flight"] for p in P):
    r1 = sorted((r for f in first(k) for r in json.load(open(f))["records"]), key=lambda r: r["i"]); r2 = {r["i"]: r for r in json.load(open(f"c27_{SET}_{k}.json"))["records"]}; L = S["per_flight"][k]["width"]
    votes += [abs(np.log(w / L)) for _, w in c27.votes(r1) if L]
    for r, t in zip(r1, truth(k, [r["i"] for r in r1])):
        d = lambda c: float(np.hypot(c[0] - t[0], c[1] - t[1])); last = r2.get(r["i"], r); five[(k, r["i"])] = any(d(c) < near for c in last["photo"]["cands"][:5]); far = lambda x, c: d(x["r2"] or x["r1"] or c) >= near and d(c) >= near
        for q in [r] + ([r2[r["i"]]] if r["i"] in r2 else []):
            for w in ("photo", "mirror"):
                for x in q[w]["tried"]:
                    reg[(w, "elsewhere" if far(x, q[w]["cands"][x["rank"]]) else "own place")].append(x["count"])          # elsewhere: neither the candidate nor the registered position is near
ok = [p for p in P if p["answerable"]]; right = lambda p: p["error"] < 100; right1 = lambda p: p["first_error"] < 100; t1, t = S["first_pass"]["threshold"], S["final"]["threshold"]
acc1 = {k: bool(t1 and p["first_count"] >= t1 and p["first_count"] > p["first_mirror"]) for k, p in row.items()}; brief = lambda v: [dict(flight=p["flight"], i=p["i"], error=p["error"], first_error=p["first_error"], count=p["count"], accepted=p["accepted"]) for p in v]
gain, loss, miss = [p for p in ok if right(p) and not right1(p)], [p for p in ok if right1(p) and not right(p)], [p for p in ok if not right(p)]; key = lambda p: (p["flight"], p["i"]); assert (len(gain), len(loss)) == (S["gained"], S["lost"]) and sum(acc1.values()) == S["first_pass"]["accepted"]
out = dict(set=SET, photos=len(P), answerable=len(ok), gained=dict(photos=len(gain), registered=sum(p["count"] > 0 for p in gain), accepted=sum(p["accepted"] for p in gain), largest_error=max((p["error"] for p in gain), default=None), list=brief(gain)),
           lost=dict(photos=len(loss), registered=sum(p["count"] > 0 for p in loss), accepted_before=sum(acc1[key(p)] for p in loss), list=brief(loss)),
           acceptance=dict(first=sum(acc1.values()), final=S["final"]["accepted"], newly=sum(p["accepted"] and not acc1[key(p)] for p in P), no_longer=sum(acc1[key(p)] and not p["accepted"] for p in P), right_not_accepted=sum(right(p) and not p["accepted"] for p in ok)),
           misses=dict(total=len(miss), right_place_not_found=sum(not five[key(p)] for p in miss), found_not_registered=sum(five[key(p)] for p in miss)),
           registrations={f"{w}, {a}": dict(tried=len(v), passed=sum(c > 0 for c in v), largest=max(v, default=0)) for (w, a), v in reg.items()},
           votes=dict(n=len(votes), within_2_percent=float(np.mean(np.array(votes) < np.log(1.02))), within_5_percent=float(np.mean(np.array(votes) < np.log(1.05))), widths=[S["per_flight"][k]["width"] for k in S["per_flight"]]))
json.dump(out, open(f"c27_{SET}_after.json", "w"), indent=1); print(json.dumps({k: ({a: b for a, b in v.items() if a != "list"} if isinstance(v, dict) else v) for k, v in out.items()}, indent=1))
