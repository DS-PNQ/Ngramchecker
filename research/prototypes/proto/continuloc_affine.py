"""Where does the image centre fall on the map? Photo rotated by the logged heading only (no pitch, no roll), matched to the map crop around the logged position,
affine fit as in ContinuLoc's appendix A.2 but with SuperPoint + LightGlue. Compared with the published correction (after the fact, research/continuloc_check.md).
Rows of affine_{fl}.json: photo, centre minus GPS position (east, north), published correction (east, north), inliers, heading.

usage: CONTINUSCENES=DIR python continuloc_affine.py FL N  -> affine_{fl}.json"""
import sys, json, numpy as np, pandas as pd, cv2, torch
torch.set_num_threads(1); cv2.setNumThreads(1)
import continuloc_splits as C, uavloc_utils as U, fine as F
fl, n = sys.argv[1], int(sys.argv[2]); RT = F.ROOTS[fl]; gm, b = U.load_visloc_map(RT, fl, gsd=0.8, cache_dir="cache"); df = pd.read_csv(f"{RT}/{fl}/{fl}.csv"); df.columns = [c.strip() for c in df.columns]
cor, raw, names = C.corrected(fl, gm, b); M = F.Matcher(); cal = json.load(open("p_v2_prep.json" if fl == "03" else f"p_v2_prep_{fl}.json"))["calibration"]; side, gsd = 560.0, 560 / 832
ks = [k for k in np.linspace(5, len(df) - 5, n).astype(int) if not np.isnan(cor[k, 0])]; out = []
for k in ks:
    r = df.iloc[k]; im = F.load_photo(fl, r["filename"], 4); h = (float(r["Phi1"]) + cal["offset"]) % 360
    a = F.warp_ground(im, float(r["height"]), h, cal["hfov"], side, gsd); e, nn = raw[k]
    y0, x0 = (gm.height_m - nn - side / 2) / gm.gsd, (e - side / 2) / gm.gsd; A = np.array([[gsd / gm.gsd, 0, x0], [0, gsd / gm.gsd, y0]], float)
    m = cv2.warpAffine(gm.img, A, (832, 832), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    pa, pb, _ = M(a, m)
    if len(pa) < 8: continue
    H, inl = cv2.estimateAffine2D(pa, pb, ransacReprojThreshold=5.0); g = int(inl.sum()) if inl is not None else 0
    if g < 15: continue
    c = H @ np.array([416, 416, 1.0]); d = np.array([(c[0] - 416) * gsd, -(c[1] - 416) * gsd]); out.append([int(k), *d, *(cor[k] - raw[k]), g, h])
    print(names[k], "heading %3.0f inliers %3d | centre from GPS, affine fit E %6.1f N %6.1f | published E %6.1f N %6.1f" % (h, g, *d, *(cor[k] - raw[k])), flush=True)
X = np.array(out); json.dump(X.tolist(), open(f"affine_{fl}.json", "w"))
for j, x in ((0, "east"), (1, "north")):
    s = np.polyfit(X[:, 1 + j], X[:, 3 + j], 1); print(fl, x, "n", len(X), "slope %.3f intercept %.2f r %.4f" % (*s, np.corrcoef(X[:, 1 + j], X[:, 3 + j])[0, 1]))
print(fl, "median distance as published", np.median(np.hypot(X[:, 3] - X[:, 1], X[:, 4] - X[:, 2])).round(2), "north reversed", np.median(np.hypot(X[:, 3] - X[:, 1], -X[:, 4] - X[:, 2])).round(2))
