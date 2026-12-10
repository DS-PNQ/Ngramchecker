"""Figures for C15 (verified registration). Reads data/v2_errors.npz and data/v2_results.json, which
proto/collect_v2.py writes from the CPU runs. ContinuLoc points are copied from its paper (Tables 3, 4, 10 and 11).
Run from research/paper: python figures/make_v2_figures.py"""
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"     # categorical slots 1-3, fixed order
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "legend.frameon": False,
                     "font.family": "serif"})

Z = np.load("data/v2_errors.npz")
R = json.load(open("data/v2_results.json"))
T = 768


def seq(tag):
    keys = sorted(k for k in Z.files if k.startswith(f"seq_{tag}_"))
    return np.stack([Z[k] for k in keys]) if keys else None


def single(split):
    for suf in ("_r200c280f_qv2", "_r200c280f", "_r280f", ""):
        k = f"p_v2_single_{split}_self{suf}"
        if k in Z.files:
            return Z[k], suf
    return None, None


def cdf(ax, e, color, label, ls="-"):
    e = np.sort(np.asarray(e, float))
    ax.step(e, np.arange(1, len(e) + 1) / len(e) * 100, where="post", color=color, lw=1.6, ls=ls, label=label)


E_fn = seq("tb2")
E_tb = seq("tb")
E_seq = E_fn if E_fn is not None else (E_tb if E_tb is not None else seq("notb"))
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.35), sharey=True)
panels = [("same-area: every 5th photo", "same", E_seq[:, 2::5] if E_seq is not None else None,
           [("ContinuLoc", 91.28), ("ContinuLoc + GIM", 99.33), ("best retrieval baseline", 32.21)]),
          ("cross-area: last 20% of photos", "cross", E_seq[:, int(0.8 * T):] if E_seq is not None else None,
           [("ContinuLoc", 87.33), ("ContinuLoc + GIM", 98.00)])]
for ax, (title, split, es, refs) in zip(axes, panels):
    a, suf = single(split)
    if es is not None:
        cdf(ax, es.ravel(), BLUE, f"C15 in the filter ({es.shape[0]} seed{'s' if es.shape[0] > 1 else ''} pooled)")
    fin = None
    for k in (f"p_d2d_p_v2_single_{split}_self_r200c280f_qv2_hop2", f"p_d2d_p_v2_single_{split}_self{suf}"):
        if k in Z.files:
            fin = Z[k]
            break
    if a is not None:
        cdf(ax, fin if fin is not None else a[:, 2], ORANGE,
            "C15 single photo (top-5 verified, photo-to-photo fallback)" if fin is not None else "C15 single photo, top-5 verified")
        cdf(ax, a[:, 1], AQUA, "retrieval top-1 (self-adapted)")
    for i, (name, r) in enumerate(refs):
        ax.plot([100], [r], marker="D", ms=4.5, color=INK, mec="white", mew=0.6, zorder=5, ls="none")
        dy = {"ContinuLoc + GIM": 2, "ContinuLoc": -8}.get(name, -3)
        ax.annotate(name, (100, r), xytext=(6, dy), textcoords="offset points", fontsize=6.5, color=INK2)
    ax.axvline(100, color=INK2, lw=0.8, ls=":")
    ax.set_xscale("log"); ax.set_xlim(1, 2000); ax.set_ylim(0, 101)
    ax.set_xticks([1, 10, 25, 100, 1000]); ax.set_xticklabels(["1", "10", "25", "100", "1000"]); ax.minorticks_off()
    ax.set_xlabel("error against logged GPS (m)"); ax.set_title(title, fontsize=7.5, color=INK)
axes[0].set_ylabel("photos within error (%)")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.1), fontsize=7)
fig.tight_layout(pad=0.3)
fig.savefig("figures/v2_cdf.pdf", bbox_inches="tight")
print("wrote figures/v2_cdf.pdf")

# error along the flight: every seed of the final C15 filter, and the two earlier versions
fig, ax = plt.subplots(figsize=(7.0, 1.9))
x = np.arange(T)
for E, color, lab in ((seq("notb"), AQUA, "no drift tracking"), (E_tb, ORANGE, "drift tracking, AMCL on every photo without a fix"),
                      (E_fn, BLUE, "C15: AMCL only when lost, re-anchoring")):
    if E is None:
        continue
    for i, e in enumerate(E):
        ax.plot(x, np.maximum(e, 0.3), color=color, lw=0.7, alpha=0.85,
                label=f"{lab} ({len(E)} seed{'s' if len(E) > 1 else ''})" if i == 0 else None)
ax.axhline(100, color=INK2, lw=0.8, ls=":")
ax.text(T - 2, 112, "100 m", ha="right", fontsize=6.5, color=INK2)
ax.set_yscale("log"); ax.set_ylim(0.3, 700); ax.set_xlim(0, T - 1)
ax.set_yticks([1, 10, 100]); ax.set_yticklabels(["1", "10", "100"]); ax.minorticks_off()
ax.set_xlabel("photo index along the flight (cold start at 0)"); ax.set_ylabel("error (m)")
ax.legend(loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.22), fontsize=6.5)
fig.tight_layout(pad=0.3)
fig.savefig("figures/v2_traces.pdf", bbox_inches="tight")
print("wrote figures/v2_traces.pdf")
