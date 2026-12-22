# Pre-registration: C30, the margin of the search as a second statistic

Written and committed on 2026-12-22, before any test photo of C26, C28 or of C27's second pass on UAV-VisLoc was scored, and while
those runs were still in progress. The commit that adds this file is its timestamp; `research/prototypes/proto/c30_score.py` is
committed with it. After that commit nothing below changes. If a bug is found later, the fix and the results before and after it are
both reported, as amendments below.

## Why

C25-C28 accept a photo only if it has a registration. Many photos without one are in the right place all the same, by the first place of
the search: 51 of the 88 unregistered photos of AerialVL after C27. The system knows where they are and does not say so.

The search has evidence of its own. If the best place stands out from the second best, at least 400 m away, it is more likely right. That
is Lowe's ratio test (IJCV 2004) at the scale of a map, and mass spectrometry, from which our decoys come, ranks its matches by several
statistics together and lets the decoys judge the result (Percolator, Käll et al., Nature Methods 2007). In visual place recognition,
Zaffar, Nan and Kooij (CVPR 2024) compare such retrieval-based measures of uncertainty with geometric verification and find that the two
make different errors, so that combining them helps.

## Method

`c30_score.py`. It reads the outputs of finished runs. No photo is processed again and nothing about the answers changes; only the set of
accepted answers does.

1. **Answers.** The final answers of C27 (on XIAN-VisLoc: of C28's run of it).
2. **Score of a copy**, that is, of a photo or of its mirror image.
   - If either copy has a registration (at least 8 inliers in both stages): the copy's inlier count.
   - If neither has: m / (1 + m), where m is the margin of the copy's last search, the z-score of its best place minus that of the second
     best. "Last" is the second pass at the width of the flight, or the first pass if the flight had no second one. The value lies between
     0 and 1, so photos with a registration rank above all others.
3. **Competition.** As in C25. A photo wins if its score is above its mirror image's; a tie goes to the mirror image. The accepted photos
   are the winners with a score of at least t, where t is the smallest value for which one plus the number of mirror images that win at t
   or above is at most q times the number of photos that do. q = 1%, over the whole test set.

There is no parameter beyond C25's q and the minimum of 8 inliers.

**Error control.** Which of the two rules in step 2 applies is decided by the pair, without knowing which copy is the photo. Swapping the
two copies therefore swaps the two scores and nothing else, which is what the competition needs (`PaperMath/Consensus.lean`,
`secondPass_flip`; for real scores `exchangeable_wins_real` in `PaperMath/Decoy.lean`). What cannot be proved is that a wrong answer's
margin has the same chance to be above its mirror image's as below. That is checked below.

## What is known when this is written

**Development on AerialVL** (250 photos, scored in C25 and C27 before the idea came up, so not a test here), and on flight 01 (34 photos).

- *Accepted at q = 1% on AerialVL:* 191 photos instead of 162, none wrong. At 2%, 197 with one wrong; at 5%, 210 with 8 wrong (3.8%); at
  10%, 217 with 11 (5.1%).
- *Which statistic.* Four were tried: the margin and the best place's score, each as a z-score and raw. For a fair decoy, a wrong answer
  beats its mirror image half of the time. The margin does so for 14 of the 37 wrong unregistered answers of AerialVL, the score for 22 of
  37. On the first pass, over all 52 photos whose first place is wrong, the margin does so 28 times, the z-score 33 times and the raw score
  34 times. At q = 1% the z-score accepts 165 photos (none wrong), the raw margin 196 (one wrong), the raw score 184 (5 wrong, 2.7%). The
  margin in z was chosen because it is the fairest of the four and errs on no photo; the choice was made on this dataset.
- *Flight 01.* 15 of 34 photos are unregistered, 4 of them right. With so few photos nothing can be accepted at 1%. Wrong answers beat
  their mirror image 4 times of 11.

**Test sets.** Nothing of C26, C27 on UAV-VisLoc, or C28 has been scored, and C28 has not processed a photo. The logs of C26 and C27 show
the inlier counts of finished photos, of both copies; I have seen some of them for flights 02, 05, 06 and 10. No margin of a test photo has
been looked at.

An earlier idea with the same number, a third pass in the neighbourhood of the registered photos, gained nothing on flight 01 and was
dropped before it was registered (`lacuna_zero_shot_datasets.md`, section 5).

## Hypotheses

A photo counts as right if its answer is within 100 m of the logged position. "Right and accepted" is a share of the answerable photos.

- **H1 (UAV-VisLoc, the seven flights of C26, 252 photos).** The margin raises the share of photos that are right and accepted, compared
  with C27's competition on counts alone: the 95% interval of the paired difference (block bootstrap, five consecutive answerable photos of
  a flight) lies above 0. And at most 1% of the photos accepted are wrong.
- **H2 (XIAN-VisLoc, 200 photos).** The same, with blocks of ten photos as in C28.

Each hypothesis has two parts and fails if one fails. With q = 1% and fewer than 200 accepted photos, "at most 1%" means that no
more than one is wrong; the competition promises an average, so a single test set can miss this without the method being wrong. It is
reported as a failure all the same.

Also reported, without a hypothesis: q = 2%, 5% and 10%; the three other statistics; accepted photos per flight; and for each statistic
how often a wrong unregistered answer beats its mirror image, on each set and on all three together.

## Order

```
c30_score.py visloc      after c26_score.py and c27_score.py visloc
c30_score.py xian        after c28's scoring, in its directory
```

Each is run once. `c30_score.py aerialvl` is development and can be repeated.

## Amendments and run log

All times are UTC, 2026-12-22.

- 12:50 development, `c30_score.py aerialvl` -> `proto/c30/c30_aerialvl_results.json`, the numbers above.
- 12:53 the script was run on random numbers in the layouts of the two test sets, to check that it reads them.
- 14:12, before the UAV-VisLoc part is scored: nine test photos of flight 06 (rows 100 to 176) carry positions that are six rows off, about 360 m
  (`prereg_c26.md`, run log). The registered scoring uses the table as published and stays the result; the same script is run a second time on the repaired table
  (`fix_labels_06.py`) and reported beside it as an analysis after the fact.
- 14:41:01 **UAV-VisLoc scored**, once (`c30_score.py visloc` -> `proto/c30/c30_visloc_results.json`). **H1 fails:** 163 photos accepted instead of 152 at q = 1%, 8 wrong instead of 7 (4.9%;
  at most 1% was asked). The other half of H1 is met: right and accepted 58.9 -> 63.0% of the answerable photos, +4.1 points, interval +1.5 to +7.4.
- 14:50 after the fact, the same script on the repaired table (-> `c30_visloc_results_repaired_labels.json`): 163 accepted, 1 wrong (0.6%), +4.1 points, interval +1.5 to +7.4;
  both halves of H1 would be met. The one wrong answer is real: photo 387 of flight 08, without a registration, 2,808 m off, margin 2.43 against 1.87 for its mirror image.
- With q = 5% and 10% (repaired table) 4 of 180 and 17 of 196 are wrong, 2.2% and 8.7%. Of 64 wrong answers without a registration 35 beat their mirror image, so the decoy looks fair here.
- 15:32:40 **XIAN-VisLoc scored**, once (`c30_score.py xian` -> `proto/c30/c30_xian_results.json`). **H2 fails**, because there was almost nothing left to gain: seven photos had no
  registration, all seven are accepted and right, so all 200 photos are accepted and none is wrong. Right and accepted 96.5 -> 100.0%, +3.5 points, but the interval is 0.0 to +8.0, and H2 asked for a lower end above
  0. The seven photos lie in 3 of the 20 blocks, all on flight 02, so 4% of the bootstrap samples miss them altogether.
- The fairness of the decoy, on all three sets: of 103 wrong answers without a registration 51 beat their mirror image with the margin (49.5%, p = 1.0), 53 with the score of the best place (51.5%).
