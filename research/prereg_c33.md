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

All times UTC, 2026-12-23. Registered in commit b55cda9. The 12 parts (4 of flight 03, 8 of flight 04) ran from 11:23 to 12:47 without an error.

- **Deviation.** They were started before the last step of C31 had ended, because that step used one of the four cores, and with three processes instead of four. Nothing else was changed, and no
  number depends on the time a run takes.
- Scored once, at 12:48. Files: `prototypes/proto/c33/c33_results.json` and `c24_eval_visloc_{03,04}_c33_token_part*.json`.

## Results

Photos within 100 m:

| flight | split | photos | ContinuLoc + GIM (published) | ours, (a) their positions | ours, (b) north reversed | ours, (c) logged GPS | median to (b) |
|---|---|---|---|---|---|---|---|
| 03 | same-area | 149 | 99.33% | 149, 100% [97.6, 100] | 149 | 149 | 1.6 m |
| 03 | cross-area | 150 | 98.00% | 149, 99.3% [96.3, 100] | 149 | 149 | 1.4 m |
| 04 | same-area | 145 | 88.03% | 132, 91.0% [85.2, 95.1] | 144 | 144 | 1.8 m |
| 04 | cross-area | 145 | 81.12% | 127, 87.6% [81.1, 92.5] | 145 | 145 | 2.1 m |

- **H1 holds**: +0.7 points, two standard errors 1.3.
- **H2 holds**: +3.0 (7.2) and +6.5 (8.5) points. Flight 04 is a development flight: the search was chosen on every 12th of its photos.
- **H3 holds**: 289 of 290 photos are within 100 m of (b) and 259 of (a).
- None of the comparisons shows that our system is better: every difference is within two standard errors, and ContinuLoc was trained and tested on positions with the sign error.
- The fixed threshold of 220 inliers verifies 57.0%, 70.7%, 51.0% and 46.9% of the photos, none of them wrong.
- **After the fact.** The sign error predicts which 12 and 18 positions of flight 04 are more than 100 m off. Our answers miss exactly these 30 and one more, 04_0535, which is 1.2 km from its GPS position
  and not verified.
