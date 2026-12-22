"""C27, the second pass (research/prereg_c27.md): reads the outputs of p_c25.py or p_c26.py for one flight, takes the width that its
photos agree on and processes the photos without a good registration again, both copies, at this width. No position is read here.
usage: SET=aerialvl KEY=<sequence> | SET=visloc KEY=<flight>  p_c27.py [pass-1 file ...]   -> c27_{set}_{key}.json"""
import sys, os, json, time, glob
import cv2, torch
torch.set_num_threads(int(os.environ.get("THREADS", "2"))); torch.set_grad_enabled(False)
import scalefield as SF, c25, c27, fine as F, fastnms
fastnms.install()

SET, KEY = os.environ["SET"], os.environ["KEY"]; name = f"c27_{SET}_{KEY}"; assert not os.path.exists(name + ".json"), "already run once"
src = sys.argv[1:] or ([f"c25_{KEY}.json"] if SET == "aerialvl" else sorted(glob.glob(f"c26_{KEY}_part*of*.json")) or [f"c26_{KEY}.json"]); d = [json.load(open(p)) for p in src]
assert all(x["complete"] for x in d) and (len(src) == 1 or len(src) == d[0]["part"][1]), f"pass 1 is not complete: {src}"
r1 = sorted((r for x in d for r in x["records"]), key=lambda r: r["i"]); L, group, voters = c27.consensus(r1); todo = [r["i"] for r in r1 if c27.again(r)] if L else []
print(name, len(r1), "photos", voters, "vote", group, "agree on", L and round(L, 1), "m;", len(todo), "again", flush=True); rec = []; t0 = time.time(); out = dict(set=SET, key=KEY, source=[os.path.basename(p) for p in src], width=L, group=group, voters=voters, photos=len(r1)); fl = lambda r: None if r is None else [float(v) for v in r]
if todo:
    if SET == "aerialvl":
        import aerialvl as A; gm, _ = A.load_map(cache="cache/aerialvl_map1_080.npz"); sf = SF.ScaleField(gm, "cache/tf_aerialvl.npz"); photo = lambda i: A.photo(KEY, i, 2)
    else:
        import visloc_zero as V; gm, _ = V.load_map(KEY); sf = SF.ScaleField(gm, f"cache/tf_visloc_{KEY}.npz"); photo = lambda i: V.photo(KEY, i, 2)
    SF.WIDTHS = (L,); c25.GATE1 = c27.GATE1; M = F.Matcher("lightglue")                       # C25's code from here on, at one width
for i in todo:
    im = photo(i); row = dict(i=i)
    for copy, ph in (("photo", im), ("mirror", cv2.flip(im, 1))):
        t = time.time(); c = sf.search_widths(ph, c25.K_CAND); ts = time.time() - t; tried = []
        for rank, (e, n, h, w, z, s) in enumerate(c):
            r = c25.two_stage(M, ph, w, h, gm, e, n); tried.append(dict(r, rank=rank, r1=fl(r["r1"]), r2=fl(r["r2"])))
            if r["count"] >= c25.STOP:
                break
        row[copy] = dict(cands=[[float(v) for v in x] for x in c], tried=tried, answer=c25.answer(c, tried), search_s=ts, total_s=time.time() - t)
    rec.append(row); print(name, len(rec), "of", len(todo), "count", row["photo"]["answer"]["count"], "mirrored", row["mirror"]["answer"]["count"], f"{time.time()-t0:.0f}s", flush=True)
    json.dump(dict(out, complete=False, records=rec), open(name + ".part", "w"))
json.dump(dict(out, complete=True, seconds=time.time() - t0, records=rec), open(name + ".json", "w")); print("wrote", name)
if todo:
    os.remove(name + ".part")
