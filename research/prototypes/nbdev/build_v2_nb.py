"""Builds the Kaggle notebook for the v2 system (verified registration) on UAV-VisLoc flights 03 and 01."""
import sys
import nbformat as nbf

HERE = sys.argv[1] if len(sys.argv) > 1 else "."
OUT = sys.argv[2] if len(sys.argv) > 2 else "uav_v2_verified_kaggle_t4x2.ipynb"
utils_src = open(f"{HERE}/uavloc_utils.py").read()
conn_src = open(f"{HERE}/uavloc_conn.py").read()
fine_src = open(f"{HERE}/uavloc_fine.py").read()

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip("\n")))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip("\n")))

md("""
# Verified registration for GNSS-denied UAV localization: a full-scale check against the state of the art

**Kaggle settings:** Accelerator **GPU T4 ×2**, Internet **On**. A full run takes about 1–1.5 hours, most of it
downloading UAV-VisLoc flights 03 and 01 and embedding their maps. Without a GPU the notebook switches to a small
"FAST" smoke-test configuration (first 60 photos of flight 03, ViT-S, 2 seeds).

This notebook re-runs, at full scale, the system that the CPU prototypes in `research/` found to beat the published
results on UAV-VisLoc flight 03 ("Taizhou03" in ContinuLoc, NeurIPS 2026). It combines:

1. **Coarse:** zero-shot DINOv2 retrieval against a grid of map crops, fused over time in a particle filter with
   (simulated) VIO. Recovery only draws on retrieval peaks that pass the look-elsewhere test (C8).
2. **Fine, every photo:** the photo is orthorectified with the logged yaw, pitch, roll and height, and registered to
   the map window at the filter's estimate with SuperPoint + LightGlue. A registration is accepted as a fix only if it
   has more inliers than any registration at a known-wrong place could (the threshold comes from a null study).
3. **Verified recovery:** when the filter is lost, the top-5 retrieval peaks are registered one by one and a verified
   peak re-seeds the filter, so the filter never follows an unverified peak.
4. **Single-photo protocol:** each photo localized on its own (no sequence), top-5 retrieval peaks verified. The
   retrieval adapter (C9) is trained on the fixes the sequential system accepted on the training photos (self-labels,
   no ground truth). This is the closest we can get to ContinuLoc's protocol (80/20 splits).

Errors are measured against the **raw logged GPS position**. ContinuLoc measures against positions re-registered to
the map with GIM, which removes GPS and attitude noise from its ground truth. Ours keeps it, which is harder.
""")

md("## 0. Setup")
code(r"""
import os, sys, json, time, math, subprocess, importlib, copy
IN_KAGGLE = os.path.exists("/kaggle/working")
WORK = "/kaggle/working" if IN_KAGGLE else os.path.abspath("uavv2_work")
os.makedirs(WORK, exist_ok=True)
os.chdir(WORK)

def pip_install(*pkgs):
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", *pkgs], check=False)

for mod, pkg in [("timm", "timm>=0.9.16"), ("cv2", "opencv-python-headless"), ("scipy", "scipy"), ("pandas", "pandas"),
                 ("tifffile", "tifffile")]:
    try:
        importlib.import_module(mod)
    except ImportError:
        pip_install(pkg)
try:
    from transformers import AutoModelForKeypointMatching      # SuperPoint + LightGlue need a recent transformers
except Exception:
    pip_install("-U", "transformers>=4.56")
    importlib.invalidate_caches()

import numpy as np, pandas as pd, torch, cv2, timm
import matplotlib.pyplot as plt
N_GPU = torch.cuda.device_count()
FAST = os.environ.get("UAVLOC_FAST", "0") == "1" or N_GPU == 0
print(f"python {sys.version.split()[0]} | torch {torch.__version__} | timm {timm.__version__}")
for i in range(N_GPU):
    p = torch.cuda.get_device_properties(i)
    print(f"cuda:{i}  {p.name}  {p.total_memory / 2**30:.1f} GiB")
print("GPUs:", N_GPU, "| FAST mode:", FAST, "| work dir:", WORK)
""")

code(r"""
CFG = dict(
    model="vit_base_patch14_reg4_dinov2.lvd142m", img_px=280, pool="cls+mean", embed_batch=96, crop_m=280.0, stride_m=40.0,
    map_gsd=0.8, n_calib=24, flights=["03", "01"], max_frames=None, seeds=4, n_particles=4000, beta=40.0, alpha=0.05,
    matcher="lightglue", match_px=832, thr_floor=40, k_verify=5, fix_sd=8.0, wide_search_m=280.0,
    adapter=dict(kind="nce", lam=1.0, steps=150, tau=0.05, lr=2e-3),
    # initial heading offset / field of view for the calibration (from the first notebook's DINOv2 calibration)
    init={"03": (356.0, 52.8), "01": (353.9, 49.3)},
)
if FAST:
    CFG.update(model="vit_small_patch14_reg4_dinov2.lvd142m", img_px=224, embed_batch=32, stride_m=80.0, n_calib=8,
               flights=["03"], max_frames=60, seeds=2, n_particles=2000)
print(json.dumps(CFG, indent=1))
""")

md("""
### Helper modules
`uavloc_utils.py` and `uavloc_conn.py` are the modules of the earlier notebooks (maps, DINOv2, particle filter, C8–C10).
`uavloc_fine.py` is new: attitude-aware orthorectification, SuperPoint + LightGlue registration, the camera calibration,
the null study, the v2 filter and the single-photo protocol.
""")
code("%%writefile uavloc_utils.py\n" + utils_src)
code("%%writefile uavloc_conn.py\n" + conn_src)
code("%%writefile uavloc_fine.py\n" + fine_src)
code(r"""
import uavloc_utils as U, uavloc_conn as C, uavloc_fine as FN
importlib.reload(U); importlib.reload(C); importlib.reload(FN)
pd.set_option("display.max_colwidth", None); pd.set_option("display.width", 200)
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6", "legend.frameon": False})
devices = [f"cuda:{i}" for i in range(N_GPU)] or ["cpu"]
if not N_GPU:
    torch.set_num_threads(os.cpu_count())
base = timm.create_model(CFG["model"], pretrained=True, num_classes=0, dynamic_img_size=True)
describers = [U.DinoDescriptor(CFG["model"], d, CFG["img_px"], CFG["pool"], model=copy.deepcopy(base)) for d in devices]
matcher = FN.Matcher(CFG["matcher"], CFG["match_px"], devices[-1])
print(f"{CFG['model']} on {devices}; {CFG['matcher']} on {devices[-1]}")
""")

md("""
## 1. Data and camera calibration

Each flight is fetched from the dataset authors' Google Drive with HTTP range requests (or read from `/kaggle/input`).
The camera is calibrated once from 24 photos with known position (the only ground truth the system uses): which logged
angle is pitch and which is roll (and their signs), the heading offset, the field of view, and the photo-centre lever
(a time lag between photo and GPS fix shows up as a forward offset).
""")
code(r"""
VL_DIRS = [d for d in os.environ.get("UAVLOC_VISLOC_DIR", "").split(os.pathsep) if d] or \
          ["/tmp/uav_visloc" if IN_KAGGLE else os.path.join(WORK, "uav_visloc")]

def prepare(fl):
    t0 = time.time()
    root = U.find_visloc_root(VL_DIRS + ["/kaggle/input"], fl)
    if root is None:
        root = U.visloc_fetch(VL_DIRS[0], fl, "example" if fl == "03" else "full")
    gmap, bounds = U.load_visloc_map(root, fl, CFG["map_gsd"], cache_dir=VL_DIRS[0])
    df = pd.read_csv(os.path.join(root, fl, f"{fl}.csv")); df.columns = [c.strip() for c in df.columns]
    if CFG["max_frames"]:
        df = df.head(CFG["max_frames"]).reset_index(drop=True)
    F = FN.Flight(root, fl, gmap, bounds, df)
    off0, fov0 = CFG["init"][fl]
    cal = FN.calibrate(matcher, F, np.linspace(0, F.T - 1, CFG["n_calib"]).astype(int), off0, fov0)
    print(f"flight {fl}: {F.T} photos | calibration: attitude axes {cal['axes']}, heading offset {cal['offset']:.1f}, "
          f"FOV {cal['hfov']:.1f}, lever {cal['fwd']:+.1f} m forward {cal['right']:+.1f} m right, registered "
          f"{cal['registered']}/{cal['n_frames']}, residual median {cal['residual_med']:.1f} m | {time.time()-t0:.0f}s")
    # retrieval: photos (1/4 size) warped north-up with the DINOv2-calibrated camera, map grid
    _, imgs = U.load_visloc_frames(root, fl, 1, max_frames=CFG["max_frames"])
    head0 = (F.yaw + off0) % 360
    q = np.stack([U.canonicalize_query(im, F.alt[k], head0[k], CFG["crop_m"], CFG["img_px"], fov0) for k, im in enumerate(imgs)])
    # single-photo queries (V2): calibrated camera, logged attitude, mean descriptor over three crop sides
    q2 = {sd: np.stack([U.canonicalize_query(im, F.alt[k], FN.heading(F, cal, k), sd, CFG["img_px"], cal["hfov"],
                                             *F.attitude(k, cal["axes"])) for k, im in enumerate(imgs)])
          for sd in (CFG["crop_m"] - 30, CFG["crop_m"], CFG["crop_m"] + 40)}
    del imgs
    grid = U.RefGrid(gmap, CFG["crop_m"], CFG["stride_m"])
    G = grid.embed(describers, CFG["img_px"], CFG["embed_batch"])
    Q = U.embed_sharded(describers, lambda i: q[i], len(q), CFG["embed_batch"])
    Q2 = sum(U.embed_sharded(describers, lambda i, a=a: a[i], len(a), CFG["embed_batch"]) for a in q2.values())
    Q2 /= np.linalg.norm(Q2, axis=1, keepdims=True)
    del q2
    mu, W = U.fit_whitening(G, 0.5)
    G, Q, Q2 = U.apply_whitening(G, mu, W), U.apply_whitening(Q, mu, W), U.apply_whitening(Q2, mu, W)
    sim = np.stack([grid.to_map(s) for s in Q @ G.T])
    ca = C.corr_cells(sim)
    props, _ = C.gated_proposals(sim, grid, CFG["beta"], CFG["alpha"], ca)
    err = np.linalg.norm(grid.centers[(Q @ G.T).argmax(1)] - F.gt, axis=1)
    print(f"   grid {len(grid)} crops, retrieval top-1 median {np.median(err):.0f} m, within 100 m {np.mean(err < 100):.0%} "
          f"| {time.time()-t0:.0f}s")
    return dict(F=F, cal=cal, grid=grid, G=G, Q=Q, Q2=Q2, sim=sim, props=props, root=root)

DATA = {}
for fl in CFG["flights"]:
    try:
        DATA[fl] = prepare(fl)
    except Exception as ex:
        print(f"flight {fl} skipped: {type(ex).__name__}: {ex}")
""")

md("""
## 2. How precise is registration, and what does a wrong place score?

- **Null study:** each calibration photo is registered in windows centred 600–1500 m from its true position. The
  acceptance threshold is twice the largest inlier count seen there, with a floor of 40. It is repeated for each
  search radius used (150 m in the filter; 200 m and 280 m for single photos).
- **Held-out precision:** every 12th photo outside the calibration set is registered in a window whose centre is up to
  100 m off, and compared with the logged GPS position.
""")
code(r"""
PREC = {}
for fl, d in DATA.items():
    F, cal = d["F"], d["cal"]
    rng = np.random.default_rng(0)
    cal_idx = np.linspace(0, F.T - 1, CFG["n_calib"]).astype(int)
    null = FN.null_inliers(matcher, F, cal, cal_idx, rng)
    d["thr"] = int(max(CFG["thr_floor"], 2 * null.max()))
    null_w = FN.null_inliers(matcher, F, cal, cal_idx, rng, dmin=CFG["wide_search_m"] + 400, dmax=CFG["wide_search_m"] + 1300,
                             margin=600.0, search=CFG["wide_search_m"])
    d["thr_wide"] = int(max(CFG["thr_floor"], 2 * null_w.max()))
    null_m = FN.null_inliers(matcher, F, cal, cal_idx, rng, margin=600.0, search=200.0)   # first pass of the single-photo cascade
    d["thr_mid"] = int(max(CFG["thr_floor"], 2 * null_m.max()))
    d["thr_by_r"] = {150.0: d["thr"], 200.0: d["thr_mid"], CFG["wide_search_m"]: d["thr_wide"]}
    rows = []
    for k in [k for k in range(6, F.T, 12) if k not in set(cal_idx)]:
        o = rng.uniform(-100, 100, 2)
        fx = FN.reg_gps(matcher, F, cal, k, F.gt[k, 0] + o[0], F.gt[k, 1] + o[1])
        rows.append((k, 0 if fx is None else fx[2], np.nan if fx is None else np.hypot(fx[0] - F.gt[k, 0], fx[1] - F.gt[k, 1])))
    a = np.array(rows, float); ok = a[:, 1] >= d["thr"]
    PREC[fl] = dict(null_n=len(null), null_accepted=int((null > 0).sum()), null_max=int(null.max()), threshold=d["thr"],
                    null_mid_max=int(null_m.max()), threshold_mid=d["thr_mid"],
                    null_wide_max=int(null_w.max()), threshold_wide=d["thr_wide"],
                    heldout_n=len(a), heldout_accepted=float(ok.mean()), error_median_m=float(np.nanmedian(a[ok, 2])),
                    error_p90_m=float(np.nanpercentile(a[ok, 2], 90)), error_max_m=float(np.nanmax(a[ok, 2])),
                    inliers_median=float(np.median(a[ok, 1])))
pd.DataFrame(PREC).T
""")

md("""
## 3. The sequential system (cold start, every photo)

The filter starts with particles spread over the whole map. VIO is simulated from the GPS track (2–4 % scale bias,
0.5° gyro random walk per step), with a different noise draw per seed. Estimates are causal (each frame uses only
photos up to that frame). ContinuLoc's split takes 20 % of the photos as test photos; "every 5th photo" and
"last 20 %" are our stand-ins for its same-area and cross-area test sets.
""")
code(r"""
SEQ = {}
for fl, d in DATA.items():
    F = d["F"]
    runs = []
    for seed in range(CFG["seeds"]):
        sens = U.simulate_sensors(np.random.default_rng(1000 + seed), dict(e=F.gt[:, 0], n=F.gt[:, 1],
                                  heading=(F.yaw + d["cal"]["offset"]) % 360, alt=F.alt))
        out = FN.run_v2(F, d["cal"], matcher, d["grid"], d["sim"], d["props"], sens, np.random.default_rng(seed), d["thr_by_r"],
                        n_particles=CFG["n_particles"], beta=CFG["beta"], fix_sd=CFG["fix_sd"], k_verify=CFG["k_verify"],
                        log_every=100)
        out["err"] = np.linalg.norm(out["est"] - F.gt, axis=1)
        runs.append(out)
        print(f"flight {fl} seed {seed}: median {np.median(out['err']):.1f} m, within 100 m {np.mean(out['err'] < 100):.2%}, "
              f"fixes {len(out['fixes'])}/{F.T}, first fix at photo {min(out['fixes']) if out['fixes'] else None}")
    d["runs"] = runs
    E = np.concatenate([r["err"] for r in runs])
    E5 = np.concatenate([r["err"][::5] for r in runs]); EL = np.concatenate([r["err"][int(0.8 * F.T):] for r in runs])
    SEQ[f"{fl}: all photos"] = FN.metrics(E); SEQ[f"{fl}: every 5th photo"] = FN.metrics(E5); SEQ[f"{fl}: last 20 %"] = FN.metrics(EL)
pd.DataFrame(SEQ).T.round(3)
""")

code(r"""
fig, axes = plt.subplots(len(DATA), 1, figsize=(10, 3.2 * len(DATA)), squeeze=False)
for ax, (fl, d) in zip(axes[:, 0], DATA.items()):
    for s, r in enumerate(d["runs"]):
        ax.plot(r["err"], lw=1, alpha=0.8, label=f"seed {s}")
    ax.set_yscale("log"); ax.axhline(100, color="#9c9c9c", ls=":", lw=1)
    ax.set_title(f"flight {fl}: error of the causal estimate against the logged GPS"); ax.set_xlabel("photo"); ax.set_ylabel("m")
    ax.legend(ncol=4, fontsize=8)
plt.tight_layout(); plt.show()
""")

md("""
## 4. Single-photo protocol (closest to ContinuLoc's)

Splits as in ContinuLoc (0.8 / 0.2): **same-area** = every 5th photo is a test photo, **cross-area** = the last 20 %.
Each test photo is localized on its own: the top-5 retrieval peaks are registered in turn with a 200 m search radius;
if none verifies, all five are tried again with a 280 m radius (one crop side, so any peak whose crop overlaps the photo
can be verified, but at a coarser resolution, hence second; its threshold comes from its own null study). The first
verified peak gives the position after a refining registration with a 100 m radius around it (else the top-1 peak does). ContinuLoc refines its top-5 with GIM; we use SuperPoint + LightGlue.
Photos that no map candidate verifies (harvested fields, new buildings, water) are then registered to the five
most similar **training photos** (same day, same season), with a threshold from wrong pairs of labelled photos at
least 1 km apart (photo-to-photo fallback). Training photos without a self-label are first labelled the same way from
the labelled ones (label propagation).
The query descriptors are computed from photos warped with the calibrated camera and the logged attitude, averaged over
three crop sides (V2 in the paper; chosen by cross-validation on self-labels in the CPU prototype). The retrieval
adapter (C9, InfoNCE, linear) is trained on the **fixes the sequential system (seed 0) accepted on
training photos**: self-labels, no ground truth. ContinuLoc trains its encoder on the training photos with ground truth.
""")
code(r"""
SINGLE = {}
for fl, d in DATA.items():
    F, grid, G, Q = d["F"], d["grid"], d["G"], d["Q2"]
    fx = d["runs"][0]["fixes"]
    for split, test in [("same-area", np.arange(2, F.T, 5)), ("cross-area", np.arange(int(0.8 * F.T), F.T))]:
        train = np.setdiff1d(np.arange(F.T), test)
        keys = np.array([k for k in sorted(fx) if k in set(train)])
        for adapter in ["none", "self-labelled"]:
            if adapter == "none" or len(keys) < 15:
                S = Q[test] @ G.T
            else:
                lab = [int(np.argmin(np.sum((grid.centers - (np.array(fx[k][:2]) + FN.lever(F, d["cal"], k))) ** 2, 1))) for k in keys]
                f = C.fit_adapter(Q[keys], G[lab], "nce", G_all=G, steps=CFG["adapter"]["steps"], tau=CFG["adapter"]["tau"],
                                  lr=CFG["adapter"]["lr"], lam=CFG["adapter"]["lam"], device=devices[0])
                S = f(Q[test]) @ G.T
            a = FN.single_photo(F, d["cal"], matcher, grid, S, test, d["thr_by_r"],
                                CFG["k_verify"], (200.0, CFG["wide_search_m"]))
            SINGLE[f"{fl} {split}, adapter {adapter}: top-1 retrieval"] = FN.metrics(a[:, 1])
            SINGLE[f"{fl} {split}, adapter {adapter}: top-5 verified"] = FN.metrics(a[:, 2])
            if adapter == "self-labelled":
                # photo-to-photo fallback: unverified photos registered to self-labelled training photos
                Qn = Q / np.linalg.norm(Q, axis=1, keepdims=True)
                a2, info = FN.photo_fallback(F, d["cal"], matcher, Qn, a, {k: fx[k] for k in keys}, train)
                print(fl, split, "photo-to-photo fallback:", info)
                SINGLE[f"{fl} {split}, adapter {adapter}: + photo-to-photo fallback"] = FN.metrics(a2[:, 2])
pd.DataFrame(SINGLE).T.round(3)
""")

md("""
## 5. Against the published state of the art on flight 03

ContinuLoc, Tables 3, 4, 10 and 11, scene Taizhou03 = UAV-VisLoc flight 03, about 150 test photos:

| Method (ContinuLoc paper) | Training on the flight | Within 100 m | Median over successes |
|---|---|---|---|
| DenseUAV / QDFL / NetVLAD / SALAD / SeLaVPR | 80 % of photos, with ground truth | 28.9–32.2 % | 72.5–75.3 m |
| QDFL + GIM refinement | 80 % of photos, with ground truth | 86.6 % | – |
| ContinuLoc, same-area | 80 % of photos, with ground truth | 91.3 % | 31.0 m |
| ContinuLoc, cross-area | 80 % of photos, with ground truth | 87.3 % | 36 m |
| ContinuLoc + GIM refinement, same-area | 80 % of photos, with ground truth | 99.3 % | – |
| ContinuLoc + GIM refinement, cross-area | 80 % of photos, with ground truth | 98.0 % | – |
""")
code(r"""
rows = {}
if "03" in DATA:
    for k, v in SEQ.items():
        if k.startswith("03"):
            rows[f"ours, sequential, {k[4:]}"] = v
    for k, v in SINGLE.items():
        if k.startswith("03") and ("verified" in k or "fallback" in k):
            rows[f"ours, single photo, {k[3:]}"] = v
pd.DataFrame(rows).T[["n", "within_100m", "within_50m", "within_25m", "median_m", "median_at_success_m", "p90_m", "max_m"]].round(3)
""")

code(r"""
json.dump(dict(cfg={k: v for k, v in CFG.items() if k != "init"}, precision=PREC, sequential=SEQ, single=SINGLE,
               calibration={fl: {k: v for k, v in d["cal"].items() if k != "attitude_trials"} for fl, d in DATA.items()}),
          open(os.path.join(WORK, "v2_results.json"), "w"), indent=1, default=str)
print("saved", os.path.join(WORK, "v2_results.json"))
""")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"] = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                  "language_info": {"name": "python"},
                  "kaggle": {"accelerator": "nvidiaTeslaT4", "isInternetEnabled": True, "isGpuEnabled": True}}
nbf.write(nb, OUT)
print("wrote", OUT, len(cells), "cells")
