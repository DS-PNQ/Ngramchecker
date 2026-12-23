"""ContinuLoc's released test photos and corrected positions (Zhou et al. 2026), for comparing our stored results with their published numbers.
Nothing of theirs is copied into this repository: the files are read from a folder that holds their published dataset repository
(https://huggingface.co/datasets/wk666/ContinuScenes), of which this needs splits/visloc_*.json, 03/*.csv and 04/*.csv only (no images).

usage: CONTINUSCENES=DIR python continuloc_splits.py      -> continuloc_compare.json   (after the fact; see research/continuloc_check.md)
       CONTINUSCENES=DIR python continuloc_splits.py c33  -> c33_results.json          (research/prereg_c33.md)

Their position of a photo is the ground point under the image centre, from an affine fit of the photo to the map (their appendix A.2). Ours is
the point under the camera. centre() turns ours into theirs with the logged height, pitch and roll and the heading of our answer."""
import os, sys, json, glob, math
import numpy as np, pandas as pd
import uavloc_utils as U, fine as F, c24_data

CS = os.environ.get("CONTINUSCENES", "continuscenes"); PROFILE = "quality_edge_scale"        # the profile of their published models
PUBLISHED = {"03": {"same": (148, 149), "cross": (147, 150)}, "04": {"same": (125, 142), "cross": (116, 143)}}      # ContinuLoc + GIM within 100 m: 99.33, 98.00, 88.03, 81.12 %


def samples(fl):
    return json.load(open(f"{CS}/splits/visloc_{fl}.json"))["samples"]


def test_photos(fl, split):
    """row numbers of their test photos; split 'same' (interval) or 'cross' (segment)"""
    c = {"same": "split_interval82", "cross": "split_segment82"}[split]
    return np.array([i for i, s in enumerate(samples(fl)) if s["profiles"][PROFILE][c] == "test"])


def corrected(fl, gm, b):
    """(T, 2) their corrected positions in our map frame, NaN where they rejected the photo"""
    t = pd.read_csv(glob.glob(f"{CS}/{fl}/*.csv")[0], encoding="utf-8-sig"); p = np.array(U.visloc_latlon_to_en(gm, b, t["latitude"], t["longitude"])); p[~(t["aff2d_corrected"].astype(str) == "True").to_numpy()] = np.nan
    raw = np.array(U.visloc_latlon_to_en(gm, b, t["lat"], t["lon"])); return p, raw, t["filename"].str.strip().tolist()


def centre(e, n, heading, alt, pitch, roll):
    """ground point under the image centre of a camera above (e, n)"""
    d = U.camera_rotation(heading, pitch, roll)[:, 2]; return np.array([e - d[0] / d[2] * alt, n - d[1] / d[2] * alt])


def recall(e):
    k, n = int((e < 100).sum()), len(e); from scipy.stats import beta
    return dict(n=n, within100=k, r100=k / n, cp95=[float(beta.ppf(.025, k, n - k + 1)) if k else 0.0, float(beta.ppf(.975, k + 1, n - k)) if k < n else 1.0], r50=float((e < 50).mean()), r25=float((e < 25).mean()), r10=float((e < 10).mean()),
                median=float(np.median(e)), median_at_success=float(np.median(e[e < 100])))


def scored(fl, parts):
    """answers of the parts (c24_data.merged names) on their test photos of flight fl, against three positions: the published one, the published
    one with its north correction reversed, and the logged GPS position (our usual reference). -> {split: summary}"""
    RT = F.ROOTS[fl]; gm, b = U.load_visloc_map(RT, fl, gsd=0.8, cache_dir="cache"); df = pd.read_csv(f"{RT}/{fl}/{fl}.csv"); df.columns = [c.strip() for c in df.columns]
    cor, raw, names = corrected(fl, gm, b); assert names == [x.strip() for x in df["filename"]] == [x["filename"] for x in samples(fl)]
    rev = np.stack([cor[:, 0], 2 * raw[:, 1] - cor[:, 1]], 1); cal = json.load(open("p_v2_prep.json" if fl == "03" else f"p_v2_prep_{fl}.json"))["calibration"]
    R = {int(r["k"]): r for p in parts for r in (c24_data.merged(p) or {"records": []})["records"]}; out = {}
    for sp in ("same", "cross"):
        ks = test_photos(fl, sp); have = [int(k) for k in ks if int(k) in R]; e = []
        for k in have:
            a = R[k]["answer"]; r = df.iloc[k]; c = centre(a["e"], a["n"], a["heading"], float(r["height"]), float(r["Kappa"]), -float(r["Omega"])); g = np.array([a["e"], a["n"]]) - U.lever_offset(np.array([a["heading"]]), cal["fwd"], cal["right"])[0]
            e.append((np.hypot(*(c - cor[k])), np.hypot(*(c - rev[k])), np.hypot(*(g - raw[k])), a["verified"]))
        if not have:
            continue
        e = np.array(e, float); g, N = PUBLISHED[fl][sp]; r = recall(e[:, 0])["r100"]; se = math.sqrt(r * (1 - r) / len(e) + g / N * (1 - g / N) / N)
        out[sp] = dict(their_test_photos=len(ks), scored=len(have), complete=len(have) == len(ks), published=recall(e[:, 0]), north_reversed=recall(e[:, 1]), logged_gps=recall(e[:, 2]), verified=float(e[:, 3].mean()), wrong_verified_gps=int(((e[:, 3] == 1) & (e[:, 2] >= 100)).sum()),
                       continuloc_gim=dict(within100=g, n=N, r100=g / N, difference=r - g / N, two_se=2 * se), missed=[dict(photo=names[k], published=float(x), north_reversed=float(y), gps=float(z)) for k, (x, y, z, _) in zip(have, e) if max(x, y, z) >= 100])
    return out


def labels(fl):
    """size of the north corrections on their test photos: twice their length is the label error if only the sign is wrong"""
    gm, b = U.load_visloc_map(F.ROOTS[fl], fl, gsd=0.8, cache_dir="cache"); cor, raw, _ = corrected(fl, gm, b); d = np.hypot(*(cor - raw).T); x = 2 * np.abs(cor[:, 1] - raw[:, 1]); s = lambda v: dict(n=len(v), median=float(np.median(v)), p90=float(np.percentile(v, 90)), max=float(v.max()), over50=int((v > 50).sum()), over100=int((v > 100).sum()))
    return dict(correction=s(d[~np.isnan(d)]), label_error_if_reversed={sp: s(x[test_photos(fl, sp)]) for sp in ("same", "cross")})


def earlier():
    """the single-photo systems of the long paper on their cross-area photos (all covered by our last 20 %), logged GPS only: their stored rows hold no position"""
    def final(a, d2d):                                                 # as in c24_score.py: the map stage's rows with the fallback's put in
        a = np.load(a, allow_pickle=False); e = a[:, 2].copy()
        for r in np.load(d2d, allow_pickle=False):
            e[a[:, 0] == r[0]] = r[2]
        return a[:, 0].astype(int), e
    out = {}
    for fl, name, a, b in (("03", "c15", "p_v2_single_cross_self_r200c280f_qv2", "p_d2d_p_v2_single_cross_self_r200c280f_qv2_hop2"), ("04", "c15", "p_v2_single_04_cross_self_r200c280f_qv2", "p_d2d_p_v2_single_04_cross_self_r200c280f_qv2_hop2"),
                           ("04", "c16", "p_c16_single_04_cross", "p_d2d_c16_p_c16_single_04_cross_hop2"), ("04", "c17", "p_c17_single_04_cross", "p_d2d_c17_p_c17_single_04_cross_hop2")):
        k, e = final(f"cache/{a}.npy", f"cache/{b}.npy"); t = test_photos(fl, "cross"); m = np.isin(k, t); assert m.sum() == len(t); r = recall(e[m]); g, N = PUBLISHED[fl]["cross"]; se = math.sqrt(r["r100"] * (1 - r["r100"]) / r["n"] + g / N * (1 - g / N) / N)
        out[f"{fl}_{name}"] = dict(ours_all=recall(e), theirs=r, continuloc_gim=g / N, difference=r["r100"] - g / N, two_se=2 * se)
    return out


def main():
    out = {"earlier": earlier()}
    # the photos they left out of flight 06, against the 92 whose logged position is shifted (06_0093 to 06_0184)
    s = samples("06"); bad = np.array([x["profiles"]["quality"]["exclude_reason"] is not None for x in s]); shift = np.zeros(len(s), bool); shift[92:184] = True
    out["flight06"] = dict(photos=len(s), left_out=int(bad.sum()), of_the_shifted_92=int((bad & shift).sum()), of_the_other=int((bad & ~shift).sum()), shifted_kept=[s[i]["filename"] for i in np.where(shift & ~bad)[0]])
    out["left_out"] = {f: dict(photos=len(samples(f)), left_out=int(sum(x["profiles"]["quality"]["exclude_reason"] is not None for x in samples(f)))) for f in ("01", "02", "03", "04", "05", "06", "08", "09", "10", "11")}
    out["labels"] = {f: labels(f) for f in ("03", "04")}; new = "c33" in sys.argv[1:]
    for f in ("03", "04") if new else ("03",):
        out[f"visloc_{f}"] = scored(f, ([f"eval_visloc_{f}_token"] if f == "03" else []) + ([f"eval_visloc_{f}_c33_token"] if new else []))
    if new:
        q = lambda f, sp: (lambda x: bool(x["complete"] and x["continuloc_gim"]["difference"] >= -x["continuloc_gim"]["two_se"]))(out[f"visloc_{f}"][sp]); out["H1"] = dict(holds=q("03", "same")); out["H2"] = dict(holds=q("04", "same") and q("04", "cross")); m = [out["visloc_04"][sp]["north_reversed"]["within100"] - out["visloc_04"][sp]["published"]["within100"] for sp in ("same", "cross")]; out["H3"] = dict(gained=m, holds=bool(sum(m) > 0))
    f = "c33_results.json" if new else "continuloc_compare.json"; json.dump(out, open(f, "w"), indent=1); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
