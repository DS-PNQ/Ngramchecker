# First Kaggle run of the zero-shot notebook (C24-C30), 2x T4, 2026-12-22

The user ran `../uav_zero_shot_c24_c30_kaggle.ipynb`, unchanged, at commit 53118f9 with all parts on and the paper's threshold for C24. It ran on Kaggle
with 2x Tesla T4 and torch 2.11.0+cu130, from 17:22 to 18:34 UTC, 72 minutes. Every part ran to its end. The executed notebook is
`uav_zero_shot_run1_2xT4.ipynb`.

| part | minutes |
|---|---|
| downloads (AirLock+, AerialVL, XIAN-VisLoc; UAV-VisLoc was attached) | 4 |
| C24 on AirLock+ | 22 |
| C25 on AerialVL | 9 |
| C26 on seven UAV-VisLoc flights | 11 |
| C27 on both | 8 |
| C28 on XIAN-VisLoc | 10 |
| C29 on all three | 7 |

## Comparison with the paper

The notebook's own table was cut by its display limit (first and last five rows). The user then sent the complete `comparison.csv`; it is stored as
`zero_shot_rerun_2026-12-22_comparison.csv`. Its `paper` column was checked against the committed results: 228 of 228 rows agree.

- **228 rows: 223 within tolerance, 3 outside, 2 without a value** (C26 has no threshold, because it accepts nothing). The tolerance is 3 points for a share
  and 2 or 15% for other numbers.
- **All 28 verdicts of hypotheses are the same**, on the published labels and on the repaired ones, the failed ones included.
- Outside the tolerance:
  1. C28, mean distance on XIAN-VisLoc: 13.3 -> 21.7 m. One of 200 photos is misplaced, by about 1.7 km if the others stay where they were. It is not accepted. The
     median is 12.7 m (12.3).
  2. and 3. C26, flight 05: 65.6% instead of 68.8% within 100 m, one photo of 32, counted once per table of labels. Flight 08 has one photo more, so C26's total is unchanged.
- Accepted photos, paper -> re-run (wrong): C24 236 -> 235 (0, 0), C25 155 -> 154 (0, 0), C27 AerialVL 162 -> 167 (0, 0), C27 UAV-VisLoc 152 -> 149 (7, 7; repaired
  labels 0, 0), C28 193 -> 191 (0, 0), C30 AerialVL 191 -> 190 (0, 0), C30 UAV-VisLoc 163 -> 155 (8, 7; repaired 1, 0), C30 XIAN-VisLoc 200 -> 199 (0, 0).
- C24's threshold, frozen again from this run's flipped development photos, came out as 73; the paper has 80. The test photos were run with 80, as the notebook is set.
- Speed: C25's last nine sequences, 225 photos each with its mirror image, took 413 s, about 2 s per photo on the two GPUs with four processes.

The pre-registered runs remain the results. The notebook now prints the whole comparison as text, with a count per round and the numbers that differ first.
