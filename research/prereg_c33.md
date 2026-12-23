# C33: our single-photo system on ContinuLoc's released test photos (pre-registration)

Written on 2026-12-23 and committed before any of the new photos is run.

## Why

Until now ContinuLoc's results on UAV-VisLoc flights 03 and 04 were compared with ours on stand-in test sets of the same size,
because its code and splits were not public when we built ours. Both are public now (https://github.com/ZhouWeikun/ContinuLoc,
https://huggingface.co/datasets/wk666/ContinuScenes). What we found when checking them is in `continuloc_check.md`. The stored answers of
C24 already cover all 150 cross-area photos of flight 03, and 38 of its 149 same-area photos. This round runs the rest.

## What is known already (after the fact, not part of this registration)

- Flight 03, cross-area, their 150 photos: C24's stored answers put 149 within 100 m of their published position; ContinuLoc with GIM
  reports 98.00% (147 of 150). Of the 38 same-area photos already answered, all 38.
- The published positions of flights 03 and 04 have the wrong sign in their north correction (`continuloc_check.md`). If that is their only
  error, 12 of the 145 same-area and 18 of the 145 cross-area positions of flight 04 are more than 100 m off.
- Flight 04 is a development flight of C24: its search was chosen on 62 photos of flight 04 (and on flight 01), so its answers there are not a held-out test. An
  evaluation of C24 on flight 04 was started on 2026-12-22 and stopped after 14 photos without writing an answer; its log shows only how
  many photos were verified.

## System

C24 as frozen (`c24_params.json`, commit of `prereg_c24.md`), unchanged: DINOv2 token search with the logged height, pitch and roll and no heading,
ten candidates, two-stage SuperPoint + LightGlue registration, fixed threshold of 220 inliers for "verified", an answer for every photo.
`p_c33.py` only changes the list of photos.

## Photos

Test photos of the profile that ContinuLoc's released models use (`quality_edge_scale`): flight 03 149 same-area and 150 cross-area, flight 04
145 and 145. New runs: 111 photos of flight 03 and 261 of flight 04. The paper's own counts for flight 04 are 142 and 143, so the released
list differs from the paper's by a few photos there.

## Measures

Distance from the ground point under the image centre (ours is converted with the logged height, pitch and roll) to
(a) their published position, (b) the published position with the north correction reversed; and from our usual camera position to
(c) the logged GPS position. Recall within 100, 50, 25 and 10 m, median, median of the photos within 100 m, exact 95% intervals.

## Hypotheses

Measured as ContinuLoc measures, against (a), with the rule of the earlier rounds: "no worse" means that our recall within 100 m is not more
than two standard errors of the difference below theirs. Their per-photo results are not published, so no paired test is possible.

- **H1.** Flight 03, same-area, all 149 photos: no worse than ContinuLoc with GIM (99.33%, 148 of 149).
- **H2.** Flight 04, both splits: no worse than ContinuLoc with GIM (88.03%, 125 of 142, and 81.12%, 116 of 143). Development flight, see above.
- **H3.** Flight 04: over both splits more photos are within 100 m of (b) than of (a). This tests the sign finding on answers that were not used to find it.

ContinuLoc was trained on 80% of the photos of each flight with these positions and is tested against positions of the same kind. A label error
therefore lowers its numbers too, and reversing it may raise them. Only its published numbers are available, so (b) and (c) are reported for our
answers alone and not set against ContinuLoc.

## Order and scoring

Starts when the last run of C31 is finished, flight 03 first, four processes. Scored once with `continuloc_splits.py c33` when all 372 photos are
complete. Logs are not read before that, except for progress.

## Run log
