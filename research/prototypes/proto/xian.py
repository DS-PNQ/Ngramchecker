"""C28 data: the unseen-city test flights of XIAN-VisLoc (Bi et al., ISPRS J. 238, 2026) as image and map only (research/prereg_c28.md).
Same interface as visloc_zero.py, so that C26's and C27's scripts run on it unchanged (c28.py puts this module in its place).

photos   N_PHOTOS evenly spaced rows of the flight's table; `photo` reads the file name column and nothing else
map      satellite01.tif of Weinan, which holds both flights, resampled to 0.8 m/px. It is a Web Mercator image, unlike UAV-VisLoc's
         maps, and is placed by its own GeoTIFF tags. The corners in the dataset's table differ from them by 10-35 m.
truth    logged latitude and longitude; read by `truth` only (scoring). The logged altitude is read by the scoring script only.

usage: xian.py DIR     fetches the map, the two tables and the photos from the authors' archive on Hugging Face by range requests"""
import os, sys, csv, math
import numpy as np, cv2
import uavloc_utils as U

ROOT = os.environ.get("XIAN", "../xian"); N_PHOTOS = 100; MAP = "01"
FLIGHTS = ("01", "02")                                         # the two Weinan flights, the "cross-area" test set of the dataset
URL = "https://huggingface.co/datasets/VERYBC/XIAN_Visloc/resolve/main/XIAN_Visloc.zip"; BASE = "XIAN_Visloc/Weinan"


def table(fl):
    with open(f"{ROOT}/{fl}/{fl}.csv", encoding="utf-8-sig") as f:
        return [dict({k.strip(): v for k, v in r.items() if k}, height=r["altitude"]) for r in csv.DictReader(f)]


def pick(n):
    """indices of the N_PHOTOS evenly spaced photos among n"""
    return [int((j + 0.5) * n / N_PHOTOS) for j in range(N_PHOTOS)]


def frames(fl):
    return pick(len(table(fl)))


def photo(fl, i, reduce=2):
    im = cv2.imread(f"{ROOT}/{fl}/drone/{table(fl)[i]['file_name'].strip()}", {1: cv2.IMREAD_COLOR, 2: cv2.IMREAD_REDUCED_COLOR_2}[reduce]); assert im is not None, (fl, i)
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def corners(shape, tags):
    """(lat_top, lon_left, lat_bottom, lon_right) of a Web Mercator GeoTIFF"""
    R = 6378137.0; lat = lambda y: math.degrees(2 * math.atan(math.exp(y / R)) - math.pi / 2); lon = lambda x: math.degrees(x / R)
    (sx, sy), (x, y) = tags[33550][:2], tags[33922][3:5]; return lat(y), lon(x), lat(y - shape[0] * sy), lon(x + shape[1] * sx)


def load_map(fl):
    """(GeoMap, bounds): one map for both flights, made once and kept in the file that uavloc_utils.load_visloc_map looks for"""
    cp = f"cache/visloc_{MAP}_map_0.80.npz"
    if not os.path.exists(cp):
        import tifffile
        p = f"{ROOT}/{MAP}/satellite{MAP}.tif"; img = tifffile.memmap(p, mode="r")[..., :3]
        with tifffile.TiffFile(p) as t:
            b = corners(img.shape, {x.code: x.value for x in t.pages[0].tags.values()})
        mlat, mlon = U._m_per_deg((b[0] + b[2]) / 2); w, h = (b[3] - b[1]) * mlon, (b[0] - b[2]) * mlat; small = U._shrink(img, max(1, int(0.8 / max(w / img.shape[1], h / img.shape[0]))))
        os.makedirs("cache", exist_ok=True); np.savez(cp, img=cv2.resize(small, (round(w / 0.8), round(h / 0.8)), interpolation=cv2.INTER_AREA), bounds=np.array(b))
    return U.load_visloc_map(ROOT, MAP, gsd=0.8, cache_dir="cache")


def truth(fl, idx, gm, bounds):
    """Logged (east, north) of the photos. Scoring only."""
    t = table(fl); return U.visloc_latlon_to_en(gm, bounds, [float(t[i]["latitude"]) for i in idx], [float(t[i]["longitude"]) for i in idx])


def fetch(dest):
    """dest gets UAV-VisLoc's layout: {flight}/{flight}.csv, {flight}/drone/*.jpg, 01/satellite01.tif, satellite_coordinates_range.csv"""
    import requests, zipfile
    global ROOT; ROOT = dest; s = requests.Session(); rf = U.HttpRangeFile(URL, s); info = {i.filename: i for i in zipfile.ZipFile(rf).infolist()}

    def get(name, to):
        if not os.path.exists(f"{dest}/{to}"):
            U._extract_member_remote(rf, info[f"{BASE}/{name}"], dest, None); os.makedirs(os.path.dirname(f"{dest}/{to}"), exist_ok=True); os.replace(f"{dest}/{BASE}/{name}", f"{dest}/{to}")
    get("satellite/satellite_coordinates_range.csv", "satellite_coordinates_range.csv")
    for fl in FLIGHTS:
        get(f"drone/{fl}/{fl}.csv", f"{fl}/{fl}.csv"); t = table(fl)
        for i in [0] + pick(len(t)):                           # photo 0 is not a test photo; it serves to check the map's orientation
            n = t[i]["file_name"].strip(); get(f"drone/{fl}/drone/{n}", f"{fl}/drone/{n}")
        print("fetched the photos of", fl, flush=True)
    get(f"satellite/satellite{MAP}.tif", f"{MAP}/satellite{MAP}.tif"); print("fetched the map", flush=True)


if __name__ == "__main__":
    fetch(sys.argv[1])
