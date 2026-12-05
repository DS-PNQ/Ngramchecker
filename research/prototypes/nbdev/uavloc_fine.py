"""Verified registration for UAV-VisLoc flights (the "v2" system).

- warp_ground: attitude-aware orthorectification of a photo onto the ground plane, north-up, centred on the nadir
- Matcher:     SuperPoint+LightGlue (or EfficientLoFTR) from transformers
- register:    photo -> map window registration (RANSAC similarity), returns the camera nadir position
- calibrate:   heading offset, field of view, attitude axes and photo-centre lever from a few known frames
- null_inliers: what a registration at a known-wrong place scores (sets the acceptance threshold)
- run_v2:      particle filter + C8-gated recovery + per-frame registration fixes + verified recovery
- single_photo: each photo on its own: top-K retrieval peaks verified by registration
"""
import math, time
import numpy as np, cv2, torch
import uavloc_utils as U


def warp_ground(img, alt, heading, hfov, side_m, gsd, pitch=0.0, roll=0.0):
    h, w = img.shape[:2]
    f = (w / 2) / math.tan(math.radians(hfov) / 2)
    K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.0]])
    Rcw = U.camera_rotation(heading, pitch, roll).T
    t = -Rcw @ np.array([0.0, 0.0, alt])
    H_g2i = K @ np.stack([Rcw[:, 0], Rcw[:, 1], t], 1)
    out = int(round(side_m / gsd))
    A = np.array([[gsd, 0, gsd * 0.5 - side_m / 2], [0, -gsd, side_m / 2 - gsd * 0.5], [0, 0, 1.0]])
    return cv2.warpPerspective(img, H_g2i @ A, (out, out), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP,
                               borderMode=cv2.BORDER_CONSTANT, borderValue=0)


class Matcher:
    IDS = {"lightglue": "ETH-CVG/lightglue_superpoint", "eloftr": "zju-community/efficientloftr"}

    def __init__(self, name="lightglue", px=832, device="cpu"):
        from transformers import AutoImageProcessor, AutoModelForKeypointMatching
        self.proc = AutoImageProcessor.from_pretrained(self.IDS[name])
        self.model = AutoModelForKeypointMatching.from_pretrained(self.IDS[name]).eval().to(device)
        self.px, self.name, self.device = px, name, device

    @torch.no_grad()
    def __call__(self, a, b, thr=0.2):
        from PIL import Image
        inp = self.proc([[Image.fromarray(a), Image.fromarray(b)]], return_tensors="pt",
                        size={"height": self.px, "width": self.px}).to(self.device)
        out = self.model(**inp)
        res = self.proc.post_process_keypoint_matching(out, [[a.shape[:2], b.shape[:2]]], threshold=thr)[0]
        return (res["keypoints0"].cpu().numpy().astype(np.float32), res["keypoints1"].cpu().numpy().astype(np.float32),
                res["matching_scores"].cpu().numpy())


def register(matcher, photo, alt, heading, hfov, gmap, e_hat, n_hat, search_m=150.0, foot_m=480.0,
             pitch=0.0, roll=0.0, min_inliers=8, ransac_px=4.0):
    """Register the orthorectified photo in the map window centred at (e_hat, n_hat). Query and window share one gsd and
    one canvas (side foot_m + 2 search_m; the query in the middle, black around it). Returns (e, n, inliers, rot_deg,
    scale) of the camera nadir, or None if no plausible similarity transform is found."""
    side = foot_m + 2 * search_m
    px = matcher.px
    gsd = side / px
    q = warp_ground(photo, alt, heading, hfov, foot_m, gsd, pitch, roll)
    canvas = np.zeros((px, px, 3), np.uint8)
    o = (px - q.shape[0]) // 2
    canvas[o:o + q.shape[0], o:o + q.shape[1]] = q
    r = U.crop_north_up(gmap, e_hat, n_hat, side, px)
    pa, pb, _ = matcher(canvas, r)
    if len(pa) < min_inliers:
        return None
    M, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=ransac_px,
                                         maxIters=10000, confidence=0.9999)
    if M is None:
        return None
    n_in = int(inl.sum())
    scale = math.hypot(M[0, 0], M[1, 0]); rot = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    if n_in < min_inliers or not (0.85 < scale < 1.18) or abs(rot) > 15:
        return None
    c = (px - 1) / 2.0
    u, v = M @ np.array([o + (q.shape[1] - 1) / 2.0, o + (q.shape[0] - 1) / 2.0, 1.0])
    return e_hat + (u - c) * gsd, n_hat - (v - c) * gsd, n_in, rot, scale


class Flight:
    """Arrays of one flight plus a photo loader (photos are read from disk at 1/2 size when needed)."""

    def __init__(self, root, fl, gmap, bounds, df):
        import os
        self.root, self.fl, self.gmap, self.df = root, fl, gmap, df
        self.T = len(df)
        self.gt = U.visloc_latlon_to_en(gmap, bounds, df["lat"], df["lon"])
        self.alt = df["height"].to_numpy(float)
        self.yaw = df["Phi1"].to_numpy(float)
        self.omega, self.kappa = df["Omega"].to_numpy(float), df["Kappa"].to_numpy(float)
        self.files = [os.path.join(root, fl, "drone", f.strip()) for f in df["filename"]]

    def photo(self, k, reduce=2):
        flag = {1: cv2.IMREAD_COLOR, 2: cv2.IMREAD_REDUCED_COLOR_2, 4: cv2.IMREAD_REDUCED_COLOR_4}[reduce]
        return cv2.cvtColor(cv2.imread(self.files[k], flag), cv2.COLOR_BGR2RGB)

    def attitude(self, k, axes):
        """axes = (pitch source, pitch sign, roll source, roll sign), sources 'O' (Omega) or 'K' (Kappa) or None."""
        val = {"O": self.omega[k], "K": self.kappa[k], None: 0.0}
        return axes[1] * val[axes[0]], axes[3] * val[axes[2]]


ATTITUDE_AXES = [(None, 0, None, 0)] + [(p, sp, r, sr) for p, r in (("O", "K"), ("K", "O")) for sp in (1, -1) for sr in (1, -1)]


def calibrate(matcher, F, idx, offset0, hfov0, rounds=3, min_inl=40):
    """Camera calibration from frames with known position (the only ground truth the system uses):
    attitude axes (which logged angle is pitch / roll, and their signs), heading offset, field of view, and the
    photo-centre lever (time lag between photo and GPS fix), by registering each frame at its true position."""
    def reg_rows(cal):
        rows = []
        for k in idx:
            p, r = F.attitude(k, cal["axes"])
            h = (F.yaw[k] + cal["offset"]) % 360
            res = register(matcher, F.photo(k), F.alt[k], h, cal["hfov"], F.gmap, F.gt[k, 0], F.gt[k, 1], 150.0, pitch=p, roll=r)
            if res is not None and res[2] >= min_inl:
                hr = math.radians(h); de, dn = res[0] - F.gt[k, 0], res[1] - F.gt[k, 1]
                rows.append((k, res[3], res[4], de * math.sin(hr) + dn * math.cos(hr), de * math.cos(hr) - dn * math.sin(hr)))
        return np.array(rows, float).reshape(-1, 5)

    def scatter(rows):
        if len(rows) < 3:
            return np.inf
        return float(np.median(np.linalg.norm(rows[:, 3:5] - np.median(rows[:, 3:5], 0), axis=1)))

    cal = dict(offset=float(offset0), hfov=float(hfov0), axes=ATTITUDE_AXES[0])
    trials = {}
    for ax in ATTITUDE_AXES:
        rows = reg_rows(dict(cal, axes=ax))
        trials[ax] = (len(rows), scatter(rows))
    best = min(trials, key=lambda a: (-(trials[a][0] >= 0.75 * max(t[0] for t in trials.values())), trials[a][1]))
    cal["axes"] = best
    for it in range(rounds):
        rows = reg_rows(cal)
        if len(rows) < 3:
            break
        if it < rounds - 1:
            cal["offset"] = (cal["offset"] + float(np.median(rows[:, 1]))) % 360
            cal["hfov"] = math.degrees(2 * math.atan(float(np.median(rows[:, 2])) * math.tan(math.radians(cal["hfov"]) / 2)))
    cal["fwd"], cal["right"] = (float(np.median(rows[:, 3])), float(np.median(rows[:, 4]))) if len(rows) else (0.0, 0.0)
    res = np.linalg.norm(rows[:, 3:5] - [cal["fwd"], cal["right"]], axis=1) if len(rows) else np.array([np.nan])
    cal.update(registered=int(len(rows)), n_frames=int(len(idx)), residual_med=float(np.median(res)),
               residual_p90=float(np.percentile(res, 90)), attitude_trials={str(k): v for k, v in trials.items()})
    return cal


def heading(F, cal, k):
    return (F.yaw[k] + cal["offset"]) % 360


def lever(F, cal, k):
    return U.lever_offset([heading(F, cal, k)], cal["fwd"], cal["right"])[0]


def reg_gps(matcher, F, cal, k, e_gps, n_gps, search=150.0):
    """Registration expressed as a fix of the logged-GPS position (nadir minus the calibrated lever)."""
    lv = lever(F, cal, k)
    p, r = F.attitude(k, cal["axes"])
    res = register(matcher, F.photo(k), F.alt[k], heading(F, cal, k), cal["hfov"], F.gmap, e_gps + lv[0], n_gps + lv[1],
                   search, pitch=p, roll=r)
    if res is None:
        return None
    return res[0] - lv[0], res[1] - lv[1], res[2]


def null_inliers(matcher, F, cal, idx, rng, per_frame=4, dmin=600.0, dmax=1500.0, margin=500.0, search=150.0):
    """Inliers of registrations whose window is centred dmin..dmax metres from the true position (0 = rejected)."""
    out = []
    for k in idx:
        for _ in range(per_frame):
            for _t in range(50):
                a = rng.uniform(0, 2 * np.pi); d = rng.uniform(dmin, dmax)
                e, n = F.gt[k, 0] + d * math.sin(a), F.gt[k, 1] + d * math.cos(a)
                if margin < e < F.gmap.width_m - margin and margin < n < F.gmap.height_m - margin:
                    break
            r = reg_gps(matcher, F, cal, k, e, n, search)
            out.append(0 if r is None else r[2])
    return np.array(out)


def thr_at(thr, r):
    """Acceptance threshold for search radius r. `thr` is a number, or a dict {studied radius: threshold} from null studies:
    use the smallest studied radius that covers r, and never less than the threshold of a smaller radius."""
    if np.isscalar(thr):
        return thr
    top = min([s for s in thr if s >= r - 1e-6] or [max(thr)])
    return max(v for s, v in thr.items() if s <= top)


def top_peaks(grid, S, k_max, sep_m=400.0):
    out = []
    for j in np.argsort(S.ravel())[::-1]:
        c = grid.centers[j]
        if all(np.hypot(*(c - o)) > sep_m for o in out):
            out.append(c)
        if len(out) == k_max:
            break
    return out


def run_v2(F, cal, matcher, grid, sim, props, sens, rng, thr, start="cold", n_particles=2000, beta=40.0, fix_sd=8.0,
           k_verify=5, lost_spread=250.0, track_bias=True, lost_after=10, reanchor=True, log_every=0):
    """Particle filter over the logged-GPS position with per-frame registration fixes and verified recovery. With
    track_bias, every particle also carries the VIO's heading drift and scale error (random walks), as a VIO/GNSS fusion
    filter would; the fixes make both observable. C8-gated AMCL runs only when the filter is lost (spread >= lost_spread
    or no fix for lost_after photos in a row), so a tracking filter never jumps to an unverified peak. With reanchor, a
    verified local fix farther than max(25 m, 3 sigma) from the estimate re-seeds half the particles around it.
    Returns per-frame causal estimates and the fixes."""
    T = F.T
    lo = np.array([grid.e_coords[0], grid.n_coords[0]]); hi = np.array([grid.e_coords[-1], grid.n_coords[-1]])
    P = rng.uniform(lo, hi, (n_particles, 2)) if start == "cold" else F.gt[0] + rng.normal(0, 30.0, (n_particles, 2))
    TH = rng.normal(0, math.radians(1.0), n_particles); SC = 1 + rng.normal(0, 0.04, n_particles)
    logw = np.zeros(n_particles)
    H_max = math.log(grid.Nn * grid.Ne)
    est = np.zeros((T, 2)); spread = np.zeros(T); conf = np.zeros(T)
    fixes, src = {}, {}
    w_slow = w_fast = None
    fails, n_reg, n_reanchor = 0, 0, 0
    t0 = time.time()

    def estimate(P, w, mode_radius=150.0):
        keys = np.floor(P[:, 0] / 100) * 100000 + np.floor(P[:, 1] / 100)
        uk, inv = np.unique(keys, return_inverse=True)
        best = uk[np.argmax(np.bincount(inv, weights=w))]
        c = np.array([(best // 100000 + 0.5) * 100, (best % 100000 + 0.5) * 100])
        near = np.sum((P - c) ** 2, 1) < (mode_radius + 70) ** 2
        m = (P[near] * w[near][:, None]).sum(0) / w[near].sum()
        return m, math.sqrt(float((w * np.sum((P - m) ** 2, 1)).sum()))

    for k in range(T):
        if k > 0:
            d = np.array([sens["vo_de"][k - 1], sens["vo_dn"][k - 1]])
            if track_bias:
                TH += rng.normal(0, math.radians(0.5), n_particles); SC += rng.normal(0, 0.003, n_particles)
                s = SC * (1 + rng.normal(0, 0.02, n_particles)); r = TH + np.radians(rng.normal(0, 1.0, n_particles)); xy = 3.0
            else:
                s = 1 + rng.normal(0, 0.04, n_particles); r = np.radians(rng.normal(0, 3.0, n_particles)); xy = 6.0
            c_, s_ = np.cos(r), np.sin(r)
            P[:, 0] += s * (c_ * d[0] - s_ * d[1]); P[:, 1] += s * (s_ * d[0] + c_ * d[1])
            P += rng.normal(0, xy, P.shape); P = np.clip(P, lo, hi)
        S = sim[k]
        Hs, _ = U.softmax_entropy(S, beta)
        conf[k] = 1 - Hs / H_max
        c_k = float(np.clip(conf[k] / (np.median(conf[:k + 1]) + 1e-9), 0.1, 1.5))
        sp = grid.interp(S, P[:, 0], P[:, 1])
        logw += beta * c_k * (sp - S.max()); logw -= logw.max()
        w = np.exp(logw); w /= w.sum()
        m, sd = estimate(P, w)
        got = None
        if sd < lost_spread:
            n_reg += 1
            rr = min(250.0, max(150.0, 2 * sd))
            fx = reg_gps(matcher, F, cal, k, m[0], m[1], rr)
            if fx is not None and fx[2] >= thr_at(thr, rr):
                got = fx; src[k] = "local"
        if got is None and (sd >= lost_spread or fails >= 1):
            best = None
            for c in top_peaks(grid, S, k_verify):
                if sd < lost_spread and np.hypot(*(c - m)) < 200:
                    continue
                n_reg += 1
                fx = reg_gps(matcher, F, cal, k, c[0], c[1], 200.0)
                if fx is not None and fx[2] >= thr_at(thr, 200.0) and (best is None or fx[2] > best[2]):
                    best = fx
            if best is not None:
                got = best; src[k] = "verified"
                mm = n_particles // 2; repl = rng.choice(n_particles, mm, replace=False)
                P[repl] = np.array(best[:2]) + rng.normal(0, 10.0, (mm, 2)); logw[repl] = logw.max()
                src_ = rng.choice(n_particles, mm); TH[repl] = TH[src_]; SC[repl] = SC[src_]
        if got is not None and reanchor and src[k] == "local" and np.hypot(got[0] - m[0], got[1] - m[1]) > max(25.0, 3 * sd):
            mm = n_particles // 2; repl = rng.choice(n_particles, mm, replace=False)
            P[repl] = np.array(got[:2]) + rng.normal(0, 10.0, (mm, 2)); logw[repl] = logw.max()
            src_ = rng.choice(n_particles, mm); TH[repl] = TH[src_]; SC[repl] = SC[src_]
            n_reanchor += 1
        if got is not None:
            fixes[k] = got
            logw += -0.5 * ((P[:, 0] - got[0]) ** 2 + (P[:, 1] - got[1]) ** 2) / fix_sd ** 2; logw -= logw.max()
            fails = 0
        else:
            fails += 1
        w = np.exp(logw); w /= w.sum()
        est[k], spread[k] = estimate(P, w)
        w_avg = float(np.mean(np.exp(beta * (sp - S.max()))))
        w_slow = w_avg if w_slow is None else w_slow + 0.05 * (w_avg - w_slow)
        w_fast = w_avg if w_fast is None else w_fast + 0.4 * (w_avg - w_fast)
        if 1.0 / np.sum(w ** 2) < n_particles / 2:
            u = (rng.random() + np.arange(n_particles)) / n_particles
            idx = np.minimum(np.searchsorted(np.cumsum(w), u), n_particles - 1)
            P = P[idx]; TH = TH[idx]; SC = SC[idx]; logw = np.zeros(n_particles)
        if props is not None and props[k] is not None and got is None and (fails >= lost_after or spread[k] >= lost_spread):
            rho = max(0.005, float(np.clip(1 - w_fast / max(w_slow, 1e-12), 0.0, 0.25)))
            mm = int(rho * n_particles)
            if mm > 0:
                pr = props[k].ravel(); cells = rng.choice(pr.size, size=mm, p=pr / pr.sum())
                repl = rng.choice(n_particles, size=mm, replace=False)
                P[repl] = grid.centers[cells] + rng.uniform(-grid.stride / 2, grid.stride / 2, (mm, 2))
                src_ = rng.choice(n_particles, mm); TH[repl] = TH[src_]; SC[repl] = SC[src_]
                logw[repl] = np.log(np.mean(np.exp(logw - logw.max())) + 1e-300) + logw.max()
        if log_every and (k % log_every == 0 or k == T - 1):
            e = np.linalg.norm(est[:k + 1] - F.gt[:k + 1], axis=1)
            print(f"  k {k:4d}  err {e[-1]:7.1f} m  median so far {np.median(e):6.1f} m  fixes {len(fixes)}  "
                  f"registrations {n_reg}  {time.time()-t0:.0f}s", flush=True)
    return dict(est=est, spread=spread, fixes=fixes, src=src, n_reg=n_reg, n_reanchor=n_reanchor, seconds=time.time() - t0)


def metrics(e):
    e = np.asarray(e, float)
    ok = e < 100
    return dict(n=int(len(e)), within_100m=float(np.mean(ok)), within_50m=float(np.mean(e < 50)),
                within_25m=float(np.mean(e < 25)), within_10m=float(np.mean(e < 10)), median_m=float(np.median(e)),
                median_at_success_m=float(np.median(e[ok])) if ok.any() else float("nan"), mean_m=float(np.mean(e)),
                p90_m=float(np.percentile(e, 90)), max_m=float(e.max()))


def single_photo(F, cal, matcher, grid, S_test, test_idx, thr, k_verify=5, search=(200.0, 280.0), refine=True, log_every=0):
    """Each photo on its own. The top-K retrieval peaks are registered in turn with the first search radius; if none
    verifies, all K are tried again with the next radius (a wider window reaches photos whose nearest peak is 170-250 m
    off, but at a coarser resolution, so it comes second). The first verified peak gives the position, refined by a
    registration with a 100 m radius around it; if nothing verifies, the top-1 retrieval peak does. `thr` maps each radius
    to its acceptance threshold, from a null study at that radius (a single number applies to all radii).
    Returns rows (k, error of top-1 retrieval, error of the result, verified, registrations)."""
    radii = [float(search)] if np.isscalar(search) else [float(r) for r in search]
    thr_of = lambda r: thr_at(thr, r)
    rows = []
    t0 = time.time()
    for i, k in enumerate(test_idx):
        cands = top_peaks(grid, S_test[i], k_verify)
        lv = lever(F, cal, k)
        top1 = cands[0] - lv
        pos, ok, n_reg = top1, False, 0
        for r in radii:
            for c in cands:
                n_reg += 1
                fx = reg_gps(matcher, F, cal, k, c[0] - lv[0], c[1] - lv[1], r)
                if fx is not None and fx[2] >= thr_of(r):
                    if refine:
                        n_reg += 1
                        fx2 = reg_gps(matcher, F, cal, k, fx[0], fx[1], 100.0)
                        if fx2 is not None and fx2[2] >= 40:
                            fx = fx2
                    pos, ok = np.array(fx[:2]), True
                    break
            if ok:
                break
        rows.append((k, float(np.hypot(*(top1 - F.gt[k]))), float(np.hypot(*(pos - F.gt[k]))), ok, n_reg))
        if log_every and i % log_every == 0:
            a = np.array(rows, float)
            print(f"  {i:4d}/{len(test_idx)}  within 100 m {np.mean(a[:, 2] < 100):.3f}  median {np.median(a[:, 2]):.1f} m  "
                  f"{time.time()-t0:.0f}s", flush=True)
    return np.array(rows, float)


def register_pair(matcher, F, cal, k, j, foot_m=480.0, search_m=200.0):
    """Register photo k to photo j (both orthorectified north-up with their logged attitude). Returns the offset
    (east, north) of k's nadir from j's nadir and the RANSAC inliers, or None."""
    px = matcher.px
    side = foot_m + 2 * search_m
    gsd = side / px
    pk, rk = F.attitude(k, cal["axes"]); pj, rj = F.attitude(j, cal["axes"])
    q = warp_ground(F.photo(k), F.alt[k], heading(F, cal, k), cal["hfov"], foot_m, gsd, pk, rk)
    canvas = np.zeros((px, px, 3), np.uint8); o = (px - q.shape[0]) // 2
    canvas[o:o + q.shape[0], o:o + q.shape[1]] = q
    r = warp_ground(F.photo(j), F.alt[j], heading(F, cal, j), cal["hfov"], side, gsd, pj, rj)[:px, :px]
    pa, pb, _ = matcher(canvas, r)
    if len(pa) < 8:
        return None
    A, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=4.0, maxIters=10000,
                                         confidence=0.9999)
    if A is None:
        return None
    s = math.hypot(A[0, 0], A[1, 0]); rot = math.degrees(math.atan2(A[1, 0], A[0, 0]))
    if not (0.85 < s < 1.18) or abs(rot) > 15:
        return None
    c = (px - 1) / 2.0
    u, v = A @ np.array([o + (q.shape[1] - 1) / 2.0, o + (q.shape[0] - 1) / 2.0, 1.0])
    return (u - c) * gsd, -(v - c) * gsd, int(inl.sum())


def photo_fallback(F, cal, matcher, Qn, rows, labels, train_idx, k_cand=5, n_null=24, seed=0):
    """Photo-to-photo fallback for single photos the map stage could not verify. `labels` = {training photo: (e, n)}
    self-labels (logged-GPS fixes the filter accepted; no ground truth); `Qn` = L2-normalised query descriptors.
    Each unverified photo is registered to the k_cand most similar TRAINING photos; an unlabelled one is first labelled
    the same way from its k_cand most similar labelled photos (label propagation). The accepted candidate with the most
    inliers gives the position. Threshold: max(40, 2 x the most inliers over known-wrong pairs of labelled photos
    (labels >= 1 km apart)). Returns (updated rows, info)."""
    lk = np.array(sorted(labels))
    nadir = np.array([np.array(labels[k][:2]) + lever(F, cal, k) for k in lk])
    lab_pos = {int(k): p for k, p in zip(lk, nadir)}
    train_idx = np.array(sorted(train_idx))

    def cands(k, n, far=None):
        order = np.argsort(Qn[lk] @ Qn[k])[::-1]
        if far is not None:
            order = [i for i in order if np.hypot(*(nadir[i] - far)) > 1000.0]
        return list(order[:n])

    rng = np.random.default_rng(seed)
    null = []
    for i0 in rng.choice(len(lk), min(n_null, len(lk)), replace=False):
        for i in cands(int(lk[i0]), 4, far=nadir[i0]):
            r = register_pair(matcher, F, cal, int(lk[i0]), int(lk[i]))
            null.append(0 if r is None else r[2])
    thr = int(max(40, 2 * max(null, default=0)))     # no known-wrong pair (tiny test flights): the floor

    def best_of(k, pool):
        best = None
        for j, nj in pool:
            r = register_pair(matcher, F, cal, k, j)
            if r is not None and r[2] >= thr and (best is None or r[2] > best[1]):
                best = (nj + np.array(r[:2]), r[2])
        return best

    prop = {}
    rows = rows.copy()
    n_fb = 0
    for row in rows:
        if row[3]:
            continue
        k = int(row[0]); pool = []
        for j in train_idx[np.argsort(Qn[train_idx] @ Qn[k])[::-1][:k_cand]]:
            j = int(j)
            if j not in lab_pos and j not in prop:
                b = best_of(j, [(int(lk[i]), nadir[i]) for i in cands(j, k_cand)])
                prop[j] = None if b is None else b[0]
            nj = lab_pos.get(j, prop.get(j))
            if nj is not None:
                pool.append((j, nj))
        best = best_of(k, pool)
        if best is not None:
            pos = best[0] - lever(F, cal, k)
            row[2] = float(np.hypot(*(pos - F.gt[k]))); row[3] = 1; n_fb += 1
    return rows, dict(null_max=int(max(null, default=0)), null_n=len(null), thr=thr, recovered=n_fb,
                      propagated=int(sum(v is not None for v in prop.values())))
