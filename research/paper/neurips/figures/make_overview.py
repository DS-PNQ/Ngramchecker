"""Figure 1 of the NeurIPS version: one photo and its mirror image go through the same search and the same registration, then compete.
The photo is chosen by rule: of the AerialVL test photos accepted with a registration, the one with the median inlier count.
Needs the dataset, the committed outputs and the token raster; run in the prototypes' working directory:
  AERIALVL=... PYTHONPATH=nbdev:proto python make_overview.py OUT.pdf"""
import json, sys
import cv2, numpy as np, torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch
import aerialvl as A, scalefield as SF, tokenfield as TF, c25, c16, fine as F, fastnms, uavloc_utils as U

torch.set_num_threads(4); torch.set_grad_enabled(False); fastnms.install()
INK, INK2, GRID, BLUE, ORANGE, AQUA = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230", "#00b894"; CMAP = LinearSegmentedColormap.from_list("blue", ["#f7fafd", "#c9def5", "#7fb2ea", "#257de0", "#0d3f7d"])
plt.rcParams.update({"pdf.fonttype": 42, "font.size": 7.5, "font.family": "serif", "font.serif": ["Nimbus Roman", "Times New Roman", "STIXGeneral"], "mathtext.fontset": "stix", "axes.edgecolor": INK2, "text.color": INK})
R = json.load(open("c27_aerialvl_results.json")); acc = sorted((p for p in R["per_photo"] if p["accepted"]), key=lambda p: p["count"]); p = acc[len(acc) // 2]; KEY, I = p["flight"], p["i"]
r = next(x for x in json.load(open(f"c25_{KEY}.json"))["records"] if x["i"] == I); W = R["per_flight"][KEY]["width"]
gm, frame = A.load_map(cache="cache/aerialvl_map1_080.npz"); sf = SF.ScaleField(gm, "cache/tf_aerialvl.npz"); M = F.Matcher("lightglue"); im = A.photo(KEY, I, 2); truth = A.truth(KEY, [I], frame)[0]


def field(ph, L):
    """z-scores of every place, the best over the 12 headings, at the footprint width L"""
    f = sf.field_covered(*sf.query_width(ph, L)).max(0)[0]; m = float(f.median()); return ((f - m) / (1.4826 * (f - m).abs().median())).numpy()


def registration(ph, L, h, e, n, gate):
    """c25.register, with the matches and the consensus set"""
    side = c25.DIAG * L + 2 * c25.RADIUS; gsd = side / M.px; q = F.warp_ground(ph, SF.nominal_alt(L), h, SF.HFOV, c25.DIAG * L, gsd); cv = np.zeros((M.px, M.px, 3), np.uint8); o = (M.px - q.shape[0]) // 2; cv[o:o + q.shape[0], o:o + q.shape[1]] = q
    cm = U.crop_north_up(gm, e, n, side, M.px); a, b, _ = M(cv, cm); T, inl = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=4.0, maxIters=10000, confidence=0.9999)
    inl = np.zeros(len(a), bool) if inl is None else inl.ravel().astype(bool); g = 0 if T is None else c16.gated(int(inl.sum()), np.degrees(np.arctan2(T[1, 0], T[0, 0])), float(np.hypot(T[0, 0], T[1, 0])), gate); return cv, cm, a, b, inl, g


fig = plt.figure(figsize=(5.5, 2.12)); H = 2.12; top, low, h = 0.555, 0.07, 0.325                                 # two rows: the photo, the mirror image
ext = (sf.e0 - TF.TK, sf.e0 + (sf.W - 1) * TF.TK, sf.n0 - (sf.H - 1) * TF.TK, sf.n0 + TF.TK); heads = [("(a) two copies", 0.002), ("(b) search", 0.205), ("(c) registration", 0.449), ("(d) competition", 0.735)]
for t, x in heads:
    fig.text(x, 0.972, t, fontsize=7.5, fontweight="bold", va="center")
info = {}
for y, copy, ph, name in ((top, "photo", im, "photo"), (low, "mirror", cv2.flip(im, 1), "mirror image")):
    hp = 0.165 * 5.5 * 9 / 16 / H; a = fig.add_axes([0.002, y + (h - hp) / 2, 0.165, hp]); a.imshow(cv2.resize(ph, (640, 360), interpolation=cv2.INTER_AREA), aspect="auto"); a.set_xticks([]); a.set_yticks([]); a.set_title(name, loc="left", fontsize=7, pad=2)
    c = r[copy]["cands"]; L = c[0][3]; z = field(ph, L); b = fig.add_axes([0.205, y, h * H / 5.5 * gm.width_m / gm.height_m, h]); b.imshow(z, extent=ext, cmap=CMAP, vmin=0, vmax=8, interpolation="nearest", aspect="auto"); b.set_xlim(0, gm.width_m); b.set_ylim(0, gm.height_m); b.set_xticks([]); b.set_yticks([])
    for k, q in enumerate(c):
        b.plot(q[0], q[1], "o", mfc="none", mec=ORANGE, mew=1.3 if k == 0 else 0.7, ms=8 if k == 0 else 5.5)
    b.set_title(f"best place: $z={c[0][4]:.1f}$", loc="left", fontsize=7, pad=2)
    t = r[copy]["tried"]; best = max(t, key=lambda v: v["count"])
    if best["count"] > 0:
        cv, cm, pa, pb, inl, g = registration(ph, best["L1"], best["h1"], *best["r1"][:2], c25.GATE); label = f"{r[copy]['answer']['count']} inliers"
    else:
        q = c[0]; cv, cm, pa, pb, inl, g = registration(ph, q[3], q[2], q[0], q[1], c25.GATE1); label = "none passes the gate"
    d = fig.add_axes([0.449, y, h * H / 5.5 * 2.02, h]); gap = 12; k = 0.5; s = int(M.px * k); w = np.full((s, 2 * s + gap, 3), 255, np.uint8); w[:, :s] = cv2.resize(cv, (s, s), interpolation=cv2.INTER_AREA); w[:, s + gap:] = cv2.resize(cm, (s, s), interpolation=cv2.INTER_AREA); cr = slice(0, s); d.imshow(w[cr], aspect="auto", extent=(0, 2 * s + gap, cr.stop, cr.start))
    for (x0, y0), (x1, y1), j in zip(pa * k, pb * k, inl):
        if (g > 0) == bool(j) or g == 0:
            d.plot([x0, x1 + s + gap], [y0, y1], color=BLUE if j and g else ORANGE, lw=0.45, alpha=0.75)
    d.set_xlim(0, 2 * s + gap); d.set_ylim(cr.stop, cr.start); d.set_xticks([]); d.set_yticks([]); d.set_title(label, loc="left", fontsize=7, pad=2); [v.set_visible(False) for v in d.spines.values()]
    info[copy] = dict(z=[round(q[4], 2) for q in c[:2]], first=[round(float(np.hypot(c[0][0] - truth[0], c[0][1] - truth[1])), 1)], count=r[copy]["answer"]["count"], redone=g, matches=len(pa))
# (d) the signed larger count of every photo of the ten sequences
P = R["per_photo"]; x, m = np.array([v["count"] for v in P]), np.array([v["mirror"] for v in P]); a = fig.add_axes([0.785, 0.2, 0.213, 0.69]); win = x > m; big = np.maximum(x, m); o = np.argsort(-big, kind="stable"); o = o[big[o] >= 8]; a.bar(np.arange(len(o)), x[o], width=1.0, color=BLUE, lw=0); a.bar(np.arange(len(o)), -m[o], width=1.0, color=AQUA, lw=0)
a.axhline(0, color=INK2, lw=0.6); a.set_yscale("symlog", linthresh=10, linscale=0.6); a.set_ylim(-60, 400); a.set_xlim(-2, len(o) + 1); a.set_yticks([-10, 0, 10, 100], ["10", "0", "10", "100"]); a.minorticks_off(); a.tick_params(labelsize=6.5, length=2, pad=1.5, colors=INK2); [a.spines[s].set_visible(False) for s in ("top", "right")]; a.set_xlabel(f"registered photos ({len(o)})", fontsize=7, labelpad=2); a.set_ylabel("inliers", fontsize=7, labelpad=0)
a.text(len(o) * 0.98, 230, "photo", ha="right", fontsize=7, color=INK); a.text(len(o) * 0.98, -34, "mirror image", ha="right", fontsize=7, color=INK)
for x0, x1 in ((0.171, 0.201), (0.416, 0.446), (0.703, 0.733)):
    for y in (top, low):
        fig.add_artist(FancyArrowPatch((x0, y + h / 2), (x1, y + h / 2), arrowstyle="-|>", mutation_scale=6, lw=0.8, color=INK2, transform=fig.transFigure))
fig.savefig(sys.argv[1], dpi=300); print(p, "width of the flight", round(W, 1), info, "photos that win", int(win.sum()), "mirror wins", int(((~win) & (m >= 8)).sum()))
