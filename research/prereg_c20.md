# Pre-registration: C20, sensitivity to pitch and roll errors

Written and committed on 2026-12-10, before any C20 development or evaluation run. The commit that adds this file is
its timestamp; the scripts it names are committed with it, in `research/prototypes/proto/`. After that commit,
nothing below changes. If a bug is found later, the fix and the results before and after it are both reported, as
amendments below.

## Why

Every system in the paper warps the photo to the ground with the LOGGED pitch and roll (`Kappa`, `−Omega`). The
logs come from a GNSS-aided attitude filter. A GNSS-denied drone still has pitch and roll from the gyroscope and the
gravity direction (the magnetometer only affects yaw), but less accurate ones. C20 asks whether C16's results survive
an attitude error of a plausible size.

## What is known when this is written

- C16's results on flights 04 and 01, both splits (paper). No C20 record exists.
- The logged pitch and roll are small on these flights (a downward camera on a gimbal-free multirotor; typically a few
  degrees). How large the error of an unaided attitude filter is depends on the hardware; σ = 2° per axis is a
  scenario chosen here, not a measurement.

## The perturbation (`c20.py`)

- Every TEST photo of either split (same-area: every 5th photo from photo 2; cross-area: the last 20 %) gets
  pitch + e_p and roll + e_r, e ~ N(0, σ = 2°) per axis and photo, drawn once per flight with seed 20.
- Training photos (labels, the self-labelling filter run, the null calibration) keep the logged attitude: C20 is about
  the photo being localized, and the map side has no attitude.
- The perturbed attitude is used everywhere the test photo's attitude enters: its V2 query descriptor
  (`q_c20.py` → `cache/qFL_v2_c20.npy`, the training rows copied unchanged), its registration to the map, and its
  drone-to-drone registrations in the fallback (`p_c16_single.py` / `p_c16_d2d.py` with `C20_TILT=1`, off by
  default; nothing else changes).
- All of C16's frozen parameters (`c16_params.json`: gate, thresholds, tail rule) stay as they are.

## Hypotheses

- **D (descriptive, no ground truth, no test photo):** tolerance curve. On 40 development photos per flight (every
  second of C16's 80, seed 16), registered at the self-label plus an offset uniform in a disc of radius 120 m (seed 20)
  with ±200 m search, the share that passes C16's gate and ±200 m threshold within 50 m of the label, when pitch and
  roll are shifted by δ ∈ {0, 1, 2, 3, 5, 8}° in one random direction per photo (`p_c20_dev.py`). No parameter
  depends on D.
- **H (primary):** C20 is non-inferior to C16 on all four splits (flights 04 and 01, same-area and cross-area): verdict
  "non-inferior (5-point margin)" or "C20 better" under the rule of `c20_compare.py` (exact two-sided McNemar
  p < 0.05 decides better/worse; otherwise the lower end of the 95 % paired bootstrap interval of the R@100 difference,
  10,000 resamples, seed 20, must be above −5 points).
- Reported with H: R@100, R@50, median error, false accepts (accepted with error ≥ 100 m) for both systems.

## Evaluation (run once, `qR.sh`)

Flight 04 then flight 01; each split: `p_c16_single.py` (`TAG=p_c20_single`), then its fallback `p_c16_d2d.py`
(two hops, as in C16); then `c20_compare.py 04 01` → `c20_results.json`.

## Smoke test

After this commit, `p_c20_dev.py` with `LIMIT=1` and `p_c16_single.py` with `C20_TILT=1 LIMIT=1` on flight 04 check
that the code runs. Their outputs (tagged `_lim1`) are deleted without being read.

## Known limitations

- σ = 2° is one scenario; D gives the shape of the dependence without ground truth, H tests one point.
- The error is white (independent per photo). A real unaided filter has slowly varying (correlated) errors; for single-
  photo localization only the error of each photo matters, so this choice does not change what is tested.
- Flights 04 and 01 are not blind: their C16 results are known.

## Run log (not an amendment)

- 2026-12-10, ~14:40 UTC, after commit f1e5382: smoke test `p_c20_dev.py` LIMIT=1 (flight 04) and, after building
  `cache/q04_v2_c20.npy` (part of the run, no ground truth), `p_c16_single.py` with `C20_TILT=1 LIMIT=1`; both ran,
  outputs deleted unread. Evaluation queued in `qR.sh` (lane A) at 14:45 UTC, to start after C19 finishes.

- 2026-12-10 ~20:15 UTC: the session's worker restarted and killed the queue. Finished steps were kept (each writes its output only on completion). Two runs that were cut off mid-way (C20 single 01 same; C21 filter 04) had written no output and were restarted from scratch at 01:47 UTC on 2026-12-11 with the same seeds and settings; their partial logs were kept as `*.interrupted.log` and not used.
- 2026-12-11 ~06:48 UTC: evaluation finished (`c20_results.json`). H fails: non-inferior on both same-area splits, inconclusive on both cross-area splits (lower CI ends −6.1 and −7.3), one false accept (flight 04 cross-area, photo 733, 108 m via the fallback). Outputs archived in `prototypes/proto/c20/`.
