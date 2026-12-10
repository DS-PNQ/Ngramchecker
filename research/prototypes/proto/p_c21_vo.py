"""C21, real frame-to-frame visual odometry for one flight (env FL), research/prereg_c21.md.

For every pair of consecutive photos (k-1, k), photo k (480 m footprint) is registered inside photo k-1's footprint
widened by +-200 m, both warped with the logged attitude (yaw + calibrated offset, pitch, roll) and logged height
(c17.pair_raw, SuperPoint+LightGlue, RANSAC similarity). This is what a downward camera plus attitude and barometer
give without GNSS, as in GeoAnchor's frame-to-frame odometry on the same data. A step is valid when the registration
passes C15's photo-to-photo gate (|rot| <= 15 deg, scale 0.85-1.18) with at least MIN_INL inliers.

The step is turned from a nadir displacement into a GPS-position displacement with the calibrated lever (the same
correction every other system here uses). Ground truth is NOT read here.
  -> cache/vo_FL.npz (de, dn, inl, rot, scale, valid; index k = step from k-1 to k, k >= 1), c21_vo_FL.json"""
import os, json, time
import torch
if os.environ.get("THREADS"):
    torch.set_num_threads(int(os.environ["THREADS"]))
import numpy as np, pandas as pd
import fine as F, uavloc_utils as U, c16, c17

MIN_INL = 20
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
cal = json.load(open(f"p_v2_prep{SUF}.json"))["calibration"]
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]
T = len(df); LIMIT = int(os.environ.get("LIMIT", "0")); N = min(T, LIMIT + 1) if LIMIT else T
alt = df["height"].to_numpy(float); head = (df["Phi1"].to_numpy(float) + cal["offset"]) % 360
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
lever = U.lever_offset(head, cal["fwd"], cal["right"])
M = F.Matcher("lightglue")
out = np.full((T, 6), np.nan); out[:, 5] = 0
prev = F.load_photo(FL, df["filename"][0], 2); t0 = time.time()
for k in range(1, N):
    cur = F.load_photo(FL, df["filename"][k], 2)
    r = c17.pair_raw(M, cur, alt[k], head[k], prev, alt[k - 1], head[k - 1], cal["hfov"], pitch[k], roll[k], pitch[k - 1], roll[k - 1])
    if r is not None:
        g = c16.gated(r[2], r[3], r[4], c16.OLD_GATE)
        de = r[0] - lever[k, 0] + lever[k - 1, 0]; dn = r[1] - lever[k, 1] + lever[k - 1, 1]
        out[k] = (de, dn, r[2], r[3], r[4], float(g >= MIN_INL))
    prev = cur
    if k % 50 == 0:
        print(f"{k}/{N-1} valid {int(out[1:k+1, 5].sum())} {time.time()-t0:.0f}s", flush=True)
tag = f"vo_{FL}" + (f"_lim{LIMIT}" if LIMIT else "")
np.savez(f"cache/{tag}.npz", de=out[:, 0], dn=out[:, 1], inl=out[:, 2], rot=out[:, 3], scale=out[:, 4], valid=out[:, 5])
json.dump(dict(flight=FL, steps=N - 1, valid=int(out[1:N, 5].sum()), min_inl=MIN_INL, seconds=time.time() - t0),
          open(f"c21_{tag}.json", "w"), indent=1)
print("wrote", tag, int(out[1:N, 5].sum()), "valid of", N - 1)
