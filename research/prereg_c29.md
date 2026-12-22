# Pre-registration: C29, a pooled descriptor on the same photos

Written and committed on 2026-12-22, before the pooled descriptor has seen a test photo of C25, C26 or C28. The commit that adds this
file is its timestamp; the scripts it names are committed with it, in `research/prototypes/proto/`. After that commit nothing below
changes. If a bug is found later, the fix and the results before and after it are both reported, as amendments below.

## Why

C25 to C28 count how often a search over a field of DINOv2 tokens finds the place of a photo on AerialVL, on seven flights of
UAV-VisLoc and on XIAN-VisLoc. They have no baseline on these photos. A reader cannot tell whether the token search is needed or
whether the photos are easy. C24 had a baseline on AirLock+, where height, pitch and roll are known: the pooled descriptor of the
paper's retrieval, without its adapter, had the right place first for 50.4% of the photos, the token search for 100%.

C29 runs that baseline on the photos of C25, C26 and C28, with the same information as the token search.

## Method

**Pooled descriptor** (`plain.py`, `p_c29.py`): the same frozen network as the token search (DINOv2 ViT-S/14 with registers), pooled
into one vector per image, the class token and the mean of the normalised patch tokens. The vectors are whitened with the statistics
of the map's own tiles (exponent 0.5). A photo is cut to a north-up square under each of 12 headings, at three sizes (250/280, 1 and
320/280 of the tile side) that are averaged. The five best places at least 400 m apart are kept, as in C25.

- **Scale:** the footprint width that the photos of the flight agree on in C27's output (`width`). It comes from photos that the
  token search has localized; the pooled descriptor gets it for free. A flight without an agreed width gets the three largest of
  C25's six widths (329, 461, 645 m), and the scores of each are standardised over the map as in C25.
- **Tiles:** as large as the photo allows: the short side of its footprint, rounded to 20 m, at most the 280 m of C24. One tile
  every 80 m, as in C24.
- **Centring:** the photos are centred on the mean of the photos of their flight, the tiles on the mean of the map (`own`). C24's
  baseline centred both on the mean of the map (`map`).
- **Not given:** heading, position, camera, label.

The mean of the patch tokens is in the descriptor on purpose. An audit of frozen DINOv2 on another matching task (Fang et al., Before
Explicit Patch-Level Correspondence, TMLR 2026, arXiv 2612.26035) finds that adding means of patch tokens to a global vector recovers
6.3 of the 8.6 points that comparing single patches gains. A baseline without it would be too weak.

**Token search:** the candidates that C25 to C28 have stored; nothing is run again. "Scale given" means the candidates of C27's second
pass, which searches at the agreed width only, and for photos that were not processed again, because their registration was already
sure, those of the first pass. "Scale unknown" means the candidates of the first pass for all photos.

## What is known when this is written

- C24 is scored on AirLock+ (above). C25 is scored: with the scale unknown, the token search has the right place first for 79.2% of
  the AerialVL photos and among five for 86.8%. C26, C27 and C28 are not scored, and C28 has not started.
- The agreed widths of nine AerialVL sequences are known from C27's logs (183-324 m).
- **Development photos**, not in any test set of C25, C26 or C28, positions read. Photos with the right place first / among five:

| | AerialVL's development sequence, 25 photos | UAV-VisLoc 04, 9 photos | UAV-VisLoc 01, 34 photos |
|---|---|---|---|
| pooled, scale given, `own` | 6 / 11 | 5 / 5 | 10 / 19 |
| pooled, scale given, `map` (C24's) | 2 / 12 | 5 / 5 | 7 / 19 |
| pooled, scale given, `own` with CSLS | 5 / 13 | 5 / 5 | 10 / 20 |
| pooled, scale given, `map` with CSLS | 5 / 14 | 5 / 5 | 7 / 21 |
| token search, scale unknown | 23 / 25 | 9 / 9 | 6 / 8 |
| token search, scale given | not complete | 9 / 9 | 22 / 24 |

  CSLS (Conneau et al., ICLR 2018) marks down tiles that are close to many photos at once. The centring was chosen on this table:
  `own` has the right place first for 21 of the 68 photos, the others for 14, 20 and 17. A first version (`map`, tiles of 178 m every
  89 m) gave no photo of the AerialVL sequence the right place first; that led to the comparison of centrings. Tiles every 160 m
  instead of 80 m were tried on nine photos each of flights 04 and 01: 4 instead of 5 and 2 instead of 1 with the right place first.
- **On flight 01 the pooled descriptor with the scale beats the token search without it** (10 against 6 first, 19 against 8 among
  five). So the comparison at unknown scale can go either way on UAV-VisLoc; it is reported without a hypothesis.
- The pooled descriptor has not been run on any test photo of C25, C26 or C28. Flights 06 and 10 were used in earlier rounds, with
  the logged heading and height, for the calibration of the camera.

## Data

The 250 photos of C25, the 252 of C26 and the 200 of C28. The right place is a candidate within 160 m of the logged position, as in
C25; a photo counts if it is answerable under the rule of C25 (at least 100 m inside the map). Positions are read by the scoring
script `c29_score.py` only.

## Hypotheses

Difference: share of photos with the right place first, token search minus pooled descriptor (`own`), both with the scale given, on
the same photos. Intervals are 95% paired block-bootstrap intervals with the blocks of each set's own scoring: five consecutive
photos on AerialVL and UAV-VisLoc, ten on XIAN-VisLoc.

- **H1 (AerialVL), H2 (the seven UAV-VisLoc flights), H3 (XIAN-VisLoc):** the interval of the difference lies above 0.

Also reported, without a hypothesis: the token search with the scale unknown against the pooled descriptor with the scale given; the
first three and the first five places; the exact McNemar test; the three other variants of the pooled descriptor; the share of photos
for which either search has the right place among its five, which says how much the two would gain together; results per flight. The
share of photos with the right place among the pooled descriptor's five is also an upper bound on what a registration could reach
from there, because it searches 160 m around a candidate; it is set next to the share that C27 places within 100 m.

## Order

```
SET=aerialvl KEY=<sequence> p_c29.py      (ten sequences, after C27's run on them)
c29_score.py aerialvl                     (after C27 has been scored on AerialVL)
SET=visloc KEY=<flight> p_c29.py          (seven flights, each after C27's run on it)
c29_score.py visloc                       (after C26 and C27 have been scored)
SET=xian KEY=<flight> p_c29.py            (two flights, in C28's directory, after C28's runs)
c29_score.py xian                         (after C28 has been scored)
```

Each run is made once; `p_c29.py` refuses to overwrite. The scoring script is run once per set.

## Amendments and run log

All times are UTC, 2026-12-22.

- 09:19 committed (2b3dce7). 09:20 the searches started, from a copy of that commit, one process of one thread.
- 09:20 C27 scored on AerialVL (`prereg_c27.md`).
- 09:22 `plain.py` turns on 16-bit autocasting on a CPU only, so that the Kaggle notebook can run it on a GPU without bfloat16. The
  output on a CPU is identical (checked), and the runs use the committed copy.
- 09:34 all ten AerialVL searches done, no run repeated. 09:35 **AerialVL scored**, once (`c29_score.py aerialvl`, the committed copy ->
  `proto/c29/c29_aerialvl_results.json`). **H1 holds.** At the same footprint width the token search has the right place first for
  84.4% of the 250 photos, the pooled descriptor for 25.2%: +59.2 points, interval +51.2 to +66.8. The right place is first for the
  token search alone on 152 photos, for the pooled descriptor alone on 4 (McNemar p < 0.001).
- Without a hypothesis: among five 90.8% against 49.6%. With the scale unknown, the token search still leads (79.2% first, +54.0
  points, +45.2 to +62.4). The other variants of the baseline are close to it: 19.2% (`map`), 30.0% (`own` with CSLS), 27.6% (`map`
  with CSLS) first; 40.8%, 51.6% and 49.6% among five. Either search has the right place among its five for 92.0%, so the pooled
  descriptor would add little to the token search (90.8%).
- 09:40 flight 05 of UAV-VisLoc searched. About 09:45 the machine was stopped, and at 12:44 started again; no search was in progress. The
  remaining flights follow as before, each after its C27 run.
- 14:12, before the UAV-VisLoc part is scored: nine test photos of flight 06 (rows 100 to 176) carry positions that are six rows off, about 360 m
  (`prereg_c26.md`, run log). The registered scoring uses the table as published and stays the result; the same script is run a second time on the repaired table
  (`fix_labels_06.py`) and reported beside it as an analysis after the fact.
- 14:52:12 all seven UAV-VisLoc searches done. 14:52:16 **UAV-VisLoc scored**, once (-> `proto/c29/c29_visloc_results.json`). **H2 holds.** At the same footprint width
  the token search has the right place first for 66.7% of the 246 answerable photos, the pooled descriptor for 30.1%: +36.6 points, interval +29.4 to +43.4. Token search
  alone right on 99 photos, pooled descriptor alone on 9 (McNemar p < 0.001).
- Without a hypothesis: among five 79.7% against 52.0%. With the scale unknown, the token search leads by 13.8 points for the first place (+6.5 to +21.1) and
  by 3.3 among five (-5.0 to +11.2, no difference shown): on these flights knowing the scale is worth about as much as the token field. On flight 09 the pooled descriptor that is told
  the scale is ahead of the token search that is not (19 against 8% first, 39 against 17% among five). The other variants: 20.7% (`map`), 37.0% (`own` with CSLS), 32.9% (`map` with
  CSLS) first; 41.5%, 51.6% and 50.4% among five. Either search has the right place among its five for 81.7%.
- 14:53 after the fact, the same script on the repaired table (-> `c29_visloc_results_repaired_labels.json`): 69.5% against 32.1% first, +37.4 (+30.2 to +44.3).
- 15:37:33 the two XIAN-VisLoc searches done. 15:37:36 **XIAN-VisLoc scored**, once (-> `proto/c29/c29_xian_results.json`). **H3 holds.** At the same footprint width the token search has the
  right place first for 95.5% of the 200 photos, the pooled descriptor for 31.5%: +64.0 points, interval +53.5 to +74.5. Token search alone right on 128 photos, pooled descriptor alone on none.
- Without a hypothesis: among five 100% against 53.5%. With the scale unknown the token search still leads by 59.5 points (+48.5 to +70.0) for the first place. The other variants: 24.0% (`map`), 32.5% (`own` with
  CSLS), 28.0% (`map` with CSLS) first. So this set is not easy in itself.
