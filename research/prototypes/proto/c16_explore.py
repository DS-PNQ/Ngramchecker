"""Exploratory analysis of the C16 evaluation (NOT pre-registered; uses ground truth on test photos, so nothing here
may feed back into a method without a new pre-registered test). -> c16_explore.json
 1. attribution: for each photo placed within 100 m by C16 but not by C15, why (candidate rank >= 5, i.e. needs
    K = 10; fewer inliers than C15's threshold; fallback);
 2. the gate: registrations C15's gate passes with >= threshold inliers that C16's gate rejects, right or wrong;
 3. separation: inliers of map registrations that did not end within 100 m of the truth;
 4. remaining failures: a registration within 100 m but below threshold (and its inliers), or none."""
import json
import numpy as np
P = json.load(open("c16_params.json"))
C15THR = {"01": {200.0: 40, 280.0: 40}, "04": {200.0: 70, 280.0: 160}}      # p_v2_single_*.json thr_per_pass
out = dict(attribution={}, gate={}, separation={}, failures={})
tot = wrong = wrong8 = wrong8g = 0; wmax = 0
for fl in ("01", "04"):
    g = P["flights"][fl]["gate"]; th = P["flights"][fl]["thr"]
    for sp in ("same", "cross"):
        key = f"{fl}_{sp}"
        a15 = np.load(f"cache/p_v2_single_{fl}_{sp}_self_r200c280f_qv2.npy"); a16 = np.load(f"cache/p_c16_single_{fl}_{sp}.npy")
        d15 = np.load(f"cache/p_d2d_p_v2_single_{fl}_{sp}_self_r200c280f_qv2_hop2.npy").reshape(-1, 6)
        d16 = np.load(f"cache/p_d2d_c16_p_c16_single_{fl}_{sp}_hop2.npy").reshape(-1, 6)
        L = np.load(f"cache/p_c16_single_{fl}_{sp}_log.npy")

        def fin(a, d):
            e = a[:, 2].copy(); src = np.where(a[:, 3] == 1, "map", "none").astype(object)
            for r in d:
                m = a[:, 0] == r[0]; e[m] = r[2]
                if r[3] == 1:
                    src[m] = "fallback"
            return e, src
        e15, _ = fin(a15, d15); e16, s16 = fin(a16, d16)
        cats = {"rank>=5": 0, "rank>=5 and below C15 threshold": 0, "below C15 threshold": 0, "fallback": 0, "other": 0}
        for i in np.where((e16 < 100) & (e15 >= 100))[0]:
            k = int(a16[i, 0])
            if s16[i] != "map":
                cats["fallback" if s16[i] == "fallback" else "other"] += 1; continue
            acc = L[(L[:, 0] == k) & (L[:, 6] == 1)][0]
            if int(acc[2]) >= 5:
                cats["rank>=5"] += 1
                if acc[3] < C15THR[fl][acc[1]]:
                    cats["rank>=5 and below C15 threshold"] += 1
            elif acc[3] < C15THR[fl][acc[1]]:
                cats["below C15 threshold"] += 1
            else:
                cats["other"] += 1
        out["attribution"][key] = cats
        inl, rot, sc, err, r = L[:, 3], L[:, 4], L[:, 5], L[:, 7], L[:, 1]
        valid = inl >= 0
        thr = np.where(r == 200, th["200"], th["280"])
        lns = np.log(np.where(valid, sc, 1.0))
        oldg = valid & (inl >= 8) & (np.abs(rot) <= 15) & (sc > 0.85) & (sc < 1.18)
        newg = valid & (inl >= 8) & (np.abs(rot) <= g["rot"]) & (lns >= g["lnscale"][0]) & (lns <= g["lnscale"][1])
        bl = oldg & ~newg & (inl >= thr)
        out["gate"][key] = dict(blocked=int(bl.sum()), blocked_wrong=int((bl & ~(err < 100)).sum()), blocked_right=int((bl & (err < 100)).sum()))
        w = ~(err < 100)
        tot += len(L); wrong += int(w.sum()); wrong8 += int((w & (inl >= 8)).sum()); wrong8g += int((w & oldg).sum())
        wmax = max(wmax, int(inl[w].max()))
        unv = a16[a16[:, 3] == 0, 0].astype(int); weak = []; none = 0
        for k in unv:
            l = L[L[:, 0] == k]; right = l[l[:, 7] < 100]
            if len(right):
                weak.append(int(right[:, 3].max()))
            else:
                none += 1
        out["failures"][key] = dict(unverified=int(len(unv)), right_but_weak=len(weak), weak_9plus=int(sum(x >= 9 for x in weak)),
                                    weak_inliers=sorted(weak), nothing_right=none)
out["separation"] = dict(registrations=tot, not_within_100m=wrong, with_8plus=wrong8, with_8plus_in_c15_gate=wrong8g, max_inliers=wmax)
json.dump(out, open("c16_explore.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items()}, indent=None)[:2000])
