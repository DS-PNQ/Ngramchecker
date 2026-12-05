"""C12 in the filter, C13 (labels without a dense matcher) and C14 (does the adapter sharpen the landscape the gate tests?)."""
import time, json, pickle, torch
from common03 import *
torch.set_num_threads(4)
t0 = time.time()
p1 = pickle.load(open("cache/pass1_03.pkl", "rb")); fixes = p1["fixes"]; fix_pos = {k: np.array(v[:2]) for k, v in fixes.items()}
SEEDS, NP, BETA, SKIP = 4, 2000, 40.0, 20
far_from = lambda pos, k, labs, d=400: len([j for j in labs if j < k]) >= 10 and np.min(np.linalg.norm(pos[[j for j in labs if j < k]] - pos[k], axis=1)) > d

def c12_props(sim, ca, alpha, alpha_cold=0.01, min_cal=10):
    """Recovery proposals gated by conformal calibration from earlier fixes; C8 at alpha_cold until enough fixes."""
    props, null = [], []
    for k in range(T):
        S = sim[k]
        t = C.peak_test(S, grid, ca); s = -np.log(max(t["p_post"], 1e-300))
        if len(null) >= min_cal:
            ok_ = (1 + np.sum(np.array(null) >= s)) / (len(null) + 1) <= alpha
        else:
            ok_ = t["p_post"] < alpha_cold
        if ok_:
            p = np.exp(BETA * (S - S.max())); props.append(p / p.sum())
        else:
            props.append(None)
        if k in fix_pos:     # the fix arrives after frame k is processed
            m = np.hypot(grid.E - fix_pos[k][0], grid.N - fix_pos[k][1]) > grid.crop_m
            null.append(-np.log(max(C.peak_test(S, grid, ca, mask=m)["p_post"], 1e-300)))
    return props

def pf_rows(sim, ca, variants):
    rows = {}
    for name, kw in variants.items():
        errs, inj = [], []
        for s in range(SEEDS):
            o = U.run_particle_filter(grid, sim, sensors(s), np.random.default_rng(s), NP, BETA, **kw)
            e = np.linalg.norm(o["est"] - pc, axis=1)[SKIP:]; errs.append(e); inj.append(np.sum(o["injected"]))
        E_ = np.concatenate(errs)
        rows[name] = dict(median_m=float(np.median(E_)), p90_m=float(np.percentile(E_, 90)), within_50m=float(np.mean(E_ < 50)),
                          over_500m=float(np.mean(E_ > 500)), per_seed=[float(np.median(e)) for e in errs], injected=float(np.mean(inj)))
        r = rows[name]
        print(f"   {name:44s} median {r['median_m']:5.0f}  p90 {r['p90_m']:6.0f}  <50 m {r['within_50m']:4.0%}  >500 m {r['over_500m']:4.0%}  "
              f"seeds {' '.join(f'{x:.0f}' for x in r['per_seed'])}  injected {r['injected']:.0f}", flush=True)
    return rows

R = {}
print("== C12 in the filter (zero-shot similarities, no refinement)")
R["c12_filter"] = pf_rows(sim0, ca0, {
    "AMCL": dict(),
    "C8 look-elsewhere, alpha 0.05": dict(proposals=C.gated_proposals(sim0, grid, BETA, 0.05, ca0)[0]),
    "C12 conformal from fixes, alpha 0.05": dict(proposals=c12_props(sim0, ca0, 0.05)),
    "C12 conformal from fixes, alpha 0.10": dict(proposals=c12_props(sim0, ca0, 0.10)),
})
print(f"({time.time()-t0:.0f}s)")

print("== C13: where the labels come from")
o = U.run_particle_filter(grid, sim0, sensors(0), np.random.default_rng(0), NP, BETA, proposals=C.gated_proposals(sim0, grid, BETA, 0.05, ca0)[0])
tests = [C.peak_test(sim0[k], grid, ca0) for k in range(T)]
lab_sets = {"dense-matching fixes (C9)": C.fixes_to_labels(fixes, grid)}
for a in (0.05, 0.01):
    lab_sets[f"significant peak (C8 p < {a}) agreeing with the filter"] = {
        k: tests[k]["peak"] for k in range(T)
        if tests[k]["p_post"] < a and np.hypot(*(grid.centers[tests[k]["peak"]] - o["est"][k])) < 100}
lab_sets["filter estimate when its spread is < 100 m"] = {k: int(np.argmin(np.sum((grid.centers - o["est"][k]) ** 2, 1))) for k in range(T) if o["spread"][k] < 100}
lab_sets["true positions (oracle)"] = {k: true_cell[k] for k in fixes}
err0 = np.linalg.norm(grid.centers[S0.argmax(1)] - pc, axis=1)
R["c13"] = {}; ADAPT = {}
for name, lab in lab_sets.items():
    le = np.array([np.hypot(*(grid.centers[c] - pc[k])) for k, c in lab.items()])
    S1, ad = C.online_adapted_sims(Q, G, lab, "nce", refit_every=12, min_labels=10, lam=1.0, steps=100)
    e1 = np.linalg.norm(grid.centers[S1.argmax(1)] - pc, axis=1)
    fm = np.array([far_from(pc, k, lab) for k in range(T)])
    r = dict(n=len(lab), label_err_median=float(np.median(le)), label_wrong=float(np.mean(le > 100)), adapted=int(ad.sum()),
             ret_med_0=float(np.median(err0[ad])), ret_med_1=float(np.median(e1[ad])), w100_0=float(np.mean(err0[ad] < 100)), w100_1=float(np.mean(e1[ad] < 100)),
             far=int(fm.sum()), far_med_0=float(np.median(err0[fm])) if fm.any() else None, far_med_1=float(np.median(e1[fm])) if fm.any() else None)
    R["c13"][name] = r; ADAPT[name] = S1
    print(f"   {name:58s} {r['n']:3d} labels, median error {r['label_err_median']:5.0f} m, {r['label_wrong']:4.0%} > 100 m | retrieval "
          f"{r['ret_med_0']:.0f} -> {r['ret_med_1']:.0f} m, <100 m {r['w100_0']:.0%} -> {r['w100_1']:.0%} | far frames ({r['far']}): "
          f"{r['far_med_0'] or float('nan'):.0f} -> {r['far_med_1'] or float('nan'):.0f} m", flush=True)
print(f"({time.time()-t0:.0f}s)")

print("== C14: what the adapter does to the landscape the gate tests")
R["c14"] = {}
for name, S in [("zero-shot", S0), ("adapted, dense-matching fixes", ADAPT["dense-matching fixes (C9)"]),
                ("adapted, significant peaks p < 0.01", ADAPT["significant peak (C8 p < 0.01) agreeing with the filter"])]:
    sm = np.stack([grid.to_map(s) for s in S]); ca = C.corr_cells(sm)
    tt = [C.peak_test(sm[k], grid, ca) for k in range(T)]
    ok = np.array([np.hypot(*(grid.centers[t["peak"]] - pc[k])) < 100 for k, t in enumerate(tt)])
    pp = np.array([t["p_post"] for t in tt])
    au = C.auroc(ok, -np.log(np.maximum(pp, 1e-300)))
    cal = C.window_calibration(sm, grid, pc, [500, 2000, 7000], ca, np.random.default_rng(0), n_windows=2)
    fa = [float(np.mean(cal[s][:, 2] < 0.05)) for s in (500, 2000, 7000)]
    r = dict(corr_cell_cells=ca, right=float(ok.mean()), auroc=au, pass05=float(np.mean(pp < 0.05)), right_passed05=float(np.mean(pp[ok] < 0.05)),
             wrong_among05=float(np.mean(~ok[pp < 0.05])) if np.any(pp < 0.05) else None, false_accept_05=fa)
    R["c14"][name] = r
    print(f"   {name:38s} corr cell {ca:4.0f} cells | right peaks {ok.mean():.0%} | AUROC {au:.3f} | alpha 0.05: right passed {r['right_passed05']:.0%}, "
          f"wrong among passed {r['wrong_among05'] if r['wrong_among05'] is None else round(100*r['wrong_among05'])}% | target-absent 0.5/2/7 km: "
          + " ".join(f"{x:.0%}" for x in fa), flush=True)
    if name != "zero-shot":
        R["c14"][name]["filter"] = pf_rows(sm, ca, {"C8 look-elsewhere, alpha 0.05": dict(proposals=C.gated_proposals(sm, grid, BETA, 0.05, ca)[0]),
                                                    "C12 conformal from fixes, alpha 0.10": dict(proposals=c12_props(sm, ca, 0.10))})
json.dump(R, open("p_c13.json", "w"), indent=1, default=float)
print(f"done ({time.time()-t0:.0f}s)")
