"""Builds uav_c17_verify_kaggle.ipynb: independent re-run of C16 and C17 (heading search) on Kaggle, with a leakage
test that scrambles the GPS of every photo and the yaw of every test photo.

python build_verify_c17_nb.py   (writes the notebook next to this file)"""
import json, os

cells = []


def md(s):
    cells.append(dict(cell_type="markdown", metadata={}, source=s.strip("\n")))


def code(s):
    cells.append(dict(cell_type="code", metadata={}, execution_count=None, outputs=[], source=s.strip("\n")))


md(r"""
# Verify C16 and C17 (heading search): re-run, compare with the paper, test for yaw and GPS leakage

## Hướng dẫn nhanh

1. Trên Kaggle: **Create → New Notebook → File → Import Notebook**, chọn file này.
2. **Settings**: Accelerator = **GPU T4 ×2**, Internet = **On**.
3. Nên **Add Input** một Kaggle dataset chứa thư mục `04/` của UAV-VisLoc (`04/04.csv`, `04/drone/`,
   `04/satellite04.tif`; thêm `01/` nếu chạy `full`). Không có thì notebook tự tải từ Google Drive của tác giả, nhưng
   Google hay báo "Quota exceeded" (xem mục *Data* bên dưới).
4. **Run All**. Mặc định là `quick` (chuyến bay 04). Đặt `MODE = "full"` ở ô cấu hình để chạy thêm chuyến bay 01 và
   tính lại tham số C16/C17 từ dữ liệu phát triển mới.
5. Đọc kết quả:
   - **Phần C**: bảng *paper vs re-run*. `ok` = khớp trong dung sai; `DIFFERS` = đáng xem log.
   - **Phần D**: kiểm tra rò rỉ. `PASS` = khi xáo trộn GPS của mọi ảnh và **yaw của mọi ảnh kiểm tra**, mọi quyết định
     của C17 (ứng viên nào được xác minh, số inlier, hướng ước lượng, ảnh huấn luyện nào được dùng) vẫn giữ nguyên. Tức
     là C17 thật sự không đọc yaw và vị trí thật của ảnh kiểm tra.
   - File `verify_c17_outputs.zip` trong `/kaggle/working` chứa mọi log và kết quả để tải về.
6. Kết quả trong bài báo (Bảng 9), để đối chiếu: C17 **kém hơn** C16 ở mọi phần chia của cả hai chuyến, nên giả thuyết
   đăng ký trước **không đứng**. Chuyến 04: 95,3% và 64,9% (C16: 100% và 89,9%); chuyến 01: 69,3% và 37,2% (C16: 74,8%
   và 60,4%). Có 1 chấp nhận sai ở chuyến 01, khác khu vực. Bản chạy lại trung thực phải tái hiện các con số này (trong
   dung sai), kể cả phần thua. Trên GPU, vài ảnh có thể đổi kết quả vì số học dấu phẩy động khác CPU.

## What this notebook checks

| Part | What | Mode |
|---|---|---|
| A | **Inputs** of the single-photo stage on flight 04: camera calibration, map grid, query descriptors (logged heading, and the 12 heading hypotheses of C17), self-labels of training photos | both |
| B | **C16** (logged yaw) and **C17** (no yaw for test photos, 12 heading hypotheses) on both splits of flight 04, with the **frozen parameters committed in the repository**, then the pre-registered comparison of C17 against C16 | both |
| C | **Paper vs re-run**: every headline number with a tolerance, per-photo agreement with the committed outputs, the verdict and the comparison with ContinuLoc recomputed | both |
| D | **Leakage test**: for each split, a copy of the CSV moves every photo 1.5–4 km and replaces the yaw (`Phi1`, `Phi2`) of every **test** photo with a random angle. The query descriptors are recomputed from that CSV and C17 is re-run. Its decisions must not change; its reported position and heading errors must | both |
| E | **Re-derive the parameters**: collect C16's and C17's development data again (training photos only, no ground truth) on flights 04 and 01, apply the pre-registered freezing rules, and compare with the committed parameters | `full` |
| (flight 01) | Parts A–D also on flight 01 | `full` |

**Inputs.** `INPUTS = "paper"` (default) uses the paper's camera calibration and self-labels, which are committed in
`research/prototypes/proto/inputs/`, so that parts B–D test the C16/C17 stage itself. The calibration is still
recomputed and printed next to the paper's. `INPUTS = "rerun"` recomputes both (calibration, null studies, the
filter that produces the self-labels). On GPU this moves numbers slightly: an earlier GPU re-run of flight 04
registered 22 instead of 23 calibration photos.

**What "match" means.** The paper's runs were on CPU; here LightGlue and DINOv2 run on GPU in fp32. Tiny float
differences can flip a registration that sits right at the threshold, so numbers are compared with a tolerance
(recall within 1.5 points or 2 photos, medians within 1.5 m or 15%, heading medians within 1° or 15%), not bit for
bit. The leakage test compares two runs on the same hardware, so there the decisions must be identical.

**Run time.** Not yet measured on Kaggle (the notebook was smoke-tested on CPU). From the C15 verification notebook's
timings on 2×T4, expect roughly 1–2 h for `quick` and 3–5 h for `full`. Every step skips itself when its outputs
exist, so after a restart you can run all cells again and it resumes.

**Data.** UAV-VisLoc is distributed through the authors' Google Drive
([github.com/IntelliSensing/UAV-VisLoc](https://github.com/IntelliSensing/UAV-VisLoc)). The notebook takes the first
of these that works: (1) an attached Kaggle dataset with the flight folders, anywhere under `/kaggle/input` (most
reliable); (2) your own copy of the archive on Google Drive, shared as "anyone with the link", with its file ID in
`MY_GDRIVE_IDS`; (3) the authors' file, fetched by HTTP range requests (only the needed flights). Route 3 fails while
Google's download quota for the file is exhausted; it resets within about a day.

**Known limits this notebook does not remove** (stated in the paper): training photos, their self-labels and the
adapter keep their logged yaw (they play the role of ContinuLoc's posed training images); pitch, roll and height of
test photos are logged values; the camera calibration uses 24 photos with known positions; the self-labels come from
a filter run that saw the whole flight with simulated odometry.
""")

code(r"""
# ---- configuration ----
import os
MODE = os.environ.get("VERIFY_MODE", "quick")         # "quick": flight 04, parts A-D   "full": adds flight 01 and part E
INPUTS = os.environ.get("VERIFY_INPUTS", "paper")     # "paper": the paper's calibration and self-labels   "rerun": recompute them
LEAK = os.environ.get("VERIFY_LEAK", "1") == "1"      # part D
LEAK_LIMIT = int(os.environ.get("VERIFY_LEAK_LIMIT", "0"))        # >0: leakage test on the first N test photos per split only
LEAK_RECOMPUTE = os.environ.get("VERIFY_LEAK_RECOMPUTE", "1") == "1"   # recompute query descriptors from the corrupted CSV (keep 1)
REPO = "https://github.com/ds-pnq/ngramchecker.git"
BRANCH = "claude/bold-noether-jcdy89"
WORK = os.environ.get("VERIFY_WORK", "/kaggle/working/w17")
INSTALL = os.environ.get("VERIFY_INSTALL", "1") == "1"  # pip install the versions the paper used
CLONE = os.environ.get("VERIFY_CLONE", "1") == "1"
DATA_SEARCH = ["/kaggle/input"] + [p for p in os.environ.get("VERIFY_DATA", "").split(":") if p]
# Google Drive file ID of YOUR OWN copy of UAV_VisLoc_dataset.zip (flights 01-11). Leave empty to use the authors' file.
MY_GDRIVE_IDS = {"full": ""}
SPLITS = ("same", "cross")
FLIGHTS = ["04"] + (["01"] if MODE == "full" else [])
assert MODE in ("quick", "full") and INPUTS in ("paper", "rerun")
print(MODE, INPUTS, FLIGHTS, WORK)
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
    print("WARNING: no GPU. Everything runs on CPU and takes many hours.")
""")

code(r"""
# ---- code: a clean checkout of the branch; frozen parameters and the paper's inputs come from it ----
import shutil, pathlib, json, glob, time
import numpy as np, pandas as pd
os.makedirs(WORK, exist_ok=True)
SRC = os.path.join(WORK, "repo")
if CLONE and not os.path.exists(SRC):
    subprocess.run(["git", "clone", "--depth", "1", "-b", BRANCH, REPO, SRC], check=True)
COMMIT = subprocess.run(["git", "-C", SRC, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
SRC_PROTO = os.path.join(SRC, "research", "prototypes", "proto")
for d in ("proto", "nbdev"):
    dst = os.path.join(WORK, d)
    if not os.path.exists(dst):
        shutil.copytree(os.path.join(SRC, "research", "prototypes", d), dst)
PROTO = os.path.join(WORK, "proto"); LOGS = os.path.join(WORK, "logs")
os.makedirs(os.path.join(PROTO, "cache"), exist_ok=True); os.makedirs(LOGS, exist_ok=True)
for f in ("c16/c16_params.json", "c17/c17_params.json"):          # the frozen parameters, exactly as committed
    shutil.copy(os.path.join(SRC_PROTO, f), os.path.join(PROTO, os.path.basename(f)))
INP = os.path.join(SRC_PROTO, "inputs")                          # the paper's calibration and self-labels
PAPER = os.path.join(SRC, "research", "paper", "data")           # the numbers the paper reports
P17 = json.load(open(os.path.join(PROTO, "c17_params.json")))
print("commit", COMMIT)
print("C17 frozen parameters: sign", P17["sign"], "| tau", P17["tau"], "deg | hypotheses per place", P17["m_hyp"],
      "|", {fl: P17["flights"][fl]["thr"] for fl in P17["flights"]})
""")

code(r"""
# ---- data: attached Kaggle dataset if present, else the authors' Google Drive archive ----
sys.path.insert(0, os.path.join(WORK, "nbdev"))
import uavloc_utils as U
LAYOUT = {"04": ("visloc_full", "full"), "01": ("visloc_full", "full")}    # proto/fine.py ROOTS: 01, 04 -> ../visloc_full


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
                       "resets within about a day); (2) 'Make a copy' of the archive in your Google Drive, share it, and put "
                       "its file ID in MY_GDRIVE_IDS; (3) attach a Kaggle dataset with the flight folders.")


for fl in FLIGHTS:
    d = get_flight(fl)
    print(fl, len(os.listdir(os.path.join(d, "drone"))), "photos")
""")

code(r"""
# ---- runner: each step logs to WORK/logs, skips itself when its outputs exist, and fails loudly ----
import itertools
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
## A. Inputs of the single-photo stage

The calibration is always recomputed (it also builds the map grid). With `INPUTS = "paper"` the paper's calibration
and self-labels then replace this run's, so that parts B–D test C16 and C17 themselves. The query descriptors at the
logged heading (`q_v2_fl.py`, used by C16 and to train the retrieval adapter on training photos) and at the 12 heading
hypotheses (`q_rot_fl.py`, used by C17 for test photos) are computed here.
""")

code(r"""
mk = os.path.join(PROTO, "inputs_mode.txt")
if os.path.exists(mk) and open(mk).read() != INPUTS:
    raise RuntimeError(f"WORK was prepared with INPUTS={open(mk).read()!r}. Use a fresh VERIFY_WORK for INPUTS={INPUTS!r}.")
open(mk, "w").write(INPUTS)
CAL, NLAB = {}, {}


def prepare(fl):
    E = dict(FL=fl)
    run(f"{fl}_prep", ["p_v2_prep_fl.py"], E, [f"p_v2_prep_{fl}.json", f"cache/q{fl}_s1.npy", f"cache/grid{fl}_280_80.npy"])
    mine = os.path.join(PROTO, f"p_v2_prep_{fl}.json"); this_run = os.path.join(PROTO, f"p_v2_prep_{fl}_thisrun.json")
    if not os.path.exists(this_run):
        shutil.copy(mine, this_run)
    if INPUTS == "paper":
        shutil.copy(os.path.join(INP, f"p_v2_prep_{fl}.json"), mine)
    CAL[fl] = dict(paper=json.load(open(os.path.join(INP, f"p_v2_prep_{fl}.json")))["calibration"],
                   this_run=json.load(open(this_run))["calibration"])
    jobs = [(f"{fl}_qv2", ["q_v2_fl.py"], E, [f"cache/q{fl}_v2.npy"]), (f"{fl}_qrot", ["q_rot_fl.py"], E, [f"cache/q{fl}_rot12.npy"])]
    if INPUTS == "rerun":     # the filter's thresholds come from these null studies (flight 01's filter used +-200 m only)
        jobs += [(f"{fl}_null{r}", ["p_null.py", str(r)], E, [f"p_null{r}_{fl}.json"]) for r in ((200, 280) if fl == "04" else (200,))]
    run_parallel(jobs)
    labels = f"cache/p_v2_{fl}_cold_s0_tb2.npz"
    if INPUTS == "paper":
        shutil.copy(os.path.join(INP, os.path.basename(labels)), os.path.join(PROTO, labels))
    else:
        run(f"{fl}_filter_s0", ["p_v2_fl.py", "0", "cold", "_tb2"], dict(E, LOST_N=10, REANCHOR=1), [labels])
    NLAB[fl] = dict(paper=int(len(np.load(os.path.join(INP, os.path.basename(labels)))["fix_k"])),
                    used=int(len(np.load(os.path.join(PROTO, labels))["fix_k"])))
    p, c = CAL[fl]["paper"], CAL[fl]["this_run"]
    print(f"flight {fl} camera calibration   paper: {p['registered']}/24 photos registered, field of view {p['hfov']:.2f} deg, "
          f"yaw offset {p['offset']:.2f} deg\n"
          f"                            this run: {c['registered']}/24, {c['hfov']:.2f} deg, {c['offset']:.2f} deg"
          f"   -> using {'the paper' if INPUTS == 'paper' else 'this run'}'s")
    print(f"flight {fl} self-labels (filter fixes): {NLAB[fl]['used']} used (the paper's run had {NLAB[fl]['paper']})")


for fl in FLIGHTS:
    prepare(fl)
""")

md(r"""
## B. C16 and C17 with the committed frozen parameters

The same commands as `research/prototypes/proto/qK.sh` (C16) and `qN.sh` (C17): map stage on both splits, then the
photo-to-photo fallback, then `c17_compare.py`, the pre-registered comparison (exact McNemar test, then a paired
bootstrap interval against a 5-point non-inferiority margin). Test splits: same-area = every 5th photo (k mod 5 = 2),
cross-area = the last 20% of the flight.
""")

code(r"""
def evaluate(fl):
    E = dict(FL=fl)
    run_parallel([(f"{fl}_c16_single_{sp}", ["p_c16_single.py", sp], E, [f"cache/p_c16_single_{fl}_{sp}.npy"]) for sp in SPLITS] +
                 [(f"{fl}_c17_single_{sp}", ["p_c17_single.py", sp], E, [f"cache/p_c17_single_{fl}_{sp}.npy"]) for sp in SPLITS])
    run_parallel([(f"{fl}_c16_fallback_{sp}", ["p_c16_d2d.py", sp, f"cache/p_c16_single_{fl}_{sp}.npy"], dict(E, HOPS=2),
                   [f"cache/p_d2d_c16_p_c16_single_{fl}_{sp}_hop2.npy"]) for sp in SPLITS] +
                 [(f"{fl}_c17_fallback_{sp}", ["p_c17_d2d.py", sp, f"cache/p_c17_single_{fl}_{sp}.npy"], E,
                   [f"cache/p_d2d_c17_p_c17_single_{fl}_{sp}_hop2.npy"]) for sp in SPLITS])


for fl in FLIGHTS:
    evaluate(fl)
cmp_out = os.path.join(PROTO, "c17_results.json")
if os.path.exists(cmp_out) and set(json.load(open(cmp_out))) != {f"{fl}_{sp}" for fl in FLIGHTS for sp in SPLITS}:
    os.remove(cmp_out)                                     # written for other flights: redo
run("c17_compare", ["c17_compare.py"] + FLIGHTS, {}, ["c17_results.json"])
RES = json.load(open(cmp_out))
def num(x, f="{:.1f}"):
    return "-" if x is None else f.format(x)


for key, r in RES.items():
    a, b = r["c16"], r["c17"]
    print(f"{key:9s} within 100 m: C16 {100 * a['r100']:.1f}%  C17 {100 * b['r100']:.1f}%  | only C17 {r['c17_only']}, only C16 "
          f"{r['c16_only']}, McNemar p = {r['mcnemar_p']:.3g}, difference {100 * r['diff']:+.1f} pts "
          f"[{100 * r['diff_ci95'][0]:+.1f}, {100 * r['diff_ci95'][1]:+.1f}] -> {r['verdict']} | false accepts C16 "
          f"{a['false_accepts']}, C17 {b['false_accepts']} | C17 heading error of accepted photos: median "
          f"{num(r['heading_accepted']['median'])} deg, max {num(r['heading_accepted']['max'])} deg")
""")

md(r"""
## C. Paper vs re-run

Tolerances: recall within **1.5 points or 2 photos**, whichever is larger; medians within **1.5 m or 15%**; heading
medians within **1° or 15%**; counts within **2**. A row outside tolerance is marked `DIFFERS`: not automatically a
failure, but worth a look in the logs. Rows marked `not in paper` are re-run values the paper does not report (for
example C17 before its results were written up).

The per-photo table compares each test photo's outcome (placed within 100 m or not) and its map-stage decision
(verified or not, registrations tried, inliers of the accepting registration) with the outputs committed in
`research/prototypes/proto/c16/per_photo/` and `c17/per_photo/`.
""")

code(r"""
rows = []


def add(group, what, paper, repro, kind, n=None):
    if repro is None:
        rows.append((group, what, "-", "-", "", "missing")); return
    if kind == "recall":
        tol = max(0.015, 2 / n if n else 0); fmt = lambda x: f"{100 * x:.1f}%"; tol_s = f"±{100 * tol:.1f} pts"
    elif kind == "metres":
        tol = None if paper is None else max(1.5, 0.15 * abs(paper)); fmt = lambda x: f"{x:.1f} m"; tol_s = "" if tol is None else f"±{tol:.1f} m"
    elif kind == "degrees":
        tol = None if paper is None else max(1.0, 0.15 * abs(paper)); fmt = lambda x: f"{x:.1f}°"; tol_s = "" if tol is None else f"±{tol:.1f}°"
    elif kind == "count":
        tol = 2; fmt = lambda x: f"{x:.0f}"; tol_s = "±2"
    else:
        tol = None; fmt = lambda x: str(x); tol_s = "info"
    if paper is None:
        rows.append((group, what, "-", fmt(repro), "", "not in paper")); return
    if tol is None:
        rows.append((group, what, fmt(paper), fmt(repro), tol_s, "info" if kind == "info" else ("ok" if paper == repro else "DIFFERS"))); return
    ok = abs(repro - paper) <= tol + 1e-9
    rows.append((group, what, fmt(paper), fmt(repro), tol_s, "ok" if ok else "DIFFERS"))


P16 = json.load(open(os.path.join(PAPER, "v2_c16.json")))["results"]
p17f = os.path.join(PAPER, "v2_c17.json")
P17R = json.load(open(p17f))["results"] if os.path.exists(p17f) else {}
if not P17R:
    print("This checkout's paper has no C17 numbers yet: C17 rows show the re-run only.\n")
for key, r in RES.items():
    fl, sp = key.split("_"); g = f"flight {fl} {sp}-area"; n = r["c16"]["n"]
    p16 = P16.get(key, {}).get("c16"); q = P17R.get(key)
    for name, mine, pap in (("C16 (logged yaw)", r["c16"], p16), ("C17 (heading search)", r["c17"], q and q["c17"])):
        add(g, f"{name}: within 100 m", pap and pap["r100"], mine["r100"], "recall", n)
        add(g, f"{name}: within 25 m", pap and pap["r25"], mine["r25"], "recall", n)
        add(g, f"{name}: Median@Success", pap and pap["median_at_success"], mine["median_at_success"], "metres")
        add(g, f"{name}: verified by the map stage", pap and pap["map_verified"], mine["map_verified"], "recall", n)
        add(g, f"{name}: false accepts", pap and pap["false_accepts"], mine["false_accepts"], "count")
    add(g, "C17: heading error of accepted photos, median", q and q["heading_accepted"]["median"], r["heading_accepted"]["median"], "degrees")
    add(g, "C17 vs C16: pre-registered verdict", q and q["verdict"], r["verdict"], "verdict")
table = pd.DataFrame(rows, columns=["group", "quantity", "paper", "re-run", "tolerance", "verdict"])
pd.set_option("display.width", 220); pd.set_option("display.max_colwidth", 60); pd.set_option("display.max_rows", 200)
print(table.to_string(index=False))


def final(single, d2d, ncol):
    a = np.load(single); err = a[:, 2].copy()
    for row in np.load(d2d).reshape(-1, ncol):
        err[a[:, 0] == row[0]] = row[2]
    return a, err


print("\nPer-photo agreement with the committed outputs (same photos, same order):")
PER_PHOTO = {}
for key in RES:
    fl, sp = key.split("_")
    for sysn, ncol in (("c16", 6), ("c17", 8)):
        cs = os.path.join(SRC_PROTO, sysn, "per_photo", f"p_{sysn}_single_{fl}_{sp}.npy")
        cd = os.path.join(SRC_PROTO, sysn, "per_photo", f"p_d2d_{sysn}_p_{sysn}_single_{fl}_{sp}_hop2.npy")
        if not (os.path.exists(cs) and os.path.exists(cd)):
            print(f"  {key} {sysn.upper()}: no committed per-photo outputs in this checkout"); continue
        a0, e0 = final(cs, cd, ncol)
        a1, e1 = final(os.path.join(PROTO, f"cache/p_{sysn}_single_{fl}_{sp}.npy"),
                       os.path.join(PROTO, f"cache/p_d2d_{sysn}_p_{sysn}_single_{fl}_{sp}_hop2.npy"), ncol)
        assert np.array_equal(a0[:, 0], a1[:, 0])
        same_out = int(np.sum((e0 < 100) == (e1 < 100))); same_dec = int(np.sum(np.all(a0[:, 3:6] == a1[:, 3:6], axis=1)))
        PER_PHOTO[f"{key}_{sysn}"] = dict(n=len(a0), same_outcome=same_out, same_map_decision=same_dec)
        print(f"  {key} {sysn.upper()}: outcome (within 100 m or not) identical on {same_out}/{len(a0)} photos; "
              f"map-stage decision identical on {same_dec}/{len(a0)}")
""")

code(r"""
# ---- the pre-registered hypothesis and the comparison with ContinuLoc, recomputed from the re-run ----
H = all(RES[f"04_{sp}"]["verdict"].startswith("non-inferior") and RES[f"04_{sp}"]["c17"]["false_accepts"] == 0 for sp in SPLITS)
print("Pre-registered hypothesis (research/prereg_c17.md): without the test photo's yaw, flight 04 stays within 5 points of C16")
print("with no false accepts, on both splits ->", "HOLDS" if H else "DOES NOT HOLD", "in this re-run\n")
print("ContinuLoc + GIM on Taizhou04 (= flight 04), from its paper: 88.03% (same-area), 81.12% (cross-area) within 100 m.")
for sp in SPLITS:
    for name in ("c16", "c17"):
        v = RES[f"04_{sp}"][name]["vs_continuloc"]
        print(f"  {sp:5s}-area {name.upper()}: {100 * RES[f'04_{sp}'][name]['r100']:.1f}%, difference {100 * v['diff']:+.1f} pts "
              f"(2 SE = {100 * v['two_se']:.1f}) -> {v['verdict']}")
""")

md(r"""
## D. Leakage test: scramble the GPS of every photo and the yaw of every test photo

For each flight and split, a separate folder gets a copy of the CSV in which **every** photo is moved 1.5–4 km in a
random direction and the yaw columns (`Phi1`, `Phi2`) of every **test** photo of that split are replaced by random
angles. Pitch, roll and height are kept: C17 is allowed to use them. The map, the calibration, the frozen parameters
and the self-labels of training photos are the same as in part B. Both query-descriptor files are then recomputed from
the corrupted CSV, and C17 (map stage and fallback) is re-run.

What must hold:
- the 12-hypothesis descriptors (`q_rot_fl.py`) are identical to part B's for **every** photo: they never read the yaw;
- the logged-heading descriptors (`q_v2_fl.py`) are identical for training photos and differ for test photos: the
  corruption took effect, and C17 must therefore not use them for test photos;
- every C17 decision is identical: per photo, whether a map candidate verified, registrations tried, the inliers and
  search radius of the accepting registration, the estimated heading; per registration, the candidate, hypothesis,
  inliers, rotation and scale of both stages; in the fallback, whether it fired, its inliers, the training photo
  used and the estimated heading;
- the reported position errors and heading errors change (the corruption reached the scoring).
""")

code(r"""
LEAK_RESULT = {}


def leak_setup(fl, sp):
    base = os.path.join(WORK, "leak", f"{fl}_{sp}"); lp = os.path.join(base, "proto"); ok = os.path.join(base, "setup.done")
    if os.path.exists(ok):
        return lp
    shutil.rmtree(base, ignore_errors=True); os.makedirs(os.path.join(lp, "cache"))
    for f in glob.glob(os.path.join(PROTO, "*.py")) + [os.path.join(PROTO, x) for x in ("c16_params.json", "c17_params.json", f"p_v2_prep_{fl}.json")]:
        shutil.copy(f, lp)
    for f in glob.glob(os.path.join(PROTO, "cache", "*")):          # read-only inputs are linked; outputs are never shared
        b = os.path.basename(f)
        if b.startswith(("p_c16", "p_c17", "p_d2d", "p_v2_single")):
            continue
        if b.startswith("q"):                                        # query descriptors: recomputed below (or copied)
            if not LEAK_RECOMPUTE and b in (f"q{fl}_v2.npy", f"q{fl}_rot12.npy"):
                shutil.copy(f, os.path.join(lp, "cache", b))
            continue
        os.symlink(f, os.path.join(lp, "cache", b))
    os.symlink(os.path.join(WORK, "nbdev"), os.path.join(base, "nbdev"))
    vroot = os.path.join(WORK, "visloc_full"); dst = os.path.join(base, "visloc_full", fl); os.makedirs(dst)
    for f in os.listdir(vroot):
        if f not in ("01", "04"):
            os.symlink(os.path.join(vroot, f), os.path.join(base, "visloc_full", f))
    src = os.path.realpath(os.path.join(vroot, fl))
    for f in os.listdir(src):
        if f != f"{fl}.csv":
            os.symlink(os.path.join(src, f), os.path.join(dst, f))
    df = pd.read_csv(os.path.join(src, f"{fl}.csv")); col = {c.strip(): c for c in df.columns}; T = len(df)
    test = np.arange(2, T, 5) if sp == "same" else np.arange(int(0.8 * T), T)
    rng = np.random.default_rng(12345 + int(fl) + (0 if sp == "same" else 100))
    d_m, ang = rng.uniform(1500, 4000, T), rng.uniform(0, 2 * np.pi, T)
    df[col["lat"]] = df[col["lat"]] + d_m * np.cos(ang) / 111320.0
    df[col["lon"]] = df[col["lon"]] + d_m * np.sin(ang) / (111320.0 * np.cos(np.radians(df[col["lat"]])))
    for c in ("Phi1", "Phi2"):
        vals = df[col[c]].to_numpy(float).copy(); vals[test] = rng.uniform(-180, 180, len(test)); df[col[c]] = vals
    df.to_csv(os.path.join(dst, f"{fl}.csv"), index=False)
    open(ok, "w").write(f"every photo moved 1.5-4 km; yaw of {len(test)} test photos randomised")
    return lp


def lim(name):
    return name + (f"_lim{LEAK_LIMIT}" if LEAK_LIMIT else "")


if LEAK:
    for fl in FLIGHTS:
        LP = {sp: leak_setup(fl, sp) for sp in SPLITS}
        E = dict(FL=fl)
        if LEAK_RECOMPUTE:                                          # both descriptor files, from the corrupted CSV
            for sp in SPLITS:
                run_parallel([(f"leak_{fl}_{sp}_qv2", ["q_v2_fl.py"], E, [f"cache/q{fl}_v2.npy"]),
                              (f"leak_{fl}_{sp}_qrot", ["q_rot_fl.py"], E, [f"cache/q{fl}_rot12.npy"])], cwd=LP[sp])
        for sp in SPLITS:
            mark = os.path.join(LP[sp], "leak_limit.txt")             # outputs from a run with another LEAK_LIMIT are stale
            if os.path.exists(mark) and open(mark).read() != str(LEAK_LIMIT):
                for f in glob.glob(os.path.join(LP[sp], "cache", "p_*")) + glob.glob(os.path.join(LP[sp], "p_*.json")):
                    if not os.path.islink(f):
                        os.remove(f)
            open(mark, "w").write(str(LEAK_LIMIT))
        for sp in SPLITS:
            run(f"leak_{fl}_{sp}_c17_single", ["p_c17_single.py", sp], dict(E, LIMIT=LEAK_LIMIT),
                [lim(f"cache/p_c17_single_{fl}_{sp}") + ".npy"], cwd=LP[sp])
        for sp in SPLITS:
            s = lim(f"cache/p_c17_single_{fl}_{sp}") + ".npy"
            run(f"leak_{fl}_{sp}_c17_fallback", ["p_c17_d2d.py", sp, s], E,
                ["cache/p_d2d_c17_" + os.path.basename(s).replace(".npy", "") + "_hop2.npy"], cwd=LP[sp])
else:
    print("LEAK = False: part D skipped")
""")

code(r"""
def eq(a, b):
    return np.array_equal(a, b, equal_nan=True)


if LEAK:
    for fl in FLIGHTS:
        T = len(pd.read_csv(os.path.join(WORK, "visloc_full", fl, f"{fl}.csv")))
        for sp in SPLITS:
            lp = os.path.join(WORK, "leak", f"{fl}_{sp}", "proto"); key = f"{fl}_{sp}"
            test = np.arange(2, T, 5) if sp == "same" else np.arange(int(0.8 * T), T); train = np.setdiff1d(np.arange(T), test)
            out = {}
            if LEAK_RECOMPUTE:
                r0, r1 = np.load(os.path.join(PROTO, f"cache/q{fl}_rot12.npy")), np.load(os.path.join(lp, f"cache/q{fl}_rot12.npy"))
                v0, v1 = np.load(os.path.join(PROTO, f"cache/q{fl}_v2.npy")), np.load(os.path.join(lp, f"cache/q{fl}_v2.npy"))
                out["rot12_max_diff_all_photos"] = float(np.abs(r0 - r1).max())
                out["v2_max_diff_train"] = float(np.abs(v0[train] - v1[train]).max())
                out["v2_test_photos_changed"] = int(np.sum(np.abs(v0[test] - v1[test]).max(1) > 1e-4))
            a = np.load(os.path.join(PROTO, f"cache/p_c17_single_{fl}_{sp}.npy"))
            b = np.load(os.path.join(lp, lim(f"cache/p_c17_single_{fl}_{sp}") + ".npy"))
            a = a[np.isin(a[:, 0], b[:, 0])]
            # rows: photo, top-1 error, error, verified, registrations, inliers, radius, estimated heading, heading error, top-1 heading error
            dec = np.all(np.isclose(a[:, [0, 3, 4, 5, 6, 7]], b[:, [0, 3, 4, 5, 6, 7]], atol=1e-9, rtol=0), axis=1)
            out.update(photos=len(a), identical_decisions=int(dec.sum()),
                       position_error_changed=int(np.sum(np.abs(a[:, 2] - b[:, 2]) > 500)),
                       heading_error_changed=int(np.sum(np.abs(a[:, 9] - b[:, 9]) > 1e-6)))
            la = np.load(os.path.join(PROTO, f"cache/p_c17_single_{fl}_{sp}_log.npy"))
            lb = np.load(os.path.join(lp, lim(f"cache/p_c17_single_{fl}_{sp}") + "_log.npy"))
            la = la[np.isin(la[:, 0], b[:, 0])]
            # log: photo, radius, candidate, hypothesis, stage 1 (inliers, rotation, scale, gated), stage 2 (same), accepted, ...
            out["registration_log_identical"] = bool(la.shape == lb.shape and eq(la[:, :13], lb[:, :13]))
            fa = np.load(os.path.join(PROTO, f"cache/p_d2d_c17_p_c17_single_{fl}_{sp}_hop2.npy")).reshape(-1, 8)
            fb = np.load(os.path.join(lp, "cache/p_d2d_c17_" + os.path.basename(lim(f"p_c17_single_{fl}_{sp}")) + "_hop2.npy")).reshape(-1, 8)
            fa = fa[np.isin(fa[:, 0], b[:, 0])]
            # fallback rows: photo, map-stage error, error, used, inliers, training photo, estimated heading, heading error
            out["fallback_photos"] = len(fa)
            out["fallback_identical"] = bool(fa.shape == fb.shape and eq(fa[:, [0, 3, 4, 5, 6]], fb[:, [0, 3, 4, 5, 6]]))
            out["PASS"] = bool(out["identical_decisions"] == out["photos"] and out["registration_log_identical"] and out["fallback_identical"]
                               and (not LEAK_RECOMPUTE or (out["rot12_max_diff_all_photos"] == 0 and out["v2_max_diff_train"] == 0)))
            LEAK_RESULT[key] = out
            print(f"{key}: {'PASS' if out['PASS'] else 'CHECK'}  decisions identical on {out['identical_decisions']}/{out['photos']} photos; "
                  f"registration log identical: {out['registration_log_identical']}; fallback identical: {out['fallback_identical']} "
                  f"({out['fallback_photos']} photos); position error changed by >500 m on {out['position_error_changed']}, "
                  f"top-1 heading error changed on {out['heading_error_changed']}")
            if LEAK_RECOMPUTE:
                print(f"         12-hypothesis descriptors, max |difference| over all {T} photos: {out['rot12_max_diff_all_photos']:.2g}; "
                      f"logged-heading descriptors: training photos {out['v2_max_diff_train']:.2g}, test photos changed: "
                      f"{out['v2_test_photos_changed']}/{len(test)}")
            if not dec.all():
                print("         differing photos:", a[~dec, 0].astype(int).tolist(), "<- inspect: GPU nondeterminism or leakage")
""")

md(r"""
## E. Re-derive the C16 and C17 parameters from fresh development data (`MODE = "full"` only)

The pre-registered pipelines, run again in a separate folder: C16's development data on flights 04 and 01
(`p_c16_dev.py`) and its freezing rules (`c16_freeze.py`), then C17's (`p_c17_dev.py`, `c17_freeze.py`, which use the
re-derived C16 parameters). These use training photos and their self-labels only: no test photo and no ground truth.
The result is compared with the parameters committed before the evaluation. Small differences in fitted values are
expected from GPU arithmetic; a difference in a decided value (sign, τ, hypotheses per place, a threshold) is worth a
look.
""")

code(r"""
REDERIVED = {}
if MODE == "full":
    RD = os.path.join(WORK, "rederive", "proto")
    if not os.path.exists(os.path.join(RD, "setup.done")):
        shutil.rmtree(os.path.dirname(RD), ignore_errors=True); os.makedirs(os.path.join(RD, "cache"))
        for f in glob.glob(os.path.join(PROTO, "*.py")) + [os.path.join(PROTO, f"p_v2_prep_{fl}.json") for fl in ("04", "01")]:
            shutil.copy(f, RD)
        for f in glob.glob(os.path.join(PROTO, "cache", "*")):
            if not os.path.basename(f).startswith(("p_c16", "p_c17", "p_d2d", "p_v2_single")):
                os.symlink(f, os.path.join(RD, "cache", os.path.basename(f)))
        os.symlink(os.path.join(WORK, "nbdev"), os.path.join(os.path.dirname(RD), "nbdev"))
        os.symlink(os.path.join(WORK, "visloc_full"), os.path.join(os.path.dirname(RD), "visloc_full"))
        open(os.path.join(RD, "setup.done"), "w").write("ok")
    run_parallel([(f"rd_c16_dev_{fl}", ["p_c16_dev.py"], dict(FL=fl), [f"c16_dev_{fl}.json"]) for fl in ("04", "01")], cwd=RD)
    run("rd_c16_freeze", ["c16_freeze.py", "01", "04"], {}, ["c16_params.json"], cwd=RD)
    run_parallel([(f"rd_c17_dev_{fl}", ["p_c17_dev.py"], dict(FL=fl), [f"c17_dev_{fl}.json"]) for fl in ("04", "01")], cwd=RD)
    run("rd_c17_freeze", ["c17_freeze.py", "04", "01"], {}, ["c17_params.json"], cwd=RD)
    C16c, C16r = json.load(open(os.path.join(PROTO, "c16_params.json"))), json.load(open(os.path.join(RD, "c16_params.json")))
    C17c, C17r = json.load(open(os.path.join(PROTO, "c17_params.json"))), json.load(open(os.path.join(RD, "c17_params.json")))
    prow = []
    for fl in ("04", "01"):
        a, b = C16c["flights"][fl], C16r["flights"][fl]
        prow += [(f"C16 flight {fl}", "gate rotation bound (deg)", round(a["gate"]["rot"], 2), round(b["gate"]["rot"], 2)),
                 (f"C16 flight {fl}", "gate scale range", [round(x, 3) for x in a["gate"]["scale"]], [round(x, 3) for x in b["gate"]["scale"]])]
        prow += [(f"C16 flight {fl}", f"threshold {k}", a["thr"][k], b["thr"][k]) for k in ("200", "280", "d2d")]
    prow += [("C17", "sign of the heading correction", C17c["sign"], C17r["sign"]), ("C17", "tolerance tau (deg)", C17c["tau"], C17r["tau"]),
             ("C17", "hypotheses per place m", C17c["m_hyp"], C17r["m_hyp"]),
             ("C17", "top-1/2/3 coverage", [round(C17c["m_cover"][j], 3) for j in "123"], [round(C17r["m_cover"][j], 3) for j in "123"])]
    for fl in ("04", "01"):
        a, b = C17c["flights"][fl], C17r["flights"][fl]
        prow += [(f"C17 flight {fl}", "stage-1 rotation bound (deg)", round(a["gate_stage1"]["rot"], 2), round(b["gate_stage1"]["rot"], 2))]
        prow += [(f"C17 flight {fl}", f"threshold {k}", a["thr"][k], b["thr"][k]) for k in ("200", "280", "d2d")]
        prow += [(f"C17 flight {fl}", "wrong places passing stage 1 (of map null)",
                  a["null"]["200"]["stage1_gate_pass"] + a["null"]["280"]["stage1_gate_pass"],
                  b["null"]["200"]["stage1_gate_pass"] + b["null"]["280"]["stage1_gate_pass"])]
    ptab = pd.DataFrame([(g, q, str(x), str(y), "same" if x == y else "differs") for g, q, x, y in prow],
                        columns=["system", "parameter", "committed", "re-derived", ""])
    print(ptab.to_string(index=False))
    REDERIVED = ptab.to_dict("records")
else:
    print("MODE is 'quick': part E skipped")
""")

code(r"""
# ---- summary and a bundle of everything for download ----
print("Leakage test (D):")
for k, r in LEAK_RESULT.items():
    print(f"  {k}: {'PASS' if r['PASS'] else 'CHECK'}")
n_diff = int((table["verdict"] == "DIFFERS").sum())
print(f"Paper vs re-run (C): {len(table)} rows, {n_diff} outside tolerance")
summary = dict(commit=COMMIT, mode=MODE, inputs=INPUTS, gpus=[torch.cuda.get_device_name(i) for i in GPUS],
               calibration=CAL, self_labels=NLAB, results=RES, table=table.to_dict("records"), per_photo=PER_PHOTO,
               hypothesis_holds_flight04=H, leakage=LEAK_RESULT, rederived=REDERIVED)
json.dump(summary, open(os.path.join(WORK, "verify_c17_summary.json"), "w"), indent=1, default=str)
import zipfile
zp = os.path.join(os.path.dirname(WORK), "verify_c17_outputs.zip")
outs = glob.glob(os.path.join(PROTO, "*.json")) + glob.glob(os.path.join(LOGS, "*")) + \
       glob.glob(os.path.join(PROTO, "cache", "p_c1[67]_single_*.npy")) + glob.glob(os.path.join(PROTO, "cache", "p_d2d_c1[67]_*.npy")) + \
       glob.glob(os.path.join(WORK, "rederive", "proto", "*.json")) + glob.glob(os.path.join(WORK, "leak", "*", "proto", "p_*.json"))
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(os.path.join(WORK, "verify_c17_summary.json"), "verify_c17_summary.json")
    for f in outs:
        z.write(f, os.path.relpath(f, WORK))
print("wrote", zp, "and", os.path.join(WORK, "verify_c17_summary.json"))
""")

nb = dict(cells=cells, metadata=dict(kernelspec=dict(display_name="Python 3", language="python", name="python3"),
                                     language_info=dict(name="python"),
                                     kaggle=dict(accelerator="nvidiaTeslaT4", isInternetEnabled=True, isGpuEnabled=True)),
          nbformat=4, nbformat_minor=5)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uav_c17_verify_kaggle.ipynb")
json.dump(nb, open(out, "w"), indent=1)
print("wrote", out, len(cells), "cells")
