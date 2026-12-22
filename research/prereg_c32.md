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

