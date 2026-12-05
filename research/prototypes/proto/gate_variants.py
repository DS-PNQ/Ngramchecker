"""Peak-significance tests for the recovery gate: the C8 test and the new random-field (C11) variants."""
import math
import numpy as np
from scipy import ndimage
from scipy.stats import norm
import uavloc_conn as C


def robust_z(S):
    v = S.ravel(); med = np.median(v); mad = 1.4826 * np.median(np.abs(v - med))
    return (S - med) / (mad + 1e-12)


def local_z(S, size):
    """Astronomy-style background subtraction: a median-filtered background map and a local robust RMS map
    (as in SExtractor), so that a region that merely resembles the query as a whole does not lift every peak in it."""
    B = ndimage.median_filter(S, size=size, mode="reflect")
    R = S - B
    sig = 1.4826 * ndimage.median_filter(np.abs(R), size=size, mode="reflect")
    return R / (sig + 1e-12)


def lam_of(z):
    """Roughness of a field: variance of its unit-step derivatives relative to its own variance."""
    dx = np.diff(z, axis=1).ravel(); dy = np.diff(z, axis=0).ravel()
    return float((dx.var() + dy.var()) / (2 * z.var() + 1e-12))


def half_perimeter(m):
    p = np.sum(m[:, 1:] != m[:, :-1]) + np.sum(m[1:, :] != m[:-1, :])
    p += m[0, :].sum() + m[-1, :].sum() + m[:, 0].sum() + m[:, -1].sum()
    return p / 2.0


def rft_p(u, n_cells, half_perim, lam):
    """Expected Euler characteristic of the excursion set {z > u} of a smooth unit-variance Gaussian field over a
    2-D region (Worsley et al. 1996; Adler 1981): a close upper estimate of P(max z > u) at high u."""
    e = math.exp(-u * u / 2)
    ec = norm.sf(u) + half_perim * math.sqrt(lam) * e / (2 * math.pi) + n_cells * lam * u * e / (2 * math.pi) ** 1.5
    return float(min(1.0, max(ec, norm.sf(u))))


class Frame:
    """Per-frame quantities shared by the variants."""
    def __init__(self, S, grid, ca, local_size):
        self.S, self.grid, self.ca = S, grid, ca
        self.zg = robust_z(S); self.lg = lam_of(self.zg)
        self.zl = local_z(S, local_size); self.ll = lam_of(self.zl)


def tests(fr, mask=None):
    """Return {variant: (peak index, p-value)} for the region `mask` (None = whole map)."""
    m = np.ones_like(fr.S, bool) if mask is None else mask
    n, hp = float(m.sum()), half_perimeter(m)
    out = {}
    t = C.peak_test(fr.S, fr.grid, fr.ca, mask=m)
    out["C8: exp tail, whole-map null"] = (t["peak"], t["p_post"])
    for name, z, lam in [("C11: random field, global z", fr.zg, fr.lg), ("C11: random field, local z", fr.zl, fr.ll)]:
        v = np.where(m, z, -np.inf); j = int(np.argmax(v)); u = float(z.ravel()[j])
        out[name] = (j, rft_p(u, n, hp, lam))
    v = np.where(m, fr.zl, -np.inf); j = int(np.argmax(v))
    out["Bonferroni, local z"] = (j, float(min(1.0, n * norm.sf(fr.zl.ravel()[j]))))
    return out


def tail_sf(bg, x, q=0.9):
    """Vectorised version of C.exp_tail: empirical survival function up to the q-quantile, exponential above."""
    bg = np.sort(np.asarray(bg, float).ravel()); n = len(bg)
    u = bg[int(q * (n - 1))]
    sig = float((bg[bg > u] - u).mean()) + 1e-12
    x = np.asarray(x, float)
    emp = np.maximum(1.0 - np.searchsorted(bg, x, side="left") / n, 1.0 / n)
    return np.where(x <= u, emp, (1 - q) * np.exp(-(x - u) / sig))


class GFrame(Frame):
    """Adds the Gaussianised field: each score mapped through the C8 tail model to a standard-normal quantile, so
    that the random-field correction only has to account for the spatial part of the look-elsewhere effect."""
    def __init__(self, S, grid, ca, local_size=21):
        super().__init__(S, grid, ca, local_size)
        p = tail_sf(S, S)
        self.zG = norm.isf(np.clip(p, 1e-300, 1 - 1e-12)).reshape(S.shape)
        self.lG = lam_of(np.clip(self.zG, -4, None))


def tests2(fr, mask=None, ec_coef=None):
    out = tests(fr, mask)
    m = np.ones_like(fr.S, bool) if mask is None else mask
    n, hp = float(m.sum()), half_perimeter(m)
    v = np.where(m, fr.S, -np.inf); j = int(np.argmax(v))
    # exclude one crop around the candidate from the null, as C8 does
    bg = fr.S.ravel()[np.sum((fr.grid.centers - fr.grid.centers[j]) ** 2, 1) > fr.grid.crop_m ** 2]
    u = float(norm.isf(max(float(tail_sf(bg, fr.S.ravel()[j])), 1e-300)))
    out["C11: random field, Gaussianised"] = (j, rft_p(u, n, hp, fr.lG))
    return out


def euler_char(m):
    """Euler characteristic of a binary lattice set (cubical complex, 4-connected foreground)."""
    m = m.astype(bool)
    return int(m.sum() - (m[:, 1:] & m[:, :-1]).sum() - (m[1:, :] & m[:-1, :]).sum()
               + (m[1:, 1:] & m[:-1, 1:] & m[1:, :-1] & m[:-1, :-1]).sum())


def ec_densities(u):
    e = np.exp(-np.asarray(u, float) ** 2 / 2)
    return norm.sf(u), e / (2 * np.pi), np.asarray(u, float) * e / (2 * np.pi) ** 1.5


def fit_vitells_gross(z_maps, u0=(0.5, 1.0, 1.5, 2.0)):
    """Vitells and Gross (2011): estimate the two unknown Lipschitz-Killing coefficients of the whole map from the
    average Euler characteristic of low excursion sets, where counts are plentiful, then extrapolate to high
    thresholds with the Gaussian EC densities. No smoothness model and no lattice-roughness assumption."""
    ecs = np.array([[euler_char(z > u) for u in u0] for z in z_maps]).mean(0)
    r0, r1, r2 = ec_densities(np.array(u0))
    A = np.stack([r1, r2], 1); y = ecs - r0
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    return np.maximum(coef, 0.0), ecs


def vg_p(u, coef, frac_hp, frac_area):
    r0, r1, r2 = ec_densities(u)
    return float(min(1.0, max(r0, r0 + coef[0] * frac_hp * r1 + coef[1] * frac_area * r2)))


def tests3(fr, coef, hp_map, n_map, mask=None):
    out = tests2(fr, mask)
    m = np.ones_like(fr.S, bool) if mask is None else mask
    j = out["C11: random field, Gaussianised"][0]
    bg = fr.S.ravel()[np.sum((fr.grid.centers - fr.grid.centers[j]) ** 2, 1) > fr.grid.crop_m ** 2]
    u = float(norm.isf(max(float(tail_sf(bg, fr.S.ravel()[j])), 1e-300)))
    out["C11: random field, Vitells-Gross"] = (j, vg_p(u, coef, half_perimeter(m) / hp_map, m.sum() / n_map))
    return out
