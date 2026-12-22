"""AirLock+ (Deng, Case, Sentis, WACV 2026; CC BY 4.0) in the frame the C15-C22 prototypes use.

map     Mapbox z17 GeoTIFF (Web Mercator) -> GeoMap at 0.8 m/px. Local east/north = Mercator metres x cos(lat_c), origin at
        the map's south-west corner; the same formula places the ground truth, so its ellipsoid error (< 0.5 % of a
        distance) does not enter the errors we report.
photos  frames of the nadir 1080p video at given times, undistorted to a centred pinhole of the calibration's fx.
log     altitude above take-off. AirLock+ has no heading and no gimbal angle: nadir is assumed, the heading is searched.
        Latitude/longitude are read by `truth` only."""
import os, math, csv
import numpy as np, cv2

ROOT = os.environ["AIRLOCK"]
HIGH = ("1001", "1003", "1004", "1006")            # test flights at 397-452 m
DEV = "1007"                                        # development flight, 350-413 m
LOW = ("1002", "1005")                              # 118-156 m, outside the design (a 480 m footprint)
R = 6378137.0
MAP_TIF = "reference-map/basemap/mapbox-satellite_z17.tif"


def calib():
    """fx, fy, cx, cy and the five plumb_bob coefficients of the 1080p video."""
    f = cv2.FileStorage(f"{ROOT}/uav-video/calibration/dji_air2s_1080p.yaml", cv2.FILE_STORAGE_READ)
    K = f.getNode("camera_matrix").mat(); D = f.getNode("distortion_coefficients").mat().ravel(); assert K.shape == (3, 3) and len(D) == 5
    return K, D


def _tiff_geo(path):
    """(width, height, data offset, x0, y0, pixel size) of the uncompressed single-strip RGB GeoTIFF."""
    import struct
    with open(path, "rb") as f:
        h = f.read(8); en = "<" if h[:2] == b"II" else ">"; assert struct.unpack(en + "H", h[2:4])[0] == 42
        f.seek(struct.unpack(en + "I", h[4:])[0]); n = struct.unpack(en + "H", f.read(2))[0]; tags = {}
        ents = [struct.unpack(en + "HHI4s", f.read(12)) for _ in range(n)]
        for t, ty, c, v in ents:
            sz = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 12: 8}.get(ty, 1) * c; fmt = {3: "H", 4: "I", 12: "d", 1: "B"}.get(ty)
            if fmt is None:
                continue
            if sz <= 4:
                raw = v[:sz]
            else:
                f.seek(struct.unpack(en + "I", v)[0]); raw = f.read(sz)
            tags[t] = struct.unpack(en + fmt * c, raw)
    assert tags[259][0] == 1 and len(tags[273]) == 1 and tags[277][0] == 3, "unexpected TIFF layout"
    return tags[256][0], tags[257][0], tags[273][0], tags[33922][3], tags[33922][4], tags[33550][0]


def load_map(gsd=0.8, cache=None):
    """(GeoMap, frame) with frame = (x0, y1, k): e = (X - x0) k, n = (Y - y1) k, X and Y in Mercator metres."""
    import uavloc_utils as U
    p = f"{ROOT}/{MAP_TIF}"; W, H, off, x0, y0, px = _tiff_geo(p); y1 = y0 - H * px
    lat_c = 2 * math.atan(math.exp((y0 + y1) / 2 / R)) - math.pi / 2; k = math.cos(lat_c)
    if cache and os.path.exists(cache):
        img = np.load(cache, allow_pickle=False)
    else:
        a = np.memmap(p, np.uint8, "r", off, (H, W, 3)); img = cv2.resize(np.asarray(a), (int(round(W * px * k / gsd)), int(round(H * px * k / gsd))), interpolation=cv2.INTER_AREA)
        if cache:
            np.save(cache, img)
    return U.GeoMap(img, gsd, name="AirLock+ Mapbox z17"), (x0, y1, k)


def to_en(lat, lon, frame):
    x0, y1, k = frame; X = R * np.radians(np.asarray(lon, float)); Y = R * np.log(np.tan(np.pi / 4 + np.radians(np.asarray(lat, float)) / 2))
    return np.stack([(X - x0) * k, (Y - y1) * k], -1)


def _telemetry(fl):
    with open(f"{ROOT}/telemetry/uav/DJI_{fl}.csv", encoding="utf-8") as f:
        r = csv.reader(f); next(r); return np.array([[float(x) for x in row] for row in r])


def altitude(fl, times):
    """Logged altitude above take-off at the given times (s). Never returns a position."""
    a = _telemetry(fl); i = np.clip(np.searchsorted(a[:, 0], times), 0, len(a) - 1); return a[i, 3]


def truth(fl, times, frame):
    """Ground truth (east, north) of the drone. Scoring only."""
    a = _telemetry(fl); i = np.clip(np.searchsorted(a[:, 0], times), 0, len(a) - 1); return to_en(a[i, 1], a[i, 2], frame)


def frames(fl, times, reduce=1):
    """Undistorted RGB frames (centred pinhole, focal length fx) at the given times (s), and the horizontal field of view."""
    K, D = calib(); v = cv2.VideoCapture(f"{ROOT}/uav-video/1080p/DJI_{fl}_1080p.mp4"); fps = v.get(cv2.CAP_PROP_FPS); w, h = int(v.get(3)), int(v.get(4)); assert (w, h) == (1920, 1080)
    fx = K[0, 0]; Kn = np.array([[fx, 0, w / 2], [0, fx, h / 2], [0, 0, 1.0]]); m1, m2 = cv2.initUndistortRectifyMap(K, D, None, Kn, (w, h), cv2.CV_16SC2); out = []
    for t in times:
        v.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * fps))); ok, im = v.read(); assert ok, (fl, t)
        im = cv2.remap(im, m1, m2, cv2.INTER_LINEAR); im = im if reduce == 1 else cv2.resize(im, (w // reduce, h // reduce), interpolation=cv2.INTER_AREA)
        out.append(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
    return out, 2 * math.degrees(math.atan(w / 2 / fx))


def duration(fl):
    return float(_telemetry(fl)[-1, 0])
