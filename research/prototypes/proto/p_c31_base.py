"""C31 (research/prereg_c31.md): two trained descriptors in the place of C29's frozen one, by C29's protocol (plain.py): tiles as large as the
photo allows, one every 80 m, the photo at the width of the flight, 12 headings, three crop sizes. No position is read here.

  game4loc   ViT-B/16 trained on drone and satellite views of a game, cross-area weights (Ji et al., AAAI 2025), 384 pixels
  megaloc    DINOv2 ViT-B/14 with optimal-transport pooling, trained on five place-recognition sets (Berton and Masone, 2025), 322 pixels

Places are ranked by cosine similarity, as both were trained (`raw`), and after centring photos and tiles on their own means (`own`).
usage: MODEL=game4loc SET=aerialvl|visloc KEY=<sequence or flight> p_c31_base.py   -> c31_{model}_{set}_{key}.json     (weights: HF31, a cache directory)"""
import glob, importlib.util, json, os, time
import numpy as np, torch
import plain, tokenfield as TF, scalefield as SF, c17, c25, math
torch.set_num_threads(int(os.environ.get("THREADS", "1"))); torch.set_grad_enabled(False)

MODEL, SET, KEY = os.environ["MODEL"], os.environ["SET"], os.environ["KEY"]; name = f"c31_{MODEL}_{SET}_{KEY}"; assert not os.path.exists(name + ".json"), "already run once"
HF = os.environ["HF31"]; TF.PX = {"game4loc": 384, "megaloc": 322}[MODEL]; P = os.path.dirname(os.path.abspath(__file__))


class Trained:
    def __init__(self):
        if MODEL == "game4loc":
            import timm
            self.m = timm.create_model("vit_base_patch16_rope_reg1_gap_256.sbb_in1k", pretrained=False, num_classes=0, img_size=384)
            s = torch.load(glob.glob(f"{HF}/models--Yux1ang--gta_uav_pretrained_models/snapshots/*/vit_base_eva_gta_cross_area.pth")[0], map_location="cpu", weights_only=True); self.m.load_state_dict({k[6:]: v for k, v in s.items() if k.startswith("model.")})
        else:
            from safetensors.torch import load_file
            d = glob.glob(f"{HF}/models--gberton--MegaLoc/snapshots/*/")[0]; sp = importlib.util.spec_from_file_location("megaloc_model", d + "megaloc_model.py"); mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod); self.m = mod.MegaLoc(); self.m.load_state_dict(load_file(d + "model.safetensors"))
        self.dev = torch.device(os.environ.get("UAV_DEVICE", "cpu")); self.m.eval().to(self.dev); self.mean, self.std = (torch.tensor(v).view(1, 3, 1, 1).to(self.dev) for v in ([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]))

    @torch.inference_mode()
    def __call__(self, batch):
        o = []
        with torch.autocast(self.dev.type, torch.bfloat16 if self.dev.type == "cpu" else torch.float16):
            for i in range(0, len(batch), 16):
                x = torch.from_numpy(np.ascontiguousarray(batch[i:i + 16])).to(self.dev).permute(0, 3, 1, 2).float() / 255; o.append(torch.nn.functional.normalize(self.m((x - self.mean) / self.std).float(), dim=-1).cpu().numpy())
        return np.concatenate(o)


def rank(Q, G, C, k):
    """as plain.rank, without whitening"""
    out = {}
    for v in ("raw", "own"):
        c = [[] for _ in next(iter(Q.values()))]
        for L, q in Q.items():
            mq, mg = (q.reshape(-1, q.shape[-1]).mean(0), G[L].mean(0)) if v == "own" else (0, 0); g = plain.unit(G[L] - mg)
            for i, x in enumerate(q):
                s = plain.unit(x - mq) @ g.T; h, b = s.argmax(0), s.max(0); med = float(np.median(b)); mad = 1.4826 * float(np.median(np.abs(b - med)))
                c[i] += [(*map(float, C[L][j]), float(TF.HYP[h[j]]), float(L), float((b[j] - med) / mad), float(b[j])) for j in c17.peaks(b, C[L], 4 * k, SF.SEP)]
        out[v] = []
        for x in c:
            keep = []
            for y in sorted(x, key=lambda y: -y[4]):
                if len(keep) < k and all(math.hypot(y[0] - z[0], y[1] - z[1]) > SF.SEP for z in keep):
                    keep.append(y)
            out[v].append(keep)
    return out


if SET == "aerialvl":
    import aerialvl as A
    gm, _ = A.load_map(cache="cache/aerialvl_map1_080.npz"); photo = lambda i: A.photo(KEY, i, 2); frames = A.frames(KEY)[::2]
else:
    import visloc_zero as V
    gm, _ = V.load_map(KEY); photo = lambda i: V.photo(KEY, i, 2); frames = V.frames(KEY)
W = json.load(open(f"{P}/c27/c27_{SET}_{KEY}.json"))["width"]; D = Trained(); t0 = time.time(); Q, G, C, T = {}, {}, {}, {}
for L in [W] if W else plain.NO_WIDTH:
    T[L] = plain.tile_side(L, photo(frames[0]).shape); C[L], G[L] = plain.tiles(gm, T[L], D, f"cache/{MODEL}_{SET if SET == 'aerialvl' else SET + KEY}_{T[L]:.0f}.npy"); print(f"{name} width {L:.0f} m, {len(C[L])} tiles of {T[L]:.0f} m, {time.time()-t0:.0f}s", flush=True)
    Q[L] = np.stack([plain.describe(photo(i), L, T[L], D) for i in frames])
R = rank(Q, G, C, c25.K_CAND)
json.dump(dict(model=MODEL, set=SET, key=KEY, width=W, tiles={str(L): [T[L], len(C[L])] for L in T}, seconds=time.time() - t0, records=[dict(i=i, cands={v: R[v][j] for v in R}) for j, i in enumerate(frames)]), open(name + ".json", "w")); print("wrote", name, f"{time.time()-t0:.0f}s")
