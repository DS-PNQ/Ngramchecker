# Pre-registration: C27, a flight agrees on its own scale

Written and committed on 2026-12-22, before any test photo of C25 or C26 was scored and before the second pass was run on any
test photo. The commit that adds this file is its timestamp; the scripts it names are committed with it, in
`research/prototypes/proto/`. After that commit nothing below changes. If a bug is found later, the fix and the results before
and after it are both reported, as amendments below.

## Why

C25 and C26 treat every photo by itself, and the size of its footprint is unknown. On flight 01, a development flight, that
costs most of the success: C24's search, which knows the scale, has the right place first for 71% of the photos, and C25's
procedure places 6 of 34 photos within 100 m. But the photos that it does register agree with each other. Four photos of the 34
have a registration in both stages, and the widths it gives are 383, 389, 389 and 399 m. One camera took all photos of the
flight from about the same height, so these four know the scale of the other thirty.

C27 is a second pass over the photos of C25 and C26. The photos of a flight agree on one footprint width, and those without a
good registration are searched and registered again at this width. It uses one fact that C25 does not use: which photos belong
to the same flight. Still not used: heading, height, camera, time, order of the photos, any position, any label.

## Why the error control survives

Scores adapted to the data can spoil a control of false accepts. Multiple testing has an answer: let the data choose the
settings, but show the chooser only a masked version of the data, one that does not tell a hit from a decoy (Lei, Ramdas and
Fithian, A general interactive framework for false discovery rate control under structural constraints, Biometrika 108, 2021).
Here the consensus is computed from the pairs {photo, mirror image} without knowing which of the two is the photo. Swapping
them therefore changes neither the width nor the list of photos to process again; it swaps the photo's two final counts and
nothing else. That is what the competition of C25 (step 6) needs. The statement is proved in Lean
(`PaperMath/Consensus.lean`: `secondPass_exchange`, `secondPass_flip`, `secondPass_law`).

## Method

`c27.py`, `p_c27.py`, `c27_score.py`, and C25's `c25.py`, `scalefield.py`, `tokenfield.py`.

1. **First pass.** The outputs of C25 (AerialVL) and C26 (UAV-VisLoc) as they are.
2. **Votes.** Of a photo and its mirror image, the copy with the larger count votes with the width that its registration
   found, if that count is at least 8. A tie gives no vote.
3. **Consensus.** For every vote, the group of votes whose widths are within a factor 1.1 of it. The group with the largest
   sum of inliers wins. The width of the flight is the median width of this group, which must have at least two votes. If it
   has not, the flight has no second pass and keeps its first answers.
4. **Second pass.** Photos whose larger count is below 40, the count at which C25 stops, are processed again, the photo and
   its mirror image in the same way: C25's search at the consensus width only, five candidates at least 400 m apart, and
   C25's two-stage registration, a count of 40 ending the list. Since the width is now known, stage 1 has C15's gate on scale
   (0.85-1.18), as in C24, instead of the gate that is one width step wider.
5. **Answer.** Each copy keeps the answer with the larger count, the second pass's if they are equal. So without any
   registration, the answer is the second pass's stage-1 position or best place.
6. **Competition.** As in C25, over all photos of the test set together, on the final counts.

The group needs only two votes because a wrong consensus does no harm to the error control and little to the success: it can
only replace answers that had no registration.

## What is known when this is written

**Development photos** (none is in a test set of C25 or C26; errors read with the scoring script):

- *Flight 04 of UAV-VisLoc*, 9 photos: all 9 vote for 534.6 m with 101-338 inliers, all were placed by the first pass, so none
  is processed again.
- *Flight 01*, 34 photos: the first pass places 6 of 34 within 100 m. Four photos vote, all right, for 388.9 m; 32 photos are
  processed again. The run was at its fifteenth of these when this file was completed: 8 of the 15 had a registration, with
  8-204 inliers, and all their mirror images had none. Counting the 17 photos still to come as they were after the first pass,
  15 of 34 photos were within 100 m, nine gained and none lost.
- *AerialVL's development sequence* (2023-03-16-16-58-43), 25 photos: 20 of 21 votes agree on 237.5 m, and 8 photos are
  processed again. A first run of this pass was killed for lack of memory after four of the 8 (counts 0, 21, 52 and 20, their
  mirror images 0); the run is repeated. All 25 photos were already within 50 m after the first pass.

The group size was first set to three votes and lowered to two before this file was written. That changes nothing on these
three flights, whose groups have 4, 9 and 20 votes. The factor 1.1 and the other settings have had one value only.

**Test sets.** Nothing of C25's or C26's test photos has been scored. The logs of C25 show the inlier counts of its test
photos, and I have looked at them, and for two sequences also at the widths: most widths of photos with a registration lie
between 217 and 288 m there. The idea came from flight 01 and was written down before I looked at those widths; they changed
nothing in it. All of C25's runs are complete. Of C26 only maps have been prepared, and no test photo has been processed.

**C24** has been scored on AirLock+ (`prereg_c24.md`). It is not used here.

## Data

- **AerialVL:** the ten test sequences of C25, 250 photos.
- **UAV-VisLoc:** the seven flights of C26, 252 photos.

A photo is answerable under the same rule as in C25 and C26. The logged positions are read by the scoring script only.

## Hypotheses

Success means within 100 m of the logged position. The first pass is C25 or C26 on the same photos.

- **H1 (AerialVL).** The second pass raises the success rate over the answerable photos: the 95% block-bootstrap interval
  (blocks of five consecutive answerable photos within a sequence) of the paired difference lies above 0.
- **H2 (UAV-VisLoc).** The same on the seven flights of C26.
- **H3 (error control).** On each of the two sets at least 100 photos are accepted and at most 1% of them are wrong.

Also reported, without a hypothesis: whether the success rates clear the bars of C25's H1 (80%) and C26's H1 (50%), photos
gained and lost, results per flight with the consensus and its number of votes, photos accepted before and after, median
errors, the competition at 2%, 5% and 10%, fixed thresholds of 40 and 80, and the field of view that the consensus implies with
the logged heights of UAV-VisLoc.

## Order

```
SET=aerialvl KEY=<sequence> p_c27.py      (ten sequences, after C25's runs)
c27_score.py aerialvl
SET=visloc KEY=<flight> p_c27.py          (seven flights, after C26's runs)
c27_score.py visloc
```

Each run is made once; `p_c27.py` refuses to overwrite. The scoring script is run once per set, when its runs are complete.
C25 and C26 are scored by their own scripts, unchanged, after this file is committed.

## Amendments and run log

All times are UTC, 2026-12-22. The runs' own log is `research/prototypes/proto/c27/progress.txt`.

- 07:51 the ten AerialVL runs started, after this file had been committed (a329c9b), one process at a time.
- 07:59 **development, flight 01 complete.** All 32 photos to process again are done. Within 100 m: 23 of 34 photos after the second
  pass (67.6%), 6 after the first (17.6%); 17 gained, none lost. Median error 26.9 m. 19 photos have a registration, 17 of them
  processed again, all right; no mirror image has one. The consensus of 388.9 m implies a field of view of 51.2 degrees at the
  logged heights; the calibration with 24 positioned photos gives 50.5 degrees.
- 08:04 the development run on AerialVL's development sequence was killed for lack of memory once more, after five of its 8 photos
  (counts 0, 21, 52, 20 and 26, mirror images 0). It was started by a separate script and does not concern the registered runs.
- 08:15-09:19 the other nine AerialVL sequences done, 09:19:28 all ten. One process at a time, no run repeated.
- 09:20 **AerialVL scored**, once (`c27_score.py aerialvl` -> `proto/c27/c27_aerialvl_results.json`). **H1 holds:** 85.2% of the 250
  photos within 100 m after both passes (interval 77.6-92.0%), 79.6% after the first; paired difference +5.6 points, interval +2.0 to
  +9.6. 18 photos gained, 4 lost, McNemar p = 0.004. **H3 holds on this set:** 162 photos accepted, none wrong (upper bound of the
  share 1.8%), threshold 8, no mirror image wins. The same at 2%, 5% and 10%; fixed thresholds of 40 and 80 accept 123 and 54, none
  wrong. The bar of C25's H1 (interval above 80%) is still not cleared.
- 132 photos were processed again. All ten sequences agree on a width (183-324 m, 10 to 20 votes each). Median error 18.6 m instead of
  20.1 m, 68.4% within 25 m instead of 61.2%. The right place is the first candidate for 84.4% instead of 79.2%, among five for 90.8%
  instead of 86.8%.
- After the fact: 16 of the 18 photos gained have no registration. Their answer is the search's first place at the agreed width, 1 to
  52 m off. The other two have 18 and 65 inliers and are accepted. The four photos lost had no registration in either pass; their first
  place moved from the right place (3 to 47 m off) to a wrong one.
- 09:24 after the fact (`c27_after.py aerialvl` -> `c27_aerialvl_after.json`): of the 37 misses left, 22 do not have the right place
  among five and 15 do not register there. 51 photos are right without being accepted. A registration was tried 1,094 times with a photo
  and 1,690 times with a mirror image where neither the candidate nor the position it led to was within 160 m of the photo's own
  place; none passed.
- 09:38 flight 05 of UAV-VisLoc done. About 09:45 the machine was stopped, and at 12:44 started again. The run in progress (flight 10, 9 of
  its 36 photos) had written no output and starts again from its beginning at 12:46.
- 14:12, before the UAV-VisLoc part is scored: C26's scoring uncovered an error of the data set. On flight 06 the photos of rows 98 to 183 show the
  places logged six rows further on (`prereg_c26.md`, run log). The registered scoring uses the table as published and stays the result, so
  H3 will probably fail on this set because of these labels. Fixed now: the same scoring script is then run a second time on the
  repaired table (`fix_labels_06.py`; of the test photos it changes the nine of rows 100 to 176), and that outcome is reported beside the first as
  an analysis after the fact. Neither C27's outputs nor its scores on this set have been looked at.
- 14:40:53 all seven flights done. 14:40:59 **UAV-VisLoc scored**, once (`c27_score.py visloc` -> `proto/c27/c27_visloc_results.json`). **H2 holds:** 72.8% of
  the 246 answerable photos within 100 m after both passes (interval 64.4-80.6%), 47.2% after the first; paired difference +25.6 points, interval +17.9 to +33.9.
  64 photos gained, 1 lost. **H3 fails on this set:** 152 photos accepted, 7 of them (4.6%) more than 100 m from the published position, threshold 8, no mirror image
  wins. H3 asked for at most 1% on each set, so as a whole it fails too, although it holds on AerialVL.
- All seven wrong ones are on flight 06, 343-378 m off, in the shifted stretch.
- Per flight, first pass -> both: 02 33 -> 58%, 05 69 -> 84%, 06 67 -> 69%, 08 17 -> 61%, 09 14 -> 78%, 10 32 -> 59%, 11 100 -> 100%. 174 photos were processed again,
  none on flight 11. Every flight agreed on a width (293-779 m); on flights 08, 09 and 10 five votes decided it.
- 14:50 after the fact, the same script on the repaired table (-> `c27_visloc_results_repaired_labels.json`): 76.4% within 100 m (69.0-83.5%), 50.0% after the first pass,
  +26.4 (+18.8 to +34.7), 152 accepted and **none wrong** (upper bound of the share 2.0%). Flight 06: 94%.
- After the fact (`c27_after.py visloc`), repaired table: 58 misses, 43 without the right place among five and 15 that do not register there; 36 right photos are not
  accepted. 1,377 registrations of photos and 1,952 of mirror images were tried away from the photo's place; none passed. As published the first number is 1,389 with 8 passes, all of them
  at the true place of a photo with a wrong label.
