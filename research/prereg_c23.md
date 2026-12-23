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

## Run log, continued: second Kaggle session (evaluation)

- **Run 2**, 2026-12-22, 19:12 to 20:08 UTC (56 minutes), by the user on 2x Tesla T4, `STAGES = "part34"`, commit d5fdc4b (torch 2.11.0, transformers
  5.26.0, timm 1.0.31), data from the same Kaggle copy of UAV-VisLoc. It resumed from the state that run 1 had saved. No preparation step ran again;
  the new `c23_check.py` recorded flight 07 as a calibration failure (amendment 1). Then the freeze, the ten evaluations and the scoring ran, once
  each. The scripts that freeze, evaluate and score are unchanged since the pre-registration. The executed notebook is
  `notebooks/runs/uav_c23_run2_evaluation_2xT4.ipynb`; its code cells are those of `notebooks/uav_c23_kaggle.ipynb`. One account name in a path was replaced by `ACCOUNT`; nothing else differs
  from the file received.
- **H1 does not hold.** 67 false accepts among 719 accepted photos, 9.32%; the bar was 2%. The one-sided 95% upper bound is 11.30%; the bar was 5%.
- **H2 does not hold.** 366 of 891 same-area photos are within 100 m, 41.1%; the bar was 50%. Cross-area, reported beside it: 325 of 893, 36.4%.
- A photo counts as accepted when the map stage or the photo-to-photo fallback reached its frozen threshold, and as a false accept when it is accepted
  and lies 100 m or more from its published position. A photo that belongs to both splits is counted in each.

  | flight | region | status | initial guess | same-area photos | same < 100 m | cross < 100 m | same < 25 m | same Median@S (m) | false accepts, both splits |
  |---|---|---|---|---|---|---|---|---|---|
  | 01 | Changjiang-20 | C16's committed evaluation | paper | 163 | 74.8% | 60.4% | 54.6% | 18.0 | 0 |
  | 02 | Changjiang-23 | evaluated | default (03/04 camera) | 214 | 51.4% | 38.1% | 43.0% | 13.2 | 0 |
  | 03 | Taizhou-1 | evaluated, development flight | built in | 154 | 98.7% | 100.0% | 98.7% | 5.4 | 0 |
  | 04 | Taizhou-6 | C16's committed evaluation | paper | 148 | 100.0% | 89.9% | 88.5% | 10.4 | 0 |
  | 05 | Yunnan | calibration failed | default (03/04 camera) | 95 | - | - | - | - | - |
  | 06 | Zhuxi | evaluated | C22 self-calibration | 69 | 43.5% | 78.3% | 15.9% | 32.8 | 12 |
  | 07 | Donghuayuan | calibration failed (no logged attitude) | - | 6 | - | - | - | - | - |
  | 08 | Huzhou-3 | calibration failed | default (03/04 camera) | 207 | - | - | - | - | - |
  | 09 | Huzhou-6 | evaluated | C22 self-calibration | 153 | 91.5% | 81.2% | 85.6% | 9.0 | 0 |
  | 10 | Huailai | calibration failed | default (03/04 camera) | 29 | - | - | - | - | - |
  | 11 | Shandan | evaluated | C22 self-calibration | 118 | 72.9% | 54.2% | 11.0% | 51.0 | 55 |

- **Checked** (`collect_c23.py`, which reads the printed output of the stored notebook, and `c23/c23_printed.json`): 67/719 = 9.32% and its
  Clopper-Pearson bound 11.30%; 366/891 = 41.1% and 325/893 = 36.4%. Every printed share belongs to exactly one count of photos: 110, 30, 140 and 86
  same-area photos within 100 m on flights 02, 06, 09 and 11 add up to 366, and 82, 54, 125 and 64 cross-area photos to 325. The false accepts per
  flight (0, 12, 0, 55) add up to 67, and the test photos per flight to 891 and 893. The number of accepted photos per flight is not printed and could
  not be checked.
- **What the failure means.** C16's acceptance rule, frozen on the flights' own development data, does not keep the precision on new flights that it
  had on flights 01 and 04 (no false accept there). The false accepts are on two of the four flights it could be run on, 06 and 11, and the
  development positives of flight 11 gave no sign of the problem (below). H2 fails first of all because C16 cannot be run on half of the new flights: the four that
  failed hold 337 of the 891 photos. On the other four, 66.1% of the same-area photos are within 100 m, where 80.5% were needed.
- **Promised and not in the notebook's output:** the shares within 50 and 10 m, the shares within 25 m and Median@S cross-area, the accepted photos
  and the false accepts per split, the number of self-labels, C22's agreement with the ground-truth calibration, and the calibrations themselves. They
  are in `proto/c23_results.json`, and the self-labels in `proto/p_v2_FL_cold_s0_tb2.json`, in the run's `full_outputs.zip`, which this project does
  not have yet.

### Flight 06 without the shifted stretch

- This count was promised above. It needs the result of every photo, which the notebook does not print, so **it cannot be given yet** (given at the end of this file). The files that
  settle it are `proto/cache/p_c23_single_06_same.npy` and `proto/cache/p_d2d_c16_p_c23_single_06_same_hop2.npy` in `full_outputs.zip` (the same files
  are in `full_state.tar.gz`).
- What the printed numbers bound: rows 98 to 183 hold 17 same-area test photos and no cross-area one, because the cross-area split starts at row 275.
  Between 0 and 12 of the 12 false accepts of flight 06 lie in the stretch. Without the stretch the share of H1 is between 7.8% and 9.5%, and that of
  H2, over 874 photos, between 39.9% and 41.9%. **Neither verdict can change.** Six of the 24 photos with which flight 06 was calibrated (rows 104,
  119, 134, 149, 164 and 178) are in the stretch as well.

### Flight 11, after the fact

Nothing in this part was pre-registered, and it changes no verdict. It was done after the result was known, with `c23_after.py`
(`c23/c23_after.json`), on the 36 photos of the flight that C26 had placed; C23's own results per photo were not available.

- **The question.** 55 of the 67 false accepts are on flight 11, and 86 of its 236 test photos (32 same-area, 54 cross-area) are 100 m or more off.
  Are these wrong places, or right places with a wrong position? A constant offset of 50 m cannot be the cause. A false accept is at least 100 m off,
  the calibrated lever removes an offset that is constant for the camera, and a shift of the map is not there: C26's registrations lie on average 5 m
  west and 3 m south of the logged positions.
- **What the data show.** The flight logs a height of 2574 m, which must be a height above sea level. The zero-shot search of C26, which reads neither
  height nor attitude, places all 36 photos within 73 m of the logged position (median 27 m), so the published positions and the map agree on this
  flight. The distance from the logged position to the centre of the photo follows the logged tilt (correlation 0.91 ahead and 0.94 to the right), as
  it would for a camera 739 m (standard error 35) above the ground. The width of the footprint gives 784 m with the lens of flight 03.
- **The mechanism.** C16 projects a photo with the logged height, and the calibration makes up for the wrong height with an effective field of view,
  about 17 degrees here where the lens has about 52. That sets the size of the footprint right. It does not set the tilt right: the nadir is placed at
  (logged height) x tan(tilt) from the photo's centre, 3.5 times too far. With the flight's median tilt of 3.3 degrees that is about 105 m too much.
  The calibrated lever removes the median of this error, and its scatter stays. "What this does not test" says above that the effective field of view
  absorbs a constant ratio of the heights. That holds for the footprint only.
- **Its size.** The 36 registrations of C26, turned into positions the way C16 does it, are 51 m off in the median and up to 194 m; 4 of 36 are within
  25 m and 30 within 100 m. For the 236 test photos of C23, the logged tilts predict a same-area Median@S of 54 m (observed: 51.0), 9% within 25 m
  (observed: 11.0%), and 52 photos beyond 100 m (95% range 44 to 60) if every photo were found at its right place. That is the ideal case: it would
  leave 84% of the same-area and 72% of the cross-area photos within 100 m, and C16 had 72.9% and 54.2%, so it also misses photos for other reasons.
  The same step helps where the logged height is the height above ground: on flights 02, 08 and 09 it lowers the median error of C26's registered
  photos (17 in all) from 9, 14 and 11 m to 5, 6 and 5 m.
- **Why the development data did not show it.** All 160 development registrations of flight 11 landed within 50 m of their self-label, more than on
  any other flight of this round. A self-label comes from the same photo with the same projection, so it carries the same displacement, and the two
  agree.
- **Conjecture:** most of the 55 false accepts of flight 11 are photos registered at the right place whose camera position is computed wrongly. The
  predicted size and number fit. Which of the 55 are of this kind cannot be said without the results per photo:
  `proto/cache/p_c23_single_11_{same,cross}.npy`, `proto/cache/p_d2d_c16_p_c23_single_11_{same,cross}_hop2.npy` and `proto/p_v2_prep_11.json` in
  `full_outputs.zip`. A photo of this kind is a false accept all the same: the position that C16 gives, and vouches for, is wrong.
- **Flight 06** also logs a height above sea level (840 m, against about 250 to 310 m above ground). The same computation gives a median error of 31 m
  (observed Median@S: 32.8) and no photo beyond 53 m, so it explains the accuracy there and not the 12 false accepts. Those may be photos of the
  shifted stretch. That is a conjecture which the files named above would test.
- **Flight 05** logs 2313 m, about 380 to 400 m above ground. Its effective field of view would be about 10 degrees. The calibration started at 52.8
  degrees, and C22's grid starts at 20. This may be why it failed (conjecture). Flight 08 logs a height above ground, and its failure has another
  cause, which was not looked for.
- **Both problems of the data together do not rescue H2.** If all 32 same-area photos of flight 11 beyond 100 m and all 17 photos of the shifted
  stretch had counted as right, the share would be at most 415 of 891, 46.6%.
- A corrected projection (the height above ground from the footprint and the known lens) has not been run. It would be a new system with its own
  pre-registration.

## Results per photo, received later

- **2026-12-23, 01:35 UTC.** The user sent the output of run 2 (`results.zip`, 1.5 GB, by Google Drive). From it, `full_outputs.zip` and the self-labels were taken;
  the rest is maps and descriptors. Stored in `prototypes/proto/c23/`: `c23_results.json`, `c23_params.json`, the results per photo (`per_photo/`), the
  self-labels (`self_labels/`), and the calibrations and development data (`dev/`). `collect_c23.py` now compares `c23_results.json` with what the
  notebook had printed, and both agree in every count. The verdicts stand: H1 and H2 fail.

### The numbers promised above

| flight | split | photos | < 100 m | < 50 m | < 25 m | < 10 m | Median@S (m) | accepted | of these by the fallback | false accepts |
|---|---|---|---|---|---|---|---|---|---|---|
| 02 | same | 214 | 51.4% | 50.0% | 43.0% | 14.5% | 13.2 | 101 | 49 | 0 |
| 02 | cross | 215 | 38.1% | 37.2% | 34.0% | 12.1% | 13.3 | 74 | 8 | 0 |
| 06 | same | 69 | 43.5% | 34.8% | 15.9% | 5.8% | 32.8 | 36 | 1 | 10 |
| 06 | cross | 69 | 78.3% | 65.2% | 27.5% | 4.3% | 32.3 | 55 | 0 | 2 |
| 09 | same | 153 | 91.5% | 90.8% | 85.6% | 49.7% | 9.0 | 139 | 38 | 0 |
| 09 | cross | 154 | 81.2% | 77.9% | 73.4% | 47.4% | 7.8 | 117 | 21 | 0 |
| 11 | same | 118 | 72.9% | 34.7% | 11.0% | 1.7% | 51.0 | 111 | 15 | 25 |
| 11 | cross | 118 | 54.2% | 19.5% | 6.8% | 1.7% | 59.0 | 86 | 3 | 30 |
| 03 (development) | same | 154 | 98.7% | 98.7% | 98.7% | 77.3% | 5.4 | 152 | 16 | 0 |
| 03 (development) | cross | 154 | 100.0% | 100.0% | 99.4% | 89.0% | 4.4 | 153 | 3 | 0 |

- Self-labels: 311, 88, 506 and 488 on flights 02, 06, 09 and 11, with median errors of 13, 40, 8 and 58 m.
- Calibration against C22's self-calibration: they agree (3 degrees, 2.5% of the footprint) on flights 02, 06 and 09. On flight 11 the footprints differ by 3.4%.
- The calibrations that failed: flights 05, 08 and 10 registered 0, 1 and 0 of their 24 photos.

### Flight 06 without the shifted stretch (promised above)

- All 10 same-area false accepts of flight 06 lie in the stretch (rows 98 to 183), and none of its 17 same-area test photos counted as right. Without the stretch H1's share is
  57 of 709, **8.0%** (upper bound 9.9%), and H2's 366 of 874, **41.9%**. Both still fail.

### Which false accepts are wrong places? (after the fact, `c23_photos.py`, `c23/c23_photos.json`)

The section on flight 11 above made two conjectures before these files were here: most of flight 11's 55 false accepts are right places with a wrongly computed position, and the
12 of flight 06 may be photos of the shifted stretch. The prediction for a photo at its right place uses the logged tilt, C23's calibration, and the height above ground and constant
offset fitted to C26's photos of the flight. No output of C23 enters it.

- **None of the 67 false accepts shows a wrong place.** For 57 of them the size of the error is the one that the height logged above sea level predicts, within
  17 m in the median and 38 m at most: all 55 of flight 11, and the two cross-area ones of flight 06 (109 and 112 m; predicted 113 and 111 m). The other 10 are those of the shifted
  stretch, where the error is the one that a label six rows on predicts, within 13 m. The 67 are 61 different photos; six are in both splits.
- **The direction fits as well.** The results per test photo store only the size of the error. The self-labels store positions. All 488 of flight 11 lie within 43 m of the
  predicted error, 14 m in the median; without the prediction their errors are 58 m in the median and up to 210 m. Of the 57 false accepts, 50 have a self-label of their own, at most 38 m from the prediction.
- **A correction.** The section above said that the logged height explains flight 06's accuracy "and not the 12 false accepts". It does explain two of them. That statement rested on
  C26's 19 registered photos of the flight, none of which is tilted as much as these two.
- **The stretch once more.** The 16 self-labels inside it fit the position six rows on, and they fit better with the attitude of that row too (median 10 m) than with the attitude of their own row (20 m).
  So the whole row of the table belongs to another photo there, and not its position alone.
- **What it changes.** No verdict: a position that is 100 m off is a false accept. It moves the cause. On these flights C16's rule accepted 719 photos and none at a wrong place, as on flights 01 and 04, and the step
  from the place to the camera's position failed. With all these photos counted by their place, H2's share would be 401 of 891, 45.0%, and would still fail, because of the four flights that C16
  cannot run on.
- **What it does not show.** The heights above ground come from logged positions, so this explains the errors and does not repair them. A repair needs the height above ground from the footprint and a known lens, or from a terrain model, and a new pre-registration.
