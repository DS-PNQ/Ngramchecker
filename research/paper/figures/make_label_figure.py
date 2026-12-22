"""Figure: a photo of UAV-VisLoc's flight 06 whose logged position is six rows off (after the fact, C26). The photo north up at the footprint
width found, the map at the logged position, the map at the place found. The photo is the one of the shifted stretch with the most inliers.
Run from research/prototypes/proto/c26 with VISLOC_ZERO and a cache directory:  python make_label_figure.py OUTDIR  -> label_{photo,logged,found}.jpg"""
import json, sys
import cv2, numpy as np
import visloc_zero as V, uavloc_utils as U, scalefield as SF

PX, SIDE = 520, 420.0
L = json.load(open("c26_labels.json")); w = max(L["wrong_as_logged"], key=lambda x: x["count"]); i = w["row"]; r = next(r for r in json.load(open("c26_06.json"))["records"] if r["i"] == i); a = r["photo"]["answer"]; gm, b = V.load_map("06"); g = np.asarray(V.truth("06", [i, i + w["shift"]], gm, b), float)
alt = SF.nominal_alt(a["width"]); q = U.canonicalize_query(V.photo("06", i), alt, a["heading"], SIDE, PX, SF.HFOV); one = U.canonicalize_query(np.full_like(V.photo("06", i), 255), alt, a["heading"], SIDE, PX, SF.HFOV); q[one < 128] = 255


def crop(p, marks):
    m = U.crop_north_up(gm, p[0], p[1], SIDE, PX).copy()
    for (x, y), cross in marks:
        u, v = int(PX / 2 + (x - p[0]) / SIDE * PX), int(PX / 2 - (y - p[1]) / SIDE * PX)
        for col, t in (((0, 0, 0), 7), ((255, 255, 255), 3)):
            if cross:
                cv2.line(m, (u - 14, v), (u + 14, v), col, t, cv2.LINE_AA); cv2.line(m, (u, v - 14), (u, v + 14), col, t, cv2.LINE_AA)
            else:
                cv2.circle(m, (u, v), 13, col, t, cv2.LINE_AA)
    return m


out = sys.argv[1]
for n, im in (("photo", q), ("logged", crop(g[0], [(g[0], True)])), ("found", crop((a["e"], a["n"]), [((a["e"], a["n"]), False), (g[1], True)]))):
    cv2.imwrite(f"{out}/label_{n}.jpg", cv2.cvtColor(im, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
print(w, a)
