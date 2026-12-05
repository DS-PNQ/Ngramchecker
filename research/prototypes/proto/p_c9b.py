exec(open("p_c9.py").read().split("labels = C.fixes_to_labels")[0])
labels = C.fixes_to_labels(fx, grid)
err0 = np.linalg.norm(grid.centers[S0.argmax(1)] - pc, axis=1)
keys = np.array(sorted(labels))
def far_mask(min_d=400):
    m = np.zeros(T, bool)
    for k in range(T):
        use = keys[keys < k]
        if len(use) >= 10:
            m[k] = np.min(np.linalg.norm(pc[use] - pc[k], axis=1)) > min_d
    return m
fm = far_mask()
for kw in [dict(lam=1.0, steps=100), dict(lam=1.0, steps=250), dict(lam=0.3, steps=150), dict(lam=3.0, steps=150)]:
    S1, ad = C.online_adapted_sims(Q, G, labels, "nce", refit_every=12, min_labels=10, **kw)
    e1 = np.linalg.norm(grid.centers[S1.argmax(1)] - pc, axis=1)
    print(f"nce {kw}: all adapted {np.median(err0[ad]):.0f}->{np.median(e1[ad]):.0f} m | >400 m from any label ({fm.sum()} frames): "
          f"{np.median(err0[fm]):.0f}->{np.median(e1[fm]):.0f} m, <100 m {np.mean(err0[fm]<100):.0%}->{np.mean(e1[fm]<100):.0%}", flush=True)
    sim1 = np.stack([grid.to_map(s) for s in S1]); ca1 = C.corr_cells(sim1)
    meds = []
    for seed in range(3):
        sens = U.simulate_sensors(np.random.default_rng(100 + seed), dict(e=gt[:, 0], n=gt[:, 1], heading=head, alt=alts))
        for nm, sm, c_ in [("zero-shot", sim0, ca), ("adapted", sim1, ca1)]:
            pr, _ = C.gated_proposals(sm, grid, 40.0, 0.05, c_)
            oo = U.run_particle_filter(grid, sm, sens, np.random.default_rng(seed), n_particles=2000, beta=40.0, proposals=pr)
            e = np.linalg.norm(oo["est"] - pc, axis=1); meds.append((seed, nm, np.median(e[60:]), np.mean(e[60:] > 500)))
    print("   PF (LEE recovery, no refinement), after frame 60:", "; ".join(f"s{s} {nm} {m:.0f} m/{o:.0%}" for s, nm, m, o in meds), flush=True)
