"""C24 on AirLock+, descriptive analysis after the fact (no hypothesis; run after c24_score.py): how much 236 successes out of 236
show, how far the counts are from the threshold, and which way the remaining errors point.
usage: c24_after.py  -> c24_after.json"""
import json
import numpy as np
import airlock as A, c24_data

HIGH = ("1001", "1003", "1004", "1006"); frame = A.load_map(cache="cache/airlock_mapbox_080.npy")[1]; rows, nb = [], 0; thr = json.load(open("c24_params.json"))["thr"]["airlock"]
for f in HIGH:
    r = c24_data.merged(f"eval_airlock_{f}_token")["records"]; t = np.array([x["k"] for x in r], float); d = np.array([[x["answer"]["e"], x["answer"]["n"]] for x in r]) - A.truth(f, t, frame); h = np.radians([x["answer"]["heading"] for x in r]); nb += -(-len(r) // 6)
    rows += list(zip([f] * len(r), t, np.hypot(*d.T), d[:, 0] * np.sin(h) + d[:, 1] * np.cos(h), d[:, 0] * np.cos(h) - d[:, 1] * np.sin(h), A.altitude(f, t), [x["answer"]["inliers"] for x in r]))      # error along the image's up direction and to its right
e, fw, rt, alt, inl = (np.array([x[k] for x in rows], float) for k in range(2, 7)); n, m = len(rows), int((e < 100).sum()); big = e > 35; tilt = np.degrees(np.arctan2(fw, alt))
out = dict(photos=n, right=m, lower95_photos_independent=0.05 ** (1 / n) if m == n else None, blocks=nb, lower95_blocks_independent=0.05 ** (1 / nb) if m == n else None, threshold=thr, smallest_count=int(inl.min()), counts_percentiles={str(q): float(np.percentile(inl, q)) for q in (5, 50, 95)},
           forward=dict(median_abs=float(np.median(np.abs(fw))), p95_abs=float(np.percentile(np.abs(fw), 95))), sideways=dict(median_abs=float(np.median(np.abs(rt))), p95_abs=float(np.percentile(np.abs(rt), 95)), largest_abs=float(np.abs(rt).max())),
           over_35m=dict(photos=int(big.sum()), per_flight={f: int(sum(b and x[0] == f for x, b in zip(rows, big))) for f in HIGH}, forward=[float(fw[big].min()), float(fw[big].max())], sideways_largest=float(np.abs(rt[big]).max()), tilt_deg=[float(tilt[big].min()), float(tilt[big].max())]),
           per_photo=[dict(flight=x[0], t=float(x[1]), error=round(float(x[2]), 1), forward=round(float(x[3]), 1), right=round(float(x[4]), 1), count=int(x[6])) for x in rows])
json.dump(out, open("c24_after.json", "w"), indent=1); print(json.dumps({k: v for k, v in out.items() if k != "per_photo"}, indent=1))
