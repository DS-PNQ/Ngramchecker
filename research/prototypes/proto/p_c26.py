"""C26: C25 as frozen, one photo and one map, on the UAV-VisLoc flights that no system of the paper has localized (research/prereg_c26.md).
The loop is p_c25.py's; only the data come from visloc_zero.py. No position, heading, height or camera value is read here.
usage: FL=05 [EVERY=n] [PART=i/n] p_c26.py   -> c26_{flight}.json (with EVERY: c26_{flight}_every{n}.json)"""
import os, json, time
import cv2, torch
torch.set_num_threads(int(os.environ.get("THREADS", "2"))); torch.set_grad_enabled(False)
import visloc_zero as V, scalefield as SF, c25, fine as F, fastnms
fastnms.install()

FL, EVERY = os.environ["FL"], int(os.environ.get("EVERY", "1")); pi, pn = (int(x) for x in os.environ.get("PART", "0/1").split("/"))
name = f"c26_{FL}" + (f"_every{EVERY}" if EVERY != 1 else "") + (f"_part{pi}of{pn}" if pn > 1 else ""); assert not os.path.exists(name + ".json"), "already run once"
gm, _ = V.load_map(FL); sf = SF.ScaleField(gm, f"cache/tf_visloc_{FL}.npz"); M = F.Matcher("lightglue"); rec = []; t0 = time.time()
fl = lambda r: None if r is None else [float(v) for v in r]
for i in V.frames(FL)[::EVERY][pi::pn]:
    im = V.photo(FL, i, 2); row = dict(i=i)
    for copy, ph in (("photo", im), ("mirror", cv2.flip(im, 1))):
        t = time.time(); c = sf.search_widths(ph, c25.K_CAND); ts = time.time() - t; tried = []
        for rank, (e, n, h, L, z, s) in enumerate(c):
            r = c25.two_stage(M, ph, L, h, gm, e, n); tried.append(dict(r, rank=rank, r1=fl(r["r1"]), r2=fl(r["r2"])))
            if r["count"] >= c25.STOP:
                break
        row[copy] = dict(cands=[[float(v) for v in x] for x in c], tried=tried, answer=c25.answer(c, tried), search_s=ts, total_s=time.time() - t)
    rec.append(row); print(name, len(rec), "count", row["photo"]["answer"]["count"], "mirrored", row["mirror"]["answer"]["count"], f"{time.time()-t0:.0f}s", flush=True)
    json.dump(dict(flight=FL, every=EVERY, complete=False, records=rec), open(name + ".part", "w"))
json.dump(dict(flight=FL, every=EVERY, part=[pi, pn], complete=True, seconds=time.time() - t0, records=rec), open(name + ".json", "w")); os.remove(name + ".part"); print("wrote", name)
