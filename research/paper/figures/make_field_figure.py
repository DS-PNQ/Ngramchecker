"""Figure: the search score of one photo and of its mirror image over the whole map (C27's second pass, C30's margin). The photo is chosen
by rule: of the AerialVL test photos that C30 accepts without a registration, the one with the median margin. Needs the data set, C27's and
C30's committed outputs and the token raster; run from the directory with the prototypes' data links and cache:
  AERIALVL=... python make_field_figure.py OUT.pdf"""
import json, sys
import cv2, numpy as np, torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import aerialvl as A, scalefield as SF, tokenfield as TF

torch.set_num_threads(1); torch.set_grad_enabled(False); INK, INK2, ORANGE = "#191919", "#666666", "#f47230"; CMAP = LinearSegmentedColormap.from_list("blue", ["#f7fafd", "#c9def5", "#7fb2ea", "#257de0", "#0d3f7d"])
plt.rcParams.update({"pdf.fonttype": 42, "font.size": 8, "font.family": "serif", "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2})
c = sorted((p for p in json.load(open("c30_aerialvl_results.json"))["per_photo"] if p["accepted"] and not p["registered"]), key=lambda p: p["margin"]); p = c[len(c) // 2]; KEY, I = p["flight"], p["i"]
d = json.load(open(f"c27_aerialvl_{KEY}.json")); r = next(x for x in d["records"] if x["i"] == I); gm, frame = A.load_map(cache="cache/aerialvl_map1_080.npz"); sf = SF.ScaleField(gm, "cache/tf_aerialvl.npz"); truth = A.truth(KEY, [I], frame)[0]; im = A.photo(KEY, I, 2)
fig = plt.figure(figsize=(6.6, 2.05)); g = fig.add_gridspec(2, 3, width_ratios=[0.92, 1.65, 1.65], wspace=0.06, hspace=0.24, left=0.004, right=0.918, top=0.9, bottom=0.02); ext = (sf.e0 - TF.TK, sf.e0 + (sf.W - 1) * TF.TK, sf.n0 - (sf.H - 1) * TF.TK, sf.n0 + TF.TK)
for row, (copy, ph, name) in enumerate((("photo", im, "photo"), ("mirror", cv2.flip(im, 1), "its mirror image"))):
    a = fig.add_subplot(g[row, 0]); a.imshow(cv2.resize(ph, (640, 360), interpolation=cv2.INTER_AREA)); a.set_xticks([]); a.set_yticks([]); a.set_title(name, loc="left", fontsize=8, color=INK, pad=3)
    F = sf.field_covered(*sf.query_width(ph, d["width"])).max(0)[0]; med = float(F.median()); z = ((F - med) / (1.4826 * (F - med).abs().median())).numpy(); q = r[copy]["cands"]; assert abs(z.max() - q[0][4]) < 0.05, (z.max(), q[0][4])
    b = fig.add_subplot(g[:, 1 + row]); h = b.imshow(z, extent=ext, cmap=CMAP, vmin=0, vmax=8, interpolation="nearest"); b.set_xlim(0, gm.width_m); b.set_ylim(0, gm.height_m); b.set_xticks([]); b.set_yticks([])
    for k, ls in ((0, "-"), (1, (0, (2, 1.4)))):
        b.add_patch(plt.Circle(q[k][:2], 170, fill=False, ec=ORANGE, lw=1.5, ls=ls)); e, n = q[k][:2]; right = e < gm.width_m * 0.8
        b.annotate(f"{q[k][4]:.1f}", (e, n), xytext=(8 if right else -8, 0), textcoords="offset points", ha="left" if right else "right", va="center", fontsize=8, color=INK, bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.8))
    if row == 0:
        b.plot(*truth, "x", ms=4, mew=1.0, color=INK); b.plot([200, 1200], [220, 220], color=INK, lw=1.6, solid_capstyle="butt"); b.text(700, 290, "1 km", ha="center", va="bottom", fontsize=7, color=INK, bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8))
    b.set_title(f"{'photo' if row == 0 else 'mirror image'}: margin {q[0][4] - q[1][4]:.1f}", loc="left", fontsize=8, color=INK, pad=3)
fig.canvas.draw(); x = b.get_position(); k = fig.colorbar(h, cax=fig.add_axes([x.x1 + 0.012, x.y0, 0.011, x.height]), ticks=[0, 4, 8]); k.set_label("score $z$", labelpad=3); k.outline.set_linewidth(0.5); fig.savefig(sys.argv[1], dpi=300); print(p, "width", round(d["width"], 1), "z", [round(x[4], 2) for x in r["photo"]["cands"][:2]], [round(x[4], 2) for x in r["mirror"]["cands"][:2]], "off by", round(float(np.hypot(r["photo"]["cands"][0][0] - truth[0], r["photo"]["cands"][0][1] - truth[1])), 1))
