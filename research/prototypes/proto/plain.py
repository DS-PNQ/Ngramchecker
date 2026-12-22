"""C29's baseline (research/prereg_c29.md): a pooled frozen descriptor that is told the scale of the photo.

The global descriptor of the paper's retrieval, norm([CLS; mean of the normalised patch tokens]) of frozen DINOv2 ViT-S/14 with registers,
whitened on the map's own tiles, over the same 12 headings as the token search. The width of the photo's footprint is given. The tiles are
as large as the photo allows, at most the 280 m of the rest of the paper, one every 80 m.

Variants, all from the same descriptors and all without a label:
  own        photos centred on the mean of the photos of their flight, tiles on the mean of the map; the registered baseline
  map        both centred on the mean of the map: C24's baseline and the paper's retrieval
  own_csls, map_csls     the same with CSLS (Conneau et al., ICLR 2018), which marks down tiles that are close to many photos at once"""
import math, os
import numpy as np, torch
import uavloc_utils as U, scalefield as SF, tokenfield as TF, c17

SIDE, STEP, STRIDE, CROPS = 280.0, 20.0, 80.0, (250 / 280, 1.0, 320 / 280)       # largest tile, steps of its side, stride (m); crop sides / tile side, as in C24's baseline
NO_WIDTH = (329.0, 461.0, 645.0)                                    # for a flight without an agreed width: the three largest of C25's widths
VARIANTS, NEAR = ("own", "map", "own_csls", "map_csls"), 10
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True)


class Plain:
    def __init__(self):
        self.D = U.DinoDescriptor(TF.MODEL, "cpu", TF.PX)

    @torch.inference_mode()
    def __call__(self, batch):
        with torch.autocast("cpu", torch.bfloat16, enabled=self.D.device.type == "cpu"):      # on a GPU as the environment says (UAV_FP32)
            return np.asarray(self.D(batch), np.float32)


def tile_side(L, shape):
    """tile side for a photo of footprint width L: the footprint's short side in steps of STEP, at most SIDE"""
    return min(SIDE, STEP * round(L * min(shape[:2]) / max(shape[:2]) / STEP))


def tiles(gm, T, D, cache):
    """(centres, descriptors) of the map's tiles of side T"""
    g = U.RefGrid(gm, T, STRIDE); f = g.make_batch_fn(TF.PX)
    if not os.path.exists(cache):
        np.save(cache, np.concatenate([D(f(range(i, min(i + 32, len(g))))) for i in range(0, len(g), 32)]))
    return g.centers, np.load(cache, allow_pickle=False)


def describe(img, L, T, D):
    """(12, 768): the photo at footprint width L under the 12 headings, mean over three crop sizes"""
    return unit(sum(D(np.stack([U.canonicalize_query(img, SF.nominal_alt(L), h, c * T, TF.PX, SF.HFOV) for h in TF.HYP])) for c in CROPS)).astype(np.float32)


def csls(S):
    """S: photos x tiles. Twice the similarity, less the mean similarity of the tile to its NEAR nearest photos and of the photo to its NEAR nearest tiles"""
    k = min(NEAR, len(S)); return 2 * S - np.sort(S, 0)[-k:].mean(0, keepdims=True) - np.sort(S, 1)[:, -NEAR:].mean(1, keepdims=True)


def rank(Q, G, C, k):
    """Q: {width: photos x 12 x 768}, G and C: {width: descriptors, centres of the tiles}. {variant: [the k best places of each photo]}, a place
    being (e, n, heading, width, z, score). z is the score standardised by its median and MAD over the map, as in scalefield.search_widths;
    with one width the order is that of the score"""
    out = {}
    for v in VARIANTS:
        c = [[] for _ in next(iter(Q.values()))]
        for L, q in Q.items():
            mu, W = U.fit_whitening(G[L], 0.5); g = unit((G[L] - mu) @ W); m = q.reshape(-1, q.shape[-1]).mean(0) if v.startswith("own") else mu
            S = np.stack([unit((x - m) @ W) @ g.T for x in q]); H, B = S.argmax(1), S.max(1); B = csls(B) if v.endswith("csls") else B
            for i, b in enumerate(B):
                med = float(np.median(b)); mad = 1.4826 * float(np.median(np.abs(b - med)))
                c[i] += [(*map(float, C[L][j]), float(TF.HYP[H[i, j]]), float(L), float((b[j] - med) / mad), float(b[j])) for j in c17.peaks(b, C[L], 4 * k, SF.SEP)]
        out[v] = []
        for x in c:
            keep = []
            for y in sorted(x, key=lambda y: -y[4]):
                if len(keep) < k and all(math.hypot(y[0] - z[0], y[1] - z[1]) > SF.SEP for z in keep):
                    keep.append(y)
            out[v].append(keep)
    return out
