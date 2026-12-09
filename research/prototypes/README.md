# CPU prototypes (C8–C15)

These are the scripts behind the CPU numbers in the report and the paper. They were written to test ideas quickly,
so they are not packaged. Each one is short, and each reads and writes files relative to its own folder.

## Layout the scripts expect

```
<work>/
  nbdev/          uavloc_utils.py, uavloc_conn.py, uavloc_fine.py (this folder's nbdev/)
  proto/          the scripts (this folder's proto/); run them from here
  proto/cache/    maps, descriptors and run outputs (created by the scripts)
  visloc/03/      UAV-VisLoc flight 03: 03.csv, drone/, satellite03.tif
  visloc_full/01/, visloc_full/04/   flights 01 and 04, same layout (paths in proto/fine.py ROOTS)
```

Get UAV-VisLoc from its authors and put each flight under `visloc/`. `nbdev/uavloc_utils.py` has `visloc_fetch`,
which downloads one flight. Python packages: torch, timm (DINOv2), transformers (SuperPoint and LightGlue), opencv-python, numpy,
pandas, scipy, tifffile, Pillow. A virtual environment with CPU torch is enough.

## The C15 runs, in order

| Step | Command (from `proto/`) | Writes |
|---|---|---|
| calibration, null, held-out precision | `python p_v2_prep.py` | `p_v2_prep.json` |
| null at wider windows | `python p_null.py 200`, `python p_null.py 280` | `p_null200.json`, `p_null280.json` |
| attitude conventions | `python p_fine1.py lightglue attitude` | `p_fine1_lightglue_attitude.json` |
| query variants, chosen without ground truth | `python q_variants.py`, `python q_select.py` | `cache/q03_v*.npy`, `q_select.json` |
| filter, cold start (final C15) | `THREADS=2 LOST_N=10 REANCHOR=1 python p_v2.py SEED cold _tb2` | `p_v2_cold_sSEED_tb2.json`, `cache/*.npz` |
| single photo, V2 queries | `QFILE=cache/q03_v2.npy QTAG=_qv2 python p_v2_single.py SPLIT self - 200+280 refine` | `p_v2_single_SPLIT_self_r200c280f_qv2.json` |
| photo-to-photo fallback with label propagation | `HOPS=2 QFILE=cache/q03_v2.npy python p_d2d.py SPLIT cache/p_v2_single_SPLIT_self_r200c280f_qv2.npy` | `p_d2d_*_hop2.json` |
| flight 01 | `FL=01 python p_v2_prep_fl.py`, `FL=01 python p_null.py 200`, `FL=01 python p_v2_fl.py 0 cold _tb2` | `*_01*.json` |
| flight 04 (ContinuLoc's Taizhou04), protocol unchanged | `bash qI.sh` (calibration, null studies, V2 queries, filter, single photo, fallback) | `*_04*.json` |
| collect for the paper | `python collect_v2.py` | `../../paper/data/v2_results.json`, `v2_errors.npz` |
| flight 03, design as first frozen (before any test-informed change) | `bash qJ.sh` | `*_frz*.json` |
| collect the frozen-design rerun | `python collect_frz.py` | `../../paper/data/v2_frz.tex`, `v2_frz.json` |
| collect flight 04 for the paper | `python collect_fl04.py` | `../../paper/data/v2_fl04.tex`, `v2_fl04.json` |

To verify these results independently, run [`../notebooks/uav_c15_verify_kaggle.ipynb`](../notebooks/uav_c15_verify_kaggle.ipynb)
on Kaggle (GPU T4 ×2, internet on). It clones this branch, fetches the data, re-runs the steps above (flight 04 in `quick`
mode, flight 03 as well in `full` mode), compares every headline number with the paper, and runs a leakage test that
corrupts every GPS position and checks that no single-photo decision changes. `UAV_DEVICE=cuda` (with `UAV_FP32=1`) moves
LightGlue and DINOv2 to the GPU; without it everything runs on CPU exactly as before.

`qA2.sh` to `qH2.sh` are the queue scripts used for the final runs (seeds 0–3, single photo, fallback, flight 01); `qI.sh` runs flight 04. Then, from `research/paper`, run
`python figures/make_v2_tables.py` and `python figures/make_v2_figures.py`.

The older scripts (`p_c8*.py` to `p_c13*.py`, `topk*.py`, `t_*.py`) are the C8–C14 prototypes and small checks
described in the report. `p_dino_fb.py` is a negative result: DINOv2 patch matching as a fallback verifier for photos
that SuperPoint cannot register (0 of 20 passed its null threshold).

Licences: SuperPoint's weights are for non-commercial use. Check the licences of the models before using this code
for anything else.
