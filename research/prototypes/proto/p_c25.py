"""C25, one photo and one map, nothing else (research/prereg_c25.md): no heading, no height, no camera, no neighbouring photo.
Every photo goes through the search and the registration twice, as it is and mirrored left to right, in the same way.
No position is read here; c25_score.py does the scoring.
usage: SEQ=2023-03-16-16-58-43 [EVERY=n] [PART=i/n] p_c25.py   -> c25_{sequence}.json"""
import os, json, time
import numpy as np, cv2, torch
torch.set_num_threads(int(os.environ.get("THREADS", "2"))); torch.set_grad_enabled(False)
import aerialvl as A, scalefield as SF, c25, fine as F, fastnms
fastnms.install()

SEQ, EVERY = os.environ["SEQ"], int(os.environ.get("EVERY", "2")); pi, pn = (int(x) for x in os.environ.get("PART", "0/1").split("/")); name = f"c25_{SEQ}" + (f"_every{EVERY}" if EVERY != 2 else "") + (f"_part{pi}of{pn}" if pn > 1 else ""); assert not os.path.exists(name + ".json"), "already run once"
gm, _ = A.load_map(cache="cache/aerialvl_map1_080.npz"); sf = SF.ScaleField(gm, "cache/tf_aerialvl.npz"); M = F.Matcher("lightglue"); rec = []; t0 = time.time()
fl = lambda r: None if r is None else [float(v) for v in r]
for i in A.frames(SEQ)[::EVERY][pi::pn]:
    im = A.photo(SEQ, i, 2); row = dict(i=i)
    for copy, ph in (("photo", im), ("mirror", cv2.flip(im, 1))):
        t = time.time(); c = sf.search_widths(ph, c25.K_CAND); ts = time.time() - t; tried = []
        for rank, (e, n, h, L, z, s) in enumerate(c):
            r = c25.two_stage(M, ph, L, h, gm, e, n); tried.append(dict(r, rank=rank, r1=fl(r["r1"]), r2=fl(r["r2"])))
            if r["count"] >= c25.STOP:
                break
        row[copy] = dict(cands=[[float(v) for v in x] for x in c], tried=tried, answer=c25.answer(c, tried), search_s=ts, total_s=time.time() - t)
    rec.append(row); print(name, len(rec), "count", row["photo"]["answer"]["count"], "mirrored", row["mirror"]["answer"]["count"], f"{time.time()-t0:.0f}s", flush=True)
    json.dump(dict(sequence=SEQ, every=EVERY, complete=False, records=rec), open(name + ".part", "w"))
json.dump(dict(sequence=SEQ, every=EVERY, complete=True, seconds=time.time() - t0, records=rec), open(name + ".json", "w")); os.remove(name + ".part"); print("wrote", name)
