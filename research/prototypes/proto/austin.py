"""C31 data: the photos of AirLock+ (Austin, Texas, August and September 2025) against maps of the same ground from other years
(research/prereg_c31.md). Same interface as visloc_zero.py, so that C26's and C27's scripts run on it unchanged (p_c31.py).

keys     "{map}-{flight}", for example "y2008-1003"; map "mapbox" is the map of the dataset
photos   frames of the nadir video at t = 5, 35, 65, ... s (every third test frame of C24), undistorted, at half resolution
maps     public orthophotos of the Texas Geographic Information Office (data.tnris.org), sampled at the pixels of the dataset's map, so that all
         maps share one frame. 1981 and 1995 are colour infrared.
truth    logged latitude and longitude; read by `truth` only (scoring)

usage: austin.py DIR SHEETS.json YEAR ...    fetches the sheets of a year, one after another, and writes cache/austin_{year}_080.npy
SHEETS.json lists the archive's files over the quadrangles 3097-42 and 3097-43 (austin_sheets.json)"""
import os, sys, json, math
import numpy as np, cv2
import airlock as A, uavloc_utils as U

FLIGHTS_A = ("1001", "1003", "1004", "1006"); STEP = 30.0
MAPS = dict(mapbox=None, y2022="naip22", y2015="top15", y2008="top08", y1995="top96", y1981="nhap81")
FLIGHTS = tuple(f"{m}-{f}" for m in MAPS for f in FLIGHTS_A); frames_of = {}


def frames(key):
    """the times of the photos, in seconds"""
    return [int(t) for t in np.arange(5.0, A.duration(key.split("-")[1]), STEP)]


def photo(key, i, reduce=2):
    return A.frames(key.split("-")[1], [float(i)], reduce)[0][0]


def load_map(key):
    """(GeoMap, frame)"""
    m = key.split("-")[0]; gm, fr = A.load_map(cache="cache/airlock_mapbox_080.npy")
    return (gm if m == "mapbox" else U.GeoMap(np.load(f"cache/austin_{m}_080.npy", mmap_mode="r"), gm.gsd, name=m)), fr


def truth(key, idx, gm, fr):
    """Logged (east, north) of the photos. Scoring only."""
    return A.truth(key.split("-")[1], [float(i) for i in idx], fr)


def utm14(lat, lon):
    """(easting, northing) in zone 14, GRS80, by Krueger's series to the third order (millimetres here)"""
    f = 1 / 298.257222101; n = f / (2 - f); a = 6378137.0 / (1 + n) * (1 + n * n / 4); p, l = np.radians(lat), np.radians(lon + 99.0)
    al = (n / 2 - 2 * n * n / 3 + 5 * n ** 3 / 16, 13 * n * n / 48 - 3 * n ** 3 / 5, 61 * n ** 3 / 240); s = 2 * math.sqrt(n) / (1 + n)
    t = np.sinh(np.arctanh(np.sin(p)) - s * np.arctanh(s * np.sin(p))); x = np.arctan2(t, np.cos(l)); e = np.arcsinh(np.sin(l) / np.hypot(t, np.cos(l)))
    E, N = e.copy(), x.copy()
    for k, c in enumerate(al, 1):
        E += c * np.cos(2 * k * x) * np.sinh(2 * k * e); N += c * np.sin(2 * k * x) * np.cosh(2 * k * e)
    return 500000 + 0.9996 * a * E, 0.9996 * a * N


def grid(gm, fr, step=64):
    """UTM coordinates of every step-th pixel of the common frame (they are smooth, so the rest is interpolated)"""
    H, W = gm.img.shape[:2]; x0, y1, k = fr; r, c = np.arange(0, H + step, step), np.arange(0, W + step, step)
    e, n = (c + 0.5) * gm.gsd, gm.height_m - (r + 0.5) * gm.gsd; X, Y = np.meshgrid(x0 + e / k, y1 + n / k)
    return utm14(np.degrees(2 * np.arctan(np.exp(Y / A.R)) - math.pi / 2), np.degrees(X / A.R)), step


def build(year, dest, sheets):
    """samples the sheets at the pixels of the dataset's map; a later sheet only fills what is still empty"""
    import requests, zipfile, tifffile
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None; gm, fr = A.load_map(cache="cache/airlock_mapbox_080.npy"); (E, N), step = grid(gm, fr); H, W = gm.img.shape[:2]; out = np.zeros((H, W, 3), np.uint8); empty = np.ones((H, W), bool)
    up = lambda z: cv2.warpAffine(z, np.array([[1 / step, 0, 0], [0, 1 / step, 0]], np.float64), (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP); os.makedirs(dest, exist_ok=True)
    for key, _ in sheets:
        z = zipfile.ZipFile(U.HttpRangeFile("https://s3.amazonaws.com/data.tnris.org/" + key, requests.Session())); names = [n for n in z.namelist() if n.lower().endswith((".jp2", ".tif")) and "-cir-50cm" not in n.replace("nc-cir", "")]; assert len(names) == 1, names
        z.extract(names[0], dest); p = os.path.join(dest, names[0])
        if p.endswith(".tif"):
            with tifffile.TiffFile(p) as t:
                g = {x.code: x.value for x in t.pages[0].tags.values()}
            im = np.asarray(Image.open(p))[..., :3]          # LZW, which tifffile does not read by itself
            px, py = g[33550][:2]; x0, y0 = g[33922][3] + px / 2, g[33922][4] - py / 2
        else:
            j = [n for n in z.namelist() if n.lower().endswith(".j2w")][:]; j = [n for n in j if n.rsplit(".", 1)[0] == names[0].rsplit(".", 1)[0]][0]; w = [float(v) for v in z.read(j).split()]; px, py, x0, y0 = w[0], -w[3], w[4], w[5]; assert w[1] == w[2] == 0
            im = np.asarray(Image.open(p))[..., :3]
        k = max(1, round(gm.gsd / px)); im = np.ascontiguousarray(im); h, w_ = im.shape[:2]
        if k > 1:                                            # average before sampling
            im = cv2.resize(im[:h // k * k, :w_ // k * k], (w_ // k, h // k), interpolation=cv2.INTER_AREA); x0, y0, px, py = x0 + (k - 1) / 2 * px, y0 - (k - 1) / 2 * py, px * k, py * k
        u, v = ((E - x0) / px).astype(np.float32), ((y0 - N) / py).astype(np.float32); print(year, names[0], im.shape, f"{px:.3f} m/px", flush=True)
        for r in range(0, H, 1024):                          # cv2.remap wants images below 32768 pixels a side, which a strip and its source window are
            R = min(H, r + 1024); M = np.array([[1 / step, 0, 0], [0, 1 / step, r / step]], np.float64); a, b = (cv2.warpAffine(z_, M, (W, R - r), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP) for z_ in (u, v))
            ok = (a >= 0) & (a <= im.shape[1] - 1) & (b >= 0) & (b <= im.shape[0] - 1)
            if ok.any():
                c0, r0 = max(0, int(a[ok].min()) - 2), max(0, int(b[ok].min()) - 2); s = im[r0:int(b[ok].max()) + 3, c0:int(a[ok].max()) + 3]
                q = cv2.remap(s, a - c0, b - r0, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); m = ok & empty[r:R] & (q.max(2) > 0); out[r:R][m] = q[m]; empty[r:R][m] = False
        os.remove(p)
    print(year, f"empty {empty.mean():.4%}", flush=True); np.save(f"cache/austin_{year}_080.npy", out)


if __name__ == "__main__":
    s = json.load(open(sys.argv[2]))
    for y in sys.argv[3:]:
        build(y, sys.argv[1], s[MAPS[y]])
