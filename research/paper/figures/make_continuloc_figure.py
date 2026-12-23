"""Figure: ContinuLoc's published position corrections of UAV-VisLoc flights 03 and 04 against a direct measurement (after the fact, research/continuloc_check.md).
Reads prototypes/proto/c33/affine_{03,04}.json, written by continuloc_affine.py.  -> continuloc_sign.pdf"""
import json, os
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE = "#257de0", "#f47230"; INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"; H = os.path.dirname(os.path.abspath(__file__))
plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False})
fig, ax = plt.subplots(1, 2, figsize=(5.0, 2.45), sharex=True, sharey=True, constrained_layout=True)
for j, (a, t) in enumerate(zip(ax, ("east", "north"))):
    a.plot([-85, 85], [-85, 85], color=INK2, lw=0.9, ls=":", zorder=1); a.text(58, 70, "equal", fontsize=7, color=INK2, ha="right", va="bottom")
    if j == 1:
        a.plot([-85, 85], [85, -85], color=INK2, lw=0.9, ls="--", zorder=1); a.text(-56, 70, "opposite sign", fontsize=7, color=INK2, ha="left", va="bottom")
    for f, c, mk in (("03", BLUE, "o"), ("04", ORANGE, "s")):
        X = np.array(json.load(open(f"{H}/../../prototypes/proto/c33/affine_{f}.json"))); a.scatter(X[:, 1 + j], X[:, 3 + j], s=20, color=c, marker=mk, edgecolor="white", linewidth=0.6, zorder=3, label=f"flight {f}")
    a.set(xlim=(-85, 85), ylim=(-85, 85), xticks=[-60, -30, 0, 30, 60], yticks=[-60, -30, 0, 30, 60], xlabel=f"measured {t} offset (m)", aspect="equal")
ax[0].set_ylabel("published correction (m)"); ax[0].legend(loc="lower right", fontsize=7, handletextpad=0.2, borderpad=0.1)
fig.savefig(f"{H}/continuloc_sign.pdf"); fig.savefig(os.environ.get("PREVIEW", "/dev/null"), dpi=110, format="png")
