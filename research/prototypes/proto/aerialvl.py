"""AerialVL (He et al., IEEE RA-L 2024; CC BY 4.0): 11 nadir sequences over one satellite map. The files give an image, a time
and a position; there is no heading, no height and no camera calibration, so all three are searched or left out.

data     49 evenly spaced frames per sequence, stored as {sequence}/{index:05d}.jpg without their positions; truth.json holds
         the original names (time and position) and is read by `truth` only.
map      map_1.tif, WGS84, about 0.96 m/px, resampled to 0.8 m/px."""
import os, json, math, glob, struct
import numpy as np, cv2

ROOT = os.environ.get("AERIALVL", "")
A_, F_ = 6378137.0, 1 / 298.257223563
E2 = F_ * (2 - F_)


def sequences():
    return sorted(d for d in os.listdir(ROOT) if os.path.isdir(f"{ROOT}/{d}"))


def frames(seq):
    """indices of the stored frames, in order"""
    return [int(os.path.basename(p)[:-4]) for p in sorted(glob.glob(f"{ROOT}/{seq}/*.jpg"))]


def photo(seq, i, reduce=1):
    return cv2.cvtColor(cv2.imread(f"{ROOT}/{seq}/{i:05d}.jpg", {1: cv2.IMREAD_COLOR, 2: cv2.IMREAD_REDUCED_COLOR_2}[reduce]), cv2.COLOR_BGR2RGB)


def _geo(path):
    with open(path, "rb") as f:
        h = f.read(8); en = "<" if h[:2] == b"II" else ">"; assert struct.unpack(en + "H", h[2:4])[0] == 42
        f.seek(struct.unpack(en + "I", h[4:])[0]); n = struct.unpack(en + "H", f.read(2))[0]; t = {}
        for tag, ty, c, v in [struct.unpack(en + "HHI4s", f.read(12)) for _ in range(n)]:
            if tag in (33550, 33922):
                f.seek(struct.unpack(en + "I", v)[0]); t[tag] = struct.unpack(en + "d" * c, f.read(8 * c))
    return t[33922][3], t[33922][4], t[33550][0], t[33550][1]


def _metres_per_degree(lat):
    s = math.sin(math.radians(lat)); w = 1 - E2 * s * s
    return math.radians(1) * A_ / math.sqrt(w) * math.cos(math.radians(lat)), math.radians(1) * A_ * (1 - E2) / w ** 1.5      # per degree of longitude, latitude


def load_map(gsd=0.8, cache=None):
    """(GeoMap, frame); frame = (lon0, lat_south, metres per degree of longitude and latitude), origin at the south-west corner"""
    import uavloc_utils as U
    lon0, lat0, dx, dy = _geo(f"{ROOT}/map_1.tif")
    if cache and os.path.exists(cache):
        z = np.load(cache, allow_pickle=False); img, H = z["img"], int(z["H"])
        kx, ky = _metres_per_degree(lat0 - H * dy / 2)
    else:
        a = cv2.cvtColor(cv2.imread(f"{ROOT}/map_1.tif", cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB); H, W = a.shape[:2]; kx, ky = _metres_per_degree(lat0 - H * dy / 2)
        img = cv2.resize(a, (int(round(W * dx * kx / gsd)), int(round(H * dy * ky / gsd))), interpolation=cv2.INTER_LINEAR)
        if cache:
            np.savez(cache, img=img, H=H)
    return U.GeoMap(img, gsd, name="AerialVL map_1"), (lon0, lat0 - H * dy, kx, ky)


def truth(seq, idx, frame):
    """Ground truth (east, north) of the frames. Scoring only."""
    t = json.load(open(f"{ROOT}/truth.json"))[seq]; name = dict(zip(t["idx"], t["names"])); lon0, lat1, kx, ky = frame; out = []
    for i in idx:
        _, _, lon, lat, _ = os.path.basename(name[int(i)]).split("@"); out.append(((float(lon) - lon0) * kx, (float(lat) - lat1) * ky))      # @time@longitude@latitude@.png
    return np.array(out)
