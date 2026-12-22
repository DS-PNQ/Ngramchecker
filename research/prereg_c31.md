# Pre-registration: C31, the mirror-image decoy where registration errs

Written and committed on 2026-12-22, before any run named below. The commit that adds this file is its timestamp; the scripts are committed
with it, in `research/prototypes/proto/`. After that commit nothing below changes. If a bug is found later, the fix and the results before
and after it are both reported, as amendments below.

## Why

A reader of the NeurIPS paper raised four objections. C31 answers those that data can answer.

1. **The main contribution was not challenged.** On every set the competition with the mirror image chose a threshold of 8 inliers, the least
   that a registration reports, and so accepted every photo that registers. With the two gated stages of C25, a registration is almost never
   wrong, and any rule would have done. The one test with many errors (acceptance by the search alone) was made after the fact.
2. **The key assumption was only checked afterwards.** Wrong answers must not beat their mirror image more than half of the time. The
   evidence is 45% of the wrong first places, with an interval of 36 to 54%.
3. **No other method was run on AerialVL and UAV-VisLoc,** and no other decoy or confidence measure was compared.
4. **The XIAN-VisLoc comparison** sets 200 of our photos beside published results on all 943.

## What is known when this is written

- **Everything about the photos of C25, C26 and C28 on their own maps** has been scored: the search, the two gated stages, the competition, the
  search margin. New for them are the plain registrations by `mnn` and `sift`, and the plain counts of LightGlue as a statistic (the numbers are
  in the stored outputs, but have not been looked at on any test photo).
- **AirLock+** was C24's test set, with the height known and the dataset's own map. It has not been run with old maps. The method of C25-C27,
  which does not read the height, has not been run on these photos either, except for a check of C25's rule on C24's stored outputs.
- **Development, on photos with their positions** (AerialVL sequence 2023-03-16-16-58-43 and flights 01 and 04 of UAV-VisLoc, none a test photo).
  Largest plain count at a wrong place, for a photo or a mirror image: LightGlue 7; `mnn` 6 (20 photos seen); `sift` 9. Two mirror images
  near their own photo's place reached more with LightGlue, 16 at 25 m and 33 at 202 m. At right places LightGlue has 10 to 362, `mnn` 5 to 37, `sift` 4 to 28. So the minimum of 8, which was set by hand,
  has done the work of the decoys for LightGlue and would not be safe for SIFT. EfficientLoFTR was too slow for a CPU (19 s per pair of images).
- **The old maps** have been built and compared with the dataset's own map, map against map: phase correlation of 35 squares of 0.8 km each gives
  a median offset of 1.3 m (2015) to 3.4 m (1981). No photo has been compared with them.
- **The off-map searches** have not been run on any photo.
- **The two trained descriptors** have been loaded and timed on random input.

## Data

**Off the map.** The 702 photos of C25, C26 and C28, searched on the map of another city: AerialVL's photos (Qingdao) on XIAN-VisLoc's map
(Weinan), the photos of UAV-VisLoc and XIAN-VisLoc on AerialVL's map. Every answer is wrong by construction. No label is needed to know it.

**Old maps.** Photos of AirLock+ (Austin, August and September 2025): the frames at t = 5, 35, 65, ... s of the four test flights, 80 in all. Maps of
the same 43 km2 from the public archive of the Texas Geographic Information Office, in the frame of the dataset's own map (`austin.py`):

| map | date | source | colour |
|---|---|---|---|
| mapbox | the dataset's own, for reference | C24 | natural |
| y2022 | June 2022 | NAIP, 0.6 m | natural |
| y2015 | January 2015, trees bare | TOP, 1 m | natural |
| y2008 | July 2008 | TOP, 1 m | natural |
| y1995 | January 1995, trees bare | TOP, 1 m | infrared |
| y1981 | September 1981 | NHAP, 0.75 m | infrared |

**XIAN-VisLoc, the rest of the test.** The 743 photos of its two test flights that C28 left out.

UAV-VisLoc's flight 06 is scored with the repaired labels in H1-H4, because the question there is whether an answer is truly wrong, and with the
published labels in H5, as in C29. The other version is reported beside each.

## Method

Nothing of the localization changes. `p_c31.py` runs C26's and C27's scripts on the new data.

**Plain registration** (`c31.py`). Stage 1 of C25 without its gate and without a minimum count: RANSAC fits one similarity of any rotation, scale and
inlier count between the photo, drawn at a candidate's heading and width, and the map around it. The answer is the candidate with most inliers.
Three matchers: `lightglue`, C25's; `mnn`, the same SuperPoint points matched as mutual nearest neighbours; `sift`, SIFT with the ratio test at
0.8. The candidates are those of C25's first pass, up to the one at which C25 stops. A pair of images with fewer than 8 matches has no
registration, as before. Photo and mirror image compete by their inlier counts, a tie goes to the mirror image, and **no threshold is given**.

**The search alone.** The margin between the standardised scores of the first and the second place of the first pass, as in C30.

## Hypotheses

Targets q are shares of wrong answers among the accepted ones. A registered position is wrong if it is 100 m or more from the logged one, a
first place of the search if it is 160 m or more away; off the map everything is wrong. Intervals are 95% block-bootstrap intervals over
consecutive photos of a flight (5; XIAN-VisLoc 10 and, for all 943 photos, 47; AirLock+ 4), given the threshold.

- **H1 (the assumption, off the map).** Of the 702 photos off the map, the share whose search margin beats that of their mirror image has an
  interval with its upper end below 55%. At 55%, a target of 5% would become at most 6.1% (the bound q p/(1-p)).
- **H2 (registrations that err).** On the 702 photos on their maps and the same 702 off the map together, for each of the three matchers: (a) accepting
  every registration gives a share of wrong answers whose interval lies above 5%, and (b) the competition at q = 5% accepts at least 20 photos,
  and the interval of its share of wrong answers starts at or below 5%. The hypothesis holds if both hold for all three.
- **H3 (the search alone, in advance this time).** At q = 5, 10, 20 and 30%, on that mixture and on the five old maps together, the interval of
  the share of wrong answers among the accepted starts at or below q wherever at least 20 photos are accepted.
- **H4 (the whole method on old maps).** Two passes, two gated stages, minimum of 8, competition at q = 1% over the five old maps together:
  it accepts some photos, and at most 1% of them are wrong.
- **H5 (trained descriptors).** On AerialVL and on UAV-VisLoc, the token search has the right place first more often than each of two trained
  descriptors that are told the same footprint width: all four intervals of the paired difference lie above 0. The descriptors are Game4Loc
  (Ji et al., AAAI 2025; weights trained on GTA-UAV, cross-area) and MegaLoc (Berton and Masone, 2025), by C29's protocol, ranked by cosine
  similarity. The same after centring on the means is reported too.
- **H6 (the whole unseen-city test).** With all 943 photos of XIAN-VisLoc's two test flights, each flight agreeing on its width over all its photos, the
  interval of the mean distance after two passes lies below 285 m, the best published value (StructGeo).

What would count against the method: H1 failing upwards would mean that the mirror image is too weak a rival, and that the estimate is too low.
H2(b), H3 or H4 failing would mean that the estimate cannot be trusted where it is needed.

Reported without a hypothesis: the counts of the three matchers off the map, for photos and mirror images; fixed thresholds of 4 to 20 for each matcher;
the threshold that labels of AerialVL would give, applied to the other sets; the same photo searched in another city as the decoy in the place of
the mirror image; the share placed right on each map after one and two passes; everything on the published labels.

## Order

```
austin.py, xian_rest.py fetch                                               (data)
FL=<key> PART=i/n p_c31.py austin p_c26.py ; SET=visloc KEY=<key> p_c31.py austin p_c27.py
FL=<key> PART=i/n p_c31.py offmap p_c26.py
SET=<set> KEY=<key> PART=i/n p_c31_more.py
LABELS=repaired c31_score.py stress ; c31_score.py stress
MODEL=<model> SET=<set> KEY=<key> p_c31_base.py ; c31_score.py baselines ; LABELS=repaired c31_score.py baselines
FL=<flight> PART=i/n p_c31.py xian_rest p_c26.py ; xian_rest.py merge <flight>
SET=visloc KEY=<flight> p_c31.py xian_rest p_c27.py c26_<flight>.json ; c31_score.py xian
```

Each run and each scoring is made once. A run that is stopped from outside writes no output and starts again from its beginning.

## Amendments and run log

All times are UTC.

- **2026-12-22, before any part was scored.** `c31_score.py xian` could not have run: the line that computes the thresholds stood behind a comment sign,
  so the function stopped with a NameError. The line now comes before the comment; no rule changed. The function was then checked on the 200 photos of
  C28, whose results are known, and gives C28's numbers (95.0% and 100% within 100 m, mean error 13 m, 193 accepted, none wrong). No output of C31 was
  read for this.
- **Interruption.** The machine was restarted at about 21:30, with 33 of the 346 jobs finished. The jobs that were running started again from their
  beginning at 21:32; the finished outputs were kept. They are stored in `prototypes/proto/c31/` as they come, unread, so that another restart cannot
  lose them.
- **Seen before scoring.** The progress lines of the running jobs print the inlier count of each photo and of its mirror image. While checking after
  the restart that the jobs advance, we saw these lines for about ten photos (flight 05 off the map, and flights 1001 and 1003 on the map of 2015).
  Nothing was changed because of them. The code for the figure and the tables of the paper was written and tested on made-up results.
