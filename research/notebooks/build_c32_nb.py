"""Builds uav_c32_full_kaggle.ipynb: C32 (research/prereg_c32.md), the zero-shot method on every photo of seven UAV-VisLoc flights.

python build_c32_nb.py   (writes the notebook next to this file)"""
import json, os

cells = []


def md(s):
    cells.append(dict(cell_type="markdown", metadata={}, source=s.strip("\n")))


def code(s):
    cells.append(dict(cell_type="code", metadata={}, execution_count=None, outputs=[], source=s.strip("\n")))


md(r"""
# C32: toàn bộ 4.421 ảnh của bảy chuyến UAV-VisLoc, zero-shot

Bài mới chạy 36 ảnh cách đều của mỗi chuyến (252 ảnh). Notebook này chạy **đúng phương pháp đó** trên mọi ảnh. Giả thuyết đã đăng ký trước ở
`research/prereg_c32.md`.

1. Kaggle: **Create → New Notebook → File → Import Notebook**, chọn file này.
2. **Settings**: Accelerator = **GPU T4 ×2**, Internet = **On**.
3. **Add Input**: dataset UAV-VisLoc có các thư mục `02/`, `05/`, `06/`, `08/`, `09/`, `10/`, `11/` (mỗi thư mục có `drone/`, file `.csv` và ảnh vệ
   tinh `.tif`), như các lượt trước.
4. **Save Version → Save & Run All**. Ước lượng 4 đến 6 giờ.
5. Nếu lượt chạy dừng vì hết giờ (ô cuối in `NOT COMPLETE`), tạo lượt mới và **Add Input** thêm output của lượt trước. Notebook tự chạy tiếp từ đó.
6. Gửi lại file notebook đã chạy và `c32_outputs.zip`.
""")

code(r"""
# ---- configuration ----
import os, sys, subprocess, shutil, json, glob, time, itertools, math, zipfile
T0 = time.time(); BUDGET_H = float(os.environ.get("C32_BUDGET", "10.5"))        # no new part starts after this many hours; a session has 12
REPO, BRANCH = "https://github.com/ds-pnq/ngramchecker.git", "claude/bold-noether-jcdy89"
WORK = os.environ.get("C32_WORK", "/kaggle/working/c32"); TMP = os.environ.get("C32_TMP", "/tmp/c32"); INPUT = os.environ.get("C32_INPUT", "/kaggle/input"); PER_PART = int(os.environ.get("C32_PART", "48"))
if os.environ.get("C32_INSTALL", "1") == "1":           # the versions used for the paper's runs
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==5.26.0", "timm==1.0.31", "tifffile"], check=True)
import torch
GPUS = list(range(torch.cuda.device_count())); print("torch", torch.__version__, "| GPUs", [torch.cuda.get_device_name(i) for i in GPUS])
if not GPUS:
    print("WARNING: no GPU. On CPU this takes days.")
""")

code(r"""
# ---- a clean checkout, and the outputs of an earlier session if one is attached ----
for d in (WORK, TMP):
    os.makedirs(d, exist_ok=True)
SRC = os.environ.get("C32_SRC", TMP + "/repo")
if not os.path.exists(SRC):
    subprocess.run(["git", "clone", "--depth", "1", "-b", BRANCH, REPO, SRC], check=True)
PROTO, NBDEV = SRC + "/research/prototypes/proto", SRC + "/research/prototypes/nbdev"; COMMIT = subprocess.run(["git", "-C", SRC, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(); print("commit", COMMIT)
os.makedirs(WORK + "/logs", exist_ok=True); os.makedirs(TMP + "/cache", exist_ok=True)
if not os.path.lexists(WORK + "/cache"):
    os.symlink(TMP + "/cache", WORK + "/cache")          # maps and rasters are large and quick to make again
n = 0
for z in glob.glob(INPUT + "/**/c32_outputs.zip", recursive=True):
    with zipfile.ZipFile(z) as f:
        for m in f.namelist():
            b = os.path.basename(m)
            if b.startswith(("c26_", "c27_visloc_")) and b.endswith(".json") and not os.path.exists(f"{WORK}/{b}"):
                open(f"{WORK}/{b}", "wb").write(f.read(m)); n += 1
print("outputs of an earlier session:", n)
""")

code(r"""
# ---- data: the attached UAV-VisLoc ----
FLIGHTS = os.environ.get("FULL_FLIGHTS", "10,06,05,11,09,08,02").split(",")            # short flights first, so that a session that ends early has whole flights
VIS = TMP + "/visloc"; os.makedirs(VIS, exist_ok=True)
for p in glob.glob(INPUT + "/**/*.csv", recursive=True):
    d, f = os.path.dirname(p), os.path.basename(p)[:-4]
    if f in FLIGHTS and os.path.isdir(d + "/drone") and glob.glob(d + "/*.tif") and not os.path.lexists(f"{VIS}/{f}"):
        os.symlink(d, f"{VIS}/{f}")
    if "coordinates_range" in p and not os.path.lexists(f"{VIS}/{os.path.basename(p)}"):
        os.symlink(p, f"{VIS}/{os.path.basename(p)}")
lost = [f for f in FLIGHTS if not os.path.exists(f"{VIS}/{f}/{f}.csv")]; assert not lost, f"flights {lost} not found: attach the UAV-VisLoc dataset (Add Input)"
if not glob.glob(VIS + "/*coordinates_range*"):          # one small table with the corners of the maps
    print("no table of map corners in the attached data, fetching the authors'"); sys.path.insert(0, NBDEV)
    import requests, uavloc_utils as U
    s = requests.Session(); rf = U.HttpRangeFile(U.gdrive_direct_url(U.VISLOC_GDRIVE["full"], s), s); I = {i.filename: i for i in zipfile.ZipFile(rf).infolist()}
    [U._extract_member_remote(rf, I[k], VIS, None) for k in I if "coordinates_range" in k]
ENV = dict(os.environ, VISLOC_ZERO=VIS, PYTHONPATH=f"{NBDEV}:{PROTO}", PYTHONUNBUFFERED="1", UAV_DEVICE="cuda" if GPUS else "cpu", UAV_FP32="1", THREADS="1", OMP_NUM_THREADS="1")
N = json.loads(subprocess.run([sys.executable, "-c", "import json, visloc_full as V; print(json.dumps({f: len(V.frames(f)) for f in V.FLIGHTS}))"], env=dict(ENV, FULL_FLIGHTS=",".join(FLIGHTS)), capture_output=True, text=True, check=True).stdout); print("photos", N, "=", sum(N.values()))
""")

code(r"""
# ---- runner: two processes per GPU, a log per run; a run whose output exists is skipped, none starts after the budget ----
def run(jobs, width=None):
    # jobs: (output, environment, arguments)
    todo = [j for j in jobs if not os.path.exists(f"{WORK}/{j[0]}")]; live, slot = [], itertools.cycle(GPUS or [None]); width = width or max(2 * len(GPUS), 1); bad = []
    while live or (todo and time.time() - T0 < BUDGET_H * 3600):
        while todo and len(live) < width and time.time() - T0 < BUDGET_H * 3600:
            out, env, args = todo.pop(0); g = next(slot); e = dict(ENV, **env, **({} if g is None else {"CUDA_VISIBLE_DEVICES": str(g)})); log = open(f"{WORK}/logs/{os.path.basename(out)}.log", "w")
            live.append((out, subprocess.Popen([sys.executable, PROTO + "/p_c32.py"] + args, cwd=WORK, env=e, stdout=log, stderr=subprocess.STDOUT)))
        time.sleep(1)
        for out, p in [x for x in live if x[1].poll() is not None]:
            live.remove((out, p))
            if p.returncode or not os.path.exists(f"{WORK}/{out}"):
                bad.append(out); print(out, "FAILED\n", open(f"{WORK}/logs/{os.path.basename(out)}.log").read()[-1500:], flush=True)
            else:
                print(f"{(time.time() - T0) / 60:6.1f} min  {out}", flush=True)
    assert not bad, bad
    return not todo


parts = {f: max(1, math.ceil(N[f] / PER_PART)) for f in FLIGHTS}; name = lambda f, i: f"c26_{f}" + (f"_part{i}of{parts[f]}" if parts[f] > 1 else "") + ".json"
have = [f for f in FLIGHTS if all(os.path.exists(f"{WORK}/{name(f, i)}") for i in range(parts[f])) and os.path.exists(f"{WORK}/c27_visloc_{f}.json")]
ok = run([(f"cache/ready_{f}", dict(FL=f), ["raster"]) for f in FLIGHTS if f not in have]); print("maps ready" if ok else "out of time")
""")

code(r"""
# ---- first pass over every photo and its mirror image, then the second pass at the width of the flight ----
for f in FLIGHTS:
    ok = run([(name(f, i), dict(FL=f, PART=f"{i}/{parts[f]}"), ["p_c26.py"]) for i in range(parts[f])]) and ok
second = [f for f in FLIGHTS if all(os.path.exists(f"{WORK}/{name(f, i)}") for i in range(parts[f]))]
ok = run([(f"c27_visloc_{f}.json", dict(SET="visloc", KEY=f), ["p_c27.py"]) for f in second]) and ok
DONE = all(os.path.exists(f"{WORK}/c27_visloc_{f}.json") for f in FLIGHTS); print("both passes complete" if DONE else "NOT COMPLETE: attach the output of this session to a new one and run again")
""")

code(r"""
# ---- scoring, once with the published table and once with the repaired one of flight 06 ----
if DONE:
    jobs = [("published", VIS, "c32_results.json")]
    if "06" in FLIGHTS:
        subprocess.run([sys.executable, PROTO + "/fix_labels_06.py", VIS, TMP + "/visloc_repaired"], check=True); jobs.append(("repaired", TMP + "/visloc_repaired", "c32_results_repaired_labels.json"))
    for lab, root, out in jobs:
        if not os.path.exists(f"{WORK}/{out}"):
            r = subprocess.run([sys.executable, PROTO + "/c32_score.py"], cwd=WORK, env=dict(ENV, LABELS=lab, VISLOC_ZERO=root), capture_output=True, text=True); open(f"{WORK}/logs/score_{lab}.log", "w").write(r.stdout + r.stderr); assert r.returncode == 0, r.stderr[-2000:]
        d = json.load(open(f"{WORK}/{out}")); p = lambda v: f"{100 * v[0]:.1f}% [{100 * v[1]:.1f}, {100 * v[2]:.1f}]"; c = d["competition"]["0.01"]
        print(f"\n== {lab} labels: {d['photos']} photos, {d['answerable']} answerable"); print("within 100 m, average of the flights: one pass", p(d["one_pass"]), "| two passes", p(d["two_passes"]), "| gain", p(d["gain"]), "| all photos, two passes", p(d["pooled"]))
        for f in FLIGHTS:
            q = d["per_flight"][f]; print(f"  {f}  n={q['photos']:5d}  one pass {100 * q['one']:5.1f}%  two passes {100 * q['two']:5.1f}%  median {q['median']:7.1f} m  accepted, wrong {c['by_flight'][f]}  width, group, votes, repeated {d['widths'][f]}")
        print("q=1%:", {k: c[k] for k in ("threshold", "accepted", "wrong", "decoy_wins")}); print("H1", d["H1"]["holds"], "| H2", d["H2"]["holds"], "| H3 (repaired labels)", d["H3"]["holds"], "| H4 (repaired labels)", d["H4"]); print("the photos of C27:", d["same_photos_as_c27"], "| wrong registrations, pass one:", d["registrations_wrong_in_pass_one"])
""")

code(r"""
# ---- everything to download, and the state for a later session ----
z = os.path.dirname(WORK) + "/c32_outputs.zip"
json.dump(dict(commit=COMMIT, complete=DONE, hours=(time.time() - T0) / 3600, gpus=[torch.cuda.get_device_name(i) for i in GPUS], photos=N), open(WORK + "/c32_run.json", "w"))
with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
    for p in sorted(glob.glob(WORK + "/c*.json") + glob.glob(WORK + "/logs/*.log")):
        f.write(p, os.path.relpath(p, WORK))
print("wrote", z, f"{os.path.getsize(z) / 1e6:.0f} MB", "| complete:", DONE)
""")

nb = dict(cells=cells, metadata=dict(kernelspec=dict(display_name="Python 3", language="python", name="python3"), language_info=dict(name="python"), accelerator="GPU"), nbformat=4, nbformat_minor=4)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uav_c32_full_kaggle.ipynb"); json.dump(nb, open(out, "w"), ensure_ascii=False, indent=1); print("wrote", out, len(cells), "cells")
