# Pre-registration: C22, in-flight camera self-calibration without positioned photos

Written and committed on 2026-12-10, before any C22 run. The commit that adds this file is its timestamp; the
scripts it names are committed with it, in `research/prototypes/proto/`. After that commit, nothing below changes.
If a bug is found later, the fix and the results before and after it are both reported, as amendments below.

## Why

Every system in the paper uses a camera calibration (yaw mount offset, field of view, photo-centre lever) estimated
from 24 photos registered at their GROUND-TRUTH positions (`p_v2_prep*.py`). A GNSS-denied drone has no such
photos. Flights 06 and 10 were dropped because an earlier calibration attempt failed on them, which selects the
flights the method works on. C22 calibrates from the system's own fixes: each photo is placed by retrieval over the
whole map, without any position.

## What is known when this is written

- The GT calibrations of flights 03, 01 and 04 (offset 354.98° / 351.79° / 359.22°, field of view 52.06° / 50.51° /
  52.38°).
- Flights 06 and 10: an earlier DINO-based calibration failed (06: effective field of view about 22°, 3 of 12 frames
  aligned; 10: about 7 dense matches, the map is about 5 years newer than the flight). Their logged heights (about
  838 m and 772 m) look like heights above sea level, so the logged height overstates the height above ground and the
  field of view found will be an effective one that absorbs the ratio.
- No C22 record exists.

## The procedure (`p_c22_selfcal.py`; no lat/lon read)

- Self-fix of a photo at a calibration (offset o, field of view f): ViT-S query descriptor at heading yaw + o and
  field of view f (280 m, as C15's), cosine similarity to the 280 m / 80 m map grid, top-3 peaks at least 400 m
  apart, SuperPoint + LightGlue registration within ±200 m of each peak. CONFIDENT: ≥ 60 inliers, |rot| ≤ 30°,
  scale 0.7–1.4. The confident peak with the most inliers is the self-fix.
- Stage 1: 12 evenly spaced photos × o ∈ {0, 90, 180, 270}° × f ∈ {20, 25, 30, 36, 43, 52, 62, 75}°; the setting with
  the most confident photos wins (ties: higher median inliers, then the earlier setting).
- Stage 2: 24 evenly spaced photos, two update rounds as in the GT procedure (o += median rot,
  tan(f′/2) = median scale · tan(f/2); the update is the identity tan(arctan x) = x, checked in Lean), then a final
  pass that records the self-fixes.
- The lever is not estimated (set to 0): it needs a positioned reference.
- Flights: 03, 01, 04 (to compare with GT calibration) and 06, 10 (`fine.ROOTS` gains them).

## Hypotheses (`c22_score.py`, run after every calibration exists)

- **H1 (primary):** on each of flights 03, 01 and 04, |offset − GT offset| ≤ 3° and the footprint ratio
  tan(f/2) / tan(f_GT/2) is within 2.5 % of 1.
- **H2 (secondary):** on each of flights 06 and 10, at least 6 of the 24 photos are confidently self-fixed, and at
  least 90 % of the self-fixes are within 50 m of the logged position.
- Reported: the stage-1 grid, the rounds, the self-fix errors on all five flights.

## What this does not test

It does not run the full localization pipeline on 06 and 10 (that needs the self-labelling filter run, null
calibration and descriptors, which in turn assume the calibration). If H2 holds, that is the next step; if it fails,
06 and 10 stay outside the paper's evaluation and the selection is stated as such.

## Smoke test

After this commit, `p_c22_selfcal.py` with `LIMIT=1` on flight 04 checks that the code runs; its output
(`c22_selfcal_04_lim1.json`) is deleted without being read.

## Known limitations

- Retrieval over the whole map with a wrong field of view may fail everywhere; then the grid has no confident setting
  and the calibration is the first setting by the tie rule. That is reported as a failure.
- The mount offset is searched in 90° steps; registration tolerates the remaining error only up to its rotation
  range (the gate allows 30°, SuperPoint itself is not rotation-invariant).
- Flights 03, 01 and 04 are not blind: their GT calibrations are known.

## Run log (not an amendment)

- 2026-12-10, ~14:45 UTC, after commit f1e5382: smoke test `p_c22_selfcal.py` LIMIT=1 (flight 04) ran; output deleted
  unread. Runs queued in `qR.sh` (lane A, after C20) at 14:45 UTC.

- 2026-12-10 ~20:15 UTC: the session's worker restarted and killed the queue. Finished steps were kept (each writes its output only on completion). Two runs that were cut off mid-way (C20 single 01 same; C21 filter 04) had written no output and were restarted from scratch at 01:47 UTC on 2026-12-11 with the same seeds and settings; their partial logs were kept as `*.interrupted.log` and not used.
- 2026-12-11 ~08:35 UTC: flight 03 finished. Lane B (C21) was idle, so flight 10 was started in parallel with the same command (`FL=10 THREADS=2 p_c22_selfcal.py`); the queue skips flights whose output exists. Nothing else changed.
- 2026-12-11: flights 01 and 10 finished; flight 06 started in the idle lane the same way (log `c22_selfcal_06.par.log`). If the queue reaches 06 before it finishes, the queue's duplicate run is stopped.
- 2026-12-11 ~10:06 UTC: the queue reached flight 06 while the parallel run was in progress; its duplicate run was stopped (log kept as `c22_selfcal_06.dup_killed.log`). The queue then ran `c22_score.py` without flight 06, and that partial output was seen. Per-flight results are fixed once written, so this changes nothing; `c22_score.py` is re-run once the parallel flight 06 run finishes, and that is the reported result.
- 2026-12-11 ~10:30 UTC: flight 06 finished; `c22_score.py` re-run with all five flights. H1 fails (03 and 04 agree; 01: Δoffset −3.8°, ratio 0.979, no confident photo in the final pass). H2 fails (06: 11 confident, 7 within 50 m; 10: no confident photo at any grid setting). Outputs archived in `prototypes/proto/c22/`.
- 2026-12-18 (after the fact, not part of the pre-registered test): a full re-run on 2× T4 (`notebooks/runs/full_rerun_2026-12-17.md`) found 4 confident photos on flight 01 and agreement with GT (Δoffset −1.0°), so H1 holds in that re-run. The pre-registered result stays "H1 fails"; the paper reports the outcome on flight 01 as on the edge.
- 2026-12-22, after the fact: the four confident self-fixes of flight 06 that lie 340 to 372 m from the logged positions (rows 104, 119, 149, 164, counted from 0) are not
  wrong places. In rows 98 to 183 UAV-VisLoc's table is out of step with the photos by six rows (`prereg_c26.md`, run log; `prototypes/proto/c26_labels.py`).
  Against the position six rows further on they are 27, 18, 84 and 22 m off, so 10 of the 11 self-fixes lie within 50 m (90.9%), and flight 06 meets its part
  of H2. H2 still fails, because of flight 10. The scoring of 2026-12-11 stays the result.
