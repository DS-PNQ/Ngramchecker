"""After the fact, descriptive: what a height logged above sea level does to C16's positions (C23's flight 11, and flights 05, 06, 10).

C16 projects a photo with the logged height H and an effective field of view that makes the footprint right. That does not make the tilt right:
the camera's nadir is put H tan(tilt) from the photo's centre, where h tan(tilt), with the height h above the ground, would be correct. The
calibrated lever removes the median of the difference over the flight and leaves its scatter.
C23's per-photo outputs are not in the repository. The 36 photos per flight of C26 are: C26 finds a photo's centre from the image and the map
alone, reads no height and no attitude, and stores where it is. From them, for every flight,
  height       the height above the ground, fitted to the way the photo's centre moves with the logged tilt, and, independently, from the width of the footprint
               and the lens of flight 03 (52.07 deg)
  zero_shot    C26's distance between the photo's centre and the logged position (registered photos, count >= 8)
  as_c16       the same registrations turned into a camera position as C16 does it: the logged tilt times the logged height, minus the median lever
  predicted    for all test photos of C23 on the flight: the error C16 makes when it finds the right place of every photo, from the logged tilt,
               the fitted height and C26's residuals (Monte Carlo)
The shifted rows of flight 06 (c26_labels.py) are left out. Reads the logged positions: descriptive, not a system.
Needs UAV-VisLoc's tables and maps (VISLOC_ZERO); of the maps only the corners are read. Run inside proto/c23/   -> c23_after.json"""
import csv, glob, json, math, os, sys
sys.path[:0] = [os.path.abspath(".."), os.path.abspath("../../nbdev")]
import numpy as np
import uavloc_utils as U

ROOT = os.environ.get("VISLOC_ZERO", "../../visloc_zero"); FLIGHTS = ("02", "05", "06", "08", "09", "10", "11")
LENS, FLOOR, SHIFTED, DRAWS = 52.07, 8, range(98, 184), 2000


def table(fl):
    """(positions east, north; height, yaw, pitch, roll) of every photo, in the frame of load_visloc_map"""
    with open(f"{ROOT}/{fl}/{fl}.csv", encoding="utf-8-sig") as f:
        t = [{k.strip(): v for k, v in r.items() if k} for r in csv.DictReader(f)]
    b = [U._read_geotiff_bounds(p)[:4] for p in sorted(glob.glob(f"{ROOT}/{fl}/*.tif"))]; top, left, bot, right = max(x[0] for x in b), min(x[1] for x in b), min(x[2] for x in b), max(x[3] for x in b)
    mlat, mlon = U._m_per_deg(0.5 * (top + bot)); W, H = round((right - left) * mlon / 0.8) * 0.8, round((top - bot) * mlat / 0.8) * 0.8; g = lambda c: np.array([float(r[c]) for r in t])
    return np.stack([(g("lon") - left) / (right - left) * W, (g("lat") - bot) / (top - bot) * H], 1), np.stack([g("height"), g("Phi1"), g("Kappa"), -g("Omega")], 1)


def ahead(h, d):
    """an east, north vector in the photo's own axes: ahead, to the right"""
    a = math.radians(h); return np.array([d[0] * math.sin(a) + d[1] * math.cos(a), d[0] * math.cos(a) - d[1] * math.sin(a)])


def tilt(h, p, r):
    """how far the optical axis meets the ground from the nadir, per metre of height, in the photo's own axes"""
    z = U.camera_rotation(h, p, r)[:, 2]; return ahead(h, -z[:2] / z[2])


def records(fl):
    fs = glob.glob(f"../c26/c26_{fl}.json") or glob.glob(f"../c26/c26_{fl}_part*of*.json"); return sorted((r for f in fs for r in json.load(open(f))["records"]), key=lambda r: r["i"])


def stats(e):
    ok = e < 100; return dict(n=len(e), within100=int(ok.sum()), within50=int((e < 50).sum()), within25=int((e < 25).sum()), median=round(float(np.median(e)), 1), median_at_success=round(float(np.median(e[ok])), 1), largest=round(float(e.max()), 1))


def fit(fl):
    """the photo's centre against the logged position, as a line in the logged tilt: height above ground and a constant (coef), with what it is made from"""
    P, A = table(fl); T = len(P); stored = {x["i"]: x["error"] for x in json.load(open("../c26/c26_results.json"))["per_photo"] if x["flight"] == fl}; D, S, H, L, EN = [], [], [], [], []
    for r in records(fl):
        a, i = r["photo"]["answer"], r["i"]
        if a["count"] < FLOOR or (fl == "06" and i in SHIFTED):
            continue
        d = np.array([a["e"], a["n"]]) - P[i]; assert abs(np.hypot(*d) - stored[i]) < 0.1, (fl, i)
        D.append(ahead(a["heading"], d)); S.append(tilt(a["heading"], A[i, 2], A[i, 3])); H.append(A[i, 0]); L.append(a["width"]); EN.append(d)
    D, S, H, L, EN = map(np.array, (D, S, H, L, EN)); n = len(D); C = D - H[:, None] * S; C -= np.median(C, 0)
    X = np.r_[np.c_[S[:, 0], np.ones(n), np.zeros(n)], np.c_[S[:, 1], np.zeros(n), np.ones(n)]]; y = np.r_[D[:, 0], D[:, 1]]; c, *_ = np.linalg.lstsq(X, y, rcond=None); e = y - X @ c; V = e @ e / (2 * n - 3) * np.linalg.inv(X.T @ X); E = np.c_[e[:n], e[n:]]
    return dict(coef=c, P=P, A=A, T=T, D=D, S=S, H=H, L=L, EN=EN, C=C, V=V, E=E, n=n)


if __name__ == "__main__":
    out = {}
    for fl in FLIGHTS:
        r = fit(fl); c, P, A, T, D, S, H, L, EN, C, V, E, n = (r[k] for k in ("coef", "P", "A", "T", "D", "S", "H", "L", "EN", "C", "V", "E", "n"))
        out[fl] = dict(logged_height=round(float(np.median(A[:, 0])), 1), tilt_median_deg=round(float(np.median(np.degrees(np.arctan(np.hypot(*np.array([tilt(0, *a[2:]) for a in A]).T))))), 1),
                       height=dict(from_tilt=round(float(c[0]), 1), se=round(float(V[0, 0] ** 0.5), 1), from_width=round(float(np.median(L)) / 2 / math.tan(math.radians(LENS / 2)), 1), width=round(float(np.median(L)), 1),
                                   effective_fov=round(2 * math.degrees(math.atan(float(np.median(L / H)) / 2)), 1), r_ahead=round(float(np.corrcoef(S[:, 0], D[:, 0])[0, 1]), 2), r_right=round(float(np.corrcoef(S[:, 1], D[:, 1])[0, 1]), 2), residual_median=round(float(np.median(np.hypot(*E.T))), 1)),
                       mean_offset_east_north=[round(float(v), 1) for v in EN.mean(0)], zero_shot=stats(np.hypot(*D.T)), as_c16=stats(np.hypot(*C.T)))
        if fl == "11":
            G = np.array([tilt(a[1], a[2], a[3]) for a in A]); cal = np.linspace(0, T - 1, 24).astype(int); splits = dict(same=np.arange(2, T, 5), cross=np.arange(int(0.8 * T), T)); rng = np.random.default_rng(0); R = {s: [] for s in splits}
            for _ in range(DRAWS):
                q = rng.multivariate_normal(c, V); z = -(A[:, :1] - q[0]) * G + q[1:] + E[rng.integers(0, n, T)]; k = cal[np.abs(z[cal]).max(1) < 150]; err = np.hypot(*(z - np.median(z[k], 0)).T)      # calibration: windows of +-150 m around the logged position
                for s, ix in splits.items():
                    x = err[ix]; R[s].append((np.sum(x < 100), np.sum(x < 25), np.median(x[x < 100]), np.sum(x >= 100)))
            q = lambda v: dict(mean=round(float(np.mean(v)), 1), range95=[round(float(w), 1) for w in np.percentile(v, [2.5, 97.5])])
            out[fl]["predicted"] = dict({s: dict(n=len(splits[s]), **{m: q(np.array(R[s])[:, j]) for j, m in enumerate(("within100", "within25", "median_at_success", "beyond100"))}) for s in splits}, beyond100_both=q(np.array(R["same"])[:, 3] + np.array(R["cross"])[:, 3]))
        print(fl, json.dumps(out[fl]))
    json.dump(out, open("c23_after.json", "w"), indent=1)
