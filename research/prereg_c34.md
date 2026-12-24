# C34: ContinuLoc's Swiss scenes, Zurich and Zuchwil (pre-registration)

Written on 2026-12-23 and committed before any test photo of the two scenes was processed or looked at. After that commit nothing above the run log changes.

## Why

C33 compared us with ContinuLoc on UAV-VisLoc flights 03 and 04. Flight 04 is a development flight of ours, and most cross-area photos of flight 03 had been answered
before. ContinuLoc's other two test areas, Zurich and Zuchwil, are new to our system. They are also a different kind of photo: low survey flights over
towns, with a footprint of about 165 m by 110 m. The flights of our earlier rounds have footprints 183 to 779 m wide (AerialVL 183-324 m).

## Data

https://huggingface.co/datasets/wk666/ContinuScenes, state of 2026-12-05. Nothing of it is copied into this repository.

| scene | map | flights | same-area test photos | cross-area test photos |
|---|---|---|---|---|
| Zurich | 3 km x 4 km | 1 | 238 | 239 |
| Zuchwil | 4 km x 3 km | 4 | 289 | 290 |

- **Test photos.** The split files that the authors name for the Swiss columns of their Table 3 (`splits_wingtra_oldVersion`, profile `april_2026_scale120m`). The counts
  agree with the paper: every published share is a whole number of photos out of 238, 239, 289 or 290. "Same-area" is every tenth photo, "cross-area" the last tenth of the scene.
  In both, the other 90% are ContinuLoc's training photos, taken on the same flights about 20 m apart. 26 (Zurich) and 506 (Zuchwil) photos that could not be registered to the map are
  left out by the authors, and in Zuchwil another 606 with an unusual footprint.
- **Photos.** The released copies, 576 x 384 pixels, read whole.
- **Map.** One map per scene, the first that the authors list: SWISSIMAGE 2019 for Zurich (flown in April 2021) and SWISSIMAGE 2018 for Zuchwil. ContinuLoc uses three and four maps.
- **Truth.** The released positions, headings and footprint widths. They are read by `c34_score.py` only.

## What is known when this is written

- **Read:** the position tables, including the ranges of the footprint width and of the logged angles over all photos and the widths of the test photos; the split files.
- **Positions.** The released latitude, longitude and LV95 coordinates are one and the same position, so the original GPS position is not in the file. On the training photos that register to
  the map, our answer for the ground point under the photo's centre is close to the released position (21 photos, medians 2.0 m in Zurich and 0.8 m in Zuchwil, largest 6 m), north included, so the sign error of flights 03 and 04 is not there.
- **Looked at:** four training photos beside the map.
- **Development.** The system was run on training photos (evenly spaced, training photos in both splits) in two settings of one parameter, described next.

| first pass on training photos | photos | right place first / in the first five (100 m) | registered | of these within 50 m | answer within 50 m | mirror images registered |
|---|---|---|---|---|---|---|
| Zurich, `ZOOM=1` | 10 | 2 / 5 | 0 | - | 2 | 0 |
| Zuchwil, `ZOOM=1` | 10 | 3 / 5 | 1 | 1 | 3 | 0 |
| Zurich, `ZOOM=2` | 23 | 13 / 19 | 10 | 10 | 16 | 0 |
| Zuchwil, `ZOOM=2` | 29 | 13 / 20 | 10 | 10 | 15 | 1 |

  On the 20 photos run in both settings, 5 answers are within 50 m at `ZOOM=1` and 11 at `ZOOM=2`. The runs were planned for 40 photos per scene and stopped when this was clear. The second pass was tried on ten of the
  Zurich photos, to test the scripts: 7 answers within 50 m became 9.

No test photo has been searched, registered or looked at.

## System

C25's first pass and C27's second pass, through the scripts of C26 and C27 without a change (`c34.py`, `swiss.py`): image and map only, no height, heading, camera or position, every photo
also as its mirror image, five candidates, two gated registrations, a stop at 40 inliers. Nothing is trained.

One thing is changed, and it was chosen on the training photos above. The system reads its maps at 0.8 m per pixel and looks at 280 m of ground at a time, which is too coarse for a footprint of 165 m. At `ZOOM=2` the unit of length is
half a metre: the map is resampled to 0.4 m per pixel and passed on as if it had 0.8 m. Every length in the system then covers half the ground (tile 140 m, footprint widths 60-322 m,
search radius 50 m, separation of candidates 200 m). No other value was tried. Using it needs one piece of prior knowledge, the rough height above ground of the flight.

- **Main system:** `ZOOM=2`, two passes, on all 1056 entries of the two test sets.
- **As frozen:** `ZOOM=1`, first pass, on every fourth same-area photo of each flight.

Each test set is processed on its own: the second pass uses the footprint width that the photos of one flight in this test set agree on. 53 photos are in both sets and are run twice.

## Measures

As ContinuLoc measures: share of all test photos of a scene within 50 m (D), with a heading within 10 degrees (D&H), and with a footprint width within a factor of 1.2 (D&H&S).
Intervals: exact, and block bootstrap with blocks of ten consecutive test photos of a flight. Accepted: C25's competition at 1% over both scenes of a test set. An accepted photo is wrong when it is
more than 50 m from the released position.

| published, within 50 m | Zurich same | Zuchwil same | Zurich cross | Zuchwil cross |
|---|---|---|---|---|
| ContinuLoc | 89.92% | 76.12% | 84.94% | 45.86% |
| ContinuLoc with GIM | 91.60% | 81.31% | 89.12% | 60.69% |
| better of QDFL and SeLaVPR, with GIM | 48.74% | 50.87% | 56.90% | 48.62% |

"Better" and "worse" mean a difference of more than two standard errors, as in C33; otherwise "level".

## Hypotheses

- **H1 (unit of length).** On the subset, the first pass at `ZOOM=2` has more answers within 50 m than at `ZOOM=1`: the 95% interval of the paired difference lies above 0.
- **H2 (second pass).** On the same-area set, both scenes together, the second pass adds answers within 50 m: the 95% interval of the difference lies above 0.
- **H3 (error control).** On each of the two test sets at least 100 photos are accepted, and at most 1% of them are wrong.
- **H4 (against trained retrieval).** On each scene of the same-area set our final answers are no worse than the better of QDFL and SeLaVPR with GIM, which are trained on the other photos of the same flights.
- **H5 (against ContinuLoc where it is weakest).** On Zuchwil's cross-area set our final answers are no worse than ContinuLoc without GIM (45.86%).

I expect our system to be worse than ContinuLoc with GIM on the other three columns: it has seen nothing of these flights, ContinuLoc has seen photos taken 20 m away, and on the training photos above only 20 of 52 register. All eight comparisons are reported.

## Order and scoring

Four processes, one thread each, in this order: main system on the same-area set, second pass, `ZOOM=1` on its subset; then the cross-area set. `c34_score.py` runs once per set, when
all runs of the set are complete. Logs are read before that for progress only. Finished parts are committed as they come. If the machine is lost, the finished parts are kept and the rest is run again.

## Run log

All times UTC, 2026-12-23. Registered in commits 17cf8b6 and 846d992. The runs started at 14:50.

- Same-area set complete at about 20:00, without an error. Scored once, at 20:05 (`c34_same_results.json`).
- `ZOOM=1` was run on 133 photos, 60 of Zurich and 73 of Zuchwil.
- Cross-area set complete at 00:06 on 2026-12-24, without an error. The raw parts were committed unread (fcf6397), then scored once (`c34_cross_results.json`).

## Results of the same-area set

| within 50 m | photos | ContinuLoc | ContinuLoc with GIM | ours, first pass | ours, two passes | difference to ContinuLoc with GIM (two standard errors) |
|---|---|---|---|---|---|---|
| Zurich | 238 | 89.92% | 91.60% | 202, 84.9% | 231, 97.1% [94.0, 98.8] | +5.5 (4.2): better |
| Zuchwil | 289 | 76.12% | 81.31% | 154, 53.3% | 235, 81.3% [76.3, 85.6] | 0.0 (6.5): level |

| with heading; with heading and scale | ContinuLoc with GIM | ours, two passes |
|---|---|---|
| Zurich | 91.18%; 81.93% | 94.1%; 86.6% |
| Zuchwil | 78.55%; 77.16% | 74.4%; 74.4% |

- **H1 holds.** On the 133 photos the first pass is within 50 m for 46.6% at `ZOOM=1` and 64.7% at `ZOOM=2`: +18.0 points [7.9, 27.8], 30 photos gained and 6 lost. By scene: Zurich 56.7% and 88.3%, Zuchwil 38.4% and 45.2%.
- **H2 holds.** The second pass adds 20.9 points [15.9, 26.2]: 112 photos gained, 2 lost.
- **H3 holds on this set.** 335 of 527 photos are accepted at a threshold of 8 inliers, none of them wrong. 17 mirror images register, and 2 of them beat their photo.
- **H4 holds.** 97.1% against 48.74% in Zurich, 81.3% against 50.87% in Zuchwil.
- **My expectation was wrong.** I expected to be worse than ContinuLoc with GIM on both scenes. The training photos had suggested about 60% for the first pass, and the second pass adds more than I had seen on ten photos.
- Median distance of the answers within 50 m: 2.4 m and 0.9 m. The released positions come from a fit of the same photos to a map, so this is the agreement of two registrations and says nothing about GPS.

**After the fact.** `c34_check.py` repeats the errors from the raw answers with other formulas (great-circle distances to the released latitude and longitude) and without the scoring code: 231 of 238 and 235 of 289, the same
photos counted as in the authors' split files. Paired with the position of another test photo, no answer is within 100 m. Eight answers were drawn on the map: five accepted ones and one right unaccepted one fit, two that count as wrong are wrong.

## Results of the cross-area set

| within 50 m | photos | ContinuLoc | ContinuLoc with GIM | ours, first pass | ours, two passes | difference to ContinuLoc with GIM (two standard errors) |
|---|---|---|---|---|---|---|
| Zurich | 239 | 84.94% | 89.12% | 238, 99.6% | 239, 100% [98.5, 100] | +10.9 (4.0): better |
| Zuchwil | 290 | 45.86% | 60.69% | 123, 42.4% | 250, 86.2% [81.7, 90.0] | +25.5 (7.0): better |

| with heading; with heading and scale | ContinuLoc with GIM | ours, two passes |
|---|---|---|
| Zurich | 89.12%; 83.26% | 98.7%; 93.3% |
| Zuchwil | 59.31%; 57.59% | 80.7%; 77.9% |

- **H3 holds.** 408 of 529 photos are accepted at a threshold of 8 inliers, none of them wrong; the largest error of an accepted photo is 10 m. 7 mirror images register and none beats its photo. Over both sets 743 of 1056 entries are accepted and none is wrong.
- **H5 holds.** 86.2% against 45.86%.
- **All five hypotheses hold.** My expectation was wrong again: I expected to be worse than ContinuLoc with GIM on the cross-area photos of Zurich as well.
- The second pass adds 24.2 points [16.1, 32.8]: 128 photos gained, none lost. By flight, Zuchwil 03 goes from 43.2% to 89.9% (199 photos) and Zuchwil 04 from 40.7% to 78.0% (91 photos).
- Consecutive photos succeed and fail together, so the exact intervals are too narrow. With blocks of ten photos Zuchwil is 86.2% [77.9, 93.4], still above 60.69%.
- Median distance of the answers within 50 m: 1.6 m and 1.0 m, with the caveat given above.

**What the second pass is worth in this comparison.** ContinuLoc sees one photo at a time, our second pass uses the test photos of the flight together. With the first pass alone, against ContinuLoc without and with GIM:

| first pass minus published, points (two standard errors) | without GIM | with GIM |
|---|---|---|
| Zurich same-area | -5.0 (6.1): level | -6.7 (5.9): worse |
| Zuchwil same-area | -22.8 (7.7): worse | -28.0 (7.4): worse |
| Zurich cross-area | +14.6 (4.7): better | +10.5 (4.1): better |
| Zuchwil cross-area | -3.4 (8.2): level | -18.3 (8.2): worse |

**After the fact.** `c34_check.py` counts the same 239 and 250 photos. Paired with the position of another photo, 3 of the 239 answers in Zurich fall within 50 m, because the photos there are close together, and none of the 290 in Zuchwil.
Eight answers were drawn on the map: four accepted and two right unaccepted ones fit, two that count as wrong are wrong (a field and a forest).
