"""Builds uav_full_c15_c22_kaggle.ipynb: the whole pipeline of the paper (C15 to C22) re-run on Kaggle, every
headline number compared with the committed results.

python build_full_nb.py   (writes the notebook next to this file)"""
import json, os

cells = []


def md(s):
    cells.append(dict(cell_type="markdown", metadata={}, source=s.strip("\n")))


def code(s):
    cells.append(dict(cell_type="code", metadata={}, execution_count=None, outputs=[], source=s.strip("\n")))


md(r"""
# UAV-VisLoc, full pipeline C15 → C22 re-run and compared with the paper, plus C23: C16 on all 11 flights

## Hướng dẫn nhanh

1. Trên Kaggle: **Create → New Notebook → File → Import Notebook**, chọn file này.
2. **Settings**: Accelerator = **GPU T4 ×2**, Internet = **On**.
3. Nên **Add Input** một Kaggle dataset chứa các thư mục chuyến bay của UAV-VisLoc (`01/` … `11/`, mỗi thư mục có
   `NN.csv`, `drone/`, `satelliteNN.tif`; C15–C22 chỉ cần 01, 03, 04, 06, 10). Notebook tìm chúng ở bất kỳ đâu dưới
   `/kaggle/input`. Không có thì notebook tự tải từ Google Drive của tác giả (chỉ các chuyến cần, vào `/tmp`, khoảng
   15 GB cho cả 11 chuyến, mỗi phiên tải lại), nhưng Google hay báo "Quota exceeded".
4. Chọn `STAGES` ở ô cấu hình:
   - `"all"` (mặc định): chạy hết C15 → C23. **Chắc chắn vượt giới hạn 12 giờ của một phiên Kaggle**: hãy chia
     `part1` → `part2` → `part3` → `part4`.
   - `"part1"`: chuẩn bị + C15, C16, C17, C18, C19 (chuyến 04 và 01).
   - `"part2"`: C20, C21 (chuyến 04, 03, 01), C22 (chuyến 03, 01, 04, 06, 10).
   - `"part3"`: **C23, chuẩn bị trên cả 11 chuyến**: tự hiệu chuẩn, hiệu chuẩn GT, null, descriptor, nhãn, dữ liệu
     phát triển cho các chuyến 02, 05, 06, 07, 08, 09, 10, 11 (và 03). Nặng nhất; có thể cần 2–3 phiên, chạy lại
     `"part3"` cho đến khi xong (bước nào xong rồi thì bỏ qua).
   - `"part4"`: **C23, đóng băng + đánh giá + bảng 11 chuyến** (cần `part3` xong hết).
   - `"part34"`: **C23 trọn gói, nên dùng**: chuẩn bị, rồi đánh giá ngay trong cùng phiên nếu chuẩn bị xong trước giờ
     thứ 6 (`FULL_EVAL_START_H`). Nếu chưa xong, notebook bỏ qua đánh giá và vẫn lưu trạng thái; chạy lại `"part34"` với
     output phiên trước được gắn vào. Không cần chạy part1/part2 trước: C23 chỉ dùng các chuyến mới và chuyến 03; bảng
     11 chuyến lấy số của 01 và 04 từ C16 đã commit nếu phiên này không chạy C16.
   - hoặc danh sách tự chọn, ví dụ `"c16,c21"`. Bước chuẩn bị (hiệu chuẩn, descriptor, nhãn) luôn chạy khi cần.
5. **Run All**, hoặc **Save Version → Save & Run All** để chạy nền.
6. Chạy qua nhiều phiên: cuối notebook ghi `/kaggle/working/full_state.tar.gz` (mọi kết quả, không kèm ảnh và bản đồ).
   Ở phiên sau, **Add Input** chính output của phiên trước (Notebook output), rồi chạy với `STAGES = "part2"`. Notebook
   tự giải nén trạng thái cũ và bỏ qua mọi bước đã có kết quả.
7. Đọc kết quả ở **Phần K**: với mỗi thí nghiệm, bảng *paper vs re-run* (mọi con số trong file `cXX_results.json` đã
   commit, có dung sai) và mức khớp từng ảnh. `ok` là khớp trong dung sai. `DIFFERS` là lệch: chưa chắc đã sai, nhưng
   nên xem log. Tải `full_outputs.zip` trong `/kaggle/working` để có mọi log và kết quả.

Kết quả trong bài báo, để đối chiếu. Một bản chạy lại trung thực phải tái hiện cả phần thua:

| | giả thuyết | kết quả trong bài |
|---|---|---|
| C16 | ngưỡng hiệu chỉnh theo null | tốt hơn C15 ở phần khác khu vực (04: 89,9% so với 82,4%; 01: 60,4% so với 56,7% trong 100 m), không khác ở phần cùng khu vực |
| C17 | bỏ yaw của ảnh kiểm tra | **thua** C16 trên mọi phần chia (04: 95,3% / 64,9%; 01: 69,3% / 37,2%) |
| C18 | null hướng sai gần nhãn | không khác C17 (lệch tối đa 0,7 điểm), vẫn thua C16 |
| C19 | prior hướng thô | H1 đứng, H2 không: tốt hơn C17 ở phần khác khu vực (04: 72,3%; 01: 51,2%), vẫn thua C16 |
| C20 | nhiễu pitch/roll 2° | **không đứng**: <100 m giữ được, nhưng Median@S tăng từ 10–18 m lên 25–28 m |
| C21 | VO thật thay VIO mô phỏng | đứng trên 04 và 03, **không đứng** trên 01 (−12 điểm) |
| C22 | tự hiệu chuẩn trong lúc bay | khớp trên 03 và 04, **không đứng** trên 01, 06 và 10 |
| C23 | C16 trên cả 11 chuyến | H1 và H2 đều **không đứng**: 4 trong 8 chuyến mới không hiệu chuẩn được; trên 4 chuyến còn lại 67 trong 719 ảnh được nhận lệch từ 100 m trở lên (9,3%, mức cho phép 2%); 41,1% ảnh cùng khu vực trong 100 m (cần 50%). Nhật ký ở `research/prereg_c23.md`, notebook đã chạy ở `notebooks/runs/` |

## What runs where

| Part | What | Flights | Stage |
|---|---|---|---|
| A | Inputs: camera calibration, map grid, null studies, query descriptors, self-labels | 04, 01 (+03 for C21/C22) | always |
| B | **C15** single photo + fallback, then **C16** (null-calibrated thresholds), `c16_compare.py` | 04, 01 | `c15`, `c16` |
| C | **C17** heading search without the test photo's yaw, `c17_compare.py` | 04, 01 | `c17` |
| D | **C18** wrong-heading null near the label (committed `c18_params.json`), `c18_compare.py` | 04, 01 | `c18` |
| E | **C19** coarse heading prior: development check, then evaluation, `c19_compare.py` | 04, 01 | `c19` |
| F | **C20** pitch/roll errors of 2°: development curve, perturbed descriptors, evaluation, `c20_compare.py` | 04, 01 | `c20` |
| G | **C21** real frame-to-frame visual odometry: VO, then the filter with simulated and with real odometry, `c21_compare.py` | 04, 03, 01 | `c21` |
| H | **C22** camera self-calibration without positioned photos, `c22_score.py` | 03, 01, 04, 06, 10 | `c22` |
| L | **C23**: C16 on every flight. Per new flight: C22 self-calibration → initial guess, GT calibration (a failure is recorded, not hidden), null studies, descriptors, self-labels, development data; then one joint freeze (`c23_params.json`), the evaluation, `c23_score.py`, and the 11-flight table | 02, 05, 06, 07, 08, 09, 10, 11, 03 | `c23prep`, `c23eval` |
| J | Re-derive the frozen C16/C17/C18 parameters from fresh development data (no ground truth) | 04, 01 | `rederive` (only if listed) |
| K | **Paper vs re-run** for every experiment that ran, plus per-photo agreement | | always |

**Frozen parameters.** Evaluations use the parameters committed before each pre-registered evaluation
(`c16_params.json`, `c17_params.json`, `c18_params.json`), exactly as the paper did. Part J (optional) checks that
the freezing rules give the same parameters again.

**Inputs.** `INPUTS = "paper"` (default) uses the paper's camera calibration and self-labels for flights 04 and 01,
which are committed in `research/prototypes/proto/inputs/`. The calibration is still recomputed and printed next to
the paper's. `INPUTS = "rerun"` recomputes them. Flight 03 (C21, C22) is always recomputed. C21 runs its two filters
(simulated and real odometry) in a separate folder, so it never overwrites the self-labels the other parts read.

**What "match" means.** The paper ran on CPU. Here LightGlue and DINOv2 run on GPU in fp32, so a registration that
sits right at a threshold can flip. Numbers are compared with a tolerance: shares within 2 points, distances and
angles within 1.5 (m or °) or 15%, counts within 2 or 10%. Verdicts and booleans must match exactly. The filter runs
of C21 are sequential: one flipped registration early in a flight changes everything after it, so expect wider
differences there than in the single-photo parts.

**Run time.** Not measured on Kaggle (the notebook was smoke-tested on CPU, with the outputs already in place). From
earlier GPU runs, expect several hours per part; `"all"` can take more than 12 hours, hence `part1` / `part2`. Every
step skips itself when its outputs exist, so a re-run after a restart resumes.

**Data.** UAV-VisLoc ([github.com/IntelliSensing/UAV-VisLoc](https://github.com/IntelliSensing/UAV-VisLoc)) is shared
through the authors' Google Drive: flight 03 in `UAV_VisLoc_example.zip`, the other flights in
`UAV_VisLoc_dataset.zip`. The notebook takes the first of these that works: (1) an attached Kaggle dataset with the
flight folders (most reliable); (2) your own copy of the archives on Google Drive, shared as "anyone with the link",
with the file IDs in `MY_GDRIVE_IDS`; (3) the authors' files, fetched by HTTP range requests (only the flights
needed). Route 3 fails while Google's download quota for the file is exhausted; it resets within about a day.

**Known limits the notebook does not remove** (stated in the paper): flight 03 is the development flight; the
self-labels come from a filter that saw the whole flight with simulated odometry; the GT camera calibration uses 24
photos with known positions (C22 is the attempt to remove that).
""")

code(r"""
# ---- configuration ----
import os
STAGES = os.environ.get("FULL_STAGES", "all")          # "all" | "part1".."part4" | "part34" | comma list: c15,...,c22,c23prep,c23eval,rederive
INPUTS = os.environ.get("FULL_INPUTS", "paper")        # "paper": the paper's calibration and self-labels (flights 04, 01)   "rerun": recompute
REPO = "https://github.com/ds-pnq/ngramchecker.git"
BRANCH = "claude/bold-noether-jcdy89"
WORK = os.environ.get("FULL_WORK", "/kaggle/working/wfull")
INSTALL = os.environ.get("FULL_INSTALL", "1") == "1"   # pip install the versions the paper used
CLONE = os.environ.get("FULL_CLONE", "1") == "1"
DATA_SEARCH = ["/kaggle/input"] + [p for p in os.environ.get("FULL_DATA", "").split(":") if p]
STATE_SEARCH = ["/kaggle/input"]                       # where to look for full_state.tar.gz from an earlier session
# Google Drive file IDs of YOUR OWN copies of the archives. Leave empty to use the authors' files.
MY_GDRIVE_IDS = {"example": "", "full": ""}            # example = UAV_VisLoc_example.zip (flight 03), full = UAV_VisLoc_dataset.zip
SPLITS = ("same", "cross")
PRESETS = {"all": "c15,c16,c17,c18,c19,c20,c21,c22,c23prep,c23eval", "part1": "c15,c16,c17,c18,c19", "part2": "c20,c21,c22",
           "part3": "c23prep", "part4": "c23eval", "part34": "c23prep,c23eval"}
ST = set(PRESETS.get(STAGES, STAGES).replace(" ", "").split(","))
assert ST <= {"c15", "c16", "c17", "c18", "c19", "c20", "c21", "c22", "c23prep", "c23eval", "rederive"}, ST
assert INPUTS in ("paper", "rerun")
CORE = ["04", "01"]                                    # the evaluation flights of C15-C20
import time as _t
T_START = _t.time()
EVAL_START_H = float(os.environ.get("FULL_EVAL_START_H", "6"))  # with "part34", C23's evaluation starts only before this hour
BUDGET_H = float(os.environ.get("FULL_BUDGET_H", "11"))  # C23 preparation starts no new step after this many hours,
                                                       # so that a 12 h Kaggle run still reaches the cell that saves the state
NEED = set()
if ST & {"c15", "c16", "c17", "c18", "c19", "c20", "rederive"}:
    NEED |= set(CORE)
if "c21" in ST:
    NEED |= {"04", "03", "01"}
if "c22" in ST:
    NEED |= {"03", "01", "04", "06", "10"}
C23_NEW = ["02", "05", "06", "07", "08", "09", "10", "11"]        # research/prereg_c23.md; flight 03 is run too
if ST & {"c23prep", "c23eval"}:
    NEED |= set(C23_NEW) | {"03"}
ALL11 = [f"{i:02d}" for i in range(1, 12)]
FLIGHTS = [f for f in ["04", "01", "03"] + [x for x in ALL11 if x not in ("01", "03", "04")] if f in NEED]
print("stages", sorted(ST), "| inputs", INPUTS, "| flights", FLIGHTS, "| work", WORK)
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
    print("WARNING: no GPU. Everything runs on CPU and takes days.")
""")

code(r"""
# ---- state from an earlier session (if attached), then a clean checkout of the branch ----
import shutil, pathlib, json, glob, time, tarfile
import numpy as np, pandas as pd
os.makedirs(WORK, exist_ok=True)
if not os.path.exists(os.path.join(WORK, "proto")):
    states = [h for b in STATE_SEARCH for h in glob.glob(os.path.join(b, "**", "full_state.tar.gz"), recursive=True)]
    def progress(p):                                   # several earlier outputs may be attached: take the one that got furthest with C23
        with tarfile.open(p) as t:
            return sum(os.path.basename(n).startswith(("c16_dev_", "c23_", "p_v2_prep_")) for n in t.getnames())
    if states:
        best = max(states, key=progress) if len(states) > 1 else states[0]
        with tarfile.open(best) as t:
            t.extractall(WORK)
        print("resumed from", best, "" if len(states) == 1 else f"(of {len(states)} attached)")
    else:
        print("no full_state.tar.gz attached: starting from the beginning")
SRC = os.path.join(WORK, "repo")
if CLONE and not os.path.exists(SRC):
    subprocess.run(["git", "clone", "--depth", "1", "-b", BRANCH, REPO, SRC], check=True)
COMMIT = subprocess.run(["git", "-C", SRC, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
SRC_PROTO = os.path.join(SRC, "research", "prototypes", "proto")
for d in ("proto", "nbdev"):
    dst = os.path.join(WORK, d)
    if not os.path.exists(dst):
        shutil.copytree(os.path.join(SRC, "research", "prototypes", d), dst)
# a state from an earlier session may hold older scripts: the scripts always come from this checkout (outputs are kept)
for d in ("proto", "nbdev"):
    for f in glob.glob(os.path.join(SRC, "research", "prototypes", d, "*.py")):
        shutil.copy(f, os.path.join(WORK, d, os.path.basename(f)))
PROTO = os.path.join(WORK, "proto"); LOGS = os.path.join(WORK, "logs")
os.makedirs(os.path.join(PROTO, "cache"), exist_ok=True); os.makedirs(LOGS, exist_ok=True)
for f in ("c16/c16_params.json", "c17/c17_params.json", "c18/c18_params.json"):   # the frozen parameters, exactly as committed
    shutil.copy(os.path.join(SRC_PROTO, f), os.path.join(PROTO, os.path.basename(f)))
INP = os.path.join(SRC_PROTO, "inputs")                # the paper's calibration and self-labels (flights 04, 01)
print("commit", COMMIT)
""")

code(r"""
# ---- data: attached Kaggle dataset if present, else the authors' Google Drive archives ----
sys.path.insert(0, os.path.join(WORK, "nbdev"))
import uavloc_utils as U
# proto/fine.py ROOTS: 03 -> ../visloc, the other flights -> ../visloc_full
LAYOUT = {"03": ("visloc", "example"), **{f: ("visloc_full", "full") for f in ALL11 if f != "03"}}
# downloads go to /tmp on Kaggle (the 20 GB of /kaggle/working is kept for results); attached data is only linked
DL = os.environ.get("FULL_DL", "/tmp/uav_visloc" if os.path.exists("/kaggle") else WORK)
for name in ("visloc", "visloc_full"):
    if not os.path.lexists(os.path.join(WORK, name)):
        os.makedirs(os.path.join(DL, name), exist_ok=True)
        if os.path.abspath(DL) != os.path.abspath(WORK):
            os.symlink(os.path.join(DL, name), os.path.join(WORK, name))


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
            if os.path.lexists(dst):
                os.remove(dst)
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
    if "c23" not in "".join(ST) or fl in ("01", "04"):
        continue
    # C23 flights: also make sure the flight folder really has its map and CSV before hours of work start
    assert glob.glob(os.path.join(d, "*.tif")) and os.path.exists(os.path.join(d, f"{fl}.csv")), f"flight {fl}: incomplete data in {d}"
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


def lanes(chains):
    # chains: one list of steps per lane, run one after the other inside a lane; lanes run at the same time.
    # Used where a step needs the previous step's output (map stage, then fallback).
    for i in range(max(len(c) for c in chains)):
        run_parallel([c[i] for c in chains if i < len(c)])


def fresh_compare(out, keys):
    # a comparison file written by an earlier session for other flights is redone
    p = os.path.join(PROTO, out)
    if os.path.exists(p) and not set(keys) <= set(json.load(open(p))):
        os.remove(p)
""")

md(r"""
## A. Inputs

Flights 04 and 01: the camera calibration (`p_v2_prep_fl.py`, which also builds the map grid), the null studies at
±200 m and ±280 m (`p_null.py`; they set C15's thresholds), the query descriptors at the logged heading
(`q_v2_fl.py`) and at 12 heading hypotheses (`q_rot_fl.py`, for C17-C19), and the self-labels of training photos (the
filter's fixes, `p_v2_fl.py`). With `INPUTS = "paper"` the paper's calibration and self-labels replace this run's.

Flight 03 (only for C21 and C22): calibration (`p_v2_prep.py`), map grid, null studies.
""")

code(r"""
mk = os.path.join(PROTO, "inputs_mode.txt")
if os.path.exists(mk) and open(mk).read() != INPUTS:
    raise RuntimeError(f"WORK was prepared with INPUTS={open(mk).read()!r}. Use a fresh FULL_WORK for INPUTS={INPUTS!r}.")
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
    run_parallel([(f"{fl}_qv2", ["q_v2_fl.py"], E, [f"cache/q{fl}_v2.npy"]),
                  (f"{fl}_qrot", ["q_rot_fl.py"], E, [f"cache/q{fl}_rot12.npy"])])
    run_parallel([(f"{fl}_null{r}", ["p_null.py", str(r)], E, [f"p_null{r}_{fl}.json"]) for r in (200, 280)])
    labels = f"cache/p_v2_{fl}_cold_s0_tb2.npz"
    if INPUTS == "paper":
        shutil.copy(os.path.join(INP, os.path.basename(labels)), os.path.join(PROTO, labels))
    else:      # flight 01's filter in the paper ran before its +-280 m null study existed; its thresholds were 40 either way
        run(f"{fl}_filter_s0", ["p_v2_fl.py", "0", "cold", "_tb2"], dict(E, LOST_N=10, REANCHOR=1), [labels])
    NLAB[fl] = dict(paper=int(len(np.load(os.path.join(INP, os.path.basename(labels)))["fix_k"])),
                    used=int(len(np.load(os.path.join(PROTO, labels))["fix_k"])))
    p, c = CAL[fl]["paper"], CAL[fl]["this_run"]
    print(f"flight {fl} camera calibration   paper: {p['registered']}/24 photos registered, field of view {p['hfov']:.2f} deg, "
          f"yaw offset {p['offset']:.2f} deg\n"
          f"                            this run: {c['registered']}/24, {c['hfov']:.2f} deg, {c['offset']:.2f} deg"
          f"   -> using {'the paper' if INPUTS == 'paper' else 'this run'}'s")
    print(f"flight {fl} self-labels (filter fixes): {NLAB[fl]['used']} used (the paper's run had {NLAB[fl]['paper']})")


def prepare03():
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
    c = json.load(open(os.path.join(PROTO, "p_v2_prep.json")))["calibration"]
    print(f"flight 03 camera calibration (this run): {c['registered']}/24, {c['hfov']:.2f} deg, {c['offset']:.2f} deg")


for fl in CORE:
    if fl in FLIGHTS:
        prepare(fl)
if "03" in FLIGHTS:
    prepare03()
""")

md(r"""
## B. C15 and C16

As in `qI.sh` (C15 on flight 04) and `qK.sh` (C15 on flight 01, C16 on both): map stage, then the photo-to-photo
fallback, then `c16_compare.py`. Test splits: same-area = every 5th photo (k mod 5 = 2), cross-area = the last 20%.
""")

code(r"""
def c15_chain(fl, sp):
    E = dict(FL=fl, QFILE=f"cache/q{fl}_v2.npy")
    s = f"cache/p_v2_single_{fl}_{sp}_self_r200c280f_qv2.npy"
    return [(f"c15_single_{fl}_{sp}", ["p_v2_single.py", sp, "self", "-", "200+280", "refine"], dict(E, QTAG="_qv2"), [s]),
            (f"c15_fallback_{fl}_{sp}", ["p_d2d.py", sp, s], dict(E, HOPS=2),
             [f"cache/p_d2d_p_v2_single_{fl}_{sp}_self_r200c280f_qv2_hop2.npy"])]


def c16_chain(fl, sp, tag="p_c16_single", extra=None):
    E = dict(FL=fl, TAG=tag, **(extra or {}))
    s = f"cache/{tag}_{fl}_{sp}.npy"
    return [(f"{tag}_{fl}_{sp}", ["p_c16_single.py", sp], E, [s]),
            (f"{tag}_fallback_{fl}_{sp}", ["p_c16_d2d.py", sp, s], dict(E, HOPS=2), [f"cache/p_d2d_c16_{tag}_{fl}_{sp}_hop2.npy"])]


def c17_chain(fl, sp, tag="p_c17_single", extra=None):
    E = dict(FL=fl, TAG=tag, **(extra or {}))
    s = f"cache/{tag}_{fl}_{sp}.npy"
    return [(f"{tag}_{fl}_{sp}", ["p_c17_single.py", sp], E, [s]),
            (f"{tag}_fallback_{fl}_{sp}", ["p_c17_d2d.py", sp, s], E, [f"cache/p_d2d_c17_{tag}_{fl}_{sp}_hop2.npy"])]


KEYS = [f"{fl}_{sp}" for fl in CORE for sp in SPLITS]
if ST & {"c15", "c16"}:
    lanes([c15_chain(fl, sp) for fl in CORE for sp in SPLITS])
    lanes([c16_chain(fl, sp) for fl in CORE for sp in SPLITS])
    fresh_compare("c16_results.json", KEYS)
    run("c16_compare", ["c16_compare.py", "01", "04"], {}, ["c16_results.json"])
else:
    print("C15/C16 not in STAGES: skipped")
""")

md(r"""
## C. C17: heading search without the test photo's yaw

As in `qN.sh`: 12 heading hypotheses per place, frozen `c17_params.json`. `c17_compare.py` needs C16's outputs, so C16
runs here too if part B was skipped (it skips itself when its outputs exist).
""")

code(r"""
def need_c16():
    lanes([c16_chain(fl, sp) for fl in CORE for sp in SPLITS])


def need_c17():
    lanes([c17_chain(fl, sp, extra=dict(C17_PARAMS="c17_params.json")) for fl in CORE for sp in SPLITS])


if "c17" in ST:
    need_c16(); need_c17()
    fresh_compare("c17_results.json", KEYS)
    run("c17_compare", ["c17_compare.py", "04", "01"], {}, ["c17_results.json"])
else:
    print("C17 not in STAGES: skipped")
""")

md(r"""
## D. C18: null of wrong headings near the label

`c18_freeze.py` changed a threshold in the paper's run (`c18/c18_freeze.json`: `changed = true`), so the
pre-registered evaluation ran: C17's scripts with the committed `c18_params.json` (`qP.sh`).
""")

code(r"""
if "c18" in ST:
    need_c16(); need_c17()
    lanes([c17_chain(fl, sp, tag="p_c18_single", extra=dict(C17_PARAMS="c18_params.json")) for fl in CORE for sp in SPLITS])
    fresh_compare("c18_results.json", KEYS)
    run("c18_compare", ["c18_compare.py", "04", "01"], {}, ["c18_results.json"])
else:
    print("C18 not in STAGES: skipped")
""")

md(r"""
## E. C19: coarse heading prior

The retrieval-only development check (`p_c19_dev.py`, training photos only, no ground truth), then the evaluation:
C17's scripts with `C19_PRIOR=1` and C17's frozen parameters (`qQ.sh`).
""")

code(r"""
if "c19" in ST:
    run_parallel([(f"c19_dev_{fl}", ["p_c19_dev.py"], dict(FL=fl), [f"c19_dev_{fl}.json"]) for fl in CORE])
    need_c16(); need_c17()
    lanes([c17_chain(fl, sp, tag="p_c19_single", extra=dict(C17_PARAMS="c17_params.json", C19_PRIOR=1)) for fl in CORE for sp in SPLITS])
    fresh_compare("c19_results.json", KEYS)
    run("c19_compare", ["c19_compare.py", "04", "01"], {}, ["c19_results.json"])
else:
    print("C19 not in STAGES: skipped")
""")

md(r"""
## F. C20: pitch and roll errors

Lane A of `qR.sh`: the development curve (`p_c20_dev.py`, training photos), the test photos' query descriptors
recomputed with perturbed pitch and roll (`q_c20.py`), then C16's scripts with `C20_TILT=1`, and `c20_compare.py`.
""")

code(r"""
if "c20" in ST:
    run_parallel([(f"c20_dev_{fl}", ["p_c20_dev.py"], dict(FL=fl), [f"c20_dev_{fl}.json"]) for fl in CORE])
    run_parallel([(f"c20_q_{fl}", ["q_c20.py"], dict(FL=fl), [f"cache/q{fl}_v2_c20.npy"]) for fl in CORE])
    need_c16()
    lanes([c16_chain(fl, sp, tag="p_c20_single", extra=dict(C20_TILT=1)) for fl in CORE for sp in SPLITS])
    fresh_compare("c20_results.json", KEYS)
    run("c20_compare", ["c20_compare.py", "04", "01"], {}, ["c20_results.json"])
else:
    print("C20 not in STAGES: skipped")
""")

md(r"""
## G. C21: real frame-to-frame visual odometry

Lane B of `qR.sh`: frame-to-frame registration of consecutive photos (`p_c21_vo.py`), then the same filter twice per
flight, same seed and settings: with simulated odometry (`_tb2`, the baseline) and with the real odometry
(`VO_REAL=1`, `_c21`). Both filters run in a separate folder (`WORK/c21/proto`) so that they never overwrite the
self-labels in `WORK/proto/cache`. `c21_compare.py` then scores both against ground truth.
""")

code(r"""
if "c21" in ST:
    C21 = os.path.join(WORK, "c21", "proto")
    os.makedirs(os.path.join(C21, "cache"), exist_ok=True)
    for f in glob.glob(os.path.join(PROTO, "*.py")) + glob.glob(os.path.join(PROTO, "p_v2_prep*.json")) + \
             glob.glob(os.path.join(PROTO, "p_null*.json")):
        if "_thisrun" not in f:
            shutil.copy(f, C21)
    for f in glob.glob(os.path.join(PROTO, "cache", "*")):                     # read-only inputs; filter outputs stay apart
        b = os.path.basename(f)
        if not b.startswith(("p_v2_", "vo_", "p_c")) and not os.path.lexists(os.path.join(C21, "cache", b)):
            os.symlink(f, os.path.join(C21, "cache", b))
    for d in ("nbdev", "visloc", "visloc_full"):
        if os.path.exists(os.path.join(WORK, d)) and not os.path.lexists(os.path.join(WORK, "c21", d)):
            os.symlink(os.path.join(WORK, d), os.path.join(WORK, "c21", d))
    run_parallel([(f"c21_vo_{fl}", ["p_c21_vo.py"], dict(FL=fl), [f"cache/vo_{fl}.npz"]) for fl in ("04", "03", "01")], cwd=C21)
    F = dict(LOST_N=10, REANCHOR=1)
    jobs = [("c21_sim_03", ["p_v2.py", "0", "cold", "_tb2"], F, ["p_v2_cold_s0_tb2.json"]),
            ("c21_real_03", ["p_v2.py", "0", "cold", "_c21"], dict(F, VO_REAL=1), ["p_v2_cold_s0_c21.json"])]
    for fl in ("04", "01"):
        jobs += [(f"c21_sim_{fl}", ["p_v2_fl.py", "0", "cold", "_tb2"], dict(F, FL=fl), [f"p_v2_{fl}_cold_s0_tb2.json"]),
                 (f"c21_real_{fl}", ["p_v2_fl.py", "0", "cold", "_c21"], dict(F, FL=fl, VO_REAL=1), [f"p_v2_{fl}_cold_s0_c21.json"])]
    for i in range(0, len(jobs), max(2, 2 * len(GPUS))):
        run_parallel(jobs[i:i + max(2, 2 * len(GPUS))], cwd=C21)
    run("c21_compare", ["c21_compare.py"], {}, ["c21_results.json"], cwd=C21)
    shutil.copy(os.path.join(C21, "c21_results.json"), os.path.join(PROTO, "c21_results.json"))
else:
    print("C21 not in STAGES: skipped")
""")

md(r"""
## H. C22: camera self-calibration without positioned photos

Lane A of `qR.sh`, second half: `p_c22_selfcal.py` on flights 03, 01, 04, 06 and 10 (it never reads latitude or
longitude), then `c22_score.py`, which compares with the GT calibration (flights 03, 01, 04) and checks the self-fixes
against ground truth. On flights 06 and 10 it builds the map grid itself.
""")

code(r"""
if "c22" in ST:
    fls = ["03", "01", "04", "06", "10"]
    for i in range(0, len(fls), max(2, 2 * len(GPUS))):
        run_parallel([(f"c22_selfcal_{fl}", ["p_c22_selfcal.py"], dict(FL=fl), [f"c22_selfcal_{fl}.json"])
                      for fl in fls[i:i + max(2, 2 * len(GPUS))]])
    run("c22_score", ["c22_score.py"], {}, ["c22_results.json"])
else:
    print("C22 not in STAGES: skipped")
""")

md(r"""
## L. C23: C16 on every UAV-VisLoc flight (pre-registered, `research/prereg_c23.md`)

**`c23prep`** (heavy; resumable). For each new flight 02, 05, 06, 07, 08, 09, 10, 11: C22's self-calibration (no
position read) and the initial guess it gives (`c23_init.py`), the GT camera calibration (`p_v2_prep_fl.py`; if a round
registers fewer than 6 of 24 photos the flight is recorded as **calibration failed** and stops there; so is flight 07,
whose CSV has no logged attitude, see amendment 1 of the pre-registration), the null
studies, the query descriptors, the self-labels (filter with simulated odometry), and C16's development data. Flight 03
is prepared the same way with its own scripts. Two flights run at a time. No new step starts after `BUDGET_H` hours;
the notebook then goes on to save `full_state.tar.gz`, and the next session (with that file attached) continues.

**`c23eval`** (needs every flight prepared). A flight with fewer than 10 development positives is recorded as
**development failed**. The others are frozen together (`c16_freeze.py`, `OUT=c23_params.json`, rules of
`prereg_c16.md`), evaluated once on both splits, and scored (`c23_score.py`: H1 precision, H2 coverage). Failed
flights stay in H2's denominator. The 11-flight table at the end adds flights 01 and 04 from C16's evaluation.
""")

code(r"""
from concurrent.futures import ThreadPoolExecutor


class OutOfTime(Exception):
    pass


def budget_ok():
    return (time.time() - T_START) / 3600 < BUDGET_H


def step(name, argv, extra, outputs, cwd=None):
    if not _done(outputs, cwd or PROTO) and not budget_ok():
        raise OutOfTime(name)
    run(name, argv, extra, outputs, cwd)


def c23_prepare(fl):
    E = dict(FL=fl); P = lambda f: os.path.join(PROTO, f)
    if fl == "03":                       # its calibration, grid and null studies come from part A (prepare03)
        step("c23_03_qv2", ["q_v2_fl.py"], E, ["cache/q03_v2.npy"])
        step("c23_03_frozen_filter", ["p_v2.py", "0", "cold"], dict(TRACK_BIAS=0, LOST_N=0, REANCHOR=0), ["cache/p_v2_cold_s0.npz"])
        step("c23_03_dev", ["p_c16_dev.py"], E, ["c16_dev_03.json"])
        return "prepared"
    step(f"c23_check_{fl}", ["c23_check.py"], E, [f"c23_check_{fl}.json"])
    if os.path.exists(P(f"p_v2_prep_{fl}_failed.json")):      # amendment 1: no logged attitude (flight 07)
        return "calibration failed"
    step(f"c22_selfcal_{fl}", ["p_c22_selfcal.py"], E, [f"c22_selfcal_{fl}.json"])
    step(f"c23_init_{fl}", ["c23_init.py"], E, [f"c23_init_{fl}.json"])
    if os.path.exists(P(f"p_v2_prep_{fl}_failed.json")):
        return "calibration failed"
    ini = json.load(open(P(f"c23_init_{fl}.json"))); EI = dict(E, INIT_OFFSET=ini["offset"], INIT_HFOV=ini["hfov"])
    try:
        step(f"c23_prep_{fl}", ["p_v2_prep_fl.py"], EI, [f"p_v2_prep_{fl}.json", f"cache/q{fl}_s1.npy", f"cache/grid{fl}_280_80.npy"])
    except RuntimeError:
        if os.path.exists(P(f"p_v2_prep_{fl}_failed.json")):
            return "calibration failed"
        raise
    for j in [(f"c23_qv2_{fl}", ["q_v2_fl.py"], E, [f"cache/q{fl}_v2.npy"])] + \
             [(f"c23_null{r}_{fl}", ["p_null.py", str(r)], E, [f"p_null{r}_{fl}.json"]) for r in (200, 280)]:
        step(*j)
    step(f"c23_filter_{fl}", ["p_v2_fl.py", "0", "cold", "_tb2"], dict(EI, LOST_N=10, REANCHOR=1), [f"cache/p_v2_{fl}_cold_s0_tb2.npz"])
    step(f"c23_dev_{fl}", ["p_c16_dev.py"], E, [f"c16_dev_{fl}.json"])
    return "prepared"


def c23_safe(fl):
    try:
        return fl, c23_prepare(fl)
    except OutOfTime as e:
        return fl, f"postponed (time budget reached before {e})"
    except Exception as e:                       # one flight's crash does not stop the others; its log says why
        return fl, f"ERROR: {str(e)[:300]}"


C23_FLIGHTS = C23_NEW + ["03"]
C23_PREP = {}
if "c23prep" in ST:
    with ThreadPoolExecutor(max_workers=max(2, len(GPUS))) as ex:
        for fl, st in ex.map(c23_safe, C23_FLIGHTS):
            C23_PREP[fl] = st
            print(f"flight {fl}: {st}")
    left = [fl for fl, st in C23_PREP.items() if st not in ("prepared", "calibration failed")]
    print("\nC23 preparation", ("COMPLETE: " + ("evaluation follows" if "c23eval" in ST else "run part4 next")) if not left
          else f"NOT complete for {left}: run the same STAGES again (attach this run's output)")
else:
    print("c23prep not in STAGES: skipped")
""")

code(r"""
def c23_status(fl):
    P = lambda f: os.path.join(PROTO, f)
    suf = "" if fl == "03" else f"_{fl}"
    if os.path.exists(P(f"p_v2_prep{suf}_failed.json")):
        return "calibration failed", None
    if not os.path.exists(P(f"c16_dev_{fl}.json")):
        return "not prepared", None
    R = json.load(open(P(f"c16_dev_{fl}.json")))["records"]
    n = sum(x["kind"] == "pos" and x["inl"] is not None and x["err"] < 50 for x in R)
    return ("developed" if n >= 10 else "development failed"), n


C23RES = None
if "c23eval" in ST:
    STAT = {fl: c23_status(fl) for fl in C23_FLIGHTS}
    for fl, (st, n) in STAT.items():
        print(f"flight {fl}: {st}" + ("" if n is None else f" ({n} development positives)"))
    missing = [fl for fl, (st, _) in STAT.items() if st == "not prepared"]
    if missing and "c23prep" in ST:
        print(f"C23 flights {missing} are not prepared yet: evaluation skipped in this session. The state is saved below;"
              " run again with the same STAGES and this run's output attached.")
        ST.discard("c23eval")
    elif missing:
        raise RuntimeError(f"C23 flights {missing} are not prepared: run STAGES='part3' first (with the earlier state attached)")
    elif "c23prep" in ST and (_t.time() - T_START) / 3600 > EVAL_START_H:
        print(f"Preparation took {(_t.time() - T_START) / 3600:.1f} h, more than {EVAL_START_H} h: evaluation skipped in this"
              " session so that the state is saved. Run again with the same STAGES and this run's output attached.")
        ST.discard("c23eval")
if "c23eval" in ST:
    ELIG = [fl for fl, (st, _) in STAT.items() if st == "developed"]
    pf = os.path.join(PROTO, "c23_params.json")
    if os.path.exists(pf) and sorted(json.load(open(pf))["flights"]) != sorted(ELIG):
        os.remove(pf)
    run("c23_freeze", ["c16_freeze.py"] + ELIG, dict(OUT="c23_params.json"), ["c23_params.json"])
    chains = []
    for fl in ELIG:
        suf = "" if fl == "03" else f"_{fl}"
        for sp in SPLITS:
            E = dict(FL=fl, TAG="p_c23_single", C16_PARAMS="c23_params.json")
            sgl = f"cache/p_c23_single{suf}_{sp}.npy"
            chains.append([(f"c23_single_{fl}_{sp}", ["p_c16_single.py", sp], E, [sgl]),
                           (f"c23_fallback_{fl}_{sp}", ["p_c16_d2d.py", sp, sgl], dict(E, HOPS=2),
                            [f"cache/p_d2d_c16_p_c23_single{suf}_{sp}_hop2.npy"])])
    width = max(2, 2 * len(GPUS))
    for i in range(0, len(chains), width):
        lanes(chains[i:i + width])
    rf = os.path.join(PROTO, "c23_results.json")
    if os.path.exists(rf):
        os.remove(rf)
    run("c23_score", ["c23_score.py"] + C23_FLIGHTS, {}, ["c23_results.json"])
    C23RES = json.load(open(rf))
else:
    print("c23eval not in STAGES: skipped")
""")

code(r"""
# ---- the 11-flight table ----
if C23RES is not None:
    c16f = os.path.join(PROTO, "c16_results.json")
    C16R = json.load(open(c16f if os.path.exists(c16f) else os.path.join(SRC_PROTO, "c16", "c16_results.json")))
    src16 = "this run" if os.path.exists(c16f) else "committed"

    def pc(d, k):
        return "-" if not d or d.get(k) is None else f"{100 * d[k]:.1f}%"

    rows = []
    for fl in ALL11:
        info = U.VISLOC_INFO.get(fl, {})
        if fl in ("01", "04"):
            a, b = C16R[f"{fl}_same"]["c16"], C16R[f"{fl}_cross"]["c16"]
            rows.append((fl, info.get("region", ""), f"C16 evaluation ({src16})", "paper", pc(a, "r100"), pc(b, "r100"), pc(a, "r25"),
                         "-" if a["median_at_success"] is None else f"{a['median_at_success']:.1f}", a["false_accepts"] + b["false_accepts"]))
            continue
        r = C23RES["flights"].get(fl, {}); a, b = r.get("same"), r.get("cross")
        st = r.get("status", "-") + (" (development flight)" if fl == "03" else "")
        rows.append((fl, info.get("region", ""), st, (r.get("init") or {}).get("source", "-" if fl != "03" else "built in"),
                     pc(a, "r100"), pc(b, "r100"), pc(a, "r25"),
                     "-" if not a or a["median_at_success"] is None else f"{a['median_at_success']:.1f}",
                     "-" if not a else a["false_accepts"] + b["false_accepts"]))
    T11 = pd.DataFrame(rows, columns=["flight", "region", "status", "initial guess", "same <100 m", "cross <100 m", "same <25 m",
                                      "same Median@S (m)", "false accepts"])
    print(T11.to_string(index=False))
    h1, h2 = C23RES["H1"], C23RES["H2"]
    print(f"\nH1 (precision, new flights, both splits): {h1['false_accepts']} false accepts of {h1['accepted']} accepted"
          + ("" if h1["rate"] is None else f" = {100 * h1['rate']:.2f}%, one-sided 95% upper bound {100 * h1['upper95']:.2f}%")
          + f" -> {'HOLDS' if h1['holds'] else 'DOES NOT HOLD'}")
    ps = C23RES["pooled"]
    print(f"H2 (coverage, all 8 new flights, same-area, failures count as not localized): {ps['same']['within100']}/{ps['same']['n']}"
          f" = {100 * (ps['same']['r100'] or 0):.1f}% -> {'HOLDS' if h2['holds'] else 'DOES NOT HOLD'}"
          f"   (cross-area, reported: {ps['cross']['within100']}/{ps['cross']['n']} = {100 * (ps['cross']['r100'] or 0):.1f}%)")
    if not C23RES["complete"]:
        print("NOTE: not every new flight has a final status, so H1 and H2 are not decided yet")
    T11.to_csv(os.path.join(WORK, "c23_eleven_flights.csv"), index=False)
""")

md(r"""
## J. Re-derive the frozen parameters (only when `rederive` is in `STAGES`)

C16's, C17's and C18's development data collected again (training photos and their self-labels only, no test photo,
no ground truth), the pre-registered freezing rules applied, and the result compared with the committed parameters.
Runs in its own folder. Small differences in fitted values are expected from GPU arithmetic; a difference in a
decided value (sign, τ, hypotheses per place, a threshold) is worth a look.
""")

code(r"""
REDERIVED = []
if "rederive" in ST:
    RD = os.path.join(WORK, "rederive", "proto")
    os.makedirs(os.path.join(RD, "cache"), exist_ok=True)            # idempotent: a resumed session keeps its outputs
    for f in glob.glob(os.path.join(PROTO, "*.py")) + [os.path.join(PROTO, f"p_v2_prep_{fl}.json") for fl in CORE]:
        shutil.copy(f, RD)
    for f in glob.glob(os.path.join(PROTO, "cache", "*")):
        b = os.path.basename(f)
        if not b.startswith(("p_c1", "p_c2", "p_d2d", "p_v2_single")) and not os.path.lexists(os.path.join(RD, "cache", b)):
            os.symlink(f, os.path.join(RD, "cache", b))
    for d in ("nbdev", "visloc_full"):
        if not os.path.lexists(os.path.join(os.path.dirname(RD), d)):
            os.symlink(os.path.join(WORK, d), os.path.join(os.path.dirname(RD), d))
    run_parallel([(f"rd_c16_dev_{fl}", ["p_c16_dev.py"], dict(FL=fl), [f"c16_dev_{fl}.json"]) for fl in CORE], cwd=RD)
    run("rd_c16_freeze", ["c16_freeze.py", "01", "04"], {}, ["c16_params.json"], cwd=RD)
    run_parallel([(f"rd_c17_dev_{fl}", ["p_c17_dev.py"], dict(FL=fl), [f"c17_dev_{fl}.json"]) for fl in CORE], cwd=RD)
    run("rd_c17_freeze", ["c17_freeze.py", "04", "01"], {}, ["c17_params.json"], cwd=RD)
    run_parallel([(f"rd_c18_dev_{fl}", ["p_c18_dev.py"], dict(FL=fl), [f"c18_dev_{fl}.json"]) for fl in CORE], cwd=RD)
    run("rd_c18_freeze", ["c18_freeze.py", "04", "01"], {}, ["c18_params.json"], cwd=RD)


    def leaves(d, p=""):
        if isinstance(d, dict):
            for k, v in d.items():
                yield from leaves(v, f"{p}/{k}")
        else:
            yield p, d


    for name in ("c16_params.json", "c17_params.json", "c18_params.json"):
        a = dict(leaves(json.load(open(os.path.join(PROTO, name)))))
        b = dict(leaves(json.load(open(os.path.join(RD, name)))))
        for k in sorted(set(a) | set(b)):
            x, y = a.get(k), b.get(k)
            if isinstance(x, float) or isinstance(y, float):
                same = isinstance(x, (int, float)) and isinstance(y, (int, float)) and abs(x - y) <= max(1e-6, 0.05 * abs(x))
            else:
                same = x == y
            REDERIVED.append((name, k, str(x)[:60], str(y)[:60], "same" if same else "differs"))
    ptab = pd.DataFrame(REDERIVED, columns=["file", "parameter", "committed", "re-derived", ""])
    pd.set_option("display.width", 220); pd.set_option("display.max_rows", 500)
    print(ptab[ptab[""] == "differs"].to_string(index=False) if (ptab[""] == "differs").any() else "every parameter re-derived identically")
    print(f"{len(ptab)} parameters, {(ptab[''] == 'differs').sum()} differ (floats: >5% relative)")
else:
    print("'rederive' not in STAGES: skipped")
""")

md(r"""
## K. Paper vs re-run

For each experiment that ran, every number in the committed `research/prototypes/proto/cXX/cXX_results.json` is
compared with the same number in this run's file. Tolerances: shares (`r100`, `r25`, `accepted`, differences of
shares, ...) within **2 points**; other measured values (metres, degrees, ratios) within **1.5 or 15%**; counts
within **2 or 10%**; verdicts, booleans and strings **exactly**; p-values are shown for information only. Then the
per-photo agreement with the committed per-photo outputs (`cXX/per_photo/`): for each test photo, whether it ends
within 100 m, and whether the map stage verified it.
""")

code(r"""
FRACTION = {"r100", "r50", "r25", "r10", "accepted", "map_verified", "retrieval_top1_r100", "within5", "heading_top1_within15",
            "fix_precision", "dropout", "d_r100", "diff", "diff_ci95", "coverage"}
INFO = {"mcnemar_p", "seconds", "path_m"}
SKIP_LISTS = {"fix_err"}


def flat(d, p=""):
    if isinstance(d, dict):
        for k, v in d.items():
            yield from flat(v, f"{p}/{k}")
    elif isinstance(d, list):
        if len(d) <= 3 and all(isinstance(x, (int, float)) or x is None for x in d):
            for i, x in enumerate(d):
                yield f"{p}[{i}]", x
        else:
            yield f"{p}#len", len(d)
    else:
        yield p, d


def judge(path, a, b):
    key = path.split("/")[-1].split("[")[0].split("#")[0]
    if key in INFO or key in SKIP_LISTS:
        return "info"
    if a is None or b is None:
        return "ok" if a is b else "DIFFERS"
    if isinstance(a, bool) or isinstance(a, str) or isinstance(b, (bool, str)):
        return "ok" if a == b else "DIFFERS"
    if path.endswith("#len") or (isinstance(a, int) and isinstance(b, int)):
        return "ok" if abs(a - b) <= max(2, 0.1 * abs(a)) else "DIFFERS"
    if key in FRACTION or path.endswith(("_ci95[0]", "_ci95[1]")):
        return "ok" if abs(a - b) <= 0.02 + 1e-9 else "DIFFERS"
    return "ok" if abs(a - b) <= max(1.5, 0.15 * abs(a)) + 1e-9 else "DIFFERS"


def fmt(x):
    return f"{x:.4g}" if isinstance(x, float) else str(x)


EXPS = [e for e in ("c16", "c17", "c18", "c19", "c20", "c21", "c22") if e in ST or (e == "c16" and "c15" in ST)]
ROWS, PER_PHOTO = [], {}
for e in EXPS:
    committed = os.path.join(SRC_PROTO, e, f"{e}_results.json"); mine = os.path.join(PROTO, f"{e}_results.json")
    if not os.path.exists(mine):
        print(f"{e}: no re-run results"); continue
    A, B = dict(flat(json.load(open(committed)))), dict(flat(json.load(open(mine))))
    for k in A:
        ROWS.append((e, k, fmt(A[k]), fmt(B.get(k, "missing")), "missing" if k not in B else judge(k, A[k], B[k])))
CMP = pd.DataFrame(ROWS, columns=["exp", "quantity", "paper", "re-run", "verdict"])
pd.set_option("display.width", 220); pd.set_option("display.max_colwidth", 70); pd.set_option("display.max_rows", 1000)
for e, g in CMP.groupby("exp", sort=False):
    n_bad = int(g["verdict"].isin(["DIFFERS", "missing"]).sum())
    print(f"\n==== {e.upper()}: {len(g)} numbers compared, {n_bad} outside tolerance")
    if n_bad:
        print(g[g["verdict"].isin(["DIFFERS", "missing"])].drop(columns="exp").to_string(index=False))
CMP.to_csv(os.path.join(WORK, "paper_vs_rerun.csv"), index=False)
print("\nfull table:", os.path.join(WORK, "paper_vs_rerun.csv"))
""")

code(r"""
# ---- headline numbers, side by side ----
def pct(x):
    return "-" if x is None else f"{100 * x:.1f}%"


def m(x):
    return "-" if x is None else f"{x:.1f}"


for e in EXPS:
    mine = os.path.join(PROTO, f"{e}_results.json")
    if not os.path.exists(mine):
        continue
    A, B = json.load(open(os.path.join(SRC_PROTO, e, f"{e}_results.json"))), json.load(open(mine))
    print(f"\n==== {e.upper()}   (paper -> re-run)")
    if e in ("c16", "c17", "c18", "c19", "c20"):
        for key in A:
            if key not in B or not isinstance(A[key], dict):
                continue
            for sysn in [s for s in A[key] if isinstance(A[key][s], dict) and "r100" in A[key][s]]:
                a, b = A[key][sysn], B[key].get(sysn, {})
                print(f"  {key:9s} {sysn.upper():4s} <100 m {pct(a['r100'])} -> {pct(b.get('r100'))} | <25 m {pct(a['r25'])} -> "
                      f"{pct(b.get('r25'))} | Median@S {m(a['median_at_success'])} -> {m(b.get('median_at_success'))} m | "
                      f"false accepts {a['false_accepts']} -> {b.get('false_accepts')}")
            for vk in [k for k in A[key] if k == "verdict" or k.startswith("vs_")]:
                va = A[key][vk] if vk == "verdict" else A[key][vk].get("verdict")
                vb = B[key].get(vk) if vk == "verdict" else (B[key].get(vk) or {}).get("verdict")
                print(f"  {key:9s} {vk}: {va} -> {vb}")
    elif e == "c21":
        for fl in ("04", "03", "01"):
            a, b = A.get(fl, {}), B.get(fl, {})
            if "sim" not in a or "sim" not in b:
                continue
            print(f"  flight {fl}: R@100 simulated {pct(a['sim']['r100'])} -> {pct(b['sim']['r100'])}, real {pct(a['real']['r100'])} -> "
                  f"{pct(b['real']['r100'])}, difference {100 * a['d_r100']:+.1f} -> {100 * b['d_r100']:+.1f} pts, "
                  f"non-inferior {a['noninferior']} -> {b['noninferior']} | VO dropout {pct(a['vo']['dropout'])} -> {pct(b['vo']['dropout'])}, "
                  f"step error median {m(a['vo']['step_err_med'])} -> {m(b['vo']['step_err_med'])} m")
    elif e == "c22":
        for fl in ("03", "01", "04", "06", "10"):
            a, b = A.get(fl, {}), B.get(fl, {})
            print(f"  flight {fl}: offset {m(a.get('offset'))} -> {m(b.get('offset'))} deg, field of view {m(a.get('hfov'))} -> "
                  f"{m(b.get('hfov'))} deg, confident {a.get('confident')} -> {b.get('confident')}, self-fixes within 50 m "
                  f"{a.get('fix_within50')} -> {b.get('fix_within50')}, agrees with GT calibration {a.get('agree')} -> {b.get('agree')}")
        print(f"  H1 (primary): {A.get('H_primary')} -> {B.get('H_primary')} | H2 (secondary): {A.get('H_secondary')} -> {B.get('H_secondary')}")
""")

code(r"""
# ---- per-photo agreement with the committed outputs ----
def final(single, d2d):
    a = np.load(single); err = a[:, 2].copy()
    ncol = 8 if "p_d2d_c17" in os.path.basename(d2d) else 6
    for row in np.load(d2d).reshape(-1, ncol):
        err[a[:, 0] == row[0]] = row[2]
    return a, err


print("Per-photo agreement (same photos, same order): final outcome within 100 m, and map-stage verification")
for e in EXPS:
    for cs in sorted(glob.glob(os.path.join(SRC_PROTO, e, "per_photo", "p_*single_*.npy"))):
        stem = os.path.basename(cs)[:-4]
        if stem.endswith("_log") or stem.startswith("p_d2d"):
            continue
        cds = glob.glob(os.path.join(SRC_PROTO, e, "per_photo", f"p_d2d_*{stem}_hop2.npy"))
        rs = os.path.join(PROTO, "cache", stem + ".npy")
        if not cds:
            continue
        rd = os.path.join(PROTO, "cache", os.path.basename(cds[0]))
        if not (os.path.exists(rs) and os.path.exists(rd)):
            print(f"  {e} {stem}: not re-run"); continue
        a0, e0 = final(cs, cds[0]); a1, e1 = final(rs, rd)
        if not np.array_equal(a0[:, 0], a1[:, 0]):
            print(f"  {e} {stem}: different test photos!"); continue
        so, sv = int(np.sum((e0 < 100) == (e1 < 100))), int(np.sum(a0[:, 3] == a1[:, 3]))
        PER_PHOTO[f"{e}/{stem}"] = dict(n=len(a0), same_outcome=so, same_verified=sv)
        print(f"  {e} {stem:45s} outcome identical {so}/{len(a0)}, map-stage verification identical {sv}/{len(a0)}")
""")

code(r"""
# ---- summary, a bundle of everything for download, and the state for a later session ----
import zipfile
summary = dict(commit=COMMIT, stages=sorted(ST), inputs=INPUTS, gpus=[torch.cuda.get_device_name(i) for i in GPUS],
               calibration=CAL, self_labels=NLAB, per_photo=PER_PHOTO, rederived=REDERIVED, c23_prep=C23_PREP, c23=C23RES,
               outside_tolerance=CMP[CMP["verdict"].isin(["DIFFERS", "missing"])].to_dict("records"),
               results={e: json.load(open(os.path.join(PROTO, f"{e}_results.json"))) for e in EXPS
                        if os.path.exists(os.path.join(PROTO, f"{e}_results.json"))})
json.dump(summary, open(os.path.join(WORK, "full_summary.json"), "w"), indent=1, default=str)
out_dir = os.path.dirname(WORK)
zp = os.path.join(out_dir, "full_outputs.zip")
outs = glob.glob(os.path.join(PROTO, "*.json")) + glob.glob(os.path.join(LOGS, "*")) + \
       glob.glob(os.path.join(PROTO, "cache", "p_*single_*.npy")) + glob.glob(os.path.join(PROTO, "cache", "p_d2d_*.npy")) + \
       glob.glob(os.path.join(WORK, "c21", "proto", "*.json")) + glob.glob(os.path.join(WORK, "c21", "proto", "cache", "vo_*.npz")) + \
       glob.glob(os.path.join(WORK, "rederive", "proto", "*.json")) + [os.path.join(WORK, "paper_vs_rerun.csv"),
       os.path.join(WORK, "c23_eleven_flights.csv")]
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(os.path.join(WORK, "full_summary.json"), "full_summary.json")
    for f in sorted(set(outs)):
        if os.path.exists(f):
            z.write(f, os.path.relpath(f, WORK))
print("wrote", zp)


def keep(ti):        # state for the next session: results and descriptors, not photos, maps or the checkout
    n = ti.name
    if ti.issym() or "/repo" in n or n.endswith(("_map_0.80.npz",)) or (ti.isfile() and ti.size > 300e6):
        return None
    return ti


sp = os.path.join(out_dir, "full_state.tar.gz")
with tarfile.open(sp, "w:gz") as t:
    for d in ("proto", "c21", "rederive", "logs"):
        if os.path.exists(os.path.join(WORK, d)):
            t.add(os.path.join(WORK, d), d, filter=keep)
print("wrote", sp, f"{os.path.getsize(sp) / 1e6:.0f} MB  (attach this notebook's output in the next session to resume)")
""")

nb = dict(cells=cells, metadata=dict(kernelspec=dict(display_name="Python 3", language="python", name="python3"),
                                     language_info=dict(name="python"),
                                     kaggle=dict(accelerator="nvidiaTeslaT4", isInternetEnabled=True, isGpuEnabled=True)),
          nbformat=4, nbformat_minor=5)
here = os.path.dirname(os.path.abspath(__file__)); out = os.path.join(here, "uav_full_c15_c22_kaggle.ipynb")
json.dump(nb, open(out, "w"), indent=1)
print("wrote", out, len(cells), "cells")

# the same notebook, set to C23 alone, with its own instructions; picks up the output of an earlier session
C23 = r"""
# C23: C16 trên cả 11 chuyến UAV-VisLoc, chạy tiếp từ lượt trước

Đây là notebook đầy đủ, đặt sẵn `STAGES = "part34"`. Các phần C15–C22 tự bỏ qua. Không cần sửa ô nào.

1. Kaggle: **Create → New Notebook → File → Import Notebook**, chọn file này.
2. **Settings**: Accelerator = **GPU T4 ×2**, Internet = **On**.
3. **Add Input**, hai thứ:
   - dataset UAV-VisLoc như lượt trước (các thư mục `02/` … `11/` và `03/`);
   - **output của lượt chạy trước** (tab *Your Work* → notebook lượt trước). Trong đó có `full_state.tar.gz`.
4. **Save Version → Save & Run All**.

Ô thứ ba phải in `resumed from …/full_state.tar.gz`. Nếu nó in `no full_state.tar.gz attached` thì output lượt trước chưa được
gắn: notebook vẫn chạy đúng, nhưng làm lại phần chuẩn bị từ đầu (lượt trước mất khoảng 1 giờ 20 phút).

Các chuyến đã chuẩn bị xong hoặc hiệu chuẩn thất bại được giữ nguyên. Chuyến 07 không có góc của máy ảnh trong file CSV nên được ghi là
hiệu chuẩn thất bại (bổ sung 1 của `research/prereg_c23.md`), rồi phần đánh giá chạy. Kết quả nằm ở bảng 11 chuyến và hai dòng H1, H2
của phần L. Khi xong, hãy gửi lại notebook đã chạy, và nếu được thì cả `full_outputs.zip` (kết quả từng ảnh).

**Đã chạy xong ngày 22/12/2026** (hai lượt; H1 và H2 đều không đứng, xem nhật ký trong `research/prereg_c23.md`). Theo đăng ký trước, phần đánh giá chỉ
chạy một lần; chạy lại notebook này là để kiểm tra, không phải để lấy kết quả mới.
"""
one = json.loads(json.dumps(nb)); one["cells"][0]["source"] = C23.strip("\n"); a = 'os.environ.get("FULL_STAGES", "all")'
assert one["cells"][1]["source"].count(a) == 1; one["cells"][1]["source"] = one["cells"][1]["source"].replace(a, 'os.environ.get("FULL_STAGES", "part34")')
out = os.path.join(here, "uav_c23_kaggle.ipynb"); json.dump(one, open(out, "w"), indent=1); print("wrote", out)
