"""Figure: a mirror-symmetric place. The flipped development photo that registers with the most inliers (C24, UAV-VisLoc flight 03),
the photo itself, and the map where the flipped photo was placed. Needs the data set and C24's committed outputs; run from the
directory with the prototypes' data links (as p_c24.py):  python make_palindrome_figure.py OUTDIR   -> palindrome_{photo,flipped,map}.jpg"""
import sys, json, math
import numpy as np, cv2, pandas as pd
import uavloc_utils as U, fine as F, c24_data

SIDE, PX = 330.0, 520
rec = json.load(open("c24_null_visloc_03.json"))["records"]; r, t = max(((r, t) for r in rec for t in r["tried"]), key=lambda x: min(x[1]["g1"], x[1]["g2"])); k = int(r["k"]); fl = c24_data.open_flight("visloc:03"); im, alt, pitch, roll, hfov = fl.photo(k)
RT = F.ROOTS["03"]; df = pd.read_csv(f"{RT}/03/03.csv"); df.columns = [c.strip() for c in df.columns]; cal = json.load(open("p_v2_prep.json"))["calibration"]; gt = np.asarray(U.visloc_latlon_to_en(fl.gm, fl.bounds, df["lat"], df["lon"]))[k]; yaw = (float(df["Phi1"][k]) + cal["offset"]) % 360


def north_up(img, heading, rl):
    """the photo drawn north up (as uavloc_utils.canonicalize_query does), white where it does not cover the ground"""
    h, w = img.shape[:2]; f = (w / 2) / math.tan(math.radians(hfov) / 2); K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1.0]]); R = U.camera_rotation(heading, pitch, rl).T; s = SIDE / PX
    A = np.array([[s, 0, s * 0.5 - SIDE / 2], [0, -s, SIDE / 2 - s * 0.5], [0, 0, 1.0]]); G = K @ np.stack([R[:, 0], R[:, 1], -R @ np.array([0.0, 0.0, alt])], 1)
    return cv2.warpPerspective(img, G @ A, (PX, PX), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))


e, n = t["r2"][:2]; lev = U.lever_offset(np.array([t["h2"]]), cal["fwd"], cal["right"])[0]; a = north_up(im, yaw, roll); b = north_up(cv2.flip(im, 1), t["h2"], -roll); c = U.crop_north_up(fl.gm, e, n, SIDE, PX).copy()


def mark(img, de, dn, cross):
    x, y = int(PX / 2 + de / SIDE * PX), int(PX / 2 - dn / SIDE * PX)
    for col, w in (((0, 0, 0), 7), ((255, 255, 255), 3)):
        if cross:
            cv2.line(img, (x - 13, y), (x + 13, y), col, w, cv2.LINE_AA); cv2.line(img, (x, y - 13), (x, y + 13), col, w, cv2.LINE_AA)
        else:
            cv2.circle(img, (x, y), 12, col, w, cv2.LINE_AA)


mark(c, 0, 0, True); mark(c, gt[0] - e, gt[1] - n, False)
for name, img in (("photo", a), ("flipped", b), ("map", c)):
    cv2.imwrite(f"{sys.argv[1]}/palindrome_{name}.jpg", cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
print("photo", k, "inliers", t["g1"], t["g2"], "distance to the logged position", round(math.hypot(e - gt[0], n - gt[1]), 1), "m; after the lever arm", round(math.hypot(e - lev[0] - gt[0], n - lev[1] - gt[1]), 1), "m; heading found", round(t["h2"], 1), "logged", round(yaw, 1))
