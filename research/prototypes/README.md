# CPU prototypes (C8–C34)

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

C24 to C30 read their data through environment variables:

- `AIRLOCK=<dir>`: AirLock+ (`zhiyundeng/AirLock-WACV2026` on Hugging Face, CC BY 4.0), with the release's own folders
  `uav-video/`, `telemetry/` and `reference-map/`. `proto/airlock.py` reads it.
- `AERIALVL=<dir>`: AerialVL (`hmf21/AerialVL` on Hugging Face, CC BY 4.0). `python proto/aerialvl_fetch.py <dir>` downloads the maps and 49 evenly
  spaced frames of each of the 11 sequences without the rest of the 57.8 GB; `proto/aerialvl.py` reads them.
- `VISLOC_ZERO=<dir>`: the seven UAV-VisLoc flights of C26, laid out like the archive (`02/02.csv`, `02/drone/`, `02/*.tif`, …).
  `PYTHONPATH=../nbdev python visloc_zero.py <dir> 02 05 06 08 09 10 11` fetches their maps, tables and 36 photos each by range requests.
- `XIAN=<dir>`: the two Weinan flights of C28 and their map, as `python proto/xian.py <dir>` leaves them.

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
| **C16** (pre-registered, [`../prereg_c16.md`](../prereg_c16.md)): development data, no ground truth | `FL=01 python p_c16_dev.py`, `FL=04 python p_c16_dev.py` | `c16_dev_FL.json` |
| C16: freeze parameters by the pre-registered rules | `python c16_freeze.py 01 04` | `c16_params.json` |
| C16: evaluation, run once (C16 on flights 01 and 04, C15 on flight 01), then the comparison | `bash qK.sh` | `p_c16_single_*.json`, `p_d2d_c16_*.json`, `c16_results.json` |
| C16: post-hoc analyses (C15's null windows; what did the work) | `python c15_null_overlap.py`, `python c16_explore.py` | `c15_null_overlap.json`, `c16_explore.json` |
| collect C16 for the paper | `python collect_c16.py` | `../../paper/data/v2_c16.tex`, `v2_c16.json` |
| **C17** heading search (pre-registered, [`../prereg_c17.md`](../prereg_c17.md)): query descriptors at 12 headings | `FL=04 python q_rot_fl.py`, `FL=01 python q_rot_fl.py` | `cache/qFL_rot12.npy` |
| C17: development data, no ground truth, no test photos | `bash qM.sh` (runs `p_c17_dev.py` on flights 04 and 01) | `c17_dev_FL.json` |
| C17: freeze parameters by the pre-registered rules | `python c17_freeze.py 04 01` | `c17_params.json` |
| C17: evaluation, run once (flights 04 then 01, map stage then fallback), then the comparison with C16 | `bash qN.sh` | `p_c17_single_*.json`, `p_d2d_c17_*.json`, `c17_results.json` |
| C17: post-hoc loss analysis (uses ground truth; not pre-registered) | `python c17_explore.py 04 01` | `c17_explore.json` |
| collect C17 for the paper (run inside `c17/`, next to `per_photo/`) | `python ../collect_c17.py` | `../../paper/data/v2_c17.tex`, `v2_c17.json` |
| **C18** null of wrong headings near the label (pre-registered, [`../prereg_c18.md`](../prereg_c18.md)): development data, no ground truth, then freezing | `bash qO.sh` (runs `p_c18_dev.py` on flights 04 and 01, then `c18_freeze.py 04 01`) | `c18_dev_FL.json`, `c18_params.json`, `c18_freeze.json` |
| C18: evaluation, run once and only if a threshold changed (C17's scripts with `c18_params.json`), then the comparison with C17 and C16 | `bash qP.sh` | `p_c18_single_*.json`, `p_d2d_c17_p_c18_single_*.json`, `c18_results.json` |
| collect C18 for the paper (run inside `c18/`, next to `per_photo/`) | `python ../collect_c18.py` | `../../paper/data/v2_c18.tex`, `v2_c18.json` |
| **C19** coarse heading prior (pre-registered, [`../prereg_c19.md`](../prereg_c19.md)): retrieval-only development check, no ground truth | `FL=04 python p_c19_dev.py`, `FL=01 python p_c19_dev.py` | `c19_dev_FL.json` |
| C19: evaluation, run once (C17's scripts with `C19_PRIOR=1` and `c17_params.json`), then the comparison with C17 and C16 | `bash qQ.sh` | `p_c19_single_*.json`, `p_d2d_c17_p_c19_single_*.json`, `c19_results.json` |
| collect C19 for the paper (run inside `c19/`) | `python ../collect_c19.py` | `../../paper/data/v2_c19.tex`, `v2_c19.json` |
| **C20** pitch/roll errors, **C21** real frame-to-frame VO, **C22** camera self-calibration (pre-registered, [`../prereg_c20.md`](../prereg_c20.md), [`../prereg_c21.md`](../prereg_c21.md), [`../prereg_c22.md`](../prereg_c22.md)) | `bash qR.sh` | `c20_results.json`, `c21_results.json`, `c22_results.json` |
| collect C20 / C21 / C22 for the paper (run inside `c20/`, `c21/`, `c22/`) | `python ../collect_c20.py` (likewise c21, c22) | `../../paper/data/v2_c20.tex`, `v2_c21.tex`, `v2_c22.tex` |
| **C23** C16 on every flight (pre-registered, [`../prereg_c23.md`](../prereg_c23.md)): initial guess, GT calibration (failure recorded), labels and development data per flight, one joint freeze, evaluation, scoring | notebook stages `c23prep`, `c23eval` (`c23_init.py`, `p_v2_prep_fl.py` with `INIT_OFFSET`/`INIT_HFOV`, `c16_freeze.py` with `OUT=c23_params.json`, `c23_score.py`) | `c23_params.json`, `c23_results.json` |
| C23: checks of the printed and received results, and macros (run inside `c23/`); after the fact: what a height logged above sea level does to C16's positions, from C26's outputs, and which of C23's false accepts it explains, photo by photo (both need UAV-VisLoc's tables and maps, `VISLOC_ZERO`) | `python ../c23_after.py`, `python ../c23_photos.py`, then `python ../collect_c23.py` | `c23/c23_after.json`, `c23/c23_photos.json`, `c23/c23_printed.json`; `../../paper/data/v2_c23.tex` |
| **C24** zero-shot search over a raster of DINOv2 tokens, threshold from mirrored photos (pre-registered, [`../prereg_c24.md`](../prereg_c24.md)): null, freeze, evaluation, old retrieval, control and mirrored test photos | `DATA=airlock:1003 python p_c24.py null` (likewise `eval`, `control`, `decoy`; `ARM=global … pairs`; `DATA=visloc:03 …`), `python c24_freeze.py airlock 1001 1003 1004 1006` | `c24_params.json`, `c24_{mode}_{dataset}_{flight}*.json` |
| C24: scoring, the only step that reads positions; macros for the paper (run inside `c24/`) | `python c24_score.py`; `python ../collect_c24.py` | `c24_results.json`; `../../paper/data/v2_c24.tex` |
| **C25** one image and one map: search over six footprint widths, competition of every photo with its mirror image (pre-registered, [`../prereg_c25.md`](../prereg_c25.md)) | `SEQ=2023-03-16-18-04-01 python p_c25.py`, once per test sequence | `c25_{sequence}.json` |
| C25: scoring, run once when all ten sequences are complete; after-the-fact analysis; macros (run inside `c25/`) | `python c25_score.py`; `python c25_after.py`; `python ../collect_c25.py` | `c25_results.json`, `c25_after.json`; `../../paper/data/v2_c25.tex` |
| after the fact: C25's competition on C24's AirLock+ outputs | `python c25_on_c24.py` | `c25_on_c24.json` |
| after the fact: where C24's flipped photos register; the photos of flight 03 that C24 misses; the axis of C25's errors; C25 and C27 beside HIM's published results | `python c24_where.py`; `python c24_misses.py` (needs UAV-VisLoc, prints); `python c25_axis.py`; `python c25_him.py` | `c24_where.json`; `c25_axis.json`; `c25/c25_him.json`, `../../paper/data/v2_him.tex` |
| after the fact: the error counts of C24-C28 by block of consecutive photos (neighbouring photos are not independent) | `python decoy_blocks.py` | `decoy_blocks.json`, `../../paper/data/v2_blocks.tex` |
| development only: Lens' positional projection in C24's search (no gain) | [`proto/dev_positional/`](proto/dev_positional/) | `pos_01.log` |
| **C26** C25 unchanged on seven UAV-VisLoc flights that no earlier round could use (pre-registered, [`../prereg_c26.md`](../prereg_c26.md)) | `FL=05 python p_c26.py`, once per flight (`PART=i/n` splits a flight) | `c26_{flight}*.json` |
| C26: scoring, run once when all seven flights are complete; macros (run inside `c26/`) | `python c26_score.py`; `python ../collect_c26.py` | `c26_results.json`; `../../paper/data/v2_c26.tex` |
| after the fact: UAV-VisLoc's flight 06 has 86 photos whose positions are six rows off; the test for it, and a repaired copy of the table for any scoring script | inside `c26/`: `python ../c26_labels.py`; `python fix_labels_06.py SRC DST`, then score with `VISLOC_ZERO=DST` | `c26/c26_labels.json`; `c26/c26_results_repaired_labels.json` |
| **C27** the photos of a flight agree on one scale and the weak ones are searched again at it (pre-registered, [`../prereg_c27.md`](../prereg_c27.md)) | `SET=aerialvl KEY={sequence} python p_c27.py`, `SET=visloc KEY=05 python p_c27.py`, next to the outputs of C25 and C26 | `c27_{set}_{key}.json` |
| C27: scoring, once per set; macros (run inside `c27/`) | `python c27_score.py aerialvl`, `python c27_score.py visloc`; `python ../collect_c27.py` | `c27_{set}_results.json`; `../../paper/data/v2_c27.tex` |
| C27, after the fact: photos gained and lost, remaining misses, registrations at wrong places | `python c27_after.py aerialvl\|visloc` | `c27_{set}_after.json` |
| **C28** C26's and C27's scripts unchanged on the unseen-city test of XIAN-VisLoc, where trained methods have been measured (pre-registered, [`../prereg_c28.md`](../prereg_c28.md)) | `python xian.py DIR`; in a directory of its own `FL=01 PART=0/4 python c28.py p_c26.py`, `SET=visloc KEY=01 python c28.py p_c27.py` | `c26_{flight}_part{i}of4.json`, `c27_visloc_{flight}.json` in [`proto/c28/`](proto/c28/) |
| C28: scoring, once; macros (run inside `c28/`) | `python c28.py c27_score.py visloc`; `python c28_score.py`; `python ../collect_c28.py` | `c27_visloc_results.json`, `c28_results.json`; `../../paper/data/v2_c28.tex` |
| **C29** baseline on the photos of C25, C26 and C28: the same network pooled into one vector per image, at the widths of C27 (pre-registered, [`../prereg_c29.md`](../prereg_c29.md)) | `SET=aerialvl KEY=<sequence> python p_c29.py`, `SET=visloc KEY=05 python p_c29.py`; in C28's directory `SET=xian KEY=01 python p_c29.py` | `c29_{set}_{key}.json` |
| C29: scoring, once per set; macros (run inside `c29/`) | `python c29_score.py aerialvl\|visloc\|xian`; `python ../collect_c29.py` | `c29_{set}_results.json`; `../../paper/data/v2_c29.tex` |
| **C30** the margin between the first and the second place of the search as a second statistic of the competition; reads the outputs of C25 to C28, processes no photo (pre-registered, [`../prereg_c30.md`](../prereg_c30.md)) | where C27's outputs are: `python c30_score.py visloc`, `aerialvl` (development); in C28's directory `python c30_score.py xian`; macros (inside `c30/`): `python ../collect_c30.py` | `c30_{set}_results.json`; `../../paper/data/v2_c30.tex` |
| **C31** the competition where registrations err: photos on the map of another city, three matchers without gates, maps of 1981 to 2022, two trained descriptors, all of XIAN-VisLoc's unseen-city test (pre-registered, [`../prereg_c31.md`](../prereg_c31.md)) | data: `python austin.py DIR SHEETS.json YEAR ...`, `python xian_rest.py fetch DIR`; the calls, in order, are in the pre-registration (`p_c31.py`, `p_c31_more.py`, `p_c31_base.py`); test of the plain registration: `test_c31.py` | `c26_*`, `c27_*`, `c31_*` in [`proto/c31/`](proto/c31/) |
| C31: scoring, once per part; macros (run inside `c31/`) | `python c31_score.py stress\|baselines\|xian`, `LABELS=repaired` for the repaired labels of flight 06; `python ../collect_c31.py` | `c31_*_results*.json`; `../../paper/data/v2_c31.tex` |
| **C32** C25 and C27 unchanged on all 4,421 photos of seven UAV-VisLoc flights; runs on Kaggle with [`../notebooks/uav_c32_full_kaggle.ipynb`](../notebooks/uav_c32_full_kaggle.ipynb) (pre-registered, [`../prereg_c32.md`](../prereg_c32.md)) | `p_c32.py` calls `p_c26.py` and `p_c27.py` on every row (`visloc_full.py`); `python c32_score.py`, and `LABELS=repaired` for the repaired labels | [`proto/c32/`](proto/c32/): `c32_results*.json`, all outputs in `c32_outputs.zip` |
| C32: why accepted photos count as wrong (after the fact); macros (run inside `c32/`) | beside the unpacked outputs `python c32_after.py DIR`; `python ../collect_c32.py` | `c32_after.json`; `../../paper/data/v2_c32.tex` |
| Check of ContinuLoc's release (after the fact, [`../continuloc_check.md`](../continuloc_check.md)); needs `splits/`, `03/*.csv` and `04/*.csv` of [ContinuScenes](https://huggingface.co/datasets/wk666/ContinuScenes) in `$CONTINUSCENES` | `python continuloc_splits.py`; `python continuloc_affine.py 03 24` and `04 24`; `python collect_continuloc.py`; `python ../../paper/figures/make_continuloc_figure.py` | `c33/continuloc_compare.json`; `c33/affine_{03,04}.json`; `../../paper/data/v2_continuloc.tex`; `../../paper/figures/continuloc_sign.pdf` |
| **C33** C24 unchanged on ContinuLoc's released test photos of flights 03 and 04 (pre-registered, [`../prereg_c33.md`](../prereg_c33.md)) | `DATA=visloc:03 PART=i/4 python p_c33.py`, `DATA=visloc:04 PART=i/8 python p_c33.py`; then `python continuloc_splits.py c33` | `c33/` |
| **C34** C25 and C27 with a halved unit of length (`ZOOM=2`) on ContinuLoc's test photos of Zurich and Zuchwil (pre-registered, [`../prereg_c34.md`](../prereg_c34.md)); photos, tables and maps are fetched into `$SWISS` | `python swiss.py DIR`; `ZOOM=2 SWISS=DIR python c34.py queue 4 c26:zurich_01_same:0/16 ...`, second pass `c27:zurich_01_same:0/8 ...` (docstring); `python c34_score.py same\|cross [frozen DIR]`; `python -I c34_check.py RUNDIR DIR same\|cross` (after the fact); `python collect_c34.py` | [`proto/c34/`](proto/c34/): raw parts, `z1/` for the original unit, `c34_{same,cross}_results.json`; `../../paper/data/v2_c34.tex` |
| the competition with the registration taken away: accept by the search alone, estimate against truth (after the fact, for the NeurIPS version of the paper) | see the docstring of `search_only_fdr.py` | `search_only/{set}.json`; figure and macros: `../../paper/neurips/collect.py` |

To verify these results independently, run [`../notebooks/uav_c15_verify_kaggle.ipynb`](../notebooks/uav_c15_verify_kaggle.ipynb)
on Kaggle (GPU T4 ×2, internet on). It clones this branch, fetches the data, re-runs the steps above (flight 04 in `quick`
mode, flight 03 as well in `full` mode), compares every headline number with the paper, and runs a leakage test that
corrupts every GPS position and checks that no single-photo decision changes. `UAV_DEVICE=cuda` (with `UAV_FP32=1`) moves
LightGlue and DINOv2 to the GPU; without it everything runs on CPU exactly as before.

To check C16 and C17 yourself, run [`../notebooks/uav_c17_verify_kaggle.ipynb`](../notebooks/uav_c17_verify_kaggle.ipynb)
on Kaggle (GPU T4 ×2, internet on; built by `../notebooks/build_verify_c17_nb.py`). It re-runs C16 and C17 on flight 04
(and flight 01 with `MODE = "full"`) with the frozen parameters committed here, compares every headline number and
every photo's outcome with the committed outputs, and runs a leakage test: every photo's GPS position and every test
photo's yaw are scrambled in a copy of the CSV, the query descriptors are recomputed, and C17's decisions must not
change. `full` mode also re-derives the C16 and C17 parameters from fresh development data and compares them with the
committed ones. By default it uses the paper's camera calibration and self-labels ([`proto/inputs/`](proto/inputs/)),
so that it tests the C16/C17 stage itself; `INPUTS = "rerun"` recomputes them too.

To re-run the whole pipeline (C15 to C22) yourself, and to run C23 (C16 on all 11 flights), run [`../notebooks/uav_full_c15_c22_kaggle.ipynb`](../notebooks/uav_full_c15_c22_kaggle.ipynb)
on Kaggle (GPU T4 ×2, internet on; built by `../notebooks/build_full_nb.py`). It uses the committed frozen parameters,
runs C15/C16 to C20 on flights 04 and 01, C21 on 04, 03 and 01, C22 on 03, 01, 04, 06 and 10, and compares every number
in each committed `cXX_results.json` (and every photo's outcome) with the re-run. `STAGES = "part1"` / `"part2"` splits it
over two Kaggle sessions (`"part3"` / `"part4"` add C23); each later one resumes from the first one's `full_state.tar.gz`. `rederive` in `STAGES` also
re-derives the C16/C17/C18 parameters from fresh development data. A run of C15 to C22 took 3.4 hours on
two T4 GPUs; it is in [`../notebooks/runs/`](../notebooks/runs/). C23 ran in two sessions
of 1.5 and 0.9 hours; both executed notebooks are there too. Its outputs are in [`proto/c23/`](proto/c23/): results per photo, self-labels, calibrations,
development data and frozen parameters.

`qA2.sh` to `qH2.sh` are the queue scripts used for the final runs (seeds 0–3, single photo, fallback, flight 01); `qI.sh` runs flight 04; `qK.sh` runs the C16 evaluation and `qN.sh` the C17 evaluation (`qN_resume.sh` re-ran the steps a container restart interrupted, from their start; see the run log in the pre-registration). The C16 and C17 inputs and outputs as run (development records, frozen parameters, per-photo results and every registration's log) are in [`proto/c16/`](proto/c16/), [`proto/c17/`](proto/c17/) and [`proto/c18/`](proto/c18/); `qP.sh` runs the C18 evaluation. Then, from `research/paper`, run
`python figures/make_v2_tables.py` and `python figures/make_v2_figures.py`.

The older scripts (`p_c8*.py` to `p_c13*.py`, `topk*.py`, `t_*.py`) are the C8–C14 prototypes and small checks
described in the report. `p_dino_fb.py` is a negative result: DINOv2 patch matching as a fallback verifier for photos
that SuperPoint cannot register (0 of 20 passed its null threshold).

Licences: SuperPoint's weights are for non-commercial use. Check the licences of the models before using this code
for anything else.

To re-run C24 to C30 yourself, run [`../notebooks/uav_zero_shot_c24_c30_kaggle.ipynb`](../notebooks/uav_zero_shot_c24_c30_kaggle.ipynb)
on Kaggle (GPU T4 ×2, internet on; built by `../notebooks/build_zero_shot_nb.py`). It downloads AirLock+ and AerialVL from Hugging Face
and takes the UAV-VisLoc flights from an attached dataset or from the authors' archive, freezes C24's threshold from the flipped
development photos, runs every test photo once and compares the results with the committed ones. C24's runs on UAV-VisLoc are not in it.
Its cells were tested on a CPU with synthetic outputs in place of the runs; its run time on Kaggle is not measured. `proto/scalefield.py`
has since been made to run on a GPU as well; on a CPU its output is bit-identical to that of the pre-registered version.
