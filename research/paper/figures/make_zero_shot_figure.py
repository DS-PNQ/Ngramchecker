"""Figure for C24-C28: inlier counts of right answers, wrong answers and mirror images, per dataset (after the second pass, except AirLock+).
Reads the committed outputs in ../prototypes/proto/{c24,c27,c28} (or below the directory given in ZS_ROOT).
Run from research/paper: python figures/make_zero_shot_figure.py"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"     # categorical slots 1-3, fixed order
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "legend.frameon": False, "font.family": "serif"})
ROOT = os.environ.get("ZS_ROOT", "../prototypes/proto")


def load(path):
    p = f"{ROOT}/{path}"; return json.load(open(p)) if os.path.exists(p) else None


a = load("c24/c25_on_c24.json"); P = [("AirLock+", a, a and a["0.01"]["threshold"])] + [(t, r, r and r["final"]["threshold"]) for t, r in (("AerialVL", load("c27/c27_aerialvl_results.json")), ("UAV-VisLoc", load("c27/c27_visloc_results.json")), ("XIAN-VisLoc", load("c28/c27_visloc_results.json")))]
P = [p for p in P if p[1]]; fig, axes = plt.subplots(1, len(P), figsize=(max(1.72 * len(P), 3.4), 2.1), sharey=True, squeeze=False)
for ax, (title, d, thr) in zip(axes[0], P):
    r = [x for x in d["per_photo"] if x.get("answerable", True)]; n = len(r); right = [x["count"] for x in r if x["error"] is not None and x["error"] < 100]; wrong = [x["count"] for x in r if x["error"] is None or x["error"] >= 100]
    for v, col, name, z in ((right, BLUE, "right place", 3), (wrong, ORANGE, "wrong place", 4), ([x["mirror"] for x in r], AQUA, "mirror image", 5)):
        v = np.array(v); t = np.arange(8, 601); y = np.array([(v >= s).sum() for s in t], float); m = int((y > 0).sum())      # y falls with t: the line ends at the largest count
        ax.step(t[:m], y[:m], where="post", color=col, lw=1.8, label=name, zorder=z)
        if m:
            ax.plot(t[m - 1], y[m - 1], "o", ms=3.2, color=col, zorder=z)
    if thr and thr > 8:                                                                                                     # 8 is the smallest count a registration can report: the left edge
        ax.axvline(thr, color=INK, lw=0.9, ls=(0, (4, 2)), zorder=2); ax.annotate(f"accept at {thr}", (thr, 1.0), xytext=(3, 2), textcoords="offset points", fontsize=7, color=INK, rotation=90, va="bottom")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(7.6, 600); ax.set_ylim(0.8, 300); ax.set_xticks([10, 30, 100, 300], ["10", "30", "100", "300"]); ax.set_yticks([1, 10, 100], ["1", "10", "100"]); ax.minorticks_off()
    ax.set_title(f"{title} ({n})", fontsize=8, color=INK, loc="left"); ax.set_xlabel("inliers $t$")
axes[0][0].set_ylabel("photos with at least $t$ inliers"); h, l = axes[0][0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.02), handlelength=1.6)
fig.tight_layout(rect=(0, 0.07, 1, 1), w_pad=1.2); out = os.environ.get("ZS_OUT", "figures/zero_shot_counts.pdf"); fig.savefig(out); print(out)
