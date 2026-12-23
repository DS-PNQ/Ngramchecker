"""Figure: an accepted photo at a wrong place that looks like the right one (after the fact, C32): UAV-VisLoc flight 09, row 693. The photo north up, the map
where it registers, the map at its logged position, each as wide as the footprint found. Run beside the outputs of p_c26.py and p_c27.py with
VISLOC_ZERO set:  python make_lookalike_figure.py 09_0694.JPG OUTDIR   -> lookalike_{photo,found,logged}.jpg"""
import glob, json, sys
import cv2, numpy as np
import c27, visloc_full as V

FL, I, PX = "09", 693, 520; A = [r for p in glob.glob(f"c26_{FL}_part*of*.json") for r in json.load(open(p))["records"] if r["i"] == I][0]; B = {r["i"]: r for r in json.load(open(f"c27_visloc_{FL}.json"))["records"]}
a = c27.final(A, B.get(I))["photo"]; gm, b = V.load_map(FL); g = np.asarray(V.truth(FL, [I], gm, b), float)[0]; W = a["width"]
im = cv2.imread(sys.argv[1], cv2.IMREAD_REDUCED_COLOR_2); h, w = im.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), -a["heading"], PX / w); M[:, 2] += (PX - w) / 2, (PX - h) / 2
photo = cv2.warpAffine(im, M, (PX, PX), flags=cv2.INTER_AREA, borderValue=(255, 255, 255))


def crop(e, n, cross):
    r = W / gm.gsd / 2; x, y = e / gm.gsd, (gm.height_m - n) / gm.gsd; k = PX / (2 * r); m = cv2.warpAffine(gm.img, np.float32([[k, 0, PX / 2 - x * k], [0, k, PX / 2 - y * k]]), (PX, PX), flags=cv2.INTER_AREA); m = cv2.cvtColor(m, cv2.COLOR_RGB2BGR); c = PX // 2
    for col, t in (((0, 0, 0), 7), ((255, 255, 255), 3)):
        if cross:
            cv2.line(m, (c - 14, c), (c + 14, c), col, t, cv2.LINE_AA); cv2.line(m, (c, c - 14), (c, c + 14), col, t, cv2.LINE_AA)
        else:
            cv2.circle(m, (c, c), 13, col, t, cv2.LINE_AA)
    return m


for n, x in (("photo", photo), ("found", crop(a["e"], a["n"], False)), ("logged", crop(*g, True))):
    cv2.imwrite(f"{sys.argv[2]}/lookalike_{n}.jpg", x, [cv2.IMWRITE_JPEG_QUALITY, 88])
print(a["width"], a["heading"], a["count"], np.hypot(a["e"] - g[0], a["n"] - g[1]))
