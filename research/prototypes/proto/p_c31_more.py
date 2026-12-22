"""C31 (research/prereg_c31.md): plain registration by `mnn` and `sift` (c31.py) for the photos of C25, C26 and C28, at the candidates that their
first passes registered. The plain counts of LightGlue are in those outputs already (r1). No position of a photo is read here.
usage: SET=aerialvl|visloc|xian KEY=<sequence or flight> [PART=i/n] p_c31_more.py   -> c31_plain_{set}_{key}[_part{i}of{n}].json"""
import glob, json, os, sys, time
import cv2, torch
torch.set_num_threads(int(os.environ.get("THREADS", "1"))); torch.set_grad_enabled(False)
import c25, c31, fastnms
fastnms.install(); torch.set_num_threads(int(os.environ.get("THREADS", "1")))


class Points(c31.Both):
    """SuperPoint without LightGlue: returns the mutual nearest neighbours"""
    def __call__(self, a, b, thr=None):
        from PIL import Image
        self.pair = (a, b); x = self.proc([[Image.fromarray(a), Image.fromarray(b)]], return_tensors="pt", size={"height": self.px, "width": self.px})["pixel_values"].to(self.device)
        self.model.keypoint_detector(x.reshape(-1, *x.shape[2:])); self.last = (*self.mnn(), None); return self.last


SET, KEY = os.environ["SET"], os.environ["KEY"]; pi, pn = (int(x) for x in os.environ.get("PART", "0/1").split("/")); P = os.path.dirname(os.path.abspath(__file__)); name = f"c31_plain_{SET}_{KEY}" + (f"_part{pi}of{pn}" if pn > 1 else ""); assert not os.path.exists(name + ".json"), "already run once"
if SET == "aerialvl":
    import aerialvl as A; gm, _ = A.load_map(cache="cache/aerialvl_map1_080.npz"); photo = lambda i: A.photo(KEY, i, 2); src = [f"{P}/c25/c25_{KEY}.json"]
else:
    import visloc_zero, xian; V = xian if SET == "xian" else visloc_zero; gm, _ = V.load_map(KEY); photo = lambda i: V.photo(KEY, i, 2); r = f"{P}/{'c28' if SET == 'xian' else 'c26'}/c26_{KEY}"; src = sorted(glob.glob(r + "_part*of*.json")) or [r + ".json"]
R = sorted((r for p in src for r in json.load(open(p))["records"]), key=lambda r: r["i"])[pi::pn]; M = Points(); out = []; t0 = time.time()
for r in R:
    im = photo(r["i"]); row = dict(i=r["i"])
    for copy, ph in (("photo", im), ("mirror", cv2.flip(im, 1))):
        row[copy] = []
        for t in r[copy]["tried"]:
            e, n, h, L = r[copy]["cands"][t["rank"]][:4]; c25.register(M, ph, L, h, gm, e, n); q = c31.plain(M, L, e, n); row[copy].append(dict(rank=t["rank"], mnn=q["mnn"], sift=q["sift"]))
    out.append(row); print(name, len(out), "of", len(R), f"{time.time()-t0:.0f}s", flush=True)
json.dump(dict(set=SET, key=KEY, part=[pi, pn], seconds=time.time() - t0, records=out), open(name + ".json", "w")); print("wrote", name)
