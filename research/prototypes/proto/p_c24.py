"""C24, zero-shot single-photo localization (research/prereg_c24.md): no training, no label, no heading, no position.

  null     development photos, mirrored: every match with the map is wrong by construction. Their pairs go through the
           two-stage registration without a threshold.                                  -> c24_null_{flight}.json
  control  the same photos not mirrored (scored against the truth afterwards, H3)        -> c24_control_{flight}.json
  eval     test photos, each once: the pairs are registered in order of their search score and the first whose two stages
           reach the threshold gives the position and heading (verified). If none does, the answer is unverified: the
           stage-1 position with most gated inliers if there is one, else the best pair's place.  -> c24_eval_{flight}_token.json
  decoy    eval on the mirrored test photos: every verified answer is a false one, seen without a label  -> c24_decoy_{flight}_token.json
  pairs    search only, for the baseline: C17's frozen descriptor (no adapter: there are no labels to train one), whitened
           global features of 280 m tiles every 80 m, crops of 250, 280 and 320 m.        -> c24_pairs_{flight}_global.json

usage: DATA=airlock:1003 [ARM=token|global] [PART=i/n] [LIMIT=n] p_c24.py MODE"""
import sys, os, json, time
import numpy as np, cv2, torch
torch.set_num_threads(int(os.environ.get("THREADS", "4"))); torch.set_grad_enabled(False)
import uavloc_utils as U, fine as F, c16, c17, c24_data, fastnms
fastnms.install()                                                      # same registrations, a quarter less time

mode = sys.argv[1]; ARM = os.environ.get("ARM", "token"); LIMIT = int(os.environ.get("LIMIT", "0")); pi, pn = (int(x) for x in os.environ.get("PART", "0/1").split("/"))
P = json.load(open(os.environ.get("C24_PARAMS", "c24_params.json"))); K = int(P["k_cand"]); RAD = float(P["radius"]); GATE = c16.OLD_GATE; GATE1 = c17.wide_gate(c16.OLD_GATE); SIGN = -1.0
MIRROR, TEST, DECIDE = mode in ("null", "decoy"), mode in ("eval", "decoy", "pairs"), mode in ("eval", "decoy"); assert mode in ("null", "control", "eval", "decoy", "pairs")
THR = int(P["thr"][os.environ["DATA"].split(":")[0]]) if DECIDE else None      # c24_freeze.py writes it; without it eval stops here
fl = c24_data.open_flight(os.environ["DATA"]); gm = fl.gm; items = (fl.test if TEST else fl.dev)[pi::pn]; items = items[:LIMIT] if LIMIT else items
if ARM == "token":
    import tokenfield as TF
    tf = TF.TokenField(gm, fl.raster)

    def search(im, alt, hfov, pitch, roll):
        return tf.search(im, alt, hfov, pitch, roll, K)
else:
    D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224); grid = U.RefGrid(gm, 280.0, 80.0)
    if not os.path.exists(fl.grid):
        np.save(fl.grid, grid.embed([D], 224))
    G_raw = np.load(fl.grid); mu, W = U.fit_whitening(G_raw, 0.5); Gd = U.apply_whitening(G_raw, mu, W)

    def search(im, alt, hfov, pitch, roll):
        m = 0
        for side in (250.0, 280.0, 320.0):
            m = m + D(np.stack([U.canonicalize_query(im, alt, h, side, 224, hfov, pitch, roll) for h in c17.HYP]))
        S = U.apply_whitening((m / np.linalg.norm(m, axis=1, keepdims=True)).astype(np.float32), mu, W) @ Gd.T
        return [(*grid.centers[c], float(c17.HYP[j]), float(S[j, c])) for c, j in c17.pairs(S, grid.centers, K, top_rot=1)[0]]

M = None if mode == "pairs" else F.Matcher("lightglue"); rec = []; t0 = time.time(); r5 = lambda r: None if r is None else [float(x) for x in r]
name = f"c24_{mode}_{fl.key}" + (f"_{ARM}" if TEST else "") + (f"_lim{LIMIT}" if LIMIT else "") + (f"_part{pi}of{pn}" if pn > 1 else "")
assert not os.path.exists(f"{name}.json"), "already run once"
for i, k in enumerate(items):
    im, alt, pitch, roll, hfov = fl.photo(k); t1 = time.time()
    if MIRROR:
        im, roll = cv2.flip(im, 1), -roll                             # a left-right mirror image turns the roll's sign, not the pitch's
    pr = search(fl.small(im), alt, hfov, pitch, roll); ts = time.time() - t1; tried = []; ans = None
    for rank, (e, n, h, s) in enumerate(pr if M else []):
        r = c17.two_stage_map(M, im, alt, h, hfov, gm, e, n, RAD, pitch, roll, GATE, SIGN, thr=THR, gate1=GATE1)
        tried.append(dict(rank=rank, r1=r5(r["r1"]), g1=r["g1"], h1=r["h1"], r2=r5(r["r2"]), g2=r["g2"], h2=r["h2"]))
        if DECIDE and min(r["g1"], r["g2"]) >= THR:
            ans = dict(e=float(r["r2"][0]), n=float(r["r2"][1]), heading=r["h2"], inliers=min(r["g1"], r["g2"]), rank=rank, verified=True); break
    if DECIDE and ans is None:
        b = max(tried, key=lambda t: t["g1"])                         # the first of the largest
        ans = dict(e=b["r1"][0], n=b["r1"][1], heading=b["h1"] if b["h1"] is not None else c17.corrected(pr[b["rank"]][2], b["r1"][3], SIGN), inliers=b["g1"], rank=b["rank"], verified=False) if b["g1"] > 0 else \
            dict(e=float(pr[0][0]), n=float(pr[0][1]), heading=pr[0][2], inliers=0, rank=0, verified=False)
    rec.append(dict(k=float(k), alt=alt, pairs=[[float(x) for x in q] for q in pr], tried=tried, answer=ans, search_s=ts, total_s=time.time() - t1))
    if i % 10 == 0:
        print(f"{name} {i+1}/{len(items)} " + (f"verified {np.mean([x['answer']['verified'] for x in rec]):.2f} " if DECIDE else f"largest count {max([min(t['g1'], t['g2']) for x in rec for t in x['tried']] + [0])} " if mode == "null" else "") + f"{time.time()-t0:.0f}s", flush=True)
json.dump(dict(flight=fl.key, mode=mode, arm=ARM, params=P, seconds=time.time() - t0, records=rec), open(f"{name}.json", "w"))
print("wrote", name)
