"""Builds uav_zero_shot_c24_c30_kaggle.ipynb: the zero-shot rounds (C24 on AirLock+, C25 on AerialVL, C26 on seven UAV-VisLoc flights,
C27 on the last two, C28 on XIAN-VisLoc, C29's baseline and C30's second statistic on the photos of C25, C26 and C28) re-run on Kaggle and compared with the committed results.

python build_zero_shot_nb.py   (writes the notebook next to this file)"""
import json, os

cells = []


def md(s):
    cells.append(dict(cell_type="markdown", metadata={}, source=s.strip("\n")))


def code(s):
    cells.append(dict(cell_type="code", metadata={}, execution_count=None, outputs=[], source=s.strip("\n")))


md(r"""
# Zero-shot trên bốn dataset: chạy lại C24 (AirLock+), C25 (AerialVL), C26 (UAV-VisLoc), C27, C28 (XIAN-VisLoc), đối chứng C29 và C30, so với kết quả trong bài

## Hướng dẫn nhanh

1. Kaggle: **Create → New Notebook → File → Import Notebook**, chọn file này.
2. **Settings**: Accelerator = **GPU T4 ×2**, Internet = **On**. Notebook tự tải AirLock+ (khoảng 2,8 GB) và phần cần dùng của
   AerialVL (khoảng 1,8 GB) và XIAN-VisLoc (khoảng 3 GB) từ Hugging Face.
3. C26 cần UAV-VisLoc. Nên **Add Input** một Kaggle dataset chứa các thư mục chuyến bay `02/`, `05/`, `06/`, `08/`, `09/`, `10/`,
   `11/` (mỗi thư mục có `drone/`, file `.csv` và ảnh vệ tinh `.tif`). Không có thì notebook tự tải bản đồ và 36 ảnh của mỗi chuyến từ
   Google Drive của tác giả.
4. **Run All**, hoặc **Save Version → Save & Run All** để chạy nền. Bước nào có kết quả rồi thì tự bỏ qua khi chạy lại. Muốn chạy một
   phần thì sửa `PARTS` ở ô cấu hình. C27 đọc kết quả của C25 và C26, C29 và C30 đọc kết quả của C25 đến C28, nên phải chạy cùng hoặc sau
   các vòng đó.
5. Đọc bảng cuối: *paper* là số đã commit, *re-run* là số của bạn. `ok` là khớp trong dung sai.

| Vòng | Đầu vào của mỗi ảnh | Dữ liệu | Đăng ký trước |
|---|---|---|---|
| **C24** | ảnh, độ cao, thông số camera; **không** hướng, **không** huấn luyện | AirLock+: 236 ảnh, bản đồ 43 km² | `research/prereg_c24.md` |
| **C25** | **chỉ** ảnh và bản đồ | AerialVL: 250 ảnh từ 10 chuỗi, bản đồ 19 km² | `research/prereg_c25.md` |
| **C26** | như C25, không đổi gì | UAV-VisLoc: 252 ảnh từ 7 chuyến chưa dùng, mỗi chuyến một bản đồ (2–114 km²) | `research/prereg_c26.md` |
| **C27** | như C25, thêm việc các ảnh của một chuyến có cùng tỉ lệ | ảnh của C25 và C26 | `research/prereg_c27.md` |
| **C28** | như C27, không đổi gì | XIAN-VisLoc: 200 ảnh từ hai chuyến ở thành phố mà các phương pháp có huấn luyện chưa thấy, bản đồ 28,8 km² | `research/prereg_c28.md` |
| **C29** | đối chứng: cùng mạng, nhưng gộp mỗi ảnh thành một vector; cùng tỉ lệ với C27 | ảnh của C25, C26 và C28 | `research/prereg_c29.md` |
| **C30** | không chạy ảnh nào thêm: ảnh chưa đăng ký được thì so độ chênh giữa hạng nhất và hạng nhì của bước tìm kiếm với ảnh lật | ảnh của C25, C26 và C28 | `research/prereg_c30.md` |

Ảnh lật trái–phải làm mồi nhử: nó chụp một nơi không tồn tại, nên mọi lần khớp của nó đều sai mà không cần nhãn. C24 lấy ngưỡng
inlier từ các ảnh lật. Từ C25, mỗi ảnh thi với ảnh lật của chính nó.

**Nhãn sai trong UAV-VisLoc:** ở flight 06, 86 ảnh (`06_0099` đến `06_0184`) mang vị trí lệch sáu hàng, khoảng 360 m. Kết quả đăng ký trước
tính theo bảng gốc; notebook chấm thêm một lần trên bảng đã sửa, ghi là *repaired labels* trong bảng cuối.

**Lưu ý.** Bài chạy trên CPU. Ở đây DINOv2 và LightGlue chạy trên GPU, nên một ảnh nằm sát ngưỡng có thể đổi kết quả. Phần
UAV-VisLoc của C24 (flight 03, 04, 01) không nằm trong notebook này vì cần dữ liệu và hiệu chuẩn của các vòng trước. Lượt chạy đầu trên
Kaggle (2× T4, 22/12) mất 1 giờ 12 phút.
""")

code(r"""
# ---- configuration ----
import os, sys, subprocess, shutil, json, glob, time, itertools
PARTS = os.environ.get("ZS_PARTS", "c24,c25,c26,c27,c28,c29,c30").split(",")  # C27 needs the outputs of C25 and C26, C29 and C30 those of C25 to C28; C28 stands alone
THETA = os.environ.get("ZS_THETA", "paper")            # C24's threshold: "paper" = the committed one, "rerun" = the one frozen from this run's flipped photos
REPO, BRANCH = "https://github.com/ds-pnq/ngramchecker.git", "claude/bold-noether-jcdy89"
WORK = os.environ.get("ZS_WORK", "/kaggle/working/wzero"); DATA = os.environ.get("ZS_DATA", "/tmp/zero_data" if os.path.exists("/kaggle") else WORK + "/data")
if os.environ.get("ZS_INSTALL", "1") == "1":           # the versions used for the paper's runs
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==5.26.0", "timm==1.0.31", "huggingface_hub"], check=True)
import torch
GPUS = list(range(torch.cuda.device_count())); print("torch", torch.__version__, "| GPUs", [torch.cuda.get_device_name(i) for i in GPUS])
if not GPUS:
    print("WARNING: no GPU. On CPU a photo takes about a minute, and there are more than a thousand to process.")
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
# ---- data: AirLock+, AerialVL (both CC BY 4.0) and XIAN-VisLoc from Hugging Face, UAV-VisLoc from an attached dataset or the authors' archive ----
AIR, AVL = DATA + "/airlock", DATA + "/aerialvl"; FL = ["1001", "1003", "1004", "1006"]
WANT = [f"telemetry/uav/DJI_{f}.csv" for f in FL] + [f"uav-video/1080p/DJI_{f}_1080p.mp4" for f in FL] + ["uav-video/calibration/dji_air2s_1080p.yaml", "reference-map/basemap/mapbox-satellite_z17.tif"]
if "c24" in PARTS and not all(os.path.exists(f"{AIR}/{f}") for f in WANT):
    from huggingface_hub import snapshot_download
    snapshot_download("zhiyundeng/AirLock-WACV2026", repo_type="dataset", local_dir=AIR, allow_patterns=WANT)
if {"c25", "c27", "c29"} & set(PARTS) and not os.path.exists(AVL + "/truth.json"):
    subprocess.run([sys.executable, PROTO + "/aerialvl_fetch.py", AVL], check=True)
VIS, VF = DATA + "/visloc", ["02", "05", "06", "08", "09", "10", "11"]; ready = lambda f: os.path.exists(f"{VIS}/{f}/{f}.csv") and glob.glob(f"{VIS}/{f}/*.tif") and os.path.isdir(f"{VIS}/{f}/drone")
if {"c26", "c27", "c29"} & set(PARTS):
    os.makedirs(VIS, exist_ok=True); have = {}
    for p in glob.glob(os.environ.get("ZS_INPUT", "/kaggle/input") + "/**/*.csv", recursive=True):       # an attached dataset with the flight folders
        d, f = os.path.dirname(p), os.path.basename(p)[:-4]
        if f in VF and os.path.isdir(d + "/drone") and glob.glob(d + "/*.tif"):
            have[f] = d
        if "coordinates_range" in p and not os.path.lexists(f"{VIS}/{os.path.basename(p)}"):
            os.symlink(p, f"{VIS}/{os.path.basename(p)}")
    for f, d in have.items():
        if not os.path.lexists(f"{VIS}/{f}"):
            os.symlink(d, f"{VIS}/{f}")
    need = [f for f in VF if not ready(f)]; print("UAV-VisLoc: attached", sorted(have), "| to fetch", need)
    if need:                                              # maps, tables and 36 photos per flight, by range requests; files already complete are skipped
        subprocess.run([sys.executable, PROTO + "/visloc_zero.py", VIS] + need, cwd=PROTO, env=dict(os.environ, PYTHONPATH=f"{WORK}/nbdev"), check=True)
XI = DATA + "/xian"
if {"c28", "c29"} & set(PARTS):                                        # two flights, 101 photos each, and one map, by range requests; files already complete are skipped
    subprocess.run([sys.executable, PROTO + "/xian.py", XI], env=dict(os.environ, PYTHONPATH=f"{WORK}/nbdev"), check=True)
print("data ready")
""")

code(r"""
# ---- runner: two processes per GPU, a log per run; a run whose output exists is skipped ----
ENV = dict(os.environ, AIRLOCK=AIR, AERIALVL=AVL, VISLOC_ZERO=VIS, PYTHONPATH=f"{WORK}/nbdev", PYTHONUNBUFFERED="1", UAV_DEVICE="cuda" if GPUS else "cpu", UAV_FP32="1", THREADS="1", OMP_NUM_THREADS="1")


def run(jobs, width=None, cwd=PROTO, base=ENV):
    # jobs: (output file, environment, arguments). At most `width` at a time, spread over the GPUs
    todo = [j for j in jobs if not os.path.exists(f"{cwd}/{j[0]}")]; live, slot = [], itertools.cycle(GPUS or [None]); width = width or max(2 * len(GPUS), 1); t0 = time.time()
    while todo or live:
        while todo and len(live) < width:
            out, env, args = todo.pop(0); g = next(slot); e = dict(base, **env, **({} if g is None else {"CUDA_VISIBLE_DEVICES": str(g)})); log = open(f"{LOGS}/{os.path.basename(cwd)}_{out}.log", "w")
            live.append((out, subprocess.Popen([sys.executable] + args, cwd=cwd, env=e, stdout=log, stderr=subprocess.STDOUT)))
        time.sleep(1)
        for out, p in [x for x in live if x[1].poll() is not None]:
            live.remove((out, p)); tail = open(f"{LOGS}/{os.path.basename(cwd)}_{out}.log").read()[-2000:]
            assert p.returncode == 0 and os.path.exists(f"{cwd}/{out}"), f"{out} failed\n{tail}"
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
# ---- C26: C25 unchanged on seven UAV-VisLoc flights, 36 photos each ----
if "c26" in PARTS:
    run([(f"c26_{f}.json", dict(FL=f), ["p_c26.py"]) for f in VF])                   # one process per flight, so each map is built once
    subprocess.run([sys.executable, "c26_score.py"], cwd=PROTO, env=ENV, check=True, stdout=open(LOGS + "/c26_score.log", "w"))
""")

code(r"""
# ---- C27: the scale that the photos of a flight agree on, and a second pass at that scale ----
if "c27" in PARTS:
    SETS = {"aerialvl": sorted(f[4:-5] for f in map(os.path.basename, glob.glob(PROTO + "/c25_20*.json"))), "visloc": [f for f in VF if os.path.exists(f"{PROTO}/c26_{f}.json")]}
    for S, n in (("aerialvl", 10), ("visloc", 7)):
        if len(SETS[S]) != n:
            print(f"{S}: the first pass is not complete ({len(SETS[S])} of {n}), skipped"); continue
        run([(f"c27_{S}_{k}.json", dict(SET=S, KEY=k), ["p_c27.py"]) for k in SETS[S]])
        subprocess.run([sys.executable, "c27_score.py", S], cwd=PROTO, env=ENV, check=True, stdout=open(f"{LOGS}/c27_score_{S}.log", "w"))
""")

code(r"""
# ---- C28: C26's and C27's scripts unchanged on XIAN-VisLoc; in a directory of its own, because they name their outputs by flight ----
W28 = WORK + "/c28"; os.makedirs(W28 + "/cache", exist_ok=True); E28 = dict(ENV, XIAN=XI, PYTHONPATH=f"{WORK}/nbdev:{PROTO}")
if "c28" in PARTS:
    first = lambda f, i: (f"c26_{f}_part{i}of2.json", dict(FL=f, PART=f"{i}/2"), [PROTO + "/c28.py", "p_c26.py"])
    run([first("01", 0)], cwd=W28, base=E28)                                       # builds the token raster of the map, which both flights share
    if not os.path.exists(W28 + "/cache/tf_visloc_02.npz"):
        shutil.copy(W28 + "/cache/tf_visloc_01.npz", W28 + "/cache/tf_visloc_02.npz")
    run([first(f, i) for i in (0, 1) for f in ("01", "02")], cwd=W28, base=E28); run([(f"c27_visloc_{f}.json", dict(SET="visloc", KEY=f), [PROTO + "/c28.py", "p_c27.py"]) for f in ("01", "02")], cwd=W28, base=E28)
    for name, a in (("c28_score_pass", ["c28.py", "c27_score.py", "visloc"]), ("c28_score", ["c28_score.py"])):
        subprocess.run([sys.executable, f"{PROTO}/{a[0]}"] + a[1:], cwd=W28, env=E28, check=True, stdout=open(f"{LOGS}/{name}.log", "w"))
""")

code(r"""
# ---- C29: the baseline. The same network pooled into one vector per image, on the photos of C25, C26 and C28, at the widths that C27 found ----
if "c29" in PARTS:
    for S, keys, d, e, wide in (("aerialvl", sorted(f[13:-5] for f in map(os.path.basename, glob.glob(PROTO + "/c27_aerialvl_20*.json"))), PROTO, ENV, 1), ("visloc", [f for f in VF if os.path.exists(f"{PROTO}/c27_visloc_{f}.json")], PROTO, ENV, None),
                                ("xian", [f for f in ("01", "02") if os.path.exists(f"{W28}/c27_visloc_{f}.json")], W28, E28, None)):
        n = dict(aerialvl=10, visloc=7, xian=2)[S]
        if len(keys) != n:
            print(f"{S}: C27's outputs are not complete ({len(keys)} of {n}), skipped"); continue
        run([(f"c29_{S}_{k}.json", dict(SET=S, KEY=k), [PROTO + "/p_c29.py"]) for k in keys], width=wide, cwd=d, base=e)       # AerialVL's sequences share the tiles of one map, so one at a time
        subprocess.run([sys.executable, PROTO + "/c29_score.py", S], cwd=d, env=e, check=True, stdout=open(f"{LOGS}/c29_score_{S}.log", "w"))
""")

code(r"""
# ---- C30: which answers without a registration can be accepted? Reads the results above, processes no photo ----
if "c30" in PARTS:
    for S, d, e in (("aerialvl", PROTO, ENV), ("visloc", PROTO, ENV), ("xian", W28, E28)):
        if not os.path.exists(f"{d}/c27_{'aerialvl' if S == 'aerialvl' else 'visloc'}_results.json"):
            print(f"{S}: C27's scores are missing, skipped"); continue
        subprocess.run([sys.executable, PROTO + "/c30_score.py", S], cwd=d, env=e, check=True, stdout=open(f"{LOGS}/c30_score_{S}.log", "w"))
""")

code(r"""
# ---- after the fact: UAV-VisLoc scored once more with the table of flight 06 repaired. 86 of its photos carry positions that belong six rows further on (prereg_c26.md, run log) ----
FX, FIXED = WORK + "/repaired", []; done = [n for n in ("c26", "c27_visloc", "c29_visloc", "c30_visloc") if os.path.exists(f"{PROTO}/{n}_results.json")]
if done:
    subprocess.run([sys.executable, PROTO + "/fix_labels_06.py", VIS, DATA + "/visloc_repaired"], check=True); os.makedirs(FX, exist_ok=True)
    if not os.path.lexists(FX + "/cache"):
        os.symlink(PROTO + "/cache", FX + "/cache")
    for f in glob.glob(PROTO + "/c26_*.json") + glob.glob(PROTO + "/c27_visloc_*.json") + glob.glob(PROTO + "/c29_visloc_*.json"):
        if not f.endswith("_results.json"):
            shutil.copy(f, FX)
    for n in done:
        c, S = (n.split("_") + [""])[:2]
        subprocess.run([sys.executable, f"{PROTO}/{c}_score.py"] + [S] * bool(S), cwd=FX, env=dict(ENV, VISLOC_ZERO=DATA + "/visloc_repaired", PYTHONPATH=f"{WORK}/nbdev:{PROTO}"), check=True, stdout=open(f"{LOGS}/{n}_score_repaired.log", "w")); FIXED.append(n)
print("scored again on the repaired table:", FIXED)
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
        "c25": ["H1/holds", "H2/holds", "threshold", "all/r100", "all/r50", "all/median", "all/verified", "all/false", "all/place160/1", "all/place160/5"],
        "c26": ["H1/holds", "H2/holds", "H3/holds", "threshold", "all/r100", "all/r50", "all/median", "all/verified", "all/false", "all/place160/1", "all/place160/5"],
        "c27": ["improves", "error_control/holds", "difference", "first_pass/r100", "final/r100", "final/median", "final/threshold", "final/accepted", "final/false", "again"],
        "c28": ["H1/holds", "H2/holds", "H3/holds", "distance/final/mean", "distance/final/median", "distance/first place of the search/mean", "within100/first place of the search/mean", "within100/first pass/mean", "within100/final/mean", "accepted", "false"],
        "c29": ["H/holds"] + [f"right_place/{a}/{n}/mean" for a in ("pooled, own", "token, scale given", "token, scale unknown") for n in (1, 5)] + ["token_minus_pooled/token, scale given/1/difference/mean"],
        "c30": ["holds", "counts_only/accepted", "with_margin/accepted", "with_margin/false", "right_and_accepted/before/mean", "right_and_accepted/after/mean", "right_and_accepted/difference/mean"]}
PER = {"c25": ("per_sequence", ["r100"]), "c26": ("per_flight", ["r100"]), "c27": ("per_flight", ["width", "r100"]), "c28": ("per_flight", ["width", "accepted"])}; rows = []
for c, name in [(c, n + x) for c in PARTS for n in {"c27": ["c27_aerialvl", "c27_visloc"], "c29": ["c29_aerialvl", "c29_visloc", "c29_xian"], "c30": ["c30_aerialvl", "c30_visloc", "c30_xian"]}.get(c, [c]) for x in ["", "@"][:1 + (n in FIXED)]]:
    fixed = name.endswith("@"); name = name.rstrip("@"); a, b = (json.load(open(p)) if os.path.exists(p) else {} for p in (f"{P0}/proto/{c}/{name}_results{'_repaired_labels' * fixed}.json", f"{FX if fixed else W28 if c == 'c28' or name.endswith('_xian') else PROTO}/{name}_results.json")); per, what = PER.get(c, ("", [])); keys = SHOW[c] + [f"{per}/{s}/{w}" for s in sorted(b.get(per, {})) for w in what]
    for k in keys:
        x, y = get(a, k), get(b, k)
        if x is None or y is None:
            v = "-"
        elif isinstance(x, bool):
            v = "ok" if x == y else "DIFFERS"
        else:
            v = "ok" if abs(x - y) <= (0.03 if 0 <= x <= 1 and isinstance(x, float) else max(2, 0.15 * abs(x))) else "DIFFERS"
        rows.append(dict(round=name.upper() + ", repaired labels" * fixed, quantity=k, paper=x, rerun=y, verdict=v))
T = pd.DataFrame(rows); print("shares agree within 3 points, other numbers within 2 or 15 %\n")
print(T.groupby("round", sort=False)["verdict"].value_counts().unstack(fill_value=0).to_string())
bad = T[T["verdict"] == "DIFFERS"]; print(f"\n{len(bad)} of {len(T)} numbers differ" + (":\n" + bad.to_string(index=False) if len(bad) else "")); print("\nall numbers:\n" + T.to_string(index=False))     # as text: a display cuts a long table
T.to_csv(WORK + "/comparison.csv", index=False)
""")

code(r"""
# ---- everything to download: results, logs, comparison ----
out = os.path.dirname(WORK) + "/zero_shot_outputs"; os.makedirs(out, exist_ok=True)
for f in glob.glob(PROTO + "/c2[45679]*.json") + glob.glob(PROTO + "/c30*.json") + glob.glob(LOGS + "/*.log") + [WORK + "/comparison.csv"]:
    shutil.copy(f, out)
if os.path.isdir(W28):                                    # C28's outputs carry the names of C26's and C27's, so they go in a folder of their own
    os.makedirs(out + "/c28", exist_ok=True); [shutil.copy(f, out + "/c28") for f in glob.glob(W28 + "/c[23]*.json")]
for n in FIXED:
    shutil.copy(f"{FX}/{n}_results.json", f"{out}/{n}_results_repaired_labels.json")
print(shutil.make_archive(out, "zip", out))
""")

nb = dict(cells=cells, metadata=dict(kernelspec=dict(display_name="Python 3", language="python", name="python3"), language_info=dict(name="python"), accelerator="GPU"), nbformat=4, nbformat_minor=5)
for i, c in enumerate(cells):
    c["id"] = f"c{i:02d}"
if __name__ == "__main__":
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uav_zero_shot_c24_c30_kaggle.ipynb"); json.dump(nb, open(p, "w"), indent=1, ensure_ascii=False); print(p, len(cells), "cells")
