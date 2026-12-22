# Pre-registration: C26, image and map only on the UAV-VisLoc flights nobody could use

Written and committed on 2026-12-22, before any run on the seven test flights and before any test photo of C25 was scored.
The commit that adds this file is its timestamp; the scripts it names are committed with it, in `research/prototypes/proto/`.
After that commit nothing below changes. If a bug is found later, the fix and the results before and after it are both
reported, as amendments below.

## Why

The paper evaluates three of UAV-VisLoc's eleven flights. Two others, 06 and 10, were dropped because their camera could not
be calibrated, with positioned photos (C15) or without (C22), and six were never tried. That is a selection. C23 will run C16
on them, but C16 needs the logged attitude, a calibration from 24 positioned photos, and labels from a filter run on the whole
flight. C25 needs none of this: its input is one image and one map. So the flights that could not be calibrated can be tested
as well as the others.

C26 is C25 without any change, on every UAV-VisLoc flight that no system of the paper has localized. AerialVL (C25) is one
city block seen on three days; these seven flights are seven sites in six regions of China, with different seasons, years and
map ages.

## What is known when this is written

- **C25's method** is frozen (`prereg_c25.md`). Its test runs on AerialVL are under way. Their logs show inlier counts of the
  first 23 photos of two sequences; nothing has been scored.
- **Flights 06 and 10** were used in C15's and C22's calibration attempts. On 06, C22 fixed 11 of 24 photos confidently, 7 of
  them within 50 m of the log and the other four 340-372 m away, all in one stretch of the flight; whether these four are
  wrong matches or an offset between log and map was not analysed. On 10 no photo was fixed at any setting. If C26 accepts
  such photos on flight 06, they count as wrong.
- **Flights 02, 05, 08, 09 and 11:** the number of photos, the column names and the map corners have been read. Their maps and
  36 photos each have been downloaded. No image has been looked at, and no position or height has been printed or used.
- **Flight 07** is outside the design: its map is 0.68 km by 0.05 km, narrower than one 280 m tile of the token raster.
- **Development check.** C24's search was chosen on flights 04 and 01 with their positions. To test the scripts, C25's
  procedure was run on every fourth of 36 evenly spaced photos of these two flights, nine photos each, and scored.
  - Flight 04: all nine photos within 100 m (median 30 m), with 101 to 338 inliers. One mirror image reached 26.
  - Flight 01: two of nine within 100 m, one of them with 55 inliers and the other with none. The right place was among the
    five candidates for three photos. C24's search, which knows the scale, has it among ten for 78% of that flight's photos,
    so not knowing the scale costs much there. No mirror image had a count.

  Nothing was changed after this check. The hypotheses and the scoring script had been written before its result was seen, and
  the bars stay where they were, although flight 01 makes H1 and H2 less likely. The competition at 1% accepts nothing unless at
  least 100 photos win against their mirror image, so H2 also needs the search to work on about 40% of the 252 photos.

## Method

`p_c26.py` is `p_c25.py` with the data of `visloc_zero.py`: the same six footprint widths and 12 headings, five candidates, two
registrations each with the same gates, a stop at a count of 40, the same answer rule, and every photo run again flipped left
to right. `scalefield.py`, `tokenfield.py` and `c25.py` are those of C25. Input of a photo: the image. Not used: heading,
pitch, roll, height, camera, time, neighbouring photos, any position. The camera is assumed to look straight down.

The map is the flight's own satellite image, resampled to 0.8 m per pixel; flight 09's four images are joined.

The competition of C25 (step 6) runs over all seven flights together: the smallest threshold t of at least 8 inliers at which
(1 + mirror images that win or tie with a count of at least t) / (photos that win with a count of at least t) is at most 1%.

## Data

| flight | region | photos in the flight | map (km²) |
|---|---|---|---|
| 02 | Changjiang-23 | 1071 | 30 |
| 05 | Yunnan | 473 | 5 |
| 06 | Zhuxi | 344 | 6 |
| 08 | Huzhou-3 | 1033 | 54 |
| 09 | Huzhou-6 | 766 | 113 |
| 10 | Huailai | 144 | 2 |
| 11 | Shandan | 590 | 34 |

- **Test photos:** 36 evenly spaced photos of each flight, rows floor((j + 0.5) N / 36) of its table for j = 0..35; 252 in all.
- The logged position is the ground truth. It is read by the scoring script only. No offset between the photo's centre and the
  logged position is estimated or removed.
- A photo whose logged position is off the map or less than 100 m from its edge cannot be answered. It is left out of the
  success rate and the number of such photos is reported. If the system accepts it, its answer is scored like any other.

## Hypotheses

Success means within 100 m of the logged position.

- **H1 (it works on most photos).** The 95% block-bootstrap interval (blocks of five consecutive test photos within a flight) of
  the success rate over the answerable photos of the seven flights together lies above 50%. The bar is lower than the 80% of
  C24 and C25 because nothing about these flights is known to be easy, and two of them defeated both calibrations.
- **H2 (error control without labels).** At least 100 photos are accepted, and at most 1% of them are wrong.
- **H3 (flights without a calibration).** On each of flights 06 and 10, more than half of the answerable photos are placed
  within 100 m.

Also reported, without a hypothesis: results per flight with intervals, median errors, the share accepted, the 95% upper bound
on the share of wrong answers, the competition at 2%, 5% and 10%, fixed thresholds instead of the competition (40, C15's floor,
and 80, C24's threshold on AirLock+), and the field of view that the widths found imply with the logged heights.

## Order

```
FL=... p_c26.py        (02, 05, 06, 08, 09, 10, 11; a flight may be split with PART=i/n and joined in photo order)
c26_score.py
```

Each run is made once; `p_c26.py` refuses to overwrite. The scoring script runs once, when all seven flights are complete.

C23 (`prereg_c23.md`) will run on the same flights later. Its rules were frozen before this file was written and are not changed
by anything C26 finds.

## Amendments and run log

All times are UTC, 2026-12-22. The runs' own log is `research/prototypes/proto/c26/progress.txt`.

- 06:16-08:06 the token rasters of the seven maps, one after the other.
- 08:06 the first two photo runs (flights 05 and 10) were stopped 28 s after their start, before they had processed a photo: with
  the other experiments on the same machine, two more processes would not have fitted into its memory. A second part of the driver
  started them again and went on with the same runs in the same order, one process at a time at first. A run that is killed for
  lack of memory writes no output; it is started again, and the log says so.
- 08:37, 09:15 and 09:22 flights 05, 10 and 06 done, each in one run. About 09:45 the machine was stopped, and at 12:44 started again. The two
  runs in progress (flight 02, 15 and 10 of 18 photos) had written no output. Flight 02 starts again from its beginning at 12:46, and it and the
  flights 11, 08 and 09 are cut into four parts each, so that another stop would cost less. Each photo is processed by itself, so the cut
  changes no result. Nothing has been scored.
- 14:09 flight 09 done, all seven flights complete. **Scoring, 14:09** (once; importing the script in a later analysis ran it again, with the
  same output). **H1, H2 and H3 fail.**
  - H1: 116 of 246 answerable photos (47.2%) within 100 m, 95% interval 37.3 to 56.8%; the lower end had to be above 50%.
  - H2: no photo is accepted. 95 photos register, no mirror image does, and at q = 1% the competition needs 100 winners. At 2, 5 and 10% it
    accepts all 95, and 5 of them count as wrong.
  - H3: 66.7% on flight 06, 32.4% on flight 10; both had to be above 50%.
  - By flight: 02 33.3%, 05 68.8%, 06 66.7%, 08 16.7%, 09 13.9%, 10 32.4%, 11 100%. The right place is among the five candidates for 55.3%.
- **After the fact (`c26_labels.py`): the five are errors of the data set, not of the method.** All five are on flight 06, in rows 119 to 176 of its
  table, with 8 to 189 inliers, 359 to 378 m from their logged positions, and always ahead in the direction of flight, whichever way the
  drone flies. Each lies 5 to 25 m from the position logged exactly six rows further on. The four confident self-fixes of C22 that
  were 340 to 372 m off on this flight (rows 104, 119, 149, 164) fit the same six rows, to 18 to 84 m. Outside this stretch 26 registered photos of the
  flight, rows 14 to 52 and 186 to 339, fit their own rows to 40 m. So in the photos taken from 10:43:23 to 10:48:25 (rows 98 to 183 of 344),
  table and photos are shifted by six rows. No other flight shows a shift: their 71 registered photos lie within 74 m of their own rows.
- With the repaired table (`fix_labels_06.py`) 123 of the 246 photos are right (50.0%), and none of the 95 registered ones is wrong. The scoring
  above stays the result. The interval would still reach below 50%, so H1 fails either way, and so do H2 and H3.
