# Pre-registration: C28, a fourth dataset, on which trained methods have been measured

Written and committed on 2026-12-22, before any test photo of XIAN-VisLoc was processed or looked at. The commit that adds this
file is its timestamp; the scripts it names are committed with it, in `research/prototypes/proto/`. After that commit nothing
below changes. If a bug is found later, the fix and the results before and after it are both reported, as amendments below.

## Why

C24 to C27 place photos of three datasets without training on them. How far a search without training is from training, they
cannot say well: the published results on the same flights use other inputs (heading, height, odometry) or other photos.

XIAN-VisLoc (Bi et al., UAV coarse visual localization in large-scale continuous scenes, ISPRS Journal of Photogrammetry and
Remote Sensing 238, 243-260, 2026) has a fixed split for this question. It has 21 flights over two Chinese cities; training uses 15
flights over Xi'an, and the "cross-area" test is two flights over Weinan, a city that the training has not seen. StructGeo (arXiv
2612.11223, Table 2) reports five trained methods on this test, all measured in one way:

| method, trained on 6,913 photos of Xi'an | right tile first (R@1) | mean distance of the first tile (Dis@1) |
|---|---|---|
| DenseUAV | 26.9% | 1808 m |
| Sample4Geo | 24.6% | 1644 m |
| InfoGeo | 44.9% | 724 m |
| UCVL, by the authors of the dataset | 55.9% | 632 m |
| StructGeo | 81.8% | 285 m |

C28 runs C25's first pass and C27's second pass on these two flights, without training and without a change.

## Method

The scripts are C26's and C27's own, `p_c26.py`, `p_c27.py` and `c27_score.py`, byte for byte. The launcher `c28.py` replaces the
module that reads UAV-VisLoc (`visloc_zero.py`) by one that reads XIAN-VisLoc (`xian.py`) and does nothing else. So the search has
six footprint widths and 12 headings, five candidates, two registrations each, a stop at 40 inliers, every photo again as its
mirror image; the second pass takes the width that a flight's photos agree on; and one competition at 1% over both flights decides
what is accepted. Input: the image, the map, and which photos belong to one flight. Not used: heading, height, camera, time, order,
any position, any label. XIAN-VisLoc logs no heading at all.

`xian.py` differs from `visloc_zero.py` in one respect that matters. The satellite image is in Web Mercator, and UAV-VisLoc's are
in degrees. It is placed by its GeoTIFF tags, which lie exactly on tile borders of zoom level 19. The corners in the dataset's own
table lie 10-31 m further in; they are not used.

## What is known when this is written

- **Read:** the list of files in the archive; the header and the first and last rows of the tables of Weinan 01 and 02; for these
  two flights the range of latitude, longitude and altitude, to see which of the two maps they are over (both lie on the first).
  The same was read for four test flights over Xi'an, which C28 does not use.
- **Looked at:** the first photo of each flight, next to the map at its logged position. Neither is a test photo. In both, photo
  and map show the same square, so the map is placed right and is the right way round. The photos are 3840 x 2160 frames of a city.
- **Not done:** no photo of this dataset has been searched or registered. There is no development run on it.
- **Other rounds:** C24 is scored on AirLock+ and C25 on AerialVL (79.6% within 100 m, 155 of 250 accepted, none wrong). C26 and
  C27 are running and unscored; their logs show inlier counts.

## Data

| flight | photos in the flight | logged altitude | test photos |
|---|---|---|---|
| Weinan 01 | 437 | 350 m | 100 |
| Weinan 02 | 506 | 375 m | 100 |

- **Map:** the first Weinan image, 6.7 km by 4.3 km (28.8 km²), resampled to 0.8 m per pixel, for both flights.
- **Test photos:** rows floor((j + 0.5) N / 100) of a flight's table, j = 0..99. The competition at 1% accepts nothing unless at
  least 100 photos win against their mirror image, so 200 photos are the smallest set on which it can work with a success of 50%.
- The logged position is the ground truth and is read by the scoring scripts only. No offset between the photo's centre and the
  logged position is estimated or removed.
- The dataset states no licence. It is used for this test only, and nothing of it is redistributed.

## Hypotheses

Intervals are 95% block-bootstrap intervals with blocks of ten consecutive test photos of a flight, 450-500 m of flight or about
the width of one photo (`c28_score.py`).

- **H1 (it works on most photos).** The interval of the share of answerable photos whose final answer is within 100 m of the logged
  position lies above 50%.
- **H2 (against training).** The mean distance between the final answer and the logged position, over all 200 photos, is below that
  of UCVL: the interval's upper end is below 632 m.
- **H3 (error control).** At least 100 photos are accepted, and at most 1% of them are wrong.

StructGeo's 285 m is reported next to our mean without a hypothesis. I do not expect to reach it: a photo without a registration
gets the search's first place, a wrong one is about 3 km off on this map, and one such photo in ten already costs 300 m.

**The comparison is not exact.** The published numbers are over all 943 photos and for the centre of a retrieved tile; ours are
over 200 of them and for a position. StructGeo describes the galleries as cut from the map of each flight; I do not know the size of
the tiles or whether it uses the altitude. R@1 counts overlapping tiles as right, so our nearest measure, the search's first place
within 160 m of the logged position, is reported next to it but not compared.

Also reported: the same measures for the search's first place and for the first pass, results per flight, the widths the flights
agree on against their logged altitudes (one camera should give one ratio), the competition at 2%, 5% and 10%, and fixed
thresholds of 40 and 80.

## Order

```
xian.py DIR                                     (data)
FL=01|02 PART=i/4 c28.py p_c26.py               (first pass, in a directory of its own)
SET=visloc KEY=01|02 c28.py p_c27.py            (second pass)
c28.py c27_score.py visloc ; c28_score.py       (scoring, once)
```

Each run is made once; the scripts refuse to overwrite. The runs start when the machine has room next to those of C24, C26 and C27.

## Amendments and run log

All times are UTC, 2026-12-22. The runs' own log is `research/prototypes/proto/c28/progress.txt`.

- 08:41 the driver started from a snapshot of commit 33233d7; 08:43 the token raster of the map done. It then waited for C26.
- About 09:45 the machine was stopped, and at 12:44 started again. No photo had been processed. The 200 photos are cut into ten parts per
  flight instead of four, so that another stop would cost less; each photo is processed by itself, so the cut changes no result.
- The twenty parts of the first pass (200 photos) were done between 14:06 and 15:12, the second pass (26 photos) at 15:12 and 15:32. No run was repeated.
- 15:32:36 **scored**, once (`c28.py c27_score.py visloc`, then `c28_score.py` -> `proto/c28/c27_visloc_results.json`, `c28_results.json`). **H1, H2 and H3 hold.**
  All 200 photos are within 100 m of the logged position (98.5% within 25 m). Mean distance 13 m, interval 11 to 16 (the bar was 632 m, and StructGeo's published mean is
  285 m). 193 photos accepted, none wrong (upper bound of the share 1.5%), threshold 8, no mirror image wins.
- The first pass alone: 95.0% within 100 m (90.5-99.0), mean 95 m (34 to 183), 184 accepted, none wrong. The search's first place alone: 90.5%, mean 191 m (76 to 328). The second pass
  gained 10 photos and lost none, +5.0 points (+1.0 to +10.0).
- The flights agree on widths of 478 m (96 of 96 votes) and 502 m (88 of 88). Over the logged altitudes that is 1.367 and 1.339, 2% apart, as one camera should give.
- **Checks, because the result is so clean.** No position is read before the scoring (`truth` in `xian.py` is called by the scoring scripts only). Four photos drawn at random were compared with
  the map by eye: the places are the right ones, and the map is another picture, taken at another time (shadows fall the other way, and two sports fields have been resurfaced), not a mosaic of the
  drone's photos.
- After the fact (`c27_after.py`): for the first time mirror images register away from the photo's own place, 4 of 1,047 tries, the best with 21 inliers. City blocks repeat. No photo did (0 of 209).
  Of 75 tries at the photo's own place 14 mirror images register, up to 48 inliers. In each case the photo's own count was higher.
