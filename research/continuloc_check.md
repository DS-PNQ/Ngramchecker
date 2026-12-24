# Check of the ContinuLoc release against our statements (2026-12-23)

Sources: repository https://github.com/ZhouWeikun/ContinuLoc (commit abac543), dataset https://huggingface.co/datasets/wk666/ContinuScenes, models
https://huggingface.co/wk666/ContinuLoc (reproduction bundle), and the paper. Nothing of theirs is copied into this repository: the
code is under a licence of its own (MIT with an exclusion of Anthropic, MITNC-1.0) that asks for its notice to go with every copy. The checks run with
`prototypes/proto/continuloc_splits.py` on a downloaded copy of the split files and position tables. Their code and models were read, not run
(they need a CUDA GPU and Kaolin Wisp).

## What was wrong in our text

- "ContinuLoc released neither code nor its test splits": no longer true. Code, splits, corrected positions, and models for flights 03 and 04, Zurich
  and Zuchwil are public.
- Consequence: the comparison no longer needs stand-in test sets. Stored answers cover the 150 cross-area photos of flight 03; C33 runs the rest.

## What agrees with what we wrote

- Their recall "within 100 m" is distance only (criterion D of their tables), as we assumed; heading (10 degrees) and scale (1.2) are added in D&H and D&H&S.
- Same-area is every fifth photo, cross-area the last fifth of the flight, trained on the other 80%. Counts: 149/150 (flight 03), 145/145 (flight 04;
  the paper's percentages imply 142/143).
- Their positions come from matching each photo to the map around its GPS position (GIM with DKM), ours are the raw GPS positions. Photos whose match
  failed are left out of training and test: 12 of 768 on flight 03, 8 of 738 on flight 04. Our counts include such photos.

## Result on the same photos (cross-area after the fact, same-area in C33)

| flight 03, within 100 m | ours, one pass, logged height, untrained | ContinuLoc + GIM, trained on the flight |
|---|---|---|
| cross-area, their 150 photos | 149 (99.3%) | 147 (98.0%) |
| same-area, their 149 photos (C33) | 149 (100%) | 148 (99.33%) |

Both differences are within two standard errors. C33 ([`prereg_c33.md`](prereg_c33.md)) also ran flight 04, a development flight of this system: 132 and 127 of 145 against their positions, 144 and 145 with the
north correction reversed; ContinuLoc + GIM reports 88.03% and 81.12%. The one photo that we miss, 03_0633, is 216 m from their position and 247 m from GPS.

## Zurich and Zuchwil (C34, pre-registered)

| within 50 m | photos | ContinuLoc | ContinuLoc + GIM | ours, one pass | ours, two passes |
|---|---|---|---|---|---|
| Zurich, same-area | 238 | 89.92% | 91.60% | 84.9% | 97.1% |
| Zurich, cross-area | 239 | 84.94% | 89.12% | 99.6% | 100% |
| Zuchwil, same-area | 289 | 76.12% | 81.31% | 53.3% | 81.3% |
| Zuchwil, cross-area | 290 | 45.86% | 60.69% | 42.4% | 86.2% |

Ours is untrained and sees image and map; the two passes use the test photos of a flight together, ContinuLoc sees one photo at a time. Details, intervals and limits: [`prereg_c34.md`](prereg_c34.md).
The released positions of these scenes do not have the sign error described next.

## The north corrections of flights 03 and 04 have the wrong sign

Their table gives, for every photo, the GPS position and a corrected one: the point of the map under the image centre. We computed the same point in
two ways.

1. From C24's stored answers and the logged tilt (flight 03, 270 photos): their eastward correction is 1.00 times ours (correlation 0.998), their northward
   correction is -0.97 times ours (correlation -0.996).
2. Directly, without tilt and without our system: photo rotated by the logged heading, matched to the map around the GPS position, affine fit, image centre
   projected (their appendix A.2 with SuperPoint + LightGlue in place of GIM). 24 evenly spaced photos per flight, 23 and 24 with a fit. Slopes: east 0.99 and 0.99, north -0.95
   and -0.97 (correlations -0.995 and -0.997) on flights 03 and 04.

With the northward correction reversed, their positions and the direct ones agree to 1.3 m (flight 03) and 2.4 m (flight 04) in the median; as published they are
13 m and 45 m apart. The map frames are the same (corners within 0.4 m), and the table is the one their reproduction bundle names (same SHA-256). The projected coordinates that their
code reads (`geo_row_proj32650`) carry the same sign, since they equal the projected latitude and longitude. We did not look for the cause in their annotation code, which is not in the release.

If the sign is the only error, the positions of the test photos are off by 14 m and 22 m in the median on flight 03 (same-, cross-area; none above 100 m) and by
38 m and 39 m on flight 04, where 12 and 18 of 145 are off by more than 100 m. Consequences:

- Recall within 100 m on flight 03 is hardly affected.
- On flight 04 a method that finds the right place is counted wrong for about a tenth of the photos. C33 tested this on new answers: they miss exactly the 30 photos that the sign error predicts, and one more. ContinuLoc's numbers there may be too low. Whether they are is not known, because it was also trained
  on these positions.
- Medians against these positions cannot be compared with medians against GPS. Our earlier remark that our Median@Success is lower than ContinuLoc's must say so.

The authors should be told; that is for the user to decide.

## Independent support for the shifted labels of flight 06

Their split files leave out 95 of the 344 photos of flight 06 because the match to the map failed. 88 of these are among the 92 photos (06_0093 to 06_0184) whose logged position
we found to be shifted, and 7 among the other 252. They kept 4 of the 92 (06_0125, 06_0136, 06_0139, 06_0157). The files give "quality_rejected" as the only reason and we found no mention of a
shift in the paper, the code or the data.

They leave out many photos of other flights too (278 of 817 on flight 01, 452 of 1,071 on flight 02, 429 of 1,033 on flight 08), so leaving out a photo is no sign of a bad label by itself.
