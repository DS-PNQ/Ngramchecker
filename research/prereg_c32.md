# Pre-registration: C32, every photo of the seven UAV-VisLoc flights

Written and committed on 2026-12-22, before any run named below. The commit that adds this file is its timestamp; the scripts are committed with
it, in `research/prototypes/proto/`. After that commit nothing below changes. If a bug is found later, the fix and the results before and after
it are both reported, as amendments below.

## Why

C26 and C27 were tested on 36 evenly spaced photos of each of seven flights, 252 of 4,421, because a pair of photo and mirror image takes about a
minute on a CPU core. On two GPUs it takes about two seconds, so the size of the subset is no longer a matter of cost. C32 runs the same method on
all 4,421 photos. It has to run on Kaggle (`research/notebooks/uav_c32_full_kaggle.ipynb`).

## What is known

The results on the 252 photos, on a CPU and once more on GPUs. Of the other 4,169 photos nothing has been computed by C25's method. C23 has localized
photos of flights 02, 06, 09 and 11 with another method that knows heading and height (`prereg_c23.md`); its results per flight were received
on the same day, before this file was written.

Consecutive photos overlap by most of their area. The full set therefore holds much less than 17 times the information of the subset. It tests
whether the subset was representative, and it tests the error control with many more accepted photos.

## Method

Nothing changes: `p_c32.py` runs `p_c26.py` and `p_c27.py` on all rows of the seven tables (`visloc_full.py`). Now all photos of a flight vote on its
width. The competition is over all 4,421 photos together.

## Hypotheses

Shares are over the photos whose logged position is at least 100 m inside the map. Because the flights have 144 to 1,071 photos, the share within
100 m is averaged over the flights with equal weight, as in the subset, where each had 36. Intervals are 95% bootstrap intervals over blocks of
consecutive photos drawn within each flight; a block covers the same stretch of a flight as five photos of the subset (5/36 of it).

- **H1.** After two passes, the interval of the flight average of the share within 100 m lies above 60%, on the published labels. (Subset: 72.8%.)
- **H2.** The second pass raises this average: the interval of the difference lies above 0, on the published labels.
- **H3.** The competition at q = 1% accepts at least 1,000 photos, and at most 1% of them lie 100 m or more from their positions, on the repaired
  labels of flight 06. On the published labels this must fail if the repair is right, because the stretch alone holds 86 photos; that count is
  reported beside it.
- **H4 (the labelling error, on photos that did not suggest it).** Of the accepted photos of flight 06 in rows 98 to 177 of the table that were
  not among the 36 of C26, at least 95% lie within 100 m of the position logged six rows further on; at least 20 are needed. Rows 178 to 183 are left out because the
  table does not hold their true positions.

Reported without a hypothesis: the share per flight and over all photos, medians, the same at q = 5%, registrations of the first pass at wrong
places and how often the photo beats its mirror image there, and the 252 photos of C27 within this run.

## Order

```
FL=<flight> p_c32.py raster
FL=<flight> PART=i/n p_c32.py p_c26.py        (all parts)
SET=visloc KEY=<flight> p_c32.py p_c27.py
c32_score.py ; LABELS=repaired VISLOC_ZERO=<directory of fix_labels_06.py> c32_score.py
```

Each run and each scoring is made once. A session that ends early is continued from its saved outputs; no part is run twice.

## Amendments and run log

All times are UTC.

- **Run on 2026-12-23, 01:44 to 06:08**, by the user on Kaggle (two T4 GPUs, 4.4 hours, one session), from commit `8e03e88`; the scripts are those of the commit that
  registered them. The executed notebook has the cells that we sent (`notebooks/runs/uav_c32_run1_2xT4.ipynb`). It scored both tables once. No run failed and none was repeated.
  All outputs are in `prototypes/proto/c32/c32_outputs.zip`. Scoring them again on another machine gives the same two files, digit for digit.

## Results

Files: `prototypes/proto/c32/c32_results.json` (published labels) and `c32_results_repaired_labels.json`. **All four hypotheses hold.**

- **H1 holds.** After two passes the flight average of the share within 100 m is 70.9% [64.7, 76.9] on the published labels; its interval had to lie above 60%. (Repaired: 74.1% [69.6, 78.2].)
- **H2 holds.** The second pass adds 27.4 points [24.2, 30.8]; one pass places 43.5% [38.8, 48.0].
- **H3 holds.** At q = 1% the competition accepts 2,481 photos at a threshold of 8, and 12 of them (0.48% [0.08, 1.03]) are 100 m or more off on the repaired labels. On the published labels 79 are.
- **H4 holds.** 60 accepted photos of flight 06 in rows 98 to 177 were not among the 36 of C26. All 60 lie within 100 m of the position logged six rows further on, and none
  within 100 m of its own.

| flight | photos | one pass | two passes | median error | accepted | wrong (published) | wrong (repaired) | photos that vote on the width |
|---|---|---|---|---|---|---|---|---|
| 02 | 1,071 | 26.5% | 61.8% | 26 m | 424 | 0 | 0 | 163 |
| 05 | 422 | 57.6% | 70.1% | 37 m | 181 | 0 | 0 | 146 |
| 06 | 335 | 63.3% | 73.1% (repaired 94.9%) | 22 m | 277 | 74 | 7 | 232 |
| 08 | 1,033 | 15.9% | 56.9% | 32 m | 472 | 0 | 0 | 147 |
| 09 | 766 | 15.4% | 78.7% | 24 m | 532 | 4 | 4 | 90 |
| 10 | 138 | 31.2% | 57.2% | 38 m | 19 | 0 | 0 | 15 |
| 11 | 590 | 94.7% | 98.6% | 27 m | 576 | 1 | 1 | 550 |

- The subset was representative: 72.8% there, 70.9% here. Of the 252 photos of C27, 184 are now within 100 m (179 then, on the published labels), because more photos vote on the width.
- At q = 5% the result is the same, since the threshold is already the smallest count.
- Six mirror images beat their photo, so the competition estimates (1 + 6) / 2,481 = 0.28% wrong answers.

## After the fact: the 79 accepted photos that count as wrong

`prototypes/proto/c32_after.py`, `c32_after.json`; we also looked at 14 photos beside the map. All of this was done after the results were known.

- **74 are on flight 06, and the table is wrong for all of them.** 68 show the place logged six rows further on (15 m off in the median, 47 m at most). The other six are rows 178 to 183, whose
  positions the table does not hold; their answers continue the track in steps of 50 to 75 m up to row 184, whose answer is right (the drone flies about 60 m per photo).
- **Where the shift comes from.** One of the 68 is row 97, before the stretch of rows 98 to 183 that C26 found. Rows 92 to 97 of the table are logged on the ground at the launch point, before take-off (10:29 to 10:39,
  height 499 m against 839 m in the air), 2.5 km from the strip. The photos of the same numbers are taken from the air and show the first six places of the strip, rows 98 to 103. So six test shots have lost
  their photos but kept their rows, and every photo up to the next pause is six rows off. This does not depend on our method: it can be read from the table and seen in the photos. The error
  covers 92 photos (rows 92 to 183), not 86. The repaired table is left as it was registered.
- **One is a tilted photo.** Flight 11, row 1, was taken while the drone climbed to its height, with a logged tilt of 24 degrees. The registration (107 inliers) finds the ground in the photo's centre, which the
  tilt puts 261 m from the drone; the error is 276 m.
- **Four are registered at a wrong place, all on flight 09:** 0.16% of the accepted photos [0.00, 0.40]. Row 398 shows fish ponds and is matched to other ponds 290 m away (10 inliers). Rows 693 to 695 show a camp of
  prefabricated buildings. The map is newer than the photos: at the true place the camp is gone, and a camp of the same plan stands 1.4 km away, where all three photos are placed (22 to 29 inliers).
  A mirror image does not protect against this, because the wrong place resembles the photo and not its mirror image. The three are consecutive, so such errors are not independent.
- **All six mirror images that win do so at their photo's own place** (62 to 137 m from it), and the two that we looked at show nearly symmetric scenes, a campus square and a road junction. Such wins make the estimate too high, not too low.
