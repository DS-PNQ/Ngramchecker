"""C13 follow-up: compare label sources on the same frames, and run the filter on the matcher-free adapter."""
import json, pickle, torch
exec(open("p_c13.py").read().split('R = {}')[0])
o = U.run_particle_filter(grid, sim0, sensors(0), np.random.default_rng(0), NP, BETA, proposals=C.gated_proposals(sim0, grid, BETA, 0.05, ca0)[0])
lab_sets = {"dense-matching fixes (C9)": C.fixes_to_labels(fixes, grid),
            "filter estimate, spread < 100 m (C13)": {k: int(np.argmin(np.sum((grid.centers - o["est"][k]) ** 2, 1))) for k in range(T) if o["spread"][k] < 100},
            "filter estimate, spread < 50 m (C13)": {k: int(np.argmin(np.sum((grid.centers - o["est"][k]) ** 2, 1))) for k in range(T) if o["spread"][k] < 50},
            "true positions at the fix frames (oracle)": {k: true_cell[k] for k in fixes}}
err0 = np.linalg.norm(grid.centers[S0.argmax(1)] - pc, axis=1)
AD, SS = {}, {}
for name, lab in lab_sets.items():
    S1, ad = C.online_adapted_sims(Q, G, lab, "nce", refit_every=12, min_labels=10, lam=1.0, steps=100); AD[name] = ad; SS[name] = S1
common = np.all(np.stack(list(AD.values())), 0)
print(f"common adapted frames: {common.sum()} (from frame {np.argmax(common)})")
out = {}
for name, lab in lab_sets.items():
    le = np.array([np.hypot(*(grid.centers[c] - pc[k])) for k, c in lab.items()])
    e1 = np.linalg.norm(grid.centers[SS[name].argmax(1)] - pc, axis=1)
    out[name] = dict(n=len(lab), wrong=float(np.mean(le > 100)), med0=float(np.median(err0[common])), med1=float(np.median(e1[common])),
                     w0=float(np.mean(err0[common] < 100)), w1=float(np.mean(e1[common] < 100)))
    r = out[name]
    print(f"{name:44s} {r['n']:3d} labels, {r['wrong']:4.0%} wrong | same frames: retrieval median {r['med0']:.0f} -> {r['med1']:.0f} m, <100 m {r['w0']:.0%} -> {r['w1']:.0%}")
sm = np.stack([grid.to_map(s) for s in SS["filter estimate, spread < 100 m (C13)"]]); ca = C.corr_cells(sm)
out["filter_on_C13_adapter"] = pf_rows(sm, ca, {"C8 look-elsewhere, alpha 0.05": dict(proposals=C.gated_proposals(sm, grid, BETA, 0.05, ca)[0]),
                                                "C12 conformal from fixes, alpha 0.10": dict(proposals=c12_props(sm, ca, 0.10))})
json.dump(out, open("p_c13b.json", "w"), indent=1, default=float)
