# Pre-registration: C23, C16 on every UAV-VisLoc flight

Written and committed on 2026-12-17, before any C23 run and before any data of flights 02, 05, 07, 08, 09 and 11 was
loaded by this project. The commit that adds this file is its timestamp; the scripts and the notebook it names are
committed with it. After that commit, nothing below changes. If a bug is found later, the fix and the results
before and after it are both reported, as amendments below.

## Why

The paper evaluates its systems on flights 04 and 01 (and develops on 03). UAV-VisLoc has 11 flights. Choosing two
evaluation flights is itself a selection: flights 06 and 10 were dropped after a calibration failure, and the other
six were never tried. C23 runs C16, the paper's best single-photo system (logged yaw), on every flight it can be run
on, and reports the flights where it cannot be run as failures, not as exclusions.

## What is known when this is written

- Flights 01, 03, 04: everything in the paper (C15–C22).
- Flights 06 and 10: C22's self-calibration (06: 11 of 24 photos confidently self-fixed at an effective field of
  view of 21.0°, 7 within 50 m; 10: no confident photo at any setting). Their logged heights look like heights above
  sea level. No GT calibration, filter or C16 run exists for them.
- Flights 02, 05, 07, 08, 09, 11: only the region and satellite-map date from the dataset paper
  (`uavloc_utils.VISLOC_INFO`). No image, CSV or map of them has been opened.
- No C23 record exists.

## The procedure (notebook `research/notebooks/uav_full_c15_c22_kaggle.ipynb`, stages `c23prep` and `c23eval`)

New flights N = {02, 05, 06, 07, 08, 09, 10, 11}. Flight 03 is run the same way and reported, but it is the
development flight and is not part of H1 or H2. Flights 01 and 04 keep their C16 evaluation with the committed
`c16_params.json`; they are shown in the 11-flight table and are not part of H1 or H2.

For each flight F in N:

1. **Initial calibration guess** (`c23_init.py`, no position read): C22's self-calibration (`p_c22_selfcal.py`)
   if its final pass has ≥ 6 confident photos, else the 03/04 camera (offset 356.0°, field of view 52.8°).
2. **GT camera calibration** (`p_v2_prep_fl.py` with `INIT_OFFSET`, `INIT_HFOV`): as in the paper, 24 evenly
   spaced photos registered at their ground-truth positions, two update rounds, then the lever. If a round registers
   fewer than 6 of 24 photos with ≥ 40 inliers, the calibration **fails**: the script writes
   `p_v2_prep_F_failed.json` and stops. The flight is then not evaluated.
3. Null studies at ±200 m and ±280 m (`p_null.py`), query descriptors (`q_v2_fl.py`), and self-labels from the
   filter with simulated odometry (`p_v2_fl.py 0 cold _tb2`, `LOST_N=10 REANCHOR=1`), exactly as for flights 01 and
   04.
4. **C16 development data** (`p_c16_dev.py`, training photos and self-labels only). A flight with fewer than 10
   positive registrations (within 50 m of the self-label) **fails development** and is not evaluated.
5. **Freezing**: `c16_freeze.py` on all flights that passed step 4 (N and 03) together, writing `c23_params.json`
   (`OUT=c23_params.json`). The rules are those of `prereg_c16.md`, unchanged, including the pooled tail across the
   flights frozen together. `c16_params.json` (flights 01, 04) is not touched.
6. **Evaluation, once**: `p_c16_single.py` and `p_c16_d2d.py` (`HOPS=2`) with `C16_PARAMS=c23_params.json`, on
   both splits (same-area: k mod 5 = 2; cross-area: the last 20 %).
7. **Scoring**: `c23_score.py` → `c23_results.json`.

Flight 03 differs only where its scripts already differ: its calibration is `p_v2_prep.py`, and its self-labels are
the frozen-design filter run (`p_v2.py 0 cold`, `TRACK_BIAS=0 LOST_N=0 REANCHOR=0`), which is what the C16 scripts
read for flight 03.

Code changes made for C23, committed with this file and not changing any earlier run: `fine.ROOTS` lists every
flight; `p_v2_prep_fl.py` and `p_v2_fl.py` take `INIT_OFFSET` / `INIT_HFOV` for flights without a built-in guess
(01, 03 and 04 keep theirs); `p_v2_prep_fl.py` stops with `p_v2_prep_F_failed.json` when a calibration round has
fewer than 6 photos (it used to crash; flights 01, 03, 04 registered 12–23); `c16_freeze.py` takes `OUT`.

## Hypotheses (decided only when every flight of N has a final status)

- **H1 (precision transfers):** over both splits of the evaluated flights of N, false accepts (accepted, ≥ 100 m
  from the truth) / accepted photos ≤ 2 %, and the one-sided 95 % Clopper–Pearson upper bound ≤ 5 %.
- **H2 (coverage transfers):** over the same-area test photos of **all** eight flights of N, counting every photo of
  a flight that failed calibration or development as not localized, the share within 100 m is ≥ 50 %.
- Reported for every flight (01–11): calibration status, where the initial guess came from, C22's agreement with
  the GT calibration (|Δoffset| ≤ 3°, footprint ratio within 2.5 %), the number of self-labels and development
  positives, and per split: within 100 / 50 / 25 / 10 m, Median@Success, accepted, false accepts. The cross-area
  pooled share is reported with H2.

## What this does not test

- C17–C22 on the new flights. C17's sign, τ and hypothesis count are frozen by pooling flights 04 and 01, so adding
  flights would change C17 itself; it lost to C16 on every split anyway.
- Whether the flights' logged heights are above ground: the effective field of view absorbs a constant ratio, not a
  varying terrain height.
- The GT calibration still reads 24 ground-truth positions per flight (the paper's stated limitation).

## Smoke test

The notebook is executed on CPU with the C15–C22 outputs already in place and with no data of the new flights; every
C23 step that would start is reported and not run. No script is run on any new flight before the real run.

## Where it runs

On Kaggle (GPU T4 ×2), by the user, not in this session: the eight flights need about 15 GB of data and many GPU
hours. The run log below is filled in from that run's outputs (`full_outputs.zip`).

## Run log (not an amendment)

- 2026-12-17, before commit: smoke tests. (1) The notebook with `STAGES = "part3"` then `"part4"` on CPU, with
  placeholder folders (a 19-row copy of flight 10's CSV, no photos, an empty map file) for flights 02, 05, 07, 08,
  09, 11: every heavy step was reported and not started; `c23_init.py` ran (default guess for the placeholders, C22's
  guess for 06); `part4` stopped as intended because no flight was prepared. (2) `c23_score.py` on flight 04's
  committed C16 outputs renamed as C23 outputs: it reproduced C16's flight 04 numbers (100 % / 89.9 % within 100 m).
  (3) `c16_freeze.py` with `OUT=c23_params.json` on flights 01 and 04 reproduced the committed `c16_params.json`
  exactly. (4) The C15–C22 part of the notebook, re-run with the outputs in place: 0 of 1061 numbers outside
  tolerance. No script ran on any data of flights 02, 05, 07, 08, 09 or 11.
- 2026-12-21, before any C23 run: the notebook gains a `"part34"` preset (commit eafcc3d) that runs preparation and,
  if it finishes before hour 6 of the session, the frozen evaluation in the same session; otherwise the evaluation
  is skipped and the state saved. After resuming from a saved state the scripts are refreshed from the checkout.
  Orchestration only: no step, rule, threshold or endpoint above changes. Smoke test as in (1), with placeholder
  flights and flight 03's earlier outputs: preparation reported its heavy steps without starting them, the
  evaluation was skipped because no flight had development data, and the state was written.

## Amendment 1 (2026-12-22, before any C23 result exists)

- **What:** a new first step, `c23_check.py`, reads the column names of a flight's CSV. A flight without the logged
  attitude (`Omega`, `Kappa`, `Phi1`) is recorded as a calibration failure before step 1 and is not run. Its photos stay
  in H2's denominator as not localized, like those of any flight that fails step 2.
- **Why:** flight 07's CSV has only `num, filename, date, lat, lon, height` (30 photos). C16 orthorectifies every photo
  with its logged yaw, pitch and roll, so it cannot run there. Without this step `p_c22_selfcal.py` stops with a missing
  column, the flight stays "not prepared", and the notebook never reaches the evaluation of the other flights.
- **How it was found:** GeoAnchor (arXiv 2612.00042) leaves out one UAV-VisLoc flight for this reason. The column names
  of all 11 CSVs, their row counts, and whether the attitude cells of the other ten are readable were then checked. No
  position, height or photo of a new flight was looked at.
- **Effect:** six same-area test photos of flight 07 count as not localized. No rule, threshold or endpoint changes.
- **Checked:** `c23_check.py` and `c23_score.py` on flight 07's CSV (status "calibration failed", 0 of 6 within
  100 m); every code cell of the notebook parses.
- 2026-12-22, before any result of C23 is known: C26 found that UAV-VisLoc's table is wrong on a stretch of flight 06. The photos of rows 98 to 183 of 344
  show the places logged six rows further on, about 360 m away (`prereg_c26.md`, run log; `prototypes/proto/c26_labels.py`). Nothing in C23 changes. Its result on flight 06
  is scored on the table as published; photos of this stretch, labels of its calibration included, will be reported apart.

## Run log, continued: first Kaggle session (preparation only)

- **Run 1**, 2026-12-22, about 03:25 to 04:53 UTC, by the user on 2x Tesla T4, `STAGES = "part34"`, commit a818794, data from an attached Kaggle copy of
  UAV-VisLoc. The executed notebook is `notebooks/runs/uav_c23_run1_preparation_2xT4.ipynb`; this project received it at 16:42 UTC.
- The run used the code from before amendment 1 (90bd4ed, 03:33 UTC, two minutes after the preparation had started), so flight 07 stopped with the
  missing-column error that the amendment describes. The notebook then skipped the evaluation, as designed. **No test photo was run, and there is
  no result for H1 or H2.** The amendment was written without knowledge of this run.
- Status of the flights. "Prepared" means calibrated, filtered and developed; in brackets the development positives (at least 10 are needed).

  | flight | status |
  |---|---|
  | 02 | prepared (146) |
  | 05 | calibration failed |
  | 06 | prepared (99) |
  | 07 | crashed; a calibration failure under amendment 1 |
  | 08 | calibration failed |
  | 09 | prepared (154) |
  | 10 | calibration failed |
  | 11 | prepared (160) |
  | 03 | prepared (156), development flight |

- What this already fixes for H2: its denominator has 891 same-area photos, and the four flights that failed hold 337 of them. H2 therefore needs 446 of the
  554 photos of flights 02, 06, 09 and 11 within 100 m, 80.5%. It can still hold or fail.
- Stated before the evaluation: 17 of the 69 same-area photos of flight 06 lie in the stretch whose published positions are about 360 m off
  (rows 98 to 183, see above). If C16 finds the true place of such a photo and accepts it, the published table counts it as a false accept, so
  H1 can fail for that reason alone. H1 and H2 are decided on the published table, as registered; the count without the stretch is reported beside it.
- Orchestration changes for the second session: the notebook picks, of several attached states, the one that got furthest; `uavloc_utils.load_visloc_map`
  writes its cache file under a temporary name first, because the state holds no maps and two runs of a flight now build the same one at once;
  `notebooks/uav_c23_kaggle.ipynb` is the same notebook set to `part34`. No step, rule, threshold or endpoint changes. Tested by resuming from a
  stand-in state with exactly the outputs that run 1 reports as done: no preparation step started again, flight 07 was recorded as a calibration
  failure, and the freeze, the ten evaluations (stand-in outputs), the scoring and the table ran.
