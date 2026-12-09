"""Builds uav_c15_verify_kaggle.ipynb: independent re-run of the C15 results in the paper, on Kaggle.

python build_verify_nb.py   (writes the notebook next to this file)"""
import json, os

cells = []


def md(s):
    cells.append(dict(cell_type="markdown", metadata={}, source=s.strip("\n")))


def code(s):
    cells.append(dict(cell_type="code", metadata={}, execution_count=None, outputs=[], source=s.strip("\n")))


md(r"""
# Verify the C15 results: re-run, compare with the paper, test for leakage

This notebook re-runs, from a clean checkout and the public UAV-VisLoc data, the **same scripts** that produced
the C15 numbers in `research/paper/main.pdf`. It then compares every headline number with the paper and runs a
**ground-truth corruption test** for data leakage.

**What it checks**

| Part | What | Mode |
|---|---|---|
| A | **Held-out flight 04** (ContinuLoc's Taizhou04), the fair test: calibration, null studies, filter (cold start), single photos on both splits, photo-to-photo fallback | `quick` and `full` |
| B | **Leakage test** on flight 04: every photo's GPS position in the CSV is replaced by a wrong one, and the single-photo stage is re-run. Its *decisions* (which candidate verified, inlier counts, which training photo the fallback used) must not change; only the reported errors may | `quick` and `full` |
| C | **Development flight 03**: the final design (4 filter seeds, single photos, fallback) and the design as first frozen (4 seeds, single photos) | `full` only |
| D | Comparison table: paper vs re-run, with tolerances, and the comparison with ContinuLoc recomputed from the re-run | always |

**Settings.** Accelerator: GPU T4 ×2 (one GPU works, more slowly; CPU-only works but takes days). Internet: on.
Rough run times on 2×T4: `quick` about 1.5–3 h, `full` about 5–8 h (timings are printed per step). Every
step skips itself if its outputs exist, so after a session restart you can re-run all cells and it resumes.

**Data.** UAV-VisLoc is distributed through the authors' Google Drive
([github.com/IntelliSensing/UAV-VisLoc](https://github.com/IntelliSensing/UAV-VisLoc)). The notebook takes the first
of these that works:

1. **An attached Kaggle dataset** containing the flight folders (`04/04.csv`, `04/drone/`, `04/satellite04.tif`; and
   `03/…` for `full` mode), anywhere under `/kaggle/input`. This is the most reliable route. To make one, download the
   archive in a browser, upload just the `03` and `04` folders as a private Kaggle dataset (about 5 GB), then "Add Input".
2. **Your own copy on Google Drive.** Google limits how often a shared file can be downloaded ("Quota exceeded"), and a
   copy has its own quota. Open the archive's link from the UAV-VisLoc GitHub page, "Make a copy" in your Drive (the
   full archive is 16.4 GB; flight 03 alone is in the 2 GB example archive), share the copy as "anyone with the link",
   and paste its file ID into `MY_GDRIVE_IDS` below.
3. **The authors' files**, fetched by HTTP range requests (only the needed flight, about 2–3 GB). This fails while
   Google's quota for the file is exhausted; it resets within about a day.

**What "match" means.** The paper's runs were on CPU; here LightGlue and DINOv2 run on GPU in fp32. Tiny float
differences can flip a registration that sits right at the inlier threshold, so results are compared with a tolerance
(recall within 1.5 points or 2 photos, medians within 1.5 m or 15%), not bit for bit. Section D explains each
tolerance and prints every difference.

**Known limits this notebook does not remove** (they are stated in the paper): the visual odometry is simulated from
the logged track; camera calibration and the null studies use 24 photos with known positions; and the self-labels
for the single-photo stage come from a filter run that saw the whole flight. The leakage test (B) covers the
single-photo stage, where the comparison with ContinuLoc is made.
""")

code(r"""
# ---- configuration ----
import os
MODE = os.environ.get("VERIFY_MODE", "quick")         # "quick": parts A, B, D (flight 04)   "full": adds part C (flight 03)
REPO = "https://github.com/ds-pnq/ngramchecker.git"
BRANCH = "claude/bold-noether-jcdy89"
WORK = os.environ.get("VERIFY_WORK", "/kaggle/working/w")
INSTALL = os.environ.get("VERIFY_INSTALL", "1") == "1"  # pip install the versions the paper used
CLONE = os.environ.get("VERIFY_CLONE", "1") == "1"
LEAK_LIMIT = int(os.environ.get("VERIFY_LEAK_LIMIT", "0"))   # >0: leakage test on the first N test photos per split only
DATA_SEARCH = ["/kaggle/input"] + [p for p in os.environ.get("VERIFY_DATA", "").split(":") if p]
# Google Drive file IDs of YOUR OWN copies of the UAV-VisLoc archives (each copy has its own download quota).
# Leave empty to use the authors' files. "full" = UAV_VisLoc_dataset.zip (flights 01-11, needed for flight 04),
# "example" = UAV_VisLoc_example.zip (flight 03 only). Share your copy as "anyone with the link".
MY_GDRIVE_IDS = {"full": "", "example": ""}
print(MODE, WORK)
""")

code(r"""
# ---- packages: the versions used for the paper's runs ----
import subprocess, sys
if INSTALL:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==5.26.0", "timm==1.0.31", "tifffile"], check=True)
import torch, transformers, timm
GPUS = list(range(torch.cuda.device_count()))
print("torch", torch.__version__, "| transformers", transformers.__version__, "| timm", timm.__version__, "| GPUs", GPUS,
      [torch.cuda.get_device_name(i) for i in GPUS])
if not GPUS:
    print("WARNING: no GPU. Everything runs on CPU and the full run takes days.")
""")

code(r"""
# ---- code: a clean checkout of the branch the paper was built from ----
import shutil, pathlib
os.makedirs(WORK, exist_ok=True)
SRC = os.path.join(WORK, "repo")
if CLONE and not os.path.exists(SRC):
    subprocess.run(["git", "clone", "--depth", "1", "-b", BRANCH, REPO, SRC], check=True)
COMMIT = subprocess.run(["git", "-C", SRC, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
for d in ("proto", "nbdev"):
    dst = os.path.join(WORK, d)
    if not os.path.exists(dst):
        shutil.copytree(os.path.join(SRC, "research", "prototypes", d), dst)
os.makedirs(os.path.join(WORK, "proto", "cache"), exist_ok=True)
PROTO = os.path.join(WORK, "proto"); LOGS = os.path.join(WORK, "logs"); REPRO = os.path.join(WORK, "repro")
os.makedirs(LOGS, exist_ok=True); os.makedirs(REPRO, exist_ok=True)
PAPER = os.path.join(SRC, "research", "paper", "data")      # the numbers the paper reports
print("commit", COMMIT)
""")

code(r"""
# ---- data: attached Kaggle dataset if present, else the authors' Google Drive archive ----
import glob, time
sys.path.insert(0, os.path.join(WORK, "nbdev"))
import uavloc_utils as U
LAYOUT = {"03": ("visloc", "example"), "04": ("visloc_full", "full")}    # proto/fine.py ROOTS: 03 -> ../visloc, 04 -> ../visloc_full


def get_flight(fl):
    root = os.path.join(WORK, LAYOUT[fl][0])
    dst = os.path.join(root, fl)
    if os.path.exists(os.path.join(dst, f"{fl}.csv")):
        return dst
    os.makedirs(root, exist_ok=True)
    for base in DATA_SEARCH:
        hits = glob.glob(os.path.join(base, "**", fl, f"{fl}.csv"), recursive=True) or \
               [h for h in glob.glob(os.path.join(base, "**", f"{fl}.csv"), recursive=True)
                if os.path.isdir(os.path.join(os.path.dirname(h), "drone"))]   # dataset uploaded without the flight folder
        if hits:
            src = os.path.dirname(hits[0])
            os.symlink(src, dst)
            for f in glob.glob(os.path.join(os.path.dirname(src), "*coordinates_range*.csv")):
                if not os.path.exists(os.path.join(root, os.path.basename(f))):
                    os.symlink(f, os.path.join(root, os.path.basename(f)))
            print(f"flight {fl}: attached data {src}")
            return dst
    src_name = LAYOUT[fl][1]
    if MY_GDRIVE_IDS.get(src_name):
        U.VISLOC_GDRIVE[src_name] = MY_GDRIVE_IDS[src_name]
    for attempt in range(3):           # files already complete are skipped, so a retry resumes
        try:
            U.visloc_fetch(root, flight=fl, source=src_name)
            return dst
        except IOError as e:
            print(f"fetch attempt {attempt + 1} failed: {e}")
            if "Quota exceeded" in str(e):
                break
            time.sleep(60)
    raise RuntimeError(f"Could not download flight {fl}. Options: (1) re-run this cell later (Google's per-file quota "
                       "resets within about a day; files already downloaded are kept while the session lasts); "
                       "(2) in Google Drive, 'Make a copy' of the archive (see the first markdown cell), share it, and put its "
                       "file ID in MY_GDRIVE_IDS; (3) attach a Kaggle dataset with the flight folders (see the first markdown cell).")


FLIGHTS = ["04"] + (["03"] if MODE == "full" else [])
for fl in FLIGHTS:
    d = get_flight(fl)
    print(fl, len(os.listdir(os.path.join(d, "drone"))), "photos")
""")

code(r"""
# ---- runner: each step logs to WORK/logs, skips itself when its outputs exist, and fails loudly ----
import time, itertools
PY = sys.executable
BASE_ENV = dict(os.environ, PYTHONUNBUFFERED="1", UAV_FP32="1", UAV_DEVICE="cuda" if GPUS else "cpu", THREADS="2")
_gpu = itertools.cycle(GPUS or [None])


def _env(extra, gpu):
    e = dict(BASE_ENV); e.update({k: str(v) for k, v in extra.items()})
    if gpu is not None:
        e["CUDA_VISIBLE_DEVICES"] = str(gpu)
    return e


def _done(outputs, cwd):
    return outputs and all(os.path.exists(os.path.join(cwd, o)) for o in outputs)


def run_parallel(jobs, cwd=None):
    # jobs: list of (name, argv, env_extra, outputs). Runs them at the same time, spread over the GPUs.
    cwd = cwd or PROTO
    procs, t0 = [], time.time()
    for name, argv, extra, outputs in jobs:
        if _done(outputs, cwd):
            print(f"[skip] {name}")
            continue
        log = open(os.path.join(LOGS, name + ".log"), "w")
        p = subprocess.Popen([PY] + argv, cwd=cwd, env=_env(extra, next(_gpu)), stdout=log, stderr=subprocess.STDOUT)
        procs.append((name, p, log, outputs))
        print(f"[start] {name}")
    for name, p, log, outputs in procs:
        rc = p.wait(); log.close()
        if rc != 0 or not _done(outputs, cwd):
            tail = open(os.path.join(LOGS, name + ".log")).read()[-3000:]
            raise RuntimeError(f"{name} failed (exit {rc}). Log tail:\n{tail}")
        print(f"[done] {name}  {time.time() - t0:.0f}s")


def run(name, argv, extra=None, outputs=(), cwd=None):
    run_parallel([(name, argv, extra or {}, list(outputs))], cwd)
""")

md(r"""
## A. Held-out flight 04 (ContinuLoc's Taizhou04)

The same steps as `research/prototypes/proto/qI.sh`. Nothing here was tuned on flight 04: only the camera calibration and
the wrong-place null studies, both automatic, are computed from it.
""")

code(r"""
F4 = dict(FL="04")
run("04_prep", ["p_v2_prep_fl.py"], F4, ["p_v2_prep_04.json", "cache/q04_s1.npy", "cache/grid04_280_80.npy"])
run_parallel([("04_null200", ["p_null.py", "200"], F4, ["p_null200_04.json"]),
              ("04_null280", ["p_null.py", "280"], F4, ["p_null280_04.json"]),
              ("04_qv2", ["q_v2_fl.py"], F4, ["cache/q04_v2.npy"])])
run("04_filter_s0", ["p_v2_fl.py", "0", "cold", "_tb2"], dict(F4, LOST_N=10, REANCHOR=1), ["cache/p_v2_04_cold_s0_tb2.npz"])
Q4 = dict(F4, QFILE="cache/q04_v2.npy", QTAG="_qv2")
run_parallel([(f"04_single_{sp}", ["p_v2_single.py", sp, "self", "-", "200+280", "refine"], Q4,
               [f"cache/p_v2_single_04_{sp}_self_r200c280f_qv2.npy"]) for sp in ("same", "cross")])
run_parallel([(f"04_fallback_{sp}", ["p_d2d.py", sp, f"cache/p_v2_single_04_{sp}_self_r200c280f_qv2.npy"], dict(Q4, HOPS=2),
               [f"cache/p_d2d_p_v2_single_04_{sp}_self_r200c280f_qv2_hop2.npy"]) for sp in ("same", "cross")])
run("04_collect", ["collect_fl04.py"], dict(PAPER_DATA=REPRO), [os.path.join(REPRO, "v2_fl04.json")])
""")

md(r"""
## B. Leakage test: corrupt every GPS position and re-run the single-photo stage

A copy of flight 04's CSV gets a wrong position for **every** photo (each moved 1.5–4 km in a random direction).
Heights and attitude angles are left as they are: they are sensor inputs. The map does not depend on the CSV. The
single-photo stage (retrieval, top-5 verification, photo-to-photo fallback) is then re-run in a separate folder on the
same inputs (calibration, null thresholds, query descriptors and the filter's self-labels).

If the ground truth reached any decision, decisions would change. The test compares, per photo: whether a map
candidate verified, the number of registrations tried, the inliers of the accepting registration, the search radius it
used, whether the fallback fired, its inliers, and which training photo it used. The reported *errors* must change,
which shows that the corruption took effect.

The self-labels come from the filter run of part A on the real CSV. That run's simulated odometry is built from the
logged track (a disclosed limitation), so this test covers the single-photo stage only.
""")

code(r"""
import numpy as np, pandas as pd
LEAK = os.path.join(WORK, "leak"); LP = os.path.join(LEAK, "proto")
if not os.path.exists(LP):
    os.makedirs(os.path.join(LP, "cache"))
    for f in glob.glob(os.path.join(PROTO, "*.py")) + glob.glob(os.path.join(PROTO, "*_04.json")):
        shutil.copy(f, LP)
    for f in glob.glob(os.path.join(PROTO, "cache", "*")):
        b = os.path.basename(f)
        if not (b.startswith("p_v2_single_") or b.startswith("p_d2d_")):      # outputs are re-created, never shared
            shutil.copy(f, os.path.join(LP, "cache", b))
    os.symlink(os.path.join(WORK, "nbdev"), os.path.join(LEAK, "nbdev"))
    src = os.path.realpath(os.path.join(WORK, "visloc_full", "04")); dst = os.path.join(LEAK, "visloc_full", "04")
    os.makedirs(dst)
    for f in os.listdir(src):
        if f != "04.csv":
            os.symlink(os.path.join(src, f), os.path.join(dst, f))
    df = pd.read_csv(os.path.join(src, "04.csv"))
    rng = np.random.default_rng(12345)
    d_m, ang = rng.uniform(1500, 4000, len(df)), rng.uniform(0, 2 * np.pi, len(df))
    lat_c = [c for c in df.columns if c.strip() == "lat"][0]; lon_c = [c for c in df.columns if c.strip() == "lon"][0]
    df[lat_c] = df[lat_c] + d_m * np.cos(ang) / 111320.0
    df[lon_c] = df[lon_c] + d_m * np.sin(ang) / (111320.0 * np.cos(np.radians(df[lat_c])))
    df.to_csv(os.path.join(dst, "04.csv"), index=False)
    print("corrupted CSV written; every photo moved 1.5-4 km")
mark = os.path.join(LP, "leak_limit.txt")                    # outputs from a run with another LEAK_LIMIT are stale
if not os.path.exists(mark) or open(mark).read() != str(LEAK_LIMIT):
    for f in glob.glob(os.path.join(LP, "cache", "p_v2_single_*")) + glob.glob(os.path.join(LP, "cache", "p_d2d_*")) + \
             glob.glob(os.path.join(LP, "p_v2_single_*")) + glob.glob(os.path.join(LP, "p_d2d_*")):
        os.remove(f)
    open(mark, "w").write(str(LEAK_LIMIT))
LQ = dict(Q4, LIMIT=LEAK_LIMIT)
run_parallel([(f"leak_single_{sp}", ["p_v2_single.py", sp, "self", "-", "200+280", "refine"], LQ,
               [f"cache/p_v2_single_04_{sp}_self_r200c280f_qv2.npy"]) for sp in ("same", "cross")], cwd=LP)
run_parallel([(f"leak_fallback_{sp}", ["p_d2d.py", sp, f"cache/p_v2_single_04_{sp}_self_r200c280f_qv2.npy"], dict(Q4, HOPS=2),
               [f"cache/p_d2d_p_v2_single_04_{sp}_self_r200c280f_qv2_hop2.npy"]) for sp in ("same", "cross")], cwd=LP)
""")

code(r"""
LEAK_RESULT = {}
for sp in ("same", "cross"):
    a = np.load(os.path.join(PROTO, f"cache/p_v2_single_04_{sp}_self_r200c280f_qv2.npy"))
    b = np.load(os.path.join(LP, f"cache/p_v2_single_04_{sp}_self_r200c280f_qv2.npy"))
    a = a[np.isin(a[:, 0], b[:, 0])]                       # LEAK_LIMIT: compare the photos both runs have
    # columns: photo, top-1 error, error, verified, registrations, inliers of the accepting registration, its radius
    dec = [3, 4, 5, 6]
    same_dec = np.all(a[:, dec] == b[:, dec], axis=1)
    moved = np.abs(a[:, 2] - b[:, 2]) > 500
    fa = np.load(os.path.join(PROTO, f"cache/p_d2d_p_v2_single_04_{sp}_self_r200c280f_qv2_hop2.npy"))
    fb = np.load(os.path.join(LP, f"cache/p_d2d_p_v2_single_04_{sp}_self_r200c280f_qv2_hop2.npy"))
    fa = fa[np.isin(fa[:, 0], fb[:, 0])]
    # fallback columns: photo, map-stage error, error, fallback used, inliers, training photo used
    same_fb = (len(fa) == len(fb)) and bool(np.all(fa[:, [0, 3, 4, 5]] == fb[:, [0, 3, 4, 5]]))
    LEAK_RESULT[sp] = dict(photos=len(a), identical_decisions=int(same_dec.sum()), errors_changed=int(moved.sum()),
                           fallback_photos=len(fa), fallback_identical=same_fb)
    print(f"{sp:5s}: map-stage decisions identical on {same_dec.sum()}/{len(a)} photos; reported error changed by >500 m on "
          f"{moved.sum()}/{len(a)} (corruption took effect); fallback decisions identical: {same_fb} ({len(fa)} photos)")
    if not same_dec.all():
        print("   differing photos:", a[~same_dec, 0].astype(int).tolist(), "<- inspect: GPU nondeterminism or leakage")
""")

if True:
    md(r"""
## C. Development flight 03 (`MODE = "full"` only)

Flight 03 is where the system was developed, so its final numbers are optimistic (paper, Section 7). This part re-runs
both the final design and the design as first frozen (`qJ.sh`), with four filter seeds each. The single-photo
self-labels come from the frozen design's seed-0 run, as in the paper. The paper's own labels came from an earlier run
of that design, which used 40 inliers for every search radius instead of the null-calibrated 44 for searches wider
than ±150 m. That run is not exactly reproducible, so the flight 03 single-photo numbers can differ slightly.
""")

code(r"""
if MODE == "full":
    run("03_prep", ["p_v2_prep.py"], {}, ["p_v2_prep.json", "cache/q03_s1.npy"])
    if not os.path.exists(os.path.join(PROTO, "cache/grid_280_80.npy")):     # same recipe as cache/grid04_280_80.npy
        open(os.path.join(PROTO, "build_grid03.py"), "w").write(
            "import sys; sys.path.insert(0, '../nbdev')\nimport numpy as np, uavloc_utils as U\n"
            "gm, b = U.load_visloc_map('../visloc', '03', gsd=0.8, cache_dir='cache')\n"
            "D = U.DinoDescriptor('vit_small_patch14_reg4_dinov2.lvd142m', 'cpu', 224)\n"
            "np.save('cache/grid_280_80.npy', U.RefGrid(gm, 280.0, 80.0).embed([D], 224, 32))\n")
    run("03_grid", ["build_grid03.py"], {}, ["cache/grid_280_80.npy"])
    run_parallel([("03_null200", ["p_null.py", "200"], {}, ["p_null200.json"]),
                  ("03_null280", ["p_null.py", "280"], {}, ["p_null280.json"])])
    FRZ = dict(TRACK_BIAS=0, LOST_N=0, REANCHOR=0)
    run("03_frozen_s0", ["p_v2.py", "0", "cold"], FRZ, ["cache/p_v2_cold_s0.npz"])
    for ext in (".json",):
        shutil.copy(os.path.join(PROTO, "p_v2_cold_s0" + ext), os.path.join(PROTO, "p_v2_cold_s0_frz" + ext))
    shutil.copy(os.path.join(PROTO, "cache/p_v2_cold_s0.npz"), os.path.join(PROTO, "cache/p_v2_cold_s0_frz.npz"))
    run("03_qvariants", ["q_variants.py"], {}, ["cache/q03_v1_320.npy"])
    run("03_qselect", ["q_select.py"], {}, ["cache/q03_v2.npy", "q_select.json"])
    jobs = [(f"03_final_s{s}", ["p_v2.py", str(s), "cold", "_tb2"], dict(LOST_N=10, REANCHOR=1), [f"cache/p_v2_cold_s{s}_tb2.npz"])
            for s in range(4)]
    jobs += [(f"03_frozen_s{s}", ["p_v2.py", str(s), "cold", "_frz"], FRZ, [f"cache/p_v2_cold_s{s}_frz.npz"]) for s in (1, 2, 3)]
    for i in range(0, len(jobs), max(2, 2 * len(GPUS))):
        run_parallel(jobs[i:i + max(2, 2 * len(GPUS))])
    Q3 = dict(QFILE="cache/q03_v2.npy", QTAG="_qv2")
    run_parallel([(f"03_single_{sp}", ["p_v2_single.py", sp, "self", "-", "200+280", "refine"], Q3,
                   [f"cache/p_v2_single_{sp}_self_r200c280f_qv2.npy"]) for sp in ("same", "cross")] +
                 [(f"03_frozen_single_{sp}", ["p_v2_single.py", sp, "self"], dict(QTAG="_frz"),
                   [f"cache/p_v2_single_{sp}_self_frz.npy"]) for sp in ("same", "cross")])
    run_parallel([(f"03_fallback_{sp}", ["p_d2d.py", sp, f"cache/p_v2_single_{sp}_self_r200c280f_qv2.npy"], dict(Q3, HOPS=2),
                   [f"cache/p_d2d_p_v2_single_{sp}_self_r200c280f_qv2_hop2.npy"]) for sp in ("same", "cross")])
    run("03_collect_frz", ["collect_frz.py"], dict(PAPER_DATA=REPRO), [os.path.join(REPRO, "v2_frz.json")])
else:
    print("MODE is 'quick': flight 03 skipped")
""")

md(r"""
## D. Paper vs re-run

Tolerances: recall (share within 100 m) within **1.5 points or 2 photos**, whichever is larger; medians within **1.5 m
or 15%**; counts (calibration photos registered, held-out photos registered) within **2**. Null-study maxima are shown for
information: they set thresholds and can move a little with float differences. A row outside tolerance is marked
`DIFFERS`. That is not automatically a failure, but every such row is worth a look in the logs.
""")

code(r"""
import json
rows = []


def add(group, what, paper, repro, kind, n=None):
    if paper is None or repro is None:
        rows.append((group, what, paper, repro, "", "missing")); return
    d = repro - paper
    if kind == "recall":
        tol = max(0.015, 2 / n if n else 0); ok = abs(d) <= tol + 1e-9; fmt = lambda x: f"{100 * x:.1f}%"
        tol_s = f"±{100 * tol:.1f} pts"
    elif kind == "metres":
        tol = max(1.5, 0.15 * abs(paper)); ok = abs(d) <= tol; fmt = lambda x: f"{x:.1f} m"; tol_s = f"±{tol:.1f} m"
    elif kind == "count":
        tol = 2; ok = abs(d) <= tol; fmt = lambda x: f"{x:.0f}"; tol_s = "±2"
    else:
        ok = None; fmt = lambda x: f"{x:.0f}"; tol_s = "info"
    rows.append((group, what, fmt(paper), fmt(repro), tol_s, "info" if ok is None else ("ok" if ok else "DIFFERS")))


def metr(e):
    e = np.asarray(e, float); ok = e < 100
    return dict(n=len(e), r100=float(ok.mean()), median=float(np.median(e)), mas=float(np.median(e[ok])) if ok.any() else float("nan"),
                max=float(e.max()))


P4 = json.load(open(os.path.join(PAPER, "v2_fl04.json"))); R4 = json.load(open(os.path.join(REPRO, "v2_fl04.json")))
g = "flight 04 (held out)"
add(g, "calibration photos registered (of 24)", P4["cal_registered"], R4["cal_registered"], "count")
add(g, "held-out photos registered (of 61)", P4["heldout"]["ok40"], R4["heldout"]["ok40"], "count")
add(g, "held-out registration median error", P4["heldout"]["err_med"], R4["heldout"]["err_med"], "metres")
for r in ("200", "280"):
    add(g, f"null study ±{r} m: max inliers at wrong places", P4["null"][r], R4["null"][r], "info")
add(g, "filter: all 738 photos within 100 m", P4["seq_all"]["r100"], R4["seq_all"]["r100"], "recall", 738)
add(g, "filter: median error", P4["seq_all"]["median"], R4["seq_all"]["median"], "metres")
add(g, "filter: same-area test photos within 100 m", P4["seq_same"]["r100"], R4["seq_same"]["r100"], "recall", 148)
add(g, "filter: cross-area test photos within 100 m", P4["seq_cross"]["r100"], R4["seq_cross"]["r100"], "recall", 148)
for sp in ("same", "cross"):
    add(g, f"single {sp}-area, map stage: within 100 m", P4[sp]["map"]["r100"], R4[sp]["map"]["r100"], "recall", 148)
    add(g, f"single {sp}-area, + fallback: within 100 m", P4[sp]["final"]["r100"], R4[sp]["final"]["r100"], "recall", 148)
    add(g, f"single {sp}-area, + fallback: Median@Success", P4[sp]["final"]["mas"], R4[sp]["final"]["mas"], "metres")

if MODE == "full":
    PR = json.load(open(os.path.join(PAPER, "v2_results.json"))); g = "flight 03 (development), final design"
    E = np.stack([np.load(os.path.join(PROTO, f"cache/p_v2_cold_s{s}_tb2.npz"))["err"] for s in range(4)]); T = E.shape[1]
    S = PR["sequential_tb2"]
    add(g, "filter, 4 seeds: all photos within 100 m", S["all"]["r100"], metr(E.ravel())["r100"], "recall", T)
    add(g, "filter, 4 seeds: median error", S["all"]["median"], metr(E.ravel())["median"], "metres")
    add(g, "filter: last 20% within 100 m", S["last20"]["r100"], metr(E[:, int(0.8 * T):].ravel())["r100"], "recall", 154)
    for sp in ("same", "cross"):
        key = f"p_d2d_p_v2_single_{sp}_self_r200c280f_qv2_hop2"
        run_ = np.load(os.path.join(PROTO, f"cache/p_v2_single_{sp}_self_r200c280f_qv2.npy"))
        fb = np.load(os.path.join(PROTO, f"cache/{key}.npy")); fin = run_[:, 2].copy()
        for row in fb:
            fin[run_[:, 0] == row[0]] = row[2]
        add(g, f"single {sp}-area, + fallback: within 100 m", PR[key]["final"]["r100"], metr(fin)["r100"], "recall", 154)
        add(g, f"single {sp}-area, + fallback: Median@Success", PR[key]["final"]["median_at_success"], metr(fin)["mas"], "metres")
    PZ = json.load(open(os.path.join(PAPER, "v2_frz.json"))); RZ = json.load(open(os.path.join(REPRO, "v2_frz.json")))
    g = "flight 03, design as first frozen"
    add(g, "filter, 4 seeds: all photos within 100 m", PZ["seq"]["all"]["r100"], RZ["seq"]["all"]["r100"], "recall", T)
    add(g, "filter, 4 seeds: median error", PZ["seq"]["all"]["median"], RZ["seq"]["all"]["median"], "metres")
    add(g, "filter: last 20% within 100 m", PZ["seq"]["last20"]["r100"], RZ["seq"]["last20"]["r100"], "recall", 154)
    for sp in ("same", "cross"):
        add(g, f"single {sp}-area within 100 m", PZ[sp]["verified"]["r100"], RZ[sp]["verified"]["r100"], "recall", 154)

table = pd.DataFrame(rows, columns=["group", "quantity", "paper", "re-run", "tolerance", "verdict"])
pd.set_option("display.max_colwidth", 60); pd.set_option("display.width", 200)
print(table.to_string(index=False))
print("\nverdicts:", table["verdict"].value_counts().to_dict())
""")

code(r"""
# ---- the comparison with ContinuLoc, recomputed from the re-run ----
CL = {"04": {"same": (83.10, 88.03), "cross": (58.04, 81.12)}, "03": {"same": (91.28, 99.33), "cross": (87.33, 98.00)}}
print("ContinuLoc numbers are from its paper (Tables 3, 4, 10, 11): recall within 100 m without / with GIM refinement.\n")
N_CL = {"same": 142, "cross": 143}     # ContinuLoc's test-set sizes on Taizhou04 implied by its percentages (20% of 738 photos)
for sp in ("same", "cross"):
    ours = R4[sp]["final"]["r100"]; cl, gim = CL["04"][sp]; n = R4[sp]["final"]["n"]; g = gim / 100
    se = np.sqrt(ours * (1 - ours) / n + g * (1 - g) / N_CL[sp])       # standard error of the difference of two shares
    d = ours - g
    verdict = "clearly above" if d > 2 * se else ("clearly below" if d < -2 * se else "no clear winner (within 2 standard errors)")
    print(f"flight 04 {sp:5s}-area, single photo: re-run {100 * ours:.1f}%  vs ContinuLoc {cl:.2f}% / +GIM {gim:.2f}%  "
          f"difference {100 * d:+.1f} pts (2 SE = {200 * se:.1f} pts) -> {verdict} ContinuLoc+GIM")
print(f"flight 04 filter (sequence, simulated odometry): {100 * R4['seq_all']['r100']:.1f}% of 738 photos within 100 m")
if MODE == "full":
    for sp in ("same", "cross"):
        cl, gim = CL["03"][sp]
        fz = 100 * RZ[sp]["verified"]["r100"]
        print(f"flight 03 {sp:5s}-area, frozen design: {fz:.1f}% vs ContinuLoc+GIM {gim:.2f}% (development flight: the final design is optimistic here)")
""")

code(r"""
# ---- leakage summary and a bundle of everything for download ----
print("Leakage test (B), flight 04 single-photo stage:")
for sp, r in LEAK_RESULT.items():
    flag = "PASS" if r["identical_decisions"] == r["photos"] and r["fallback_identical"] else "CHECK"
    print(f"  {sp:5s}: {flag}  decisions identical on {r['identical_decisions']}/{r['photos']} photos, "
          f"errors changed on {r['errors_changed']}, fallback identical: {r['fallback_identical']}")
summary = dict(commit=COMMIT, mode=MODE, gpus=[torch.cuda.get_device_name(i) for i in GPUS], table=rows, leakage=LEAK_RESULT)
json.dump(summary, open(os.path.join(WORK, "verify_summary.json"), "w"), indent=1, default=str)
outs = [f for f in glob.glob(os.path.join(PROTO, "*.json"))] + glob.glob(os.path.join(REPRO, "*")) + glob.glob(os.path.join(LOGS, "*"))
import zipfile
zp = os.path.join(os.path.dirname(WORK), "verify_outputs.zip")
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(os.path.join(WORK, "verify_summary.json"), "verify_summary.json")
    for f in outs:
        z.write(f, os.path.relpath(f, WORK))
print("wrote", zp, "and", os.path.join(WORK, "verify_summary.json"))
""")

nb = dict(cells=cells, metadata=dict(kernelspec=dict(display_name="Python 3", language="python", name="python3"),
                                     language_info=dict(name="python"),
                                     kaggle=dict(accelerator="nvidiaTeslaT4", isInternetEnabled=True, isGpuEnabled=True)),
          nbformat=4, nbformat_minor=5)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uav_c15_verify_kaggle.ipynb")
json.dump(nb, open(out, "w"), indent=1)
print("wrote", out, len(cells), "cells")
