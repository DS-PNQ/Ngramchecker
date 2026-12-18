# Pre-registration: C17, heading search instead of the logged yaw

Written and committed on 2026-12-09, before any C17 development or evaluation run. The commit that adds this file is
its timestamp; the scripts it names are committed with it, in `research/prototypes/proto/`. After that commit,
nothing below changes. If a bug is found later, the fix and the results before and after it are both reported, as
amendments below.

One step started before this commit: extracting the rotation-search query descriptors (`q_rot_fl.py`, flights 04
and 01). It reads photos and logged pitch, roll and height, makes no decision and reads no label or position.

## Why

Every system so far (C8–C16) orthorectifies each test photo with its logged yaw plus a mount offset calibrated on
24 known-position frames. An external critique (section 1.1) pointed out that this makes the method 2-DoF: the
heading is given, only the position is searched. Yaw is the weakest attitude angle on a small UAV without GNSS: a
magnetometer is disturbed by motors, power lines and metal, and an INS heading drifts once GNSS aiding is lost.
Pitch and roll are observable from gravity and the height from the barometer, so those stay.

C17 asks: how much of C16's single-photo result survives when the test photo's yaw is not read at all?

## What is known when this is written

- C16's results on flights 04 and 01, both splits, are known (they are in the paper): flight 04 same-area 100%,
  cross-area 89.9%; flight 01 same-area and cross-area near 60%. C17's results are not known.
- Nothing has been run with an unknown heading on any flight.
- C16's frozen parameters (`c16_params.json`) and development photos are reused; flight 04 is not blind, flight 01
  was blind only for C16.

## Hypothesis

H (C17): without the test photo's yaw, single-photo R@100 (map stage + fallback) on flight 04 stays within
5 percentage points of C16 with the yaw, with no false accepts. This is a robustness claim, not a claim to beat C16:
C16 is given information C17 must estimate, so C17 is expected to be no better.

## Method

Fixed by `c17.py`, `q_rot_fl.py`, `p_c17_dev.py`, `c17_freeze.py`, `p_c17_single.py`, `p_c17_d2d.py` and
`c17_compare.py`.

**What a test photo may use:** its image, logged pitch and roll (IMU), logged height (barometer). Its logged yaw is
read only to score the estimated heading after the fact.

**What stays as in C16:** the camera calibration (field of view, lever arm), the map grid and its descriptors, the
self-labels of training photos and the retrieval adapter trained on them (with the training photos' logged yaw),
the matcher, rendering and RANSAC, 10 candidates per pass, passes at ±200 m then ±280 m, the fallback with label
propagation (`HOPS=2`) between training photos (with their logged yaw), and C16's per-flight geometric gate.
Training photos and the sequential system that labels them keep their logged yaw; they play the role of
ContinuLoc's posed training images. This is a stated limitation.

**Changed:**

1. **Heading hypotheses:** 12, at 0°, 30°, …, 330°. The nearest is at most 15° from the true heading.
2. **Query descriptors:** the V2 recipe (ViT-S, crops of side 250, 280 and 320 m, averaged) computed once per
   hypothesis (`cache/q{FL}_rot12.npy`).
3. **Retrieval:** every map cell is scored with each hypothesis (adapter applied to each); a place scores the best of
   its 12. The 10 best places (at least 400 m apart) each contribute their 3 best hypotheses; these (place, heading)
   pairs are ranked by score and the first 10 are the candidates of a pass. The registration budget is therefore
   C16's (10 per pass), plus a confirmation registration (below) only when stage 1 passes. The retrieval-only answer
   is the top pair's place, with the lever arm at the top pair's heading.
4. **Two-stage verification of a candidate (map):**
   - Stage 1: the photo warped with the hypothesis heading is registered to the window at ±r. The gate is C16's
     flight gate with its rotation bound widened by 15° (half the hypothesis spacing); the gated inlier count must
     reach the threshold.
   - Heading correction: the measured rotation obeys rot ≈ s·(h_hypothesis − h_true); the corrected heading is
     h_hypothesis − s·rot. The sign s is measured on development photos (D1 below); if fewer than 10 registrations
     qualify, s = −1 (the sign derived from the warp geometry).
   - Stage 2: the photo re-warped with the corrected heading is registered at ±100 m around the stage-1 position,
     with C16's gate unchanged; the gated count must reach the same threshold.
   - Accepted when both stages pass. Position and heading come from stage 2 (the heading corrected once more by the
     stage-2 rotation). Stage 2 replaces C16's refinement step, which also searched ±100 m.
5. **Fallback (photo to photo):** the 5 training photos most similar to the test photo, by the best of its 12
   hypothesis descriptors; the best hypothesis for that pair is the heading tried. Same two stages: stage 1 with
   C15's fallback gate widened by 15° (rotation 30°, scale 0.85–1.18), stage 2 at the corrected heading with that
   gate unchanged (rotation 15°). The accepted pair with the largest stage-2 count wins.
6. **Thresholds:** the null statistic of a two-stage check is the smaller of its two gated counts (0 if stage 2
   did not run). For each flight, radius and the fallback, the threshold is C16's procedure (`c16.tail_threshold`,
   the flight's frozen C16 tail model, the same levels α/20 for the map and α/5 for the fallback with α = 0.01, the
   same pooling and the same fallbacks of C16's amendments 1 and 2) applied to the C17 null, and then the larger of
   that and C16's frozen threshold. C17 is never looser than C16. Label propagation in the fallback uses the same
   threshold.

## Development data (`p_c17_dev.py`, flights 04 and 01)

Ground-truth-free and test-photo-free: C16's 80 development photos per flight (training photos in both splits,
drawn with seed 16; labels are self-labels). The logged yaw of these training photos is the heading reference.

- **D1, tolerance and sign:** 40 photos (every second one). One window at the label plus a uniform offset within
  120 m, searched at ±200 m, with the photo warped at logged heading + δ, δ ∈ {−60, −45, −30, −15, 0, 15, 30,
  45, 60, 90, 180}°. Reported: the share with at least 40 inliers within the scale gate and within 50 m of the label,
  per δ. The sign uses the registrations with 0 < |δ| ≤ 45°, at least 30 inliers and within 50 m: s = sign of the
  median of rot/δ, pooled over both flights at freezing (each flight's collection uses its own D1 sign for stage 2).
- **Positives:** the same 40 photos, both radii: a two-stage check at the label plus an offset within 0.6 r, at the
  best hypothesis of the label's cell (raw descriptors, no adapter). Reported, not used to set anything.
- **Map null:** all 80 photos, both radii: the 3 best look-alike places (best-of-12 raw score, peaks at least 400 m
  apart, at least r + 600 m from the label), each at its 2 best hypotheses: a two-stage check, recorded raw (stage 2
  runs whenever stage 1 passes the widened gate, whatever its count).
- **Fallback null:** all 80 photos against their 4 most similar pool photos (best-of-12 similarity) whose labels are
  at least 1 km away, at the best hypothesis for the pair: a two-stage check, recorded raw.
- **Heading retrieval diagnostic:** for all 80 photos, the rank of the hypothesis nearest the logged heading among
  the 12, at the label's cell.
- **Freezing:** `c17_freeze.py 04 01` writes `c17_params.json`, committed before the evaluation.

## Evaluation (run once)

- **C17 on flights 04 (primary) and 01 (secondary), both splits** (same-area: k mod 5 = 2; cross-area: the last
  20%): `p_c17_single.py`, then `p_c17_d2d.py` on its unverified photos. Order: 04 same, 04 cross, 01 same, 01 cross.
- **Comparison (`c17_compare.py`):** against C16's reported per-photo results, paired on the same photos.
  - Exact two-sided McNemar on R@100: p < 0.05 gives "C17 worse" or "C17 better".
  - Otherwise, the 95% paired bootstrap interval of R@100(C17) − R@100(C16) (10,000 resamples, seed 17): a lower
    end above −5 points gives "non-inferior (5-point margin)", else "inconclusive".
  - Also reported: R@50, R@25, R@10, median error of the successes, share accepted (map and fallback), false
    accepts (accepted but more than 100 m from the truth), registrations, retrieval-only top-1 R@100, the share of
    test photos whose top retrieval pair has a heading within 15° of the logged one, and the heading error of
    accepted photos (median, 95th percentile, maximum).
  - Flight 04: ContinuLoc+GIM by the two-sample standard-error rule, as before.
- **Reading H:** H holds if flight 04 is "non-inferior" on both splits with no false accepts. Flight 01 is
  reported the same way. Every flight and split is reported, including losses. If H holds, the paper says the
  single-photo stage no longer needs the logged yaw (training photos still do); if not, it reports the measured
  cost of not knowing the yaw.

## Known limitations

- Training photos, their self-labels and the sequential filter still use logged yaw. Only the test photo is
  yaw-free.
- Pitch, roll and height are still logged values; the camera calibration (field of view, lever arm) is C15's.
- One seed, CPU only. The 5-point margin is a judgement made now, not derived from a power analysis; with about 150
  photos per split, one photo is 0.7 points.
- Flight 04 is not blind for the pipeline as a whole; C17 itself has not been run on it.

### Amendment 1

Added on 2026-12-09, after a two-photo smoke test of `p_c17_dev.py` on flight 04 (training photos only) and before
any development record was collected. That smoke test is the only C17 output seen; it is discarded.

What it showed, on one photo: the matcher registered the photo at the label with 260–310 inliers at every heading
offset from −30° to +60° (δ = −60°, −45° and 90° returned no model; 180° gave 3 inliers), and the measured
rotation followed rot ≈ −δ (the sign derived from the warp). The positive check of the second photo failed only
because its best hypothesis was 35° off and the stage-1 gate (C16's rotation bound + 15° = 24.4°) rejected a
rotation of about 35°. Rule 4's stage-1 gate assumed the matcher tolerates little more than half the hypothesis
spacing; it tolerates much more, and the retrieval's best hypothesis is often a neighbour of the nearest one. A gate
narrower than the matcher's tolerance discards correct registrations without protecting against wrong ones, which
the threshold and stage 2 do. So, decided now and applied mechanically at freezing:

1. **Tolerance τ (from D1, pooled over both flights and both signs):** the largest δ in {15, 30, 45, 60, 90} at
   which the D1 success share is at least 90% of the share at δ = 0 (15 if none).
2. **Stage-1 rotation bound:** C16's flight rotation bound + τ for the map (C15's 15° + τ for the fallback),
   replacing "+ 15°".
3. **Hypotheses per place:** the smallest m in {1, 2, 3} such that, for at least 95% of the 160 development photos,
   one of the m best hypotheses at the label's cell (raw descriptors) is within τ of the logged heading; 3 if none.
   The candidates of a pass are then the first 10 (place, heading) pairs from the 10 best places with m hypotheses
   each (with m = 1 this is C16's candidate list, one heading per place).
4. **Development collection:** stage 2 runs whenever stage 1 has at least 8 inliers within the scale gate, whatever
   its rotation, so that the null statistic can be computed for the frozen stage-1 gate afterwards. The full
   hypothesis order at the label's cell is recorded for rule 3.

Nothing else changes: thresholds (rule 6), the sign rule, the evaluation and the verdict rule are as above.

## Run log (not an amendment)

- 2026-12-09 19:28 UTC: frozen parameters committed (`c17/c17_params.json`), evaluation started with `qN.sh`.
- About 20:10 UTC: the container was restarted, which killed the run. Completed by then: flight 04 same-area map
  stage. Interrupted: flight 04 same-area fallback and flight 04 cross-area map stage. No result had been compared
  with C16 and nothing was changed. `qN_resume.sh` reran every interrupted step from its start, with the same
  scripts and the same frozen parameters, skipping only steps whose final output already existed. The steps are
  deterministic, so this is the same single evaluation.
- 2026-12-10 01:22 UTC: evaluation finished (flight 01 cross-area last); `c17_compare.py 04 01` wrote
  `c17_results.json`. Results are reported in the paper (Section 6.7, Table 9) and the report (section 14).
- Correction of a description, found while writing up (no rule depends on it): "What is known when this is written" says C16's
  flight 01 results are "near 60%" on both splits. That holds for the cross-area split (60.4%); the same-area split
  is 74.8%.
- 2026-12-18 (after the fact): in a full re-run on 2× T4 (`notebooks/runs/full_rerun_2026-12-17.md`), photo 743 of flight 01 (accepted at exactly the 40-inlier threshold here) was not accepted, so the re-run has no false accept. The pre-registered result is unchanged.
