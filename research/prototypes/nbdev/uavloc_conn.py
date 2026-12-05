"""Tests of three connections from the report (C8-C10), on top of uavloc_utils.

C8  look-elsewhere-corrected recovery: accept a retrieval peak for recovery only if it is significant after
    correcting for how many independent places were searched, optionally after stacking a few frames along
    the VIO track.
C9  registration fixes as free labels: dense-refinement fixes accepted during the flight label the query with
    a map cell; a small adapter fitted on those labels re-scores later frames.
C10 archive-change-aware likelihood: places whose map crops changed between two archive epochs get a
    flatter likelihood, because a mismatch there says little.
"""
import math
import numpy as np
from scipy import ndimage


# ----------------------------------------------------------------------------
# shared
# ----------------------------------------------------------------------------
def l2n(X):
    X = np.asarray(X, np.float32)
    return X / (np.linalg.norm(X, axis=-1, keepdims=True) + 1e-12)


def track_metrics(err, skip=0):
    e = np.asarray(err)[skip:]
    return dict(median_m=float(np.median(e)), p90_m=float(np.percentile(e, 90)),
                within_50m=float(np.mean(e < 50)), over_500m=float(np.mean(e > 500)))


# ----------------------------------------------------------------------------
# C8. look-elsewhere-corrected recovery
# ----------------------------------------------------------------------------
def corr_cells(sim_maps, thr=0.5, n_sample=40, seed=0):
    """Median area, in grid cells, of one correlation cell of the similarity maps (autocorrelation > thr).
    Neighbouring grid cells share most of their crop, so their scores are far from independent; the number
    of independent trials in a window is its area divided by this."""
    rng = np.random.default_rng(seed)
    T, Nn, Ne = sim_maps.shape
    areas = []
    for k in rng.choice(T, size=min(T, n_sample), replace=False):
        z = sim_maps[k] - sim_maps[k].mean()
        F = np.fft.rfft2(z, s=(2 * Nn, 2 * Ne))
        ac = np.fft.irfft2(np.abs(F) ** 2, s=(2 * Nn, 2 * Ne))
        ac /= ac[0, 0] + 1e-12
        areas.append(int((ac > thr).sum()))
    return float(np.median(areas))


def exp_tail(bg, x, q=0.9):
    """P(background score > x): empirical up to the q-quantile, exponential tail above it. An exponential
    tail never runs out, unlike a fitted generalized Pareto with a bounded (negative-shape) tail, which puts
    every peak beyond its endpoint and calls it infinitely significant."""
    bg = np.asarray(bg, float)
    u = np.quantile(bg, q)
    if x <= u:
        return float(max(np.mean(bg >= x), 1.0 / len(bg)))
    sig = float((bg[bg > u] - u).mean()) + 1e-12
    return float((1 - q) * math.exp(-(x - u) / sig))


def peak_test(S_map, grid, corr_area, excl_m=None, mask=None, q=0.9):
    """Significance of the best place in a window of a similarity map.

    The background is every place of the whole map farther than one crop from the peak (the null estimated
    online from the same map). p_local is the chance that one background place scores at least the peak;
    n_eff is the number of independent places in the window (window area / correlation cell); p_post is
    the chance that the best of n_eff background places would score that high, i.e. the look-elsewhere
    corrected p-value. Also returns the peak-to-sidelobe ratio (PSR) for comparison."""
    S = np.asarray(S_map, float)
    m = np.ones_like(S, bool) if mask is None else mask
    vals = np.where(m, S, -np.inf)
    j = int(np.argmax(vals)); r = float(S.ravel()[j])
    excl = grid.crop_m if excl_m is None else excl_m
    bg = S.ravel()[np.sum((grid.centers - grid.centers[j]) ** 2, 1) > excl ** 2]
    psr = (r - bg.mean()) / (bg.std() + 1e-9)
    p_loc = exp_tail(bg, r, q)
    n_eff = max(1.0, float(m.sum()) / corr_area)
    p_post = -math.expm1(n_eff * math.log1p(-min(p_loc, 1 - 1e-12)))
    return dict(peak=j, score=r, psr=float(psr), p_local=p_loc, n_eff=n_eff, p_post=float(p_post))


def sequence_maps(sim_maps, sensors, grid, L=4):
    """Stack each frame with the previous L-1 frames, shifted along the VIO track so that every stacked map
    is expressed in the current frame's position (no GNSS involved). A place that is a coincidence in one
    frame rarely stays one when the evidence must also agree with the motion."""
    T = sim_maps.shape[0]
    de = np.asarray(sensors["vo_de"], float); dn = np.asarray(sensors["vo_dn"], float)
    cum = np.concatenate([[[0.0, 0.0]], np.cumsum(np.stack([de, dn], 1)[:T - 1], 0)])
    out = np.empty_like(sim_maps)
    for k in range(T):
        acc, n = np.zeros(sim_maps.shape[1:]), 0
        for j in range(max(0, k - L + 1), k + 1):
            dv = cum[k] - cum[j]                      # metres from frame j to frame k
            # a place that scored s at frame j is where the drone would be dv later
            sh = ndimage.shift(sim_maps[j], (dv[1] / grid.stride, dv[0] / grid.stride), order=1,
                               mode="constant", cval=float(np.median(sim_maps[j])))
            acc += sh; n += 1
        out[k] = acc / n
    return out


def gated_proposals(maps, grid, beta, alpha, corr_area, excl_m=None):
    """Recovery proposals for run_particle_filter: the softmax of the map when its peak passes the
    look-elsewhere test at level alpha, None (no injection) otherwise."""
    props, tests = [], []
    for S in maps:
        t = peak_test(S, grid, corr_area, excl_m)
        tests.append(t)
        if t["p_post"] < alpha:
            p = np.exp(beta * (S - S.max())); props.append(p / p.sum())
        else:
            props.append(None)
    return props, tests


def window_calibration(sim_maps, grid, truth, sizes_m, corr_area, rng, n_windows=3, margin_m=None):
    """Target-absent windows: square windows of each side length, with every place within one crop of the
    true position removed. Whatever peak such a window holds is a false candidate. Returns, per size, an
    array of (peak score, PSR, p_post, n_eff) over frames x windows."""
    margin = grid.crop_m if margin_m is None else margin_m
    E, N = grid.E, grid.N
    e0, e1, n0, n1 = grid.e_coords[0], grid.e_coords[-1], grid.n_coords[0], grid.n_coords[-1]
    out = {}
    for s in sizes_m:
        rows = []
        for k in range(sim_maps.shape[0]):
            far = np.hypot(E - truth[k, 0], N - truth[k, 1]) > margin
            for _ in range(n_windows):
                for _try in range(30):
                    ce = rng.uniform(e0 + s / 2, e1 - s / 2) if e1 - e0 > s else (e0 + e1) / 2
                    cn = rng.uniform(n0 + s / 2, n1 - s / 2) if n1 - n0 > s else (n0 + n1) / 2
                    win = (np.abs(E - ce) <= s / 2) & (np.abs(N - cn) <= s / 2)
                    m = win & far
                    if m.sum() >= max(9, 0.5 * win.sum()):
                        break
                else:
                    continue
                t = peak_test(sim_maps[k], grid, corr_area, mask=m)
                rows.append((t["score"], t["psr"], t["p_post"], t["n_eff"]))
        out[s] = np.array(rows)
    return out


# ----------------------------------------------------------------------------
# C9. registration fixes as free labels for an in-flight adapter
# ----------------------------------------------------------------------------
def fit_adapter(Qp, Gp, kind="ridge", lam=1.0, G_all=None, steps=150, tau=0.05, lr=2e-3, device="cpu"):
    """Map query descriptors towards the map's descriptor space using labelled pairs (Qp[i] ~ Gp[i]).

    mean   add the mean offset between the two domains (first-order alignment)
    ridge  Q -> Q + Q D, with D the ridge solution of Qp D ~ Gp - Qp (lam relative to the data scale)
    nce    a linear map trained with InfoNCE against every map cell (G_all), pulled towards the identity
    """
    Qp, Gp = np.asarray(Qp, np.float32), np.asarray(Gp, np.float32)
    d = Qp.shape[1]
    if kind == "mean":
        delta = (Gp - Qp).mean(0)
        return lambda Q: l2n(np.asarray(Q, np.float32) + delta)
    if kind == "ridge":
        A = Qp.T @ Qp
        reg = lam * np.trace(A) / d
        D = np.linalg.solve(A + reg * np.eye(d, dtype=np.float32), Qp.T @ (Gp - Qp))
        return lambda Q: l2n(np.asarray(Q, np.float32) @ (np.eye(d, dtype=np.float32) + D))
    if kind == "nce":
        import torch
        dev = torch.device(device)
        G = torch.as_tensor(l2n(G_all), device=dev)
        q = torch.as_tensor(Qp, device=dev)
        tgt = torch.as_tensor(np.argmax(l2n(Gp) @ l2n(G_all).T, 1), device=dev)
        W = torch.eye(d, device=dev, requires_grad=True)
        opt = torch.optim.Adam([W], lr=lr)
        for _ in range(steps):
            z = torch.nn.functional.normalize(q @ W, dim=1)
            loss = torch.nn.functional.cross_entropy(z @ G.T / tau, tgt) + lam * 1e-2 * ((W - torch.eye(d, device=dev)) ** 2).sum()
            opt.zero_grad(); loss.backward(); opt.step()
        Wn = W.detach().cpu().numpy()
        return lambda Q: l2n(np.asarray(Q, np.float32) @ Wn)
    raise ValueError(kind)


def online_adapted_sims(Q, G, labels, kind="ridge", refit_every=20, min_labels=15, **kw):
    """Similarities as an online system would see them: frame k is scored with an adapter fitted only on
    labels from frames before k (refitted every `refit_every` frames). labels: {frame: map cell index}."""
    Q, G = np.asarray(Q, np.float32), np.asarray(G, np.float32)
    S = Q @ G.T
    adapted = np.zeros(len(Q), bool)
    f, last_fit = None, -10 ** 9
    keys = np.array(sorted(labels))
    for k in range(len(Q)):
        if k - last_fit >= refit_every:
            use = keys[keys < k]
            if len(use) >= min_labels:
                f = fit_adapter(Q[use], G[[labels[i] for i in use]], kind, G_all=G, **kw)
            last_fit = k
        if f is not None:
            S[k] = f(Q[k:k + 1])[0] @ G.T
            adapted[k] = True
    return S, adapted


def fixes_to_labels(fixes, grid, lever=None):
    """Turn accepted refinement fixes {k: (e, n, score)} into nearest-map-cell labels."""
    out = {}
    for k, v in fixes.items():
        p = np.array(v[:2], float)
        out[k] = int(np.argmin(np.sum((grid.centers - p) ** 2, 1)))
    return out


# ----------------------------------------------------------------------------
# C10. archive-change-aware likelihood
# ----------------------------------------------------------------------------
def change_weight(G_cur, G_arc, grid, floor=0.3, keep_frac=0.5):
    """Per-place likelihood weight from how much the map changed between two archive epochs (no flight data).
    The keep_frac least-changed places keep weight 1; above that the weight falls linearly with the change
    rank down to `floor` for the most-changed place."""
    r = np.sum(l2n(G_cur) * l2n(G_arc), 1)
    ch = 1 - r
    rank = np.argsort(np.argsort(ch)) / (len(ch) - 1)
    w = 1 - (1 - floor) * np.clip((rank - keep_frac) / (1 - keep_frac), 0, 1)
    return grid.to_map(w), grid.to_map(ch)


def auroc(labels, scores):
    """Area under the ROC curve (Mann-Whitney), labels True = positive."""
    from scipy.stats import rankdata
    y = np.asarray(labels, bool); r = rankdata(np.asarray(scores, float))
    n1, n0 = y.sum(), (~y).sum()
    if n1 == 0 or n0 == 0:
        return float("nan")
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
