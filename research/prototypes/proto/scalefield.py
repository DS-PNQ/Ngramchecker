"""C25, token-field search over place, heading and footprint (research/prereg_c25.md): the photo's scale on the ground is unknown.

tokenfield.py with three changes. The photo is rendered at several footprint widths (metres on the ground across its long
side). Tokens that the photo does not cover are left out of the mean, so a photo smaller than the 280 m crop can be used. The
scores of a width are standardised by their own median and MAD over the map, because a mean over few tokens has a wider noise
than a mean over many; the candidates of all widths are then ranked together."""
import math
import numpy as np, cv2, torch
import tokenfield as TF, uavloc_utils as U

HFOV = 60.0                                                    # nominal: seen from straight above, only the footprint matters
RATIO = 1.4
WIDTHS = tuple(round(120 * RATIO ** k) for k in range(6))      # 120, 168, 235, 329, 461, 645 m
COVER, SEP, CHUNK = 0.75, 400.0, 64


def nominal_alt(L):
    """the height at which a camera of field of view HFOV sees a strip of width L"""
    return L / 2 / math.tan(math.radians(HFOV) / 2)


class ScaleField(TF.TokenField):
    def query_width(self, img, L):
        """(12, 256, DIM) tokens and (12, 256) covered or not, at footprint width L"""
        alt = nominal_alt(L); one = np.full(img.shape[:2], 255, np.uint8); H = self._homography(img.shape, alt); n = len(TF.HYP)
        d = self.tok(np.stack([U.canonicalize_query(img, alt, h, TF.TILE, TF.PX, HFOV) for h in TF.HYP]))
        v = np.stack([cv2.warpPerspective(one, H(h), (TF.PX, TF.PX), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=0) for h in TF.HYP])
        v = v.reshape(n, TF.G, TF.PATCH, TF.G, TF.PATCH).mean((2, 4)).reshape(n, -1) / 255
        return torch.nn.functional.normalize(d.reshape(n, TF.G ** 2, -1) @ self.P, dim=-1), v >= COVER

    @staticmethod
    def _homography(shape, alt):
        """heading -> matrix from the pixels of the 280 m crop to the photo, as in uavloc_utils.canonicalize_query"""
        h, w = shape[:2]; f = (w / 2) / math.tan(math.radians(HFOV) / 2); K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.0]]); a = TF.TILE / TF.PX
        A = np.array([[a, 0, a * 0.5 - TF.TILE / 2], [0, -a, TF.TILE / 2 - a * 0.5], [0, 0, 1.0]])

        def H(heading):
            R = U.camera_rotation(heading, 0.0, 0.0).T; return K @ np.stack([R[:, 0], R[:, 1], -R @ np.array([0.0, 0.0, alt])], 1) @ A
        return H

    @torch.inference_mode()
    def field_covered(self, q, cov):
        """(12, H, W), TokenField.field with the mean over the covered tokens only; in chunks, with buffers that stay in cache"""
        G, H, W, dev = TF.G, self.H, self.W, self.ZT.device; out = torch.zeros(len(q), H, W, device=dev); bv, ba, bb = (torch.empty(CHUNK, H * W, device=dev) for _ in range(3)); mx = torch.maximum
        for h in range(len(q)):
            t = np.flatnonzero(cov[h]); S = torch.zeros(H + 2 * G, W + 2 * G, device=dev); Q = q[h][torch.from_numpy(t).to(dev)]
            for k in range(0, len(t), CHUNK):
                m = min(CHUNK, len(t) - k); torch.matmul(Q[k:k + m], self.ZT, out=bv[:m]); v, a, b = (x[:m].view(m, H, W) for x in (bv, ba, bb))
                a.copy_(v); mx(a[:, :, 1:], v[:, :, :-1], out=a[:, :, 1:]); mx(a[:, :, :-1], v[:, :, 1:], out=a[:, :, :-1])            # max3
                b.copy_(a); mx(b[:, 1:], a[:, :-1], out=b[:, 1:]); mx(b[:, :-1], a[:, 1:], out=b[:, :-1])
                for x, i in zip(b, t[k:k + m]):
                    r, c = divmod(int(i), G); S[G - r:G - r + H, G - c:G - c + W] += x
            out[h] = S[G - G // 2:G - G // 2 + H, G - G // 2:G - G // 2 + W] / max(len(t), 1)
        return out

    def search_widths(self, img, n_pairs):
        """[(e, n, heading, width, z, score)]: the best places at least SEP apart, over all widths, by standardised score"""
        c = []
        for L in WIDTHS:
            S = self.field_covered(*self.query_width(img, L)); F = S.max(0)[0]; med = float(F.median()); mad = 1.4826 * float((F - med).abs().median())
            c += [(e, n, h, float(L), (s - med) / mad, s) for e, n, h, s in self.pairs(S, 4 * n_pairs, SEP)]
        keep = []
        for x in sorted(c, key=lambda x: -x[4]):
            if all(math.hypot(x[0] - y[0], x[1] - y[1]) > SEP for y in keep):
                keep.append(x)
            if len(keep) == n_pairs:
                break
        return keep
