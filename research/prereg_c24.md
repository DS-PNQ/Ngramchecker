# Pre-registration: C24, zero-shot localization on a second dataset

Written and committed on 2026-12-22, before any run on the AirLock+ test flights or on UAV-VisLoc flight 03. The commit
that adds this file is its timestamp; the scripts it names are committed with it, in `research/prototypes/proto/`. After
that commit nothing below changes. If a bug is found later, the fix and the results before and after it are both
reported, as amendments below.

## Why

Two gaps in the paper:

- **One dataset.** Every result (C8–C22) is on UAV-VisLoc.
- **Retrieval needs the flight.** C15–C17 train a small adapter on each flight's own photos, labelled by the sequential
  system with logged headings. Without the adapter and without the heading, the frozen global descriptor puts the right
  place among its first ten for 56% (flight 04) and 42% (flight 01) of the photos. That is not a zero-shot system.

C24 removes both the adapter and the heading and replaces the retrieval step. It asks whether one photo, its height and
its attitude are enough to find and verify a position on a map of 43 km² that no part of the system has seen.

## What is known when this is written

**The search was chosen on flights 04 and 01 with their ground truth.** About ten variants were compared on every 12th to
36th photo: DINOv2 and DINOv3 global features, VLAD with 64 centres, both followed by a displacement vote over patch
tokens, raw against differential tokens, neighbourhood consensus, and an exhaustive search over the whole map with a
280 m crop (12 headings) or the whole photo (12 or 24 headings). The exhaustive search with the 280 m crop was kept.
Right place (within 160 m) at rank 1 / among the first ten: flight 04 95% / 97% (62 photos), flight 01 71% / 78%
(69 photos); the frozen global descriptor of C17: 47% / 56% and 20% / 42%. Numbers of C24 on flights 04 and 01 are
therefore development numbers, whatever the split.

**Registration at the first two pairs** was tried with a search radius of 100 m and 200 m on nine photos of those
flights; the statistic below was at least as large with 100 m in every case, so 100 m is used.

**Mirrored photos** (see "Threshold") were registered on four photos of each of those flights, 80 pairs: three reached 8
inliers in stage 1 (10, 12 and 16), two of them at the photo's own place on the map; none reached 12 in both stages. The
same photos, not mirrored, at 63 wrong places: none reached 8.

**Flight 03** was C15's development flight. C24's search has never been run on it.

**AirLock+** (Deng, Case and Sentis, WACV 2026; CC BY 4.0): the durations, altitudes, camera calibration and file formats
of all seven flights have been read. Four frames of flight 1007 have been looked at, and the scripts were tested on that
flight, with its ground truth: with θ = 40, all 19 frames were verified within 15 m (median 8.3 m), and none of 40 pairs of
mirrored frames reached 8 inliers. It is the development flight and is not in the test set. No image of any other flight
and no image of the map has been looked at, and nothing has been run on the other flights.

## Method

`tokenfield.py`, `c24_data.py`, `airlock.py`, `p_c24.py`, `c24_freeze.py`, `c24_score.py`; `fastnms.py` is SuperPoint's
non-maximum suppression with the same output, bit for bit, in less time. Nothing is trained. Inputs of a
test photo: the image, the camera's intrinsics, the logged height, the logged pitch and roll (AirLock+ has none: nadir is
assumed). Not used: heading, time, neighbouring photos, any position.

1. **Map as a raster of differential tokens.** Frozen DINOv2 ViT-S/14 patch tokens of 280 m tiles every 140 m, the central
   8 × 8 tokens of each tile kept: one token per 17.5 m. Tokens are L2-normalised, replaced by their signed central
   differences along both axes (the differential token field of TokenGeo, arXiv:2612.25006), projected on the 192 leading
   principal axes of the map's own tokens and normalised.
2. **Search.** The 280 m north-up crop of the photo (16 × 16 tokens) is slid over the whole raster at 12 headings. The score
   of a place is the mean over the crop's tokens of the best cosine similarity within one token of its position. The ten
   best places at least 400 m apart, each at its best heading, are the candidates.
3. **Verification.** C17's two-stage registration (SuperPoint + LightGlue, similarity by RANSAC): stage 1 within ±100 m of
   the candidate, stage 2 re-rendered at the corrected heading. The gates are C15's generic ones (scale 0.85–1.18,
   rotation 15°, 30° in stage 1), because C16's per-flight gates need labels. Candidates are tried in order; the first
   whose two inlier counts both reach θ is the answer, **verified**.
4. **No candidate verified:** the stage-1 position with the most gated inliers (at least 8) is the answer, or, if there is
   none, the first candidate's place. The answer is marked **unverified**.

## Threshold: mirrored photos as decoys

C16–C18 estimated the null from photos registered at places known to be wrong, which needs labels. A photo flipped
left to right shows a scene that exists nowhere, so every registration of it is wrong by construction and no label is
needed. This is the target–decoy method of protein identification (Elias and Gygi, Nature Methods 2007), where reversed
sequences are searched against the same database to count false matches.

- Development photos: AirLock+, the frames at 10, 40, 70, … s of the test flights, 5 s away from the nearest test frame;
  UAV-VisLoc, every 36th photo from photo 3 that is in neither test split. Mirrored, with the sign of the roll reversed.
  This gives 79 and 44 photos.
- Each goes through steps 1–3 with all ten candidates and no θ. The statistic of a registration is the smaller of its two
  gated inlier counts, 0 if a stage fails.
- One θ per dataset, from the counts of its flights together, by C16's tail rule at α = 0.01 per photo, 0.001 per
  candidate: exponential tail with 95% bounds, floor 30; with fewer than five passes, C15's rule max(40, 2 × the largest).

A mirrored photo can still match along an axis of symmetry, such as a straight road, at its own place. The same happens
with reversed sequences that contain approximate palindromes (Glidden-Handgis and Wheeler, Bioinformatics Advances 2024).
It raises the null's counts, so it can only make θ larger.

## Data

| set | flights | test photos | role |
|---|---|---|---|
| AirLock+ | 1001, 1003, 1004, 1006 (397–452 m above take-off) | a frame every 10 s from 5 s: 69, 68, 47, 52 = 236 | **test** |
| AirLock+ | 1007 (350–413 m) | same rule | development, reported apart |
| AirLock+ | 1002, 1005 (118–156 m) | none | outside the design: the photo is smaller than the 280 m crop |
| UAV-VisLoc | 03 | C15's same-area and cross-area splits | **test** |
| UAV-VisLoc | 04, 01 | the two splits of C15–C17 | development, reported apart |

The AirLock+ map is the dataset's own Mapbox image, resampled to 0.8 m. On UAV-VisLoc the camera calibration of C15–C17
(field of view and lever arm, from 24 photos with known positions) is kept, so that the comparison with them isolates the
search; on AirLock+ the published calibration is used and no position enters anywhere.

**Baseline A0 (AirLock+):** C17's retrieval as it is without labels to train the adapter: whitened global features of the same
frozen network, 280 m tiles every 80 m, crops of 250, 280 and 320 m, the same 12 headings, ten places at least 400 m apart.

## Hypotheses

Success means within 100 m of the true position.

- **H1 (transfer).** On the four AirLock+ test flights together, the 95% block-bootstrap interval (blocks of 60 s within a
  flight) of the success rate lies above 80%, and at most 1% of the photos are verified at a wrong place. 80% is what C17
  reaches on average over the two splits of flight 04 (95.3% and 64.9%) with an adapter trained on that flight.
- **H2 (the search).** On the same photos, C24's success rate is higher than the share of photos for which A0 has the right
  place (within 160 m) among its ten candidates, which is the most any verification could reach with A0. Criterion: the 95%
  block-bootstrap interval of the paired difference lies above 0.
- **H3 (the decoys).** On the development photos of AirLock+, registered once mirrored and once as they are: a real photo at
  a place that shares no ground with it (more than 600 m away) passes stage 1 at most one percentage point more often than a
  mirrored photo (upper 95% bootstrap bound), and no such pair reaches θ.
- **H4 (no loss on UAV-VisLoc).** On both splits of flight 03, C24 is non-inferior to C15 with its fallback (C17's rule: lower
  end of the paired 95% interval above −5 percentage points) and verifies no photo at a wrong place. C15 has the logged
  heading, an adapter trained on the flight, and neighbouring photos; C24 has none of them.

**S1, a label-free estimate of the false share.** The AirLock+ test photos are run once more, mirrored, with the frozen θ. If T
photos and D mirrored photos are verified, (D + 1) / T estimates the share of wrong answers among the verified ones
without a single label (He et al., Null-free FDR control using decoy permutations; the +1 makes it conservative). It is
reported beside the true share. No hypothesis; it runs last.

Also reported, without a hypothesis: per-flight results, median errors, the share verified, H3's comparison on UAV-VisLoc,
flights 04 and 01 against C16, C17 and ContinuLoc with GIM (two-standard-error rule), and flight 03 against ContinuLoc.

## Order

```
DATA=airlock:F p_c24.py null       (F = 1001, 1003, 1004, 1006)
c24_freeze.py airlock 1001 1003 1004 1006
DATA=airlock:F p_c24.py eval       DATA=airlock:F ARM=global p_c24.py pairs       DATA=airlock:F p_c24.py control
DATA=visloc:F p_c24.py null        (F = 03, 04, 01)
c24_freeze.py visloc 03 04 01
DATA=visloc:F p_c24.py eval        DATA=visloc:F p_c24.py control
DATA=airlock:F p_c24.py decoy
c24_score.py
```

Each run is made once; `p_c24.py` refuses to overwrite. The scoring script is the only one that reads positions. H1 and H2
are scored when the AirLock+ runs are complete, H4 when flight 03 is; the result is the first complete one.

## Amendments and run log

All times are UTC, 2026-12-22. The runs' own log is `research/prototypes/proto/c24/progress.txt`.

- 04:37 start, two processes of two threads each. 05:11: the machine has four cores and one thread per process turned out to be
  as fast as two, so the remaining runs use four processes of one thread, and long runs are split into parts (`PART=i/n`, which
  takes every n-th photo). Order, scripts, thresholds and photos are unchanged. The two mirrored-photo runs in progress at
  that moment were left to finish.
- 05:17 threshold for AirLock+ frozen from 79 mirrored development photos (790 registrations): 22 pass both stages, the
  largest count is 50, and C16's exponential tail rule gives a threshold of 80. The frozen file is
  `research/prototypes/proto/c24/c24_params.json`; it was committed before any test photo was scored.
- 06:18 AirLock+ main runs complete (236 test photos, the baseline A0). **First scoring, 06:18**, on the complete AirLock+ runs
  only; nothing of UAV-VisLoc or of the flipped test photos existed yet.
  - **H1 holds.** All 236 photos are placed within 100 m and all are verified, none at a wrong place (allowed: 2). The bootstrap
    interval is 100-100%, which only says that nothing failed; taking the 41 one-minute blocks as the independent units, 41 of 41
    gives a one-sided 95% lower bound of 93%. Median error 10.9 m; per flight 10.7, 12.3, 13.0 and 7.7 m.
  - **H2 holds.** The token search has the right place first for all 236 photos. A0 has it first for 50.4% and among ten for 66.5%.
    The paired difference between C24's success rate and the latter is 33.5 points, 95% interval 23.7 to 43.9.
  - After the fact (`c24_after.py`): the smallest count of a verified photo is 80, the threshold itself; the 5th percentile is 132.
    14 photos are off by more than 35 m, 11 of them on flight 1004. Every one is displaced along the camera's forward axis
    (35 to 86 m) and at most 6 m sideways. AirLock+ logs no attitude and C24 assumes a level camera; a gimbal tilted 5 to 11
    degrees forward gives this error, a wrong match does not. Sideways, the median error over all photos is 2.3 m.
- 06:21 two runs in progress (control on flights 1001 and 1006) were killed because the machine ran out of memory: extra
  development runs for a later round had been started next to them. They had written nothing. The driver stopped after the runs
  that were still in progress (07:20), and a third part of it (07:20) started the two runs again and went on with the same runs
  in the same order. It uses three or four processes, as memory allows.
- 07:20 threshold for UAV-VisLoc frozen from 44 mirrored development photos (440 registrations): two pass both stages, with 110
  inliers on flight 03 and 19 on flight 04. Two are too few for the tail model, so C15's rule applies, twice the largest count:
  the threshold is 220. It was committed before any UAV-VisLoc test photo was scored. It is high, so many right answers on
  flight 03 will probably stay unverified; H4 is about the answers, verified or not, and is not affected.
- 07:55 change of order, for time: once flight 03 is complete, a fourth part of the driver runs the controls of UAV-VisLoc and the
  flipped AirLock+ test photos (S1) before the descriptive runs on flights 04 and 01, which come last. Scripts, thresholds and photos
  are unchanged. H4 needs flight 03 only and H3 the AirLock+ controls only, so neither depends on the order.
- 08:21 the control runs on AirLock+ are complete. **Second scoring, 08:21** (H1 and H2 come out unchanged).
  - **H3 holds.** Of the 676 registrations of unflipped development photos at places more than 600 m from the truth, none passes
    stage 1. Of the 790 registrations of the same photos flipped, 3.8% do. The difference is -3.8 points and its upper 95% bound -2.9
    (allowed: +1). At the right place all 79 photos pass, all of them above the threshold of 80.
  - After the fact (`c24_where.py`): the flipped photos register on their own ground. Of their 30 registrations that pass stage 1, 25
    are within 160 m of the photo's true place, four within 230 m, where the two footprints still overlap, and one, with 8 inliers, is
    2.2 km away and fails stage 2. All 22 that pass both stages lie within 210 m. So this null consists of near-symmetric ground,
    and the threshold taken from it is higher than wrong places alone would ask for.
- About 09:45 the machine was stopped, and at 12:44 started again. The one run in progress (flight 03, part 4 of 4, 61 of its 69 photos) had
  written no output and starts again from its beginning at 12:46. A new queue (one process of one thread per job, four at a time) makes all the
  remaining runs in the order of the fourth part of the driver; flights 04 and 01 are cut into eight parts each instead of four, so that
  another stop would cost less.
- 13:23 flight 03 is complete. **Third scoring, 13:25** (the AirLock+ part comes out unchanged).
  - **H4 holds.** Same-area split: 98.1% of 154 photos within 100 m, against 100.0% for C15 with its fallback; difference -1.9 points
    (95% interval -4.5 to 0.0; allowed: a lower end of -5). Cross-area split: 99.4% of 154 against 100.0%, -0.6 points (-1.9 to 0.0). No
    verified photo is at a wrong place on either split. C24 uses no heading, no adapter and no neighbouring photo; C15 uses all three.
  - Median error 5.8 and 4.9 m. As expected at 07:20, the threshold of 220 inliers leaves many right answers unverified: 57.1% and 71.4%
    of the photos are verified, 63 and 43 right answers are not.
  - Against ContinuLoc+GIM (99.33% and 98.00%, trained with the flight's positions): -1.3 and +1.4 points, both within two standard errors.
  - After the fact (`c24_misses.py`): the two splits share photos; 277 different photos were run and three are missed (467, 577 and 632, the
    last in both splits). None of the three has a candidate within 160 m, and all 274 photos with one are placed within 100 m.
- 16:32 the flipped AirLock+ test photos are complete. **Fourth scoring, 16:33** (H1, H2, H3 and H4 come out unchanged).
  - **S1.** None of the 236 flipped photos is verified. The estimate (D + 1) / T is 1/236 = 0.4%, the true share is 0 of 236. The two agree, but
    there was no wrong answer to find, so this is a weak test of the estimate.
  - A zero looked suspicious, because 22 of 790 flipped registrations of the development photos had passed both stages. The reason is in the
    code: with the threshold in place, stage 2 runs only if stage 1 reaches it. 74 of the 2360 registrations (3.1%, on 73 photos) pass stage 1,
    as in development (3.8%), but with at most 53 inliers, and the threshold is 80. The scorer's field `largest_decoy_count` is 0 for that
    reason and says nothing about the largest count; it is not used.
  - The control runs on UAV-VisLoc's 44 development photos (no hypothesis): 0.9% of 440 flipped registrations pass stage 1, none of 352 at wrong
    places, 77.5% of 40 at the right place.
  - After the fact (`c25_on_c24.py`): C25's competition accepts the same 236 photos, none wrong (at most 1.3%), and no flipped photo wins. The count
    of a flipped photo is taken from stage 1 alone, which can only favour it.
- 16:35 the queue was stopped by hand. **The descriptive runs on flights 04 and 01 were not finished**: four of the sixteen parts were in progress.
  No output was written. The logs print a running share of verified photos, and that was seen for the four parts (0.64 after 11 photos, and one
  photo each); nothing was scored. The search was chosen on these two flights, so their numbers would have been development numbers.
