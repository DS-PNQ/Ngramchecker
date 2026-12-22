"""Builds uav_zero_shot_c24_c25_kaggle.ipynb: the two zero-shot rounds (C24 on AirLock+, C25 on AerialVL) re-run on Kaggle and
compared with the committed results.

python build_zero_shot_nb.py   (writes the notebook next to this file)"""
import json, os

cells = []


def md(s):
    cells.append(dict(cell_type="markdown", metadata={}, source=s.strip("\n")))


def code(s):
    cells.append(dict(cell_type="code", metadata={}, execution_count=None, outputs=[], source=s.strip("\n")))


md(r"""
# Zero-shot trên hai dataset mới: chạy lại C24 (AirLock+) và C25 (AerialVL), so với kết quả trong bài

## Hướng dẫn nhanh

1. Kaggle: **Create → New Notebook → File → Import Notebook**, chọn file này.
2. **Settings**: Accelerator = **GPU T4 ×2**, Internet = **On**. Không cần thêm dữ liệu: notebook tự tải AirLock+ (khoảng 2,8 GB)
   và phần cần dùng của AerialVL (khoảng 1,8 GB) từ Hugging Face.
3. **Run All**, hoặc **Save Version → Save & Run All** để chạy nền. Bước nào có kết quả rồi thì tự bỏ qua khi chạy lại.
4. Đọc bảng cuối: *paper* là số đã commit, *re-run* là số của bạn. `ok` là khớp trong dung sai.

| Vòng | Đầu vào của mỗi ảnh | Dữ liệu | Đăng ký trước |
|---|---|---|---|
| **C24** | ảnh, độ cao, thông số camera; **không** hướng, **không** huấn luyện | AirLock+: 236 ảnh, bản đồ 43 km² | `research/prereg_c24.md` |
| **C25** | **chỉ** ảnh và bản đồ | AerialVL: 250 ảnh từ 10 chuỗi, bản đồ 19 km² | `research/prereg_c25.md` |

Ảnh lật trái–phải làm mồi nhử: nó chụp một nơi không tồn tại, nên mọi lần khớp của nó đều sai mà không cần nhãn. C24 lấy ngưỡng
inlier từ các ảnh lật. C25 cho mỗi ảnh thi với ảnh lật của chính nó.

**Lưu ý.** Bài chạy trên CPU. Ở đây DINOv2 và LightGlue chạy trên GPU, nên một ảnh nằm sát ngưỡng có thể đổi kết quả. Phần
UAV-VisLoc của C24 (flight 03, 04, 01) không nằm trong notebook này vì cần dữ liệu và hiệu chuẩn của các vòng trước. Thời gian chạy trên Kaggle
chưa được đo.
""")

code(r"""
# ---- configuration ----
import os, sys, subprocess, shutil, json, glob, time, itertools
PARTS = os.environ.get("ZS_PARTS", "c24,c25").split(",")
THETA = os.environ.get("ZS_THETA", "paper")            # C24's threshold: "paper" = the committed one, "rerun" = the one frozen from this run's flipped photos
REPO, BRANCH = "https://github.com/ds-pnq/ngramchecker.git", "claude/bold-noether-jcdy89"
WORK = os.environ.get("ZS_WORK", "/kaggle/working/wzero"); DATA = os.environ.get("ZS_DATA", "/tmp/zero_data" if os.path.exists("/kaggle") else WORK + "/data")
if os.environ.get("ZS_INSTALL", "1") == "1":           # the versions used for the paper's runs
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==5.26.0", "timm==1.0.31", "huggingface_hub"], check=True)
import torch
GPUS = list(range(torch.cuda.device_count())); print("torch", torch.__version__, "| GPUs", [torch.cuda.get_device_name(i) for i in GPUS])
if not GPUS:
    print("WARNING: no GPU. On four CPU cores this takes about six hours.")
""")

code(r"""
# ---- a clean checkout of the branch; the scripts run from their own copy ----
os.makedirs(WORK, exist_ok=True); SRC = os.environ.get("ZS_SRC", WORK + "/repo")
if not os.path.exists(SRC):
    subprocess.run(["git", "clone", "--depth", "1", "-b", BRANCH, REPO, SRC], check=True)
P0 = SRC + "/research/prototypes"; PROTO = WORK + "/proto"; LOGS = WORK + "/logs"
for d in ("proto", "nbdev"):
    os.makedirs(f"{WORK}/{d}", exist_ok=True)
    for f in glob.glob(f"{P0}/{d}/*.py"):
        shutil.copy(f, f"{WORK}/{d}/")
os.makedirs(PROTO + "/cache", exist_ok=True); os.makedirs(LOGS, exist_ok=True)
print("commit", subprocess.run(["git", "-C", SRC, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip())
""")

code(r"""
# ---- data, both under CC BY 4.0 ----
AIR, AVL = DATA + "/airlock", DATA + "/aerialvl"; FL = ["1001", "1003", "1004", "1006"]
WANT = [f"telemetry/uav/DJI_{f}.csv" for f in FL] + [f"uav-video/1080p/DJI_{f}_1080p.mp4" for f in FL] + ["uav-video/calibration/dji_air2s_1080p.yaml", "reference-map/basemap/mapbox-satellite_z17.tif"]
if "c24" in PARTS and not all(os.path.exists(f"{AIR}/{f}") for f in WANT):
    from huggingface_hub import snapshot_download
    snapshot_download("zhiyundeng/AirLock-WACV2026", repo_type="dataset", local_dir=AIR, allow_patterns=WANT)
if "c25" in PARTS and not os.path.exists(AVL + "/truth.json"):
    subprocess.run([sys.executable, PROTO + "/aerialvl_fetch.py", AVL], check=True)
print("data ready")
""")

code(r"""
# ---- runner: two processes per GPU, a log per run; a run whose output exists is skipped ----
ENV = dict(os.environ, AIRLOCK=AIR, AERIALVL=AVL, PYTHONPATH=f"{WORK}/nbdev", PYTHONUNBUFFERED="1", UAV_DEVICE="cuda" if GPUS else "cpu", UAV_FP32="1", THREADS="1", OMP_NUM_THREADS="1")


def run(jobs, width=None):
    # jobs: (output file, environment, arguments). At most `width` at a time, spread over the GPUs
    todo = [j for j in jobs if not os.path.exists(f"{PROTO}/{j[0]}")]; live, slot = [], itertools.cycle(GPUS or [None]); width = width or max(2 * len(GPUS), 1); t0 = time.time()
    while todo or live:
        while todo and len(live) < width:
            out, env, args = todo.pop(0); g = next(slot); e = dict(ENV, **env, **({} if g is None else {"CUDA_VISIBLE_DEVICES": str(g)})); log = open(f"{LOGS}/{out}.log", "w")
            live.append((out, subprocess.Popen([sys.executable] + args, cwd=PROTO, env=e, stdout=log, stderr=subprocess.STDOUT)))
        time.sleep(1)
        for out, p in [x for x in live if x[1].poll() is not None]:
            live.remove((out, p)); tail = open(f"{LOGS}/{out}.log").read()[-2000:]
            assert p.returncode == 0 and os.path.exists(f"{PROTO}/{out}"), f"{out} failed\n{tail}"
            print(f"{time.time() - t0:6.0f}s  {out}", flush=True)


def c24(mode, f, arm="token"):
    name = f"c24_{mode}_airlock_{f}" + (f"_{arm}" if mode in ("eval", "decoy", "pairs") else "") + ".json"
    return name, dict(DATA=f"airlock:{f}", ARM=arm), ["p_c24.py", mode]
""")

code(r"""
# ---- C24 on AirLock+: flipped development photos -> threshold -> test photos, once each ----
if "c24" in PARTS:
    par = PROTO + "/c24_params.json"; paper = json.load(open(P0 + "/proto/c24/c24_params.json"))
    if not os.path.exists(par):
        json.dump(dict(k_cand=paper["k_cand"], radius=paper["radius"], thr={}), open(par, "w"))
    run([c24("null", "1004")]); run([c24("null", f) for f in FL])                    # the first run builds the map's token raster
    if "airlock" not in json.load(open(par))["thr"]:
        subprocess.run([sys.executable, "c24_freeze.py", "airlock"] + FL, cwd=PROTO, env=ENV, check=True, stdout=subprocess.DEVNULL)
        mine = json.load(open(par)); print("threshold from this run's flipped photos:", mine["thr"]["airlock"], "| in the paper:", paper["thr"]["airlock"])
        if THETA == "paper":
            mine["thr"]["airlock"] = paper["thr"]["airlock"]; json.dump(mine, open(par, "w"), indent=1)
    run([c24("pairs", "1004", "global")]); run([c24("eval", f) for f in FL] + [c24("pairs", f, "global") for f in FL] + [c24("control", f) for f in FL] + [c24("decoy", f) for f in FL])
    subprocess.run([sys.executable, "c24_score.py"], cwd=PROTO, env=ENV, check=True, stdout=open(LOGS + "/c24_score.log", "w"))
""")

code(r"""
# ---- C25 on AerialVL: ten test sequences, every photo as it is and flipped, then the competition ----
if "c25" in PARTS:
    SEQ = [s for s in sorted(os.listdir(AVL)) if os.path.isdir(f"{AVL}/{s}") and s != "2023-03-16-16-58-43"]; job = lambda s: (f"c25_{s}.json", dict(SEQ=s), ["p_c25.py"])
    run([job(SEQ[0])]); run([job(s) for s in SEQ])                                 # the first run builds the map's token raster
    subprocess.run([sys.executable, "c25_score.py"], cwd=PROTO, env=ENV, check=True, stdout=open(LOGS + "/c25_score.log", "w"))
""")

code(r"""
# ---- paper vs re-run ----
import pandas as pd


def get(d, path):
    for k in path.split("/"):
        d = None if d is None else d.get(k)
    return d


SHOW = {"c24": ["H1/holds", "H2/holds", "H3_airlock/holds", "airlock_test/r100", "airlock_test/r25", "airlock_test/median", "airlock_test/verified", "airlock_test/false_accepts", "airlock_test/place160/1", "airlock_test/place160/10",
                "H2/global_place160/1", "H2/global_place160/10", "S1_airlock/decoys_verified", "S1_airlock/photos_verified", "S1_airlock/true_false"] + [f"airlock_token/{f}/r100" for f in FL],
        "c25": ["H1/holds", "H2/holds", "threshold", "all/r100", "all/r50", "all/median", "all/verified", "all/false", "all/place160/1", "all/place160/5"]}
rows = []
for c in PARTS:
    a, b = (json.load(open(p)) if os.path.exists(p) else {} for p in (f"{P0}/proto/{c}/{c}_results.json", f"{PROTO}/{c}_results.json")); keys = SHOW[c] + ([f"per_sequence/{s}/r100" for s in sorted(b.get("per_sequence", {}))] if c == "c25" else [])
    for k in keys:
        x, y = get(a, k), get(b, k)
        if x is None or y is None:
            v = "-"
        elif isinstance(x, bool):
            v = "ok" if x == y else "DIFFERS"
        else:
            v = "ok" if abs(x - y) <= (0.03 if 0 <= x <= 1 and isinstance(x, float) else max(2, 0.15 * abs(x))) else "DIFFERS"
        rows.append(dict(round=c.upper(), quantity=k, paper=x, rerun=y, verdict=v))
T = pd.DataFrame(rows); pd.set_option("display.max_rows", 200); print("shares agree within 3 points, other numbers within 2 or 15 %"); display(T)
T.to_csv(WORK + "/comparison.csv", index=False)
""")

code(r"""
# ---- everything to download: results, logs, comparison ----
out = os.path.dirname(WORK) + "/zero_shot_outputs"; os.makedirs(out, exist_ok=True)
for f in glob.glob(PROTO + "/c2[45]*.json") + glob.glob(LOGS + "/*.log") + [WORK + "/comparison.csv"]:
    shutil.copy(f, out)
print(shutil.make_archive(out, "zip", out))
""")

nb = dict(cells=cells, metadata=dict(kernelspec=dict(display_name="Python 3", language="python", name="python3"), language_info=dict(name="python"), accelerator="GPU"), nbformat=4, nbformat_minor=5)
for i, c in enumerate(cells):
    c["id"] = f"c{i:02d}"
if __name__ == "__main__":
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uav_zero_shot_c24_c25_kaggle.ipynb"); json.dump(nb, open(p, "w"), indent=1, ensure_ascii=False); print(p, len(cells), "cells")
