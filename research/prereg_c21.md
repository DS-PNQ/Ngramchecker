# Pre-registration: C21, real frame-to-frame visual odometry in the filter

Written and committed on 2026-12-10, before any C21 run. The commit that adds this file is its timestamp; the
scripts it names are committed with it, in `research/prototypes/proto/`. After that commit, nothing below changes.
If a bug is found later, the fix and the results before and after it are both reported, as amendments below.

## Why

The particle filter (C15, `p_v2.py` / `p_v2_fl.py`) predicts motion with SIMULATED visual-inertial odometry: the GT
step plus a random-walk heading and scale bias and white noise (`uavloc_utils.simulate_sensors`, seed 1000 + seed).
That is a model of a VIO, not a VIO, and it is idealised: no dropouts, no outliers. C21 replaces it with odometry
measured from the photos themselves, as GeoAnchor does on the same data: consecutive photos registered to each other.

## What is known when this is written

- The filter's results with simulated VIO on flights 03, 04 and 01 (`p_v2_cold_s0_tb2.json`,
  `p_v2_04_cold_s0_tb2.json`, `p_v2_01_cold_s0_tb2.json`; seed 0, cold start, LOST_N = 10, re-anchoring on).
- Consecutive photos of these flights overlap (about 2–3 s apart); how often a registration fails is not known.
- No C21 record exists.

## The odometry (`p_c21_vo.py`)

- For every k ≥ 1, photo k is registered inside photo k−1's footprint widened by ±200 m (`c17.pair_raw`:
  SuperPoint + LightGlue, RANSAC similarity), both warped to the ground with the logged attitude (yaw + C15's mount
  offset, pitch, roll) and logged height, at C15's calibrated field of view. The camera sensors this needs (attitude,
  barometer) are the ones a GNSS-denied drone has; the yaw caveat of the paper (magnetometer) applies unchanged.
- A step is VALID when it passes C15's photo-to-photo gate (`c16.OLD_GATE`: |rot| ≤ 15°, scale 0.85–1.18) with at
  least 20 inliers. The nadir displacement is converted into a displacement of the logged position with C15's lever.
- No ground truth is read. Output `cache/vo_FL.npz`.

## The filter with real odometry (`VO_REAL=1`, off by default)

- Valid step: the measured step replaces the simulated one. Everything else (particle heading/scale random walks,
  white noise 3 m, map fixes, gate, thresholds, LOST_N, re-anchoring) is unchanged.
- Dropout: the last valid step is repeated and the per-particle white noise becomes √(3² + 30²) m per step
  (`VO_DROP_SD = 30`). Before the first valid step the repeated step is zero.
- Run: `VO_REAL=1 p_v2_fl.py 0 cold _c21` (flights 04, 01; THREADS / LOST_N / REANCHOR as in their baselines) and
  `VO_REAL=1 p_v2.py 0 cold _c21` (flight 03).

## Hypotheses

- **H (primary):** on each of flights 04, 03 and 01, the filter's R@100 over all photos with real odometry is at most
  5 points below the same filter with simulated VIO (`c21_compare.py`). One run per flight (seed 0); no interval —
  this is a robustness check, not a comparison of methods.
- **Secondary (descriptive, scored with GT afterwards):** VO dropout rate; median and 90th-percentile step error
  against the GT step; open-loop drift of the chained VO (final error / path length, and maximum error).
- Reported with H: R@50, R@25, median and maximum error, number of fixes.

## Smoke test

After this commit, `p_c21_vo.py` with `LIMIT=3` on flight 04 checks that the code runs; its outputs
(`vo_04_lim3`) are deleted without being read. The filter path is not smoke-tested separately.

## Known limitations

- The VO uses the logged attitude and height and C15's calibration (from GT-positioned photos; C22 tests removing
  that). It has the same flat-ground warping as every other part of the system.
- One seed per flight; the filter's particle noise is not averaged out.
- The flights are not blind: the simulated-VIO results are known.

## Run log (not an amendment)

- 2026-12-10, ~14:40 UTC, after commit f1e5382: smoke test `p_c21_vo.py` LIMIT=3 (flight 04) ran; outputs deleted
  unread. Runs queued in `qR.sh` (lane B) at 14:45 UTC, to start after C19 finishes.

- 2026-12-10 ~20:15 UTC: the session's worker restarted and killed the queue. Finished steps were kept (each writes its output only on completion). Two runs that were cut off mid-way (C20 single 01 same; C21 filter 04) had written no output and were restarted from scratch at 01:47 UTC on 2026-12-11 with the same seeds and settings; their partial logs were kept as `*.interrupted.log` and not used.
- 2026-12-11 ~05:10 UTC: all three filter runs and `c21_compare.py` finished (`qR_B.done`). H fails: non-inferior on 04 (+0.0) and 03 (−0.3), not on 01 (−12.0; 24.1% VO dropout). Outputs archived in `prototypes/proto/c21/`. A post hoc look (not pre-registered) relates flight 01's failures to runs of VO dropouts; it is labelled as such in the paper.
