"""C34 data: ContinuLoc's two Swiss scenes, Zurich and Zuchwil, as image and map only (research/prereg_c34.md). Same interface as
visloc_zero.py, so that C26's and C27's scripts run on it unchanged (c34.py puts this module in its place).

zoom     ZOOM=1: metres, the system as it is. ZOOM=2: the unit of length is half a metre. The map is resampled to 0.4 m/px and handed
         over as if it had 0.8 m/px, and every length in the system (tile, widths, radius, separation) covers half the ground.
flights  zurich_01, zuchwil_01 .. zuchwil_04: the flight is the number in the file name; ContinuLoc treats a scene as one set.
         zurich_01_same, zurich_01_cross, ...: the photos of the flight in one of the two test sets, processed on their own
photos   the released copies, 576 x 384 pixels. They are read whole, `reduce` is for originals of 20 megapixels and more
map      the first map that the authors list for the scene, SWISSIMAGE 2019 and 2018, resampled from 0.3 to 0.8 / ZOOM m/px, in LV95
frames   the test photos in the split files that the authors name for the Swiss columns of their Table 3: "same", every tenth
         photo of the scene, and "cross", the last tenth
truth    released positions; read by `truth` and `row` only, which the runs do not call

usage: swiss.py DIR [train N]     fetches the tables, the split files, the maps and the test photos (or N training photos per scene)"""
import os, sys, csv, json
import numpy as np, cv2
import uavloc_utils as U

ROOT = os.environ.get("SWISS", "../swiss"); ZOOM = int(os.environ.get("ZOOM", "1")); URL = "https://huggingface.co/datasets/wk666/ContinuScenes/resolve/main"
SCENES = {"zurich": ("Zurich", "SWISSIMAGE2019_blocks12_res03m.tif"), "zuchwil": ("Zuchwil", "SWISSIMAGE2018_blocks12_res03m.tif")}
FLIGHTS = ("zurich_01", "zuchwil_01", "zuchwil_02", "zuchwil_03", "zuchwil_04"); GROUPS = {"same": tuple(f + "_same" for f in FLIGHTS), "cross": ("zurich_01_cross", "zuchwil_03_cross", "zuchwil_04_cross")}; PROFILE = "april_2026_scale120m"; SPLITS = {"same": "split_interval91", "cross": "split_segment91"}
INFO = "uavimgs_info/uavimgs_geo_corrected_gim_dkm.csv"; _t, _s, _m = {}, {}, {}


def table(scene):
    if scene not in _t:
        with open(f"{ROOT}/{SCENES[scene][0]}/{INFO}", encoding="utf-8-sig") as f:
            _t[scene] = list(csv.DictReader(f))
    return _t[scene]


def split(scene):
    """per row of the table: {"same": train|test|None, "cross": ...}"""
    if scene not in _s:
        d = {x["filename"]: x["profiles"][PROFILE] for x in json.load(open(f"{ROOT}/splits_wingtra_oldVersion/{scene}.json"))["samples"]}
        _s[scene] = [{k: d[r["filename"]][c] for k, c in SPLITS.items()} for r in table(scene)]
    return _s[scene]


def flight(name):
    return name.rsplit("_", 2)[1]


def test(fl, which=None):
    """rows of flight fl in one test set ("same" or "cross"), or in either"""
    sc, f = fl.split("_")[:2]; return [i for i, (r, s) in enumerate(zip(table(sc), split(sc))) if flight(r["filename"]) == f and "test" in ([s[which]] if which else s.values())]


def frames(fl):
    if os.environ.get("DEV"):
        sc, f = fl.split("_")[:2]; return [i for i in train(sc, int(os.environ["DEV"])) if flight(table(sc)[i]["filename"]) == f]
    return test(fl, (fl.split("_") + [None])[2])


def train(scene, n):
    """n evenly spaced photos that are training photos in both splits"""
    k = [i for i, s in enumerate(split(scene)) if set(s.values()) == {"train"}]; return [k[int((j + 0.5) * len(k) / n)] for j in range(n)]


def photo(fl, i, reduce=2):
    sc = fl.split("_")[0]; im = cv2.imread(f"{ROOT}/{SCENES[sc][0]}/uavimgs_h384/{table(sc)[i]['filename']}", cv2.IMREAD_COLOR); assert im is not None, (fl, i)
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def load_map(fl):
    """(GeoMap in units of 1 / ZOOM m, (E, N) of its lower left corner in LV95)"""
    sc = fl.split("_")[0]; g = 0.8 / ZOOM; cp = f"cache/swiss_{sc}_map_{g:.2f}.npz"
    if sc not in _m:
        if not os.path.exists(cp):
            import tifffile
            p = f"{ROOT}/maps/{sc}.tif"
            with tifffile.TiffFile(p) as t:
                tag = {x.code: x.value for x in t.pages[0].tags.values()}
            img = cv2.cvtColor(cv2.imread(p, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)          # LZW, which tifffile does not read by itself
            (sx, sy), (x, y) = tag[33550][:2], tag[33922][3:5]; w, h = img.shape[1] * sx, img.shape[0] * sy
            os.makedirs("cache", exist_ok=True); np.savez(cp, img=cv2.resize(img, (round(w / g), round(h / g)), interpolation=cv2.INTER_AREA), origin=np.array([x, y - h]))
        z = np.load(cp); _m[sc] = (U.GeoMap(z["img"], 0.8, name=sc), tuple(float(v) for v in z["origin"]))
    return _m[sc]


def row(fl, i):
    return table(fl.split("_")[0])[i]


def truth(fl, idx, gm, origin):
    """(east, north) on the map, in its units, scoring only: the position in the authors' table"""
    t = [row(fl, i) for i in idx]; return ZOOM * np.array([[float(r["geo_col_proj2056"]) - origin[0], float(r["geo_row_proj2056"]) - origin[1]] for r in t])


def fetch(dest, n_train=0):
    import requests
    from concurrent.futures import ThreadPoolExecutor
    global ROOT; ROOT = dest; s = requests.Session()

    def get(name, to=None):
        to = f"{dest}/{to or name}"
        if not os.path.exists(to):
            os.makedirs(os.path.dirname(to), exist_ok=True); r = s.get(f"{URL}/{name}", timeout=600); r.raise_for_status()
            with open(to + ".tmp", "wb") as f:
                f.write(r.content)
            os.replace(to + ".tmp", to)
    for sc, (d, tif) in SCENES.items():
        get(f"{d}/{INFO}"); get(f"splits_wingtra_oldVersion/{sc}.json"); get(f"{d}/sattifs_multisource_aligned/{tif}", f"maps/{sc}.tif")
        rows = train(sc, n_train) if n_train else [i for fl in FLIGHTS if fl.startswith(sc) for i in frames(fl)]
        with ThreadPoolExecutor(8) as ex:
            list(ex.map(get, [f"{d}/uavimgs_h384/{table(sc)[i]['filename']}" for i in rows]))
        print(sc, "fetched", len(rows), "photos", flush=True)


if __name__ == "__main__":
    fetch(sys.argv[1], int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[2] == "train" else 0)
