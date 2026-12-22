"""C26 data: UAV-VisLoc flights as image and map only (research/prereg_c26.md).

photos   N_PHOTOS evenly spaced rows of the flight's CSV; `photo` reads the file name column and nothing else
map      the flight's satellite image(s), resampled to 0.8 m/px by uavloc_utils.load_visloc_map
truth    logged latitude and longitude; read by `truth` only (scoring)

usage: visloc_zero.py DIR FLIGHT ...     fetches the maps, the tables and the N_PHOTOS photos of the flights from the authors'
                                         archive on Google Drive by range requests; nothing else of the archive is transferred"""
import os, sys, csv
import numpy as np, cv2
import uavloc_utils as U

ROOT = os.environ.get("VISLOC_ZERO", "../visloc_zero"); N_PHOTOS = 36
FLIGHTS = ("02", "05", "06", "08", "09", "10", "11")          # not 01, 03, 04 (used by C8-C24) and not 07 (its map is 50 m wide)


def table(fl):
    with open(f"{ROOT}/{fl}/{fl}.csv", encoding="utf-8-sig") as f:
        return [{k.strip(): v for k, v in r.items() if k} for r in csv.DictReader(f)]


def pick(n):
    """indices of the N_PHOTOS evenly spaced photos among n"""
    return [int((j + 0.5) * n / N_PHOTOS) for j in range(N_PHOTOS)]


def frames(fl):
    return pick(len(table(fl)))


def photo(fl, i, reduce=2):
    im = cv2.imread(f"{ROOT}/{fl}/drone/{table(fl)[i]['filename'].strip()}", {1: cv2.IMREAD_COLOR, 2: cv2.IMREAD_REDUCED_COLOR_2}[reduce]); assert im is not None, (fl, i)
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def load_map(fl):
    """(GeoMap, bounds)"""
    return U.load_visloc_map(ROOT, fl, gsd=0.8, cache_dir="cache")


def truth(fl, idx, gm, bounds):
    """Logged (east, north) of the photos. Scoring only."""
    t = table(fl); return U.visloc_latlon_to_en(gm, bounds, [float(t[i]["lat"]) for i in idx], [float(t[i]["lon"]) for i in idx])


def fetch(dest, flights):
    import requests, zipfile
    s = requests.Session(); rf = U.HttpRangeFile(U.gdrive_direct_url(U.VISLOC_GDRIVE["full"], s), s); info = {i.filename: i for i in zipfile.ZipFile(rf).infolist()}
    get = lambda names: [U._extract_member_remote(rf, info[n], dest, None) for n in names]
    get([n for n in info if "coordinates_range" in n])
    for fl in flights:
        get([f"{fl}/{fl}.csv"]); names = {n.split("/")[-1].lower(): n for n in info if n.startswith(f"{fl}/drone/")}; global ROOT; ROOT = dest; t = table(fl)
        get([names[t[i]["filename"].strip().lower()] for i in pick(len(t))]); get([n for n in info if n.startswith(f"{fl}/") and n.lower().endswith(".tif")]); print("fetched", fl, flush=True)


if __name__ == "__main__":
    fetch(sys.argv[1], sys.argv[2:])
