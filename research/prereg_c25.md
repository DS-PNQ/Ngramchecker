# Pre-registration: C25, localization from the image alone on a third dataset

Written and committed on 2026-12-22, before any run on the ten test sequences. The commit that adds this file is its
timestamp; the scripts it names are committed with it, in `research/prototypes/proto/`. After that commit nothing below
changes. If a bug is found later, the fix and the results before and after it are both reported, as amendments below.

## Why

C24 needs no training, no heading and no position, but it still reads two things from the log: the height, and the camera's
field of view. AerialVL (He et al., IEEE RA-L 2024) publishes neither, only nadir photos, their positions and a satellite
map. C25 therefore searches the size of the photo's footprint along with place and heading. The input is one image and one
map.

C24 also needs a development set per dataset: its threshold comes from mirrored development photos, through a tail model and
a floor that make it high. C25 sets no threshold in advance. Every test photo competes with its own mirror image, and the
competition itself says how many of the accepted answers are likely to be wrong, without a label. This is target-decoy
competition as used in protein identification (Elias and Gygi, Nature Methods 2007; He et al., Null-free false discovery
rate control using decoy permutations), which the knockoff filter also uses.

## What is known when this is written

**AerialVL.** File formats, the number of images per sequence, the map's extent and its geo-reference have been read. Two
images were opened in an earlier survey of datasets and four frames of the development sequence were looked at. No position of
a test sequence has been printed or used.

**The development sequence**, 2023-03-16-16-58-43, was used with its positions. It served for four things.

- *Scale.* On 16 frames the search was run at eight widths a factor 1.25 apart. The right place (within 160 m) came first in
  15 or 16 of the 16 frames at 188-293 m, in 3 at 120 m and in 3 at 572 m. Over all widths together it came first in 13 and
  among the first three in 16. Registration at the first candidate was then tried on 8 of them; 6 passed both stages.
- *Gate.* Stage 1 first allowed half a step in width. One frame then rejected the right place with 32 inliers, because the
  search had preferred the neighbouring width (measured scale 1.53). The gate was widened to a whole step.
- *Stop.* The development run ended a photo's list of candidates at a count of 60. The test ends it at 40, to save time.
- *The whole procedure* (p_c25.py on 25 frames, stop at 60): all 25 answers lie within 50 m of the file's position, median
  28 m. Nearly all of that is one constant offset, about 28 m to the south; the median distance to it is 2 m. The right place
  was the first candidate in 23 frames and the second in 2. 21 photos have a count of at least 8 (18 to 90) and 4 have none.
  All 25 mirror images have a count of 0. The competition accepts the 21 at 5%, none of them wrong. At 1% it cannot accept
  anything among 25 photos, since one over 21 is more than 1%.

The scoring script ran on this sequence only. The rule of step 6 was also run on simulated counts in which wrong photos and
their mirror images are exchangeable. The mean share of wrong answers stayed below the target in all four settings tried and
at 1%, 5% and 10%, but in settings with many high mirror counts the rule accepted few photos at 1%.

**C24** is running while this is written. None of its results on AirLock+ or UAV-VisLoc has been scored. Its logs show two
things: the largest inlier counts of mirrored development photos (39, 50, 16 and 25 on the four AirLock+ flights, which gives
a threshold of 80 by C24's rule), and that the first 11 test photos of each AirLock+ flight were all verified. Whether they are
right has not been looked at. No part of C25 was chosen from them.

## Method

`aerialvl.py`, `scalefield.py`, `c25.py`, `p_c25.py`, `c25_score.py`, and from C24 `tokenfield.py` and `fastnms.py`. Nothing is
trained. Input of a photo: the image. Not used: heading, height, camera, time, neighbouring photos, any position. The camera
is assumed to look straight down.

1. **Map.** C24's raster of differential DINOv2 tokens (17.5 m per token, 192 principal axes), of `map_1.tif` resampled to
   0.8 m (5.7 x 3.4 km).
2. **Search.** The photo is drawn at six footprint widths, 120 m to 645 m, a factor 1.4 apart, and at 12 headings. The 280 m
   crop of tokens around its centre is slid over the map with C24's score. Tokens of which the photo covers less than 75% are
   left out of the mean. The scores of one width are standardised by their median and MAD over the map, and the five best
   places at least 400 m apart, over all widths, are the candidates, each with its best heading and width.
3. **Registration.** C17's two stages with SuperPoint and LightGlue, within 100 m of the candidate, then within 100 m of the
   position found, at the heading and the width that stage 1 found. The canvas is 1.25 footprint widths plus 200 m. Stage 2 has
   C15's generic gate (scale 0.85-1.18, rotation 15 degrees); stage 1 is wider by half a step of the search in heading (30
   degrees) and by a whole step in width (scale 0.61-1.65). A registration's count is the smaller of the two gated inlier counts, 0 if a
   stage fails. A count of 40 ends the list of candidates.
4. **Answer.** The registration with the largest count; without one, the stage-1 position with the most gated inliers;
   without one, the first candidate's place.
5. **Mirror image.** Every photo is flipped left to right and goes through steps 2-4 in exactly the same way.
6. **Competition.** Let x and d be the counts of a photo and of its mirror image. A photo wins if x > d; a tie goes to the
   mirror image. Over all test photos together, t is the smallest threshold of at least 8 inliers at which

   (1 + number of photos whose mirror image wins or ties with d >= t) / (number of photos that win with x >= t) <= 1%.

   A photo that wins with x >= t is **accepted**, and only then does the system claim to know where it is. If wrong matches
   favour a photo no more than its mirror image, the expected share of wrong answers among the accepted ones is at most 1%
   (the theorem of target-decoy competition; for a fixed threshold, `decoy_ratio_le_one` in the paper's Lean appendix).

## Data

AerialVL validation set, 11 sequences flown on three days over one map. From each sequence 49 evenly spaced frames were
stored; the test uses every second one, 25 per sequence.

- **Test:** the ten sequences other than 2023-03-16-16-58-43, 250 photos.
- The position in a photo's file name is its ground truth. It is read by the scoring script only.
- A photo whose true position is off the map or less than 100 m from its edge cannot be answered. It is left out of the
  success rate and the number of such photos is reported. If the system accepts it, its answer is scored like any other: wrong
  if it is 100 m or more from the true position.

## Hypotheses

Success means within 100 m of the true position.

- **H1 (localization from the image alone).** The 95% block-bootstrap interval (blocks of five consecutive photos within a
  sequence) of the success rate over the answerable test photos, accepted or not, lies above 80%. This is the bar of C24's H1.
- **H2 (error control without labels).** At least 100 photos are accepted, and at most 1% of them are wrong.

Also reported, without a hypothesis: results per sequence, the median error, the share accepted, the 95% upper bound on the
share of wrong answers, the same competition at 2%, 5% and 10%, fixed thresholds instead of the competition (40 inliers, C15's
floor, and C24's thresholds), and, after the fact, the competition applied to C24's AirLock+ outputs.

## Order

```
SEQ=... p_c25.py        (ten test sequences)
c25_score.py
```

Each run is made once; `p_c25.py` refuses to overwrite. The scoring script is the only one that reads positions, and it runs
once, when all ten sequences are complete.

## Amendments and run log

**2026-12-22, runs.** The ten sequences ran from 05:29 to 07:47 UTC, two at a time, each once. The inlier counts in the logs
were visible while they ran. Nothing was changed.

**2026-12-22, 07:51 UTC, scored once**, after `prereg_c27.md` had been committed (a329c9b). All 250 photos are answerable.

- **H1 fails.** 79.6% of the photos (199 of 250) are placed within 100 m; the 95% interval is 71.2% to 87.2%, and its lower end
  had to be above 80%. The same 199 photos are within 50 m; 61.2% of all photos are within 25 m. Median error 20.1 m.
- **H2 holds.** 155 photos are accepted and none of them is wrong (95% upper bound on the share: 1.9%). The competition put its
  threshold at the smallest possible count, 8, because no mirror image won. So "accepted" means here: registered twice at all.
- The result is the same at 2%, 5% and 10%. A fixed threshold of 40 accepts 118 photos, 80 accepts 54, 220 accepts one, none
  of them wrong.
- By sequence, success ranges from 56% (11 March, 11:48) to 100% (18 March, 16:43).

**After the fact** (`c25_after.py`, written before scoring): of the 51 misses, 32 do not have the right place among the five
candidates and 19 have it but do not register there. Another 44 photos are right without being accepted: the search was right
and the registration failed. No registration at a wrong place passed both stages, neither the 521 of photos nor the 1,105 of
mirror images. All 8 mirrored counts, the largest of them 39, come from the photo's own place, where the ground happens to be
nearly symmetric. The search is less strict about the flip than the registration: the own place of the flipped photo is its
first candidate for 35% of the photos (79% unflipped) and among the five for 58% (87%).

**2026-12-22, 07:58 UTC, after the fact** (`c25_axis.py`, written after the scoring; it reads the positions and the time stamps).
Where does the error of the registered photos come from? All 155 of them have a heading between 86.7 and 96.1 degrees: the drone
always faces east, also when it flies west. So AerialVL does not test the search over heading. On the 124 photos taken in straight
flight, 123 registered positions lie *behind* the logged one: 16.6 m along the track and 5.2 m across it in the median, 17.3 m when
flying east and 17.0 m when flying west. A shifted map would push both directions the same way. One common delay of 2.1 s (the speed
is 8.0 m/s) brings the median error of these photos from 17.8 to 7.4 m. A stamp that comes late, or a drone that leans into its
flight, both explain this; the data do not tell them apart. The scored numbers above stay as they are.
