"""Figures for the paper. Numbers are copied from the full Kaggle 2xT4 run (report section 11a) and from the CPU
prototypes at reduced scale (report section 12); nothing here is simulated."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"     # categorical slots 1-3, fixed order
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "legend.frameon": False,
                     "font.family": "serif"})

full = {  # window side (km) -> share of target-absent windows whose best peak passes, alpha = 0.05
    "VisLoc 03, full run": ([0.5, 1, 2, 4, 8], [31, 60, 87, 100, 100], [31, 28, 30, 21, 9]),
    "VisLoc 01, full run": ([0.5, 1, 2, 4, 8], [30, 55, 86, 99, 100], [30, 28, 25, 19, 12]),
    "Swiss (sim.), full run": ([0.5, 1, 2, 4], [41, 78, 100, 100], [41, 52, 58, 28]),
}
proto = dict(x=[0.5, 1, 2, 4, 7], c8=[20.4, 19.5, 12.3, 3.6, 2.0], c12=[1.3, 8.1, 2.0, 4.0, 6.0])

fig, axes = plt.subplots(1, 4, figsize=(7.0, 1.95), sharey=True)
for ax, (name, (x, raw, lee)) in zip(axes, full.items()):
    ax.plot(x, raw, "-o", color=BLUE, lw=1.6, ms=3.5, label="raw peak score")
    ax.plot(x, lee, "-o", color=ORANGE, lw=1.6, ms=3.5, label="C8 look-elsewhere test")
    ax.set_title(name, fontsize=7.5, color=INK)
ax = axes[3]
ax.plot(proto["x"], proto["c8"], "-o", color=ORANGE, lw=1.6, ms=3.5)
ax.plot(proto["x"], proto["c12"], "-o", color=AQUA, lw=1.6, ms=3.5, label="C12 conformal, from own fixes")
ax.set_title("VisLoc 03, reduced scale", fontsize=7.5, color=INK)
for ax in axes:
    ax.set_xscale("log"); ax.set_xticks([0.5, 1, 2, 4, 8]); ax.set_xticklabels(["0.5", "1", "2", "4", "8"])
    ax.minorticks_off(); ax.axhline(5, color=INK2, lw=0.8, ls=":"); ax.set_xlabel("window side (km)")
    ax.set_ylim(-3, 103)
axes[0].set_ylabel("false peaks accepted (%)")
axes[0].text(0.52, 7.5, r"$\alpha$ = 5%", fontsize=6.5, color=INK2)
h = [axes[0].lines[0], axes[0].lines[1], axes[3].lines[1]]
fig.legend(h, [l.get_label() for l in h], loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.13), fontsize=7.5)
fig.tight_layout(pad=0.3)
fig.savefig("figures/calibration.pdf", bbox_inches="tight")

# filter: share of frames more than 500 m off and p90 error, flight 03, full run and reduced scale
fig, axes = plt.subplots(1, 2, figsize=(7.0, 1.9))
rules = ["AMCL", "robust", "C8", "C12"]
full_over = [21, 18, 3, None]; full_p90 = [1743, 1496, 153, None]
red_over = [15, 4, 3, 1]; red_p90 = [1202, 212, 155, 130]
import numpy as np
xi = np.arange(len(rules)); w = 0.38
for ax, (fv, rv, lab) in zip(axes, [(full_over, red_over, "frames > 500 m off (%)"), (full_p90, red_p90, "90th-percentile error (m)")]):
    ax.bar(xi - w / 2, [v if v is not None else 0 for v in fv], w * 0.95, color=BLUE, label="full run (ViT-B, 768 photos, 4 seeds)")
    ax.bar(xi + w / 2, [v if v is not None else 0 for v in rv], w * 0.95, color=ORANGE, label="reduced scale (ViT-S, 192 photos, 4 seeds)")
    for i, (a, b) in enumerate(zip(fv, rv)):
        for dx, v in ((-w / 2, a), (w / 2, b)):
            ax.text(i + dx, (60 if v is None else v * 1.04) if lab.startswith("90") else ((0 if v is None else v) + 0.5),
                    "not run" if v is None else (f"{v}" if lab.startswith("90") else f"{v}%"), ha="center", va="bottom", fontsize=6.3, color=INK2)
    ax.set_xticks(xi); ax.set_xticklabels(rules); ax.set_ylabel(lab); ax.grid(axis="x", visible=False)
    if lab.startswith("90"):
        ax.set_yscale("log"); ax.set_ylim(50, 4000); ax.minorticks_off()
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.1), fontsize=7)
fig.tight_layout(pad=0.3)
fig.savefig("figures/filter.pdf", bbox_inches="tight")
print("ok")
