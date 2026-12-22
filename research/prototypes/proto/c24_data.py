"""C24: flights of UAV-VisLoc and AirLock+ behind one interface. Nothing here returns a position or a heading; the ground truth
is read by c24_score.py only.

open_flight("airlock:1003")  test frames every 10 s from t = 5 s; development frames every 30 s from t = 10 s (5 s from the
                             nearest test frame); altitude above take-off; nadir assumed; intrinsics from the dataset
open_flight("visloc:03")     test photos: C15-C17's two splits (k mod 5 = 2, and the last 20 %); development photos: every 36th
                             photo from k = 3 that is in neither split; logged height, pitch and roll; C15's field of view"""
import os, json, glob
import numpy as np, pandas as pd, cv2
import uavloc_utils as U, fine as F


class Flight:
    def small(self, im):
        """the photo at half the resolution registration uses (the search reads this one)"""
        return cv2.resize(im, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)


class AirLock(Flight):
    def __init__(self, fl):
        import airlock as A
        self.A, self.fl, self.key = A, fl, f"airlock_{fl}"
        self.gm, self.frame = A.load_map(cache="cache/airlock_mapbox_080.npy"); self.raster = "cache/tf_airlock_mapbox.npz"; self.grid = "cache/grid_airlock_mapbox_280_80.npy"
        dur = A.duration(fl); self.test = np.arange(5.0, dur, 10.0); self.dev = np.arange(10.0, dur, 30.0)

    def photo(self, t):
        im, hfov = self.A.frames(self.fl, [t]); return im[0], float(self.A.altitude(self.fl, [t])[0]), 0.0, 0.0, hfov


class VisLoc(Flight):
    def __init__(self, fl):
        self.fl, self.key = fl, f"visloc_{fl}"; RT = F.ROOTS[fl]
        self.gm, self.bounds = U.load_visloc_map(RT, fl, gsd=0.8, cache_dir="cache"); self.raster = f"cache/tf_visloc_{fl}.npz"; self.grid = "cache/grid_280_80.npy" if fl == "03" else f"cache/grid{fl}_280_80.npy"
        head = list(pd.read_csv(f"{RT}/{fl}/{fl}.csv", nrows=0).columns); keep = [c for c in head if c.strip() in ("filename", "height", "Omega", "Kappa")]
        df = pd.read_csv(f"{RT}/{fl}/{fl}.csv", usecols=keep); df.columns = [c.strip() for c in df.columns]; self.df = df; T = len(df); k = np.arange(T)
        self.hfov = float(json.load(open("p_v2_prep.json" if fl == "03" else f"p_v2_prep_{fl}.json"))["calibration"]["hfov"])
        test = (k % 5 == 2) | (k >= int(0.8 * T)); self.test = k[test]; self.dev = np.array([i for i in range(3, T, 36) if not test[i]])

    def photo(self, k):
        r = self.df.iloc[int(k)]; return F.load_photo(self.fl, r["filename"], 2), float(r["height"]), float(r["Kappa"]), -float(r["Omega"]), self.hfov


def open_flight(spec):
    ds, fl = spec.split(":"); return dict(airlock=AirLock, visloc=VisLoc)[ds](fl)


def merged(name):
    """the records of c24_{name}.json, or of all its parts c24_{name}_partIofN.json, sorted by photo; None when incomplete"""
    if os.path.exists(f"c24_{name}.json"):
        return json.load(open(f"c24_{name}.json"))
    f = sorted(glob.glob(f"c24_{name}_part*of*.json"))
    if not f or len(f) != int(f[0].rsplit("of", 1)[1].split(".")[0]):
        return None
    d = [json.load(open(x)) for x in f]; assert all(x["params"] == d[0]["params"] for x in d); out = dict(d[0]); out["records"] = sorted((r for x in d for r in x["records"]), key=lambda r: r["k"]); return out
