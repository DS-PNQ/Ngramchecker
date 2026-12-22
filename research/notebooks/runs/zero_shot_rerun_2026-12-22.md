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

## What the output shows, and what it does not

The notebook compares 228 numbers with the committed ones, but its table was displayed with a limit of 200 rows, so pandas cut it to the first and last five. **Only
these ten numbers are known.** Whether the other 218 agree is not known until `zero_shot_outputs.zip` or `wzero/comparison.csv` of that session is read.

| round | number | paper | re-run |
|---|---|---|---|
| C24, AirLock+ | H1, H2, H3 | hold | hold |
| C24, AirLock+ | within 100 m | 100% | 100% |
| C24, AirLock+ | within 25 m | 81.4% | 80.9% |
| C30, XIAN-VisLoc | accepted with the margin, wrong | 200, 0 | 199, 0 |
| C30, XIAN-VisLoc | right and accepted, counts alone | 96.5% | 95.5% |
| C30, XIAN-VisLoc | right and accepted, with the margin | 100% | 99.5% |
| C30, XIAN-VisLoc | difference | +3.5 points | +4.0 points |

- C24's threshold, frozen again from this run's flipped development photos, came out as 73; the paper has 80. The test photos were run with 80, as the notebook is set.
- C30's H2 on XIAN-VisLoc failed in the paper because the interval of the difference touched zero. Whether it does here is among the numbers not shown.
- Speed: C25's last nine sequences, 225 photos each with its mirror image, took 413 s, about 2 s per photo on the two GPUs with four processes.

The pre-registered runs remain the results. The notebook now prints the whole comparison as text, with a count per round and the numbers that differ first.
