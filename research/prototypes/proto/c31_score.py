"""C31 scoring (research/prereg_c31.md). The only script of C31 that reads positions. Run once per part, after the part's runs are complete.

  c31_score.py stress       H1-H4: photos off the map, three matchers without a gate or a minimum count, old maps
  c31_score.py baselines    H5: two trained descriptors beside the token search
  c31_score.py xian         H6: all 943 photos of the unseen-city test (run it in the directory of those runs)
  -> c31_{part}_results.json.  VISLOC_ZERO names the directory of UAV-VisLoc; with the repaired table of flight 06 set LABELS=repaired"""
import glob, json, os, sys
import numpy as np
import c25, c27, c31

PART, LABELS = sys.argv[1], os.environ.get("LABELS", "published"); P = os.path.dirname(os.path.abspath(__file__)); NB, SEED, EDGE, NEAR, RIGHT = 10000, 31, 100.0, 100.0, 160.0; DEV = "2023-03-16-16-58-43"
load = lambda f: json.load(open(f)); nan = float("nan")


def boot(num, den, bl):
    """[ratio of the sums of num and den, lower and upper end of its 95 % interval], resampling the blocks bl"""
    num, den = np.asarray(num, float), np.asarray(den, float); u = np.concatenate(bl); a, b = (np.array([x[k].sum() for k in bl]) for x in (num, den))
    if not den[u].sum():
        return [nan] * 3
    i = np.random.default_rng(SEED).integers(0, len(bl), (NB, len(bl))); B = b[i].sum(1); r = a[i].sum(1)[B > 0] / B[B > 0]; return [float(num[u].sum() / den[u].sum()), float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))]


def compete(x, d, q, least=0.0):
    """c25.compete for any scores and without the minimum of 8: (threshold or None, accepted, mirror images that win at the threshold)"""
    x, d = np.asarray(x, float), np.asarray(d, float); win = x > d
    for t in np.unique(np.maximum(x, d)):
        if t > least:
            acc = win & (x >= t); D = int((~win & (d >= t)).sum())
            if acc.any() and 1 + D <= q * acc.sum():
                return float(t), acc, D
    return None, np.zeros(len(x), bool), 0


def blocks(group, size):
    """consecutive photos of one group in blocks"""
    g = np.array(group); return [a[i:i + s] for k, s in dict(zip(group, size)).items() for a in [np.flatnonzero(g == k)] for i in range(0, len(a), s)]


SHORT = dict(aerialvl="avl", visloc="vis", xian="xian")          # keys on the map "avl:...", off the map "avl-..."
margin = lambda c: float(c[0][4] - c[1][4]) if len(c) > 1 else 0.0
err = lambda e, n, g: float("inf") if e is None or g is None else float(np.hypot(e - g[0], n - g[1]))


def records(pattern, one=None):
    f = sorted(glob.glob(pattern)) or ([one] if one else []); assert f, pattern; d = [load(p) for p in f]; assert len(f) == 1 or len(f) == d[0]["part"][1], (pattern, len(f)); return sorted((r for x in d for r in x["records"]), key=lambda r: r["i"])


def rows(where, key, R, G, size, more=None, inside=None):
    """one row per photo of a first pass: search and plain registrations of both copies, and their errors (inf off the map)"""
    out = []
    for j, r in enumerate(R):
        g = None if G is None else G[j]; o = dict(where=where, key=key, i=r["i"], size=size, answerable=bool(inside[j]) if inside is not None else False)
        for c in ("photo", "mirror"):
            b = r[c]["cands"][0]; o[c] = dict(margin=margin(r[c]["cands"]), score=float(b[4]), search_error=err(b[0], b[1], g), count=r[c]["answer"]["count"], error=err(r[c]["answer"]["e"], r[c]["answer"]["n"], g))
            t = [dict(plain=x["plain"]) if "plain" in x else dict(plain=dict(lightglue=x["r1"], **{m: y[m] for m in ("mnn", "sift")})) for x, y in zip(r[c]["tried"], more[j][c] if more else r[c]["tried"])]
            if more:
                assert more[j]["i"] == r["i"] and [y["rank"] for y in more[j][c]] == [x["rank"] for x in r[c]["tried"]], (key, r["i"])
            for m in c31.PLAIN:
                n, e, k = c31.plain_answer(t, m); o[c][m] = n; o[c][m + "_error"] = err(e, k, g)
        out.append(o)
    return out


def inside(gm, g):
    return (g[:, 0] >= EDGE) & (g[:, 0] <= gm.width_m - EDGE) & (g[:, 1] >= EDGE) & (g[:, 1] <= gm.height_m - EDGE)


def on_map(sets=("aerialvl", "visloc", "xian")):
    import aerialvl as A, visloc_zero as V, xian as X
    o = []
    for s in sets:
        for k in [x for x in A.sequences() if x != DEV] if s == "aerialvl" else V.FLIGHTS if s == "visloc" else X.FLIGHTS:
            R = records(f"{P}/{dict(aerialvl='c25/c25', visloc='c26/c26', xian='c28/c26')[s]}_{k}_part*of*.json", f"{P}/{dict(aerialvl='c25/c25', visloc='c26/c26', xian='c28/c26')[s]}_{k}.json"); i = [r["i"] for r in R]
            gm, fr = A.load_map(cache="cache/aerialvl_map1_080.npz") if s == "aerialvl" else (V if s == "visloc" else X).load_map(k); G = np.asarray(A.truth(k, i, fr) if s == "aerialvl" else (V if s == "visloc" else X).truth(k, i, gm, fr), float)
            o += rows(s, f"{SHORT[s]}:{k}", R, G, 10 if s == "xian" else 5, records(f"c31_plain_{s}_{k}_part*of*.json", f"c31_plain_{s}_{k}.json"), inside(gm, G))
    return o


def off_map():
    import offmap as O
    return [x for k in O.FLIGHTS for x in rows("off", k, records(f"c26_{k}_part*of*.json", f"c26_{k}.json"), None, 10 if k.startswith("xian-") else 5)]


def old_maps():
    import austin as T
    o = []
    for k in T.FLIGHTS:
        R = records(f"c26_{k}_part*of*.json", f"c26_{k}.json"); gm, fr = T.load_map(k); i = [r["i"] for r in R]; G = np.asarray(T.truth(k, i, gm, fr), float); a = rows(k.split("-")[0], k, R, G, 4, None, inside(gm, G)); d = load(f"c27_visloc_{k}.json"); assert d["complete"]; r2 = {r["i"]: r for r in d["records"]}
        for x, r, g in zip(a, R, G):
            f = c27.final(r, r2.get(r["i"]))
            for c in ("photo", "mirror"):
                x[c].update(final=f[c]["count"], final_error=err(f[c]["e"], f[c]["n"], g))
            x["width"] = d["width"]
        o += a
    return o


def judge(R, stat, wrong, q, least=0.0):
    """the competition on statistic `stat` at target q: what it accepts, what it estimates and what is true"""
    x, d = (np.array([r[c][stat] for r in R], float) for c in ("photo", "mirror")); w = np.array([wrong(r) for r in R]); t, acc, D = compete(x, d, q, least); bl = blocks([r["key"] for r in R], [r["size"] for r in R]); n = int(acc.sum())
    return dict(q=q, threshold=t, accepted=n, wrong=int((acc & w).sum()), decoy_wins=D, estimate=(1 + D) / n if n else None, true=boot(acc & w, acc, bl) if n else None), acc


def everything(R, stat, wrong, least):
    """accept every photo whose statistic is at least `least`, whatever its mirror image does"""
    x = np.array([r["photo"][stat] for r in R], float); a = x >= least; w = np.array([wrong(r) for r in R]); return dict(least=least, accepted=int(a.sum()), wrong=int((a & w).sum()), true=boot(a & w, a, blocks([r["key"] for r in R], [r["size"] for r in R])))


def fair(R, stat, pick):
    """of the photos picked: how many beat, equal and lose to their mirror image, and the share that beats it"""
    S = [r for r in R if pick(r)]; x, d = (np.array([r[c][stat] for r in S], float) for c in ("photo", "mirror")); b = blocks([r["key"] for r in S], [r["size"] for r in S]); return dict(n=len(S), beat=int((x > d).sum()), equal=int((x == d).sum()), lose=int((x < d).sum()), share=boot(x > d, np.ones(len(S)), b))


def stress():
    ON, OFF, OLD = on_map(), off_map(), old_maps(); past = [r for r in OLD if r["where"] != "mapbox"]; MIX = ON + OFF; out = dict(photos=dict(on=len(ON), off=len(OFF), old=len(past), mapbox=len(OLD) - len(past)), labels=LABELS); bad = lambda k, lim: lambda r: not r["photo"][k] < lim
    # H1, the assumption where every answer is wrong
    h = fair(OFF, "margin", lambda r: True); out["H1"] = dict(h, holds=bool(h["share"][2] < 0.55), by_source={s: fair(OFF, "margin", lambda r: r["key"].startswith(s))["share"] for s in ("avl-", "vis-", "xian-")}, score=fair(OFF, "score", lambda r: True), counts={m: fair(OFF, m, lambda r: True) for m in ("count",) + c31.PLAIN}, largest={m: [max(r[c][m] for r in OFF) for c in ("photo", "mirror")] for m in ("count",) + c31.PLAIN})
    # H2, plain registration, on the map and off it
    H = {}
    for m in c31.PLAIN:
        w = bad(m + "_error", NEAR); a = judge(MIX, m, w, 0.05)[0]; e = everything(MIX, m, w, 1); H[m] = dict(competition=a, all_registrations=e, holds=bool(a["accepted"] >= 20 and a["true"][1] <= 0.05 and e["true"][1] > 0.05), fixed={str(t): everything(MIX, m, w, t) for t in (4, 6, 8, 10, 15, 20)}, other_q={str(q): judge(MIX, m, w, q)[0] for q in (0.01, 0.02, 0.1, 0.2)},
                                                                                              right=int(sum(not w(r) for r in ON)), old_maps=dict(competition=judge(past, m, w, 0.05)[0], fixed={str(t): everything(past, m, w, t) for t in (4, 6, 8, 10, 15, 20)}, right=int(sum(not w(r) for r in past))))
    out["H2"] = dict(matchers=H, holds=all(H[m]["holds"] for m in H))
    # H3, the search alone
    w = bad("search_error", RIGHT); Q = (0.05, 0.1, 0.2, 0.3); C = {n: {str(q): judge(R, "margin", w, q)[0] for q in Q} for n, R in (("mixture", MIX), ("old maps", past))}; ok = [v for c in C.values() for v in c.values() if v["accepted"] >= 20]
    out["H3"] = dict(cells=C, wrong={n: [int(sum(map(w, R))), len(R)] for n, R in (("mixture", MIX), ("old maps", past), ("on the map", ON))}, tested=len(ok), holds=bool(ok and all(v["true"][1] <= v["q"] for v in ok)), wrong_against_mirror={n: fair(R, "margin", w) for n, R in (("on the map", ON), ("old maps", past))})
    # H4, the whole method on old maps
    w = bad("final_error", NEAR); a, acc = judge(past, "final", w, 0.01, 7.0); out["H4"] = dict(a, holds=bool(a["accepted"] > 0 and a["wrong"] <= 0.01 * a["accepted"]), other_q={str(q): judge(past, "final", w, q, 7.0)[0] for q in (0.05, 0.1)}, largest_wrong=max([r["photo"]["final"] for r in past if w(r)] + [0]), largest_mirror=max(r["mirror"]["final"] for r in past))
    y = {}
    for m in dict.fromkeys(r["where"] for r in OLD):
        S = [r for r in OLD if r["where"] == m]; A_ = np.array([r["answerable"] for r in S]); b = [x[A_[x]] for x in blocks([r["key"] for r in S], [r["size"] for r in S])]; b = [x for x in b if len(x)]; f = lambda k, lim: boot([r["photo"][k] < lim for r in S], np.ones(len(S)), b)
        y[m] = dict(photos=len(S), answerable=int(A_.sum()), widths={r["key"]: r["width"] for r in S}, one_pass=f("error", NEAR), two_passes=f("final_error", NEAR), search=f("search_error", RIGHT), registered=int(sum(r["photo"]["final"] >= 8 for r in S)), registered_wrong=int(sum(r["photo"]["final"] >= 8 and w(r) for r in S)), accepted=int(sum(a for a, r in zip(acc, past) if r["where"] == m)), median_error=float(np.median([r["photo"]["final_error"] for r in S if r["photo"]["final_error"] < NEAR] or [nan])))
    out["maps"] = y
    # other ways to judge an answer, without a hypothesis: the same photo in another city as the decoy, thresholds learned from labels
    twin = {(r["key"], r["i"]): r for r in OFF}; S = [dict(r, mirror=twin[(r["key"].replace(":", "-", 1), r["i"])]["photo"]) for r in ON]; w = bad("search_error", RIGHT)
    out["other_city_decoy"] = dict(wrong_against_mirror=fair(ON, "margin", w), wrong_against_other_city=fair(S, "margin", w), by_set={s: dict(mirror=fair([r for r in ON if r["where"] == s], "margin", w)["share"], other_city=fair([r for r in S if r["where"] == s], "margin", w)["share"]) for s in SHORT}, mirror={str(q): judge(ON, "margin", w, q)[0] for q in Q}, other_city={str(q): judge(S, "margin", w, q)[0] for q in Q}, counts={m: {n: judge(R, m, bad(m + "_error", NEAR), 0.05)[0] for n, R in (("mirror", ON), ("other_city", S))} for m in c31.PLAIN})
    L = {}
    for m in c31.PLAIN + ("margin",):
        k, lim = (m + "_error", NEAR) if m != "margin" else ("search_error", RIGHT); w = bad(k, lim); src = [r for r in MIX if r["key"].startswith("avl")]; x = np.array([r["photo"][m] for r in src], float); wr = np.array([w(r) for r in src]); t = next((float(t) for t in np.unique(x) if t > 0 and 1 + (wr & (x >= t)).sum() <= 0.05 * (x >= t).sum()), None)
        L[m] = dict(threshold=t, applied={n: (dict(learned=everything(R, m, w, t) if t is not None else None, competition=judge(R, m, w, 0.05)[0])) for n, R in (("UAV-VisLoc", [r for r in MIX if r["key"].startswith("vis")]), ("XIAN-VisLoc", [r for r in MIX if r["key"].startswith("xian")]), ("old maps", past))})
    out["threshold_from_labels_of_aerialvl"] = L; out["rows"] = MIX + OLD; return out


def baselines():
    import aerialvl as A, visloc_zero as V
    out = {}
    for s in ("aerialvl", "visloc"):
        E, ok, group = {}, [], []
        for k in [x for x in A.sequences() if x != DEV] if s == "aerialvl" else V.FLIGHTS:
            R = records(f"{P}/{dict(aerialvl='c25/c25', visloc='c26/c26')[s]}_{k}_part*of*.json", f"{P}/{dict(aerialvl='c25/c25', visloc='c26/c26')[s]}_{k}.json"); i = [r["i"] for r in R]; gm, fr = A.load_map(cache="cache/aerialvl_map1_080.npz") if s == "aerialvl" else V.load_map(k); G = np.asarray(A.truth(k, i, fr) if s == "aerialvl" else V.truth(k, i, gm, fr), float)
            d2 = load(f"{P}/c27/c27_{s}_{k}.json"); r2 = {r["i"]: r for r in d2["records"]}; C = {"token": [r2.get(r["i"], r)["photo"]["cands"] for r in R]}
            for m in ("game4loc", "megaloc"):
                d = load(f"c31_{m}_{s}_{k}.json"); assert d["width"] == d2["width"] and [r["i"] for r in d["records"]] == i, (m, k); C.update({f"{m}, {v}": [r["cands"][v] for r in d["records"]] for v in ("raw", "own")})
            for a, c in C.items():
                E.setdefault(a, []).extend(([err(x[0], x[1], g) for x in p] + [np.inf] * 5)[:5] for p, g in zip(c, G))
            ok += list(inside(gm, G)); group += [k] * len(i)
        ok = np.array(ok); b = [x[ok[x]] for x in blocks(group, [5] * len(group))]; b = [x for x in b if len(x)]; hit = lambda a, n: (np.array(E[a])[:, :n] < RIGHT).any(1).astype(float); one = np.ones(len(ok))
        out[s] = dict(answerable=int(ok.sum()), right_place={a: {str(n): boot(hit(a, n), one, b) for n in (1, 5)} for a in E}, token_minus={a: {str(n): boot(hit("token", n) - hit(a, n), one, b) for n in (1, 5)} for a in E if a != "token"})
    out["H5"] = dict(holds=all(out[s]["token_minus"][f"{m}, raw"]["1"][1] > 0 for s in ("aerialvl", "visloc") for m in ("game4loc", "megaloc")), labels=LABELS); return out


def xian_all():
    import xian as X
    e1, e2, x, d, group, per = [], [], [], [], [], {}
    for k in X.FLIGHTS:
        R = records(f"c26_{k}.json"); assert len(R) == len(X.table(k)); gm, b = X.load_map(k); i = [r["i"] for r in R]; G = np.asarray(X.truth(k, i, gm, b), float); assert inside(gm, G).all(); q = load(f"c27_visloc_{k}.json"); assert q["complete"]; r2 = {r["i"]: r for r in q["records"]}
        for r, g in zip(R, G):
            f = c27.final(r, r2.get(r["i"])); e1.append(err(r["photo"]["answer"]["e"], r["photo"]["answer"]["n"], g)); e2.append(err(f["photo"]["e"], f["photo"]["n"], g)); x.append(f["photo"]["count"]); d.append(f["mirror"]["count"])
        group += [k] * len(i); per[k] = dict(photos=len(i), width=q["width"], votes=q["voters"], again=len(r2))
    e1, e2 = np.array(e1), np.array(e2); b = blocks(group, [47] * len(group)); one = np.ones(len(e1)); t, acc = c25.compete(x, d, 0.01); m = boot(e2, one, b)      # 47 of all photos span what 10 of C28's do
    return dict(photos=len(e1), flights=per, one_pass=boot(e1 < NEAR, one, b), two_passes=boot(e2 < NEAR, one, b), mean_one_pass=boot(e1, one, b), mean_two_passes=m, median=float(np.median(e2)), H6=dict(holds=bool(m[2] < 285.0)), accepted=int(acc.sum()), accepted_wrong=int((acc & (e2 >= NEAR)).sum()), threshold=t, misses=[[g, float(a)] for g, a in zip(group, e2) if a >= NEAR], errors=[float(v) for v in e2], counts=list(map(int, x)), mirror=list(map(int, d)))


if __name__ == "__main__":
    out = dict(stress=stress, baselines=baselines, xian=xian_all)[PART](); f = f"c31_{PART}_results" + ("_repaired_labels" if LABELS == "repaired" else "") + ".json"; json.dump(out, open(f, "w"), indent=1); print(json.dumps({k: v for k, v in out.items() if k not in ("rows", "errors", "counts", "mirror")}, indent=1))
