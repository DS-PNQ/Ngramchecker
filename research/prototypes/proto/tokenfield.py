"""C24, token-field search: find a photo on a whole map with frozen features only. See research/prereg_c24.md.

No training, no label, no heading. The map becomes one raster of patch tokens (17.5 m per token) and the photo's token crop
is slid over it at 12 headings:

  tokens    DINOv2 ViT-S/14 patch tokens (frozen), L2-normalised, turned into signed central differences along both token axes
            and normalised again (the differential token field of TokenGeo, arXiv 2612.25006); projected on the 192 leading
            principal axes of the map's own tokens and normalised.
  map       280 m tiles every 140 m; the central 8 x 8 of each tile's 16 x 16 tokens are kept, so the raster has no seam
            wider than the ViT's context and each ground point is stored once.
  photo     the 280 m north-up crop under the drone (16 x 16 tokens) at headings 0, 30, ..., 330 deg.
  score     S_h(x) = mean over the crop's tokens i of max_{|d|<=1} <q_hi, m_{x+i+d}>: every token may match within one token
            (17.5 m) of its place, which absorbs the heading step, scale error and parallax.
  output    the best (place, heading) pairs: 10 best places at least 400 m apart, each at its best heading, ranked by S."""
import os, time
import numpy as np, cv2, torch
import uavloc_utils as U

TILE, PX, PATCH, G, HALF, Q4 = 280.0, 224, 14, 16, 8, 4       # tile side (m), its pixels, ViT patch, tokens per side, kept, first kept
TK = TILE / G                                                  # 17.5 m
DIM = 192
HYP = np.arange(12) * 30.0
BLOCK = 4                                                      # peaks are taken over 4 x 4 raster cells (70 m)
MODEL = "vit_small_patch14_reg4_dinov2.lvd142m"


class Tokens:
    def __init__(self, name=MODEL):
        import timm
        self.device = torch.device(os.environ.get("UAV_DEVICE", "cpu"))
        self.m = timm.create_model(name, pretrained=True, num_classes=0, dynamic_img_size=True).eval().to(self.device)
        self.np = self.m.num_prefix_tokens
        self.mean = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1).to(self.device); self.std = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1).to(self.device)

    @torch.inference_mode()
    def __call__(self, batch):
        """(B, 224, 224, 3) uint8 -> (B, 16, 16, 768) differential tokens"""
        x = torch.from_numpy(np.ascontiguousarray(batch)).to(self.device).permute(0, 3, 1, 2).float() / 255
        t = torch.nn.functional.normalize(self.m.forward_features((x - self.mean) / self.std)[:, self.np:].float(), dim=-1).reshape(len(batch), G, G, -1)
        p = torch.nn.functional.pad(t.permute(0, 3, 1, 2), (1, 1, 1, 1), mode="replicate")
        d = torch.cat([p[:, :, 1:-1, 2:] - p[:, :, 1:-1, :-2], p[:, :, 2:, 1:-1] - p[:, :, :-2, 1:-1]], 1).permute(0, 2, 3, 1)
        return torch.nn.functional.normalize(d, dim=-1)


def max3(v):
    """3 x 3 maximum filter over the last two axes; nothing outside the raster"""
    a = v.clone()
    a[:, :, 1:] = torch.maximum(a[:, :, 1:], v[:, :, :-1]); a[:, :, :-1] = torch.maximum(a[:, :, :-1], v[:, :, 1:])
    b = a.clone()
    b[:, 1:] = torch.maximum(b[:, 1:], a[:, :-1]); b[:, :-1] = torch.maximum(b[:, :-1], a[:, 1:])
    return b


class TokenField:
    def __init__(self, gm, cache, tokens=None, batch=32):
        """gm: GeoMap; cache: npz path of the raster (built when missing)"""
        self.gm = gm; self.tok = tokens or Tokens(); dev = self.tok.device
        if not os.path.exists(cache):
            st = TK * HALF; nx, ny = int((gm.width_m - TILE) // st) + 1, int((gm.height_m - TILE) // st) + 1
            R = None; todo = [(i, j) for i in range(ny) for j in range(nx)]
            for a in range(0, len(todo), batch):
                ij = todo[a:a + batch]
                d = self.tok(np.stack([U.crop_north_up(gm, TILE / 2 + j * st, gm.height_m - TILE / 2 - i * st, TILE, PX) for i, j in ij]))[:, Q4:Q4 + HALF, Q4:Q4 + HALF].half().cpu().numpy()
                if R is None:
                    R = np.zeros((ny * HALF, nx * HALF, d.shape[-1]), np.float16)
                for (i, j), x in zip(ij, d):
                    R[i * HALF:(i + 1) * HALF, j * HALF:(j + 1) * HALF] = x
            X = torch.from_numpy(R.reshape(-1, R.shape[-1]).astype(np.float32)); r = torch.randperm(len(X), generator=torch.Generator().manual_seed(0))[:60000]
            P = torch.linalg.eigh(X[r].T @ X[r] / len(r))[1][:, -DIM:]
            Z = torch.nn.functional.normalize(X @ P, dim=-1).reshape(R.shape[0], R.shape[1], DIM)
            np.savez(cache, Z=Z.half().numpy(), P=P.numpy())
        z = np.load(cache, allow_pickle=False); Z = torch.from_numpy(z["Z"].astype(np.float32)); self.P = torch.from_numpy(z["P"]).to(dev)
        self.H, self.W, _ = Z.shape; self.ZT = Z.reshape(-1, DIM).T.contiguous().to(dev)
        self.e0 = (Q4 + 0.5) * TK; self.n0 = gm.height_m - (Q4 + 0.5) * TK             # centre of raster token (0, 0)

    def query(self, img, alt, hfov, pitch=0.0, roll=0.0):
        """(12, 256, DIM) tokens of the 280 m crop at the 12 headings"""
        d = self.tok(np.stack([U.canonicalize_query(img, alt, h, TILE, PX, hfov, pitch, roll) for h in HYP]))
        return torch.nn.functional.normalize(d.reshape(len(HYP), G * G, -1) @ self.P, dim=-1)

    @torch.inference_mode()
    def field(self, q):
        """(12, H, W): score of the crop centred on the corner north-west of raster token (row, col)"""
        out = []
        for h in range(len(q)):
            v = max3((q[h] @ self.ZT).reshape(G * G, self.H, self.W)); S = torch.zeros(self.H + 2 * G, self.W + 2 * G, device=v.device)
            for t in range(G * G):
                r, c = divmod(t, G); S[G - r:G - r + self.H, G - c:G - c + self.W] += v[t]
            out.append(S[G - G // 2:G - G // 2 + self.H, G - G // 2:G - G // 2 + self.W])
        return torch.stack(out) / (G * G)

    def pairs(self, S, n_pairs=10, sep=400.0):
        """[(e, n, heading, score)] ranked by score; e, n is the ground point under the drone (crop centre)"""
        hb, wb = self.H // BLOCK * BLOCK, self.W // BLOCK * BLOCK
        s, a = torch.nn.functional.max_pool2d(S[:, None, :hb, :wb], BLOCK, BLOCK, return_indices=True)
        s = s[:, 0].flatten(1).cpu().numpy(); a = a[:, 0].flatten(1).cpu().numpy(); best = s.max(0); pk = []

        def pos(h, b):
            r, c = divmod(int(a[h, b]), wb); return self.e0 + (c - 0.5) * TK, self.n0 - (r - 0.5) * TK
        for b in np.argsort(best)[::-1]:
            p = pos(int(s[:, b].argmax()), b)
            if all(np.hypot(p[0] - q[0], p[1] - q[1]) > sep for q, _ in pk):
                pk.append((p, b))
            if len(pk) == n_pairs:
                break
        return [(*p, float(HYP[int(s[:, b].argmax())]), float(best[b])) for p, b in pk]

    def search(self, img, alt, hfov, pitch=0.0, roll=0.0, n_pairs=10):
        return self.pairs(self.field(self.query(img, alt, hfov, pitch, roll)), n_pairs)
