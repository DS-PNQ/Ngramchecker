# Full re-run of C15–C22 on Kaggle (2× T4), 2026-12-17

The user ran `../uav_full_c15_c22_kaggle.ipynb` at commit 70be151 with `STAGES = "all"` and `INPUTS = "paper"`. It ran on Kaggle with 2× Tesla T4, torch 2.11.0+cu130, transformers 5.26.0 and timm 1.0.31, and data came from an attached Kaggle copy of UAV-VisLoc. It ran from 18:52 to 22:13 UTC, 3.4 h in total. The executed notebook is `uav_full_c15_c22_run1_2xT4.ipynb`.

## Summary

- 1061 numbers were compared and 53 fell outside tolerance. A number reported by several experiments is counted once for each of them. One of the 53, the offset of flight 06, differs only by wrapping around 360°.
- Single photos (C16–C20): 0–5 of the 148–164 photos per split change their outcome within 100 m. Recall within 100 m moves by at most 1.8 points. Recall within 10 m and 25 m moves by up to 3.4 points.
- Every paired verdict of C17–C21 reproduces (better, worse, non-inferior, inconclusive), and so do the hypotheses of C17, C19, C20 and C21. The hypotheses of C18 and C22 (H1) flip; see items 3 and 4.
- Four threshold-edge decisions do not reproduce:
  1. C16 vs ContinuLoc+GIM on 04 cross: 89.9% → 89.2%. The verdict changes from "clearly above" to "no clear winner" (8.1 points against two SE of about 8.2).
  2. C16 vs C15 on 01 cross: the verdict changes from "C16 better" to "no detectable difference". The paper already said this does not survive Bonferroni.
  3. C17's and C18's false accept on 01 cross, photo 743 at exactly 40 inliers, is not accepted in the re-run. C17 and C18 therefore have 0 false accepts there, so C18's H (no false accept, non-inferior to C17 on every split) holds in the re-run, although it failed in the paper's run.
  4. C22, flight 01: 4 photos are confident, the offset is −1.0° from GT, and the calibration agrees, so H1 holds in the re-run. In the paper's run H1 failed.
- The pre-registered runs remain the results. The paper (section "Full re-run on GPUs", the abstract and the limitations) now says these four decisions are on the edge.

## Notebook output (comparison, headline numbers, per-photo agreement)

```

==== C16: 116 numbers compared, 8 outside tolerance
                           quantity         paper                   re-run verdict
                   /01_same/c15/r25        0.5337                   0.5092 DIFFERS
                   /01_same/c15/r10        0.2086                    0.184 DIFFERS
                   /01_same/c16/r25         0.546                   0.5215 DIFFERS
                   /01_same/c16/r10        0.2086                    0.184 DIFFERS
                  /01_cross/verdict    C16 better no detectable difference DIFFERS
                  /04_cross/c15/r10        0.3986                   0.3649 DIFFERS
                  /04_cross/c16/r10        0.4324                   0.3986 DIFFERS
/04_cross/c16/vs_continuloc/verdict clearly above          no clear winner DIFFERS

==== C17: 160 numbers compared, 8 outside tolerance
                           quantity         paper          re-run verdict
                  /04_cross/c16/r10        0.4324          0.3986 DIFFERS
/04_cross/c16/vs_continuloc/verdict clearly above no clear winner DIFFERS
                   /01_same/c16/r25         0.546          0.5215 DIFFERS
                   /01_same/c16/r10        0.2086           0.184 DIFFERS
                  /01_cross/c17/r25        0.2866          0.3171 DIFFERS
     /01_cross/heading_accepted/p95         13.17           11.04 DIFFERS
     /01_cross/heading_accepted/max         172.4           13.64 DIFFERS
 /01_cross/heading_accepted/within5        0.2941          0.2453 DIFFERS

==== C18: 244 numbers compared, 11 outside tolerance
                            quantity         paper          re-run verdict
                   /04_cross/c16/r10        0.4324          0.3986 DIFFERS
 /04_cross/c16/vs_continuloc/verdict clearly above no clear winner DIFFERS
                    /01_same/c16/r25         0.546          0.5215 DIFFERS
                    /01_same/c16/r10        0.2086           0.184 DIFFERS
                   /01_cross/c17/r25        0.2866          0.3171 DIFFERS
                   /01_cross/c18/r25        0.2866          0.3171 DIFFERS
/01_cross/false_accept_photos_c17[0]           743         missing missing
/01_cross/false_accept_photos_c18[0]           743         missing missing
      /01_cross/heading_accepted/p95         13.17           11.04 DIFFERS
      /01_cross/heading_accepted/max         172.4           13.64 DIFFERS
  /01_cross/heading_accepted/within5        0.2941          0.2453 DIFFERS

==== C19: 261 numbers compared, 11 outside tolerance
                            quantity         paper          re-run verdict
                   /04_cross/c16/r10        0.4324          0.3986 DIFFERS
 /04_cross/c16/vs_continuloc/verdict clearly above no clear winner DIFFERS
                    /01_same/c16/r25         0.546          0.5215 DIFFERS
                    /01_same/c16/r10        0.2086           0.184 DIFFERS
       /01_same/heading_accepted/max         12.44           8.733 DIFFERS
                   /01_cross/c17/r25        0.2866          0.3171 DIFFERS
           /01_cross/vs_c17/c19_only            24              20 DIFFERS
               /01_cross/vs_c17/diff        0.1402          0.1159 DIFFERS
       /01_cross/vs_c17/diff_ci95[1]        0.1951          0.1707 DIFFERS
/01_cross/false_accept_photos_c17[0]           743         missing missing
  /01_cross/heading_accepted/within5        0.2917          0.2639 DIFFERS

==== C20: 142 numbers compared, 5 outside tolerance
                           quantity         paper          re-run verdict
                  /04_cross/c16/r10        0.4324          0.3986 DIFFERS
/04_cross/c16/vs_continuloc/verdict clearly above no clear winner DIFFERS
                   /01_same/c16/r25         0.546          0.5215 DIFFERS
                   /01_same/c16/r10        0.2086           0.184 DIFFERS
                   /01_same/c20/r25        0.3374          0.3681 DIFFERS

==== C21: 91 numbers compared, 2 outside tolerance
           quantity paper re-run verdict
       /03/real/max 238.7  33.66 DIFFERS
/03/vo/step_err_p90  10.1  11.92 DIFFERS

==== C22: 47 numbers compared, 8 outside tolerance
         quantity  paper  re-run verdict
     /03/d_offset -1.468 0.09563 DIFFERS
    /01/confident      0       4 DIFFERS
     /01/d_offset -3.796 -0.9769 DIFFERS
        /01/agree  False    True DIFFERS
 /01/fix_within50      0       4 DIFFERS
/01/fix_precision   None       1 DIFFERS
       /06/offset 0.1151   358.2 DIFFERS
       /H_primary  False    True DIFFERS

full table: /kaggle/working/wfull/paper_vs_rerun.csv


==== C16   (paper -> re-run)
  01_same   C15  <100 m 74.2% -> 74.2% | <25 m 53.4% -> 50.9% | Median@S 18.4 -> 18.3 m | false accepts 0 -> 0
  01_same   C16  <100 m 74.8% -> 74.8% | <25 m 54.6% -> 52.1% | Median@S 18.0 -> 17.8 m | false accepts 0 -> 0
  01_same   verdict: no detectable difference -> no detectable difference
  01_cross  C15  <100 m 56.7% -> 57.9% | <25 m 45.1% -> 45.1% | Median@S 16.2 -> 15.6 m | false accepts 0 -> 0
  01_cross  C16  <100 m 60.4% -> 61.0% | <25 m 48.8% -> 48.2% | Median@S 15.6 -> 15.0 m | false accepts 0 -> 0
  01_cross  verdict: C16 better -> no detectable difference
  04_same   C15  <100 m 100.0% -> 100.0% | <25 m 88.5% -> 89.9% | Median@S 10.4 -> 10.7 m | false accepts 0 -> 0
  04_same   C16  <100 m 100.0% -> 100.0% | <25 m 88.5% -> 89.9% | Median@S 10.4 -> 10.6 m | false accepts 0 -> 0
  04_same   verdict: no detectable difference -> no detectable difference
  04_cross  C15  <100 m 82.4% -> 81.1% | <25 m 77.0% -> 77.0% | Median@S 10.2 -> 10.3 m | false accepts 0 -> 0
  04_cross  C16  <100 m 89.9% -> 89.2% | <25 m 83.1% -> 83.8% | Median@S 10.3 -> 10.4 m | false accepts 0 -> 0
  04_cross  verdict: C16 better -> C16 better

==== C17   (paper -> re-run)
  04_same   C16  <100 m 100.0% -> 100.0% | <25 m 88.5% -> 89.9% | Median@S 10.4 -> 10.6 m | false accepts 0 -> 0
  04_same   C17  <100 m 95.3% -> 95.3% | <25 m 85.1% -> 85.1% | Median@S 10.9 -> 11.0 m | false accepts 0 -> 0
  04_same   verdict: C17 worse -> C17 worse
  04_cross  C16  <100 m 89.9% -> 89.2% | <25 m 83.1% -> 83.8% | Median@S 10.3 -> 10.4 m | false accepts 0 -> 0
  04_cross  C17  <100 m 64.9% -> 64.9% | <25 m 62.2% -> 60.8% | Median@S 10.1 -> 10.2 m | false accepts 0 -> 0
  04_cross  verdict: C17 worse -> C17 worse
  01_same   C16  <100 m 74.8% -> 74.8% | <25 m 54.6% -> 52.1% | Median@S 18.0 -> 17.8 m | false accepts 0 -> 0
  01_same   C17  <100 m 69.3% -> 69.3% | <25 m 50.9% -> 51.5% | Median@S 17.0 -> 17.1 m | false accepts 0 -> 0
  01_same   verdict: C17 worse -> C17 worse
  01_cross  C16  <100 m 60.4% -> 61.0% | <25 m 48.8% -> 48.2% | Median@S 15.6 -> 15.0 m | false accepts 0 -> 0
  01_cross  C17  <100 m 37.2% -> 39.0% | <25 m 28.7% -> 31.7% | Median@S 17.3 -> 17.4 m | false accepts 1 -> 0
  01_cross  verdict: C17 worse -> C17 worse

==== C18   (paper -> re-run)
  04_same   C16  <100 m 100.0% -> 100.0% | <25 m 88.5% -> 89.9% | Median@S 10.4 -> 10.6 m | false accepts 0 -> 0
  04_same   C17  <100 m 95.3% -> 95.3% | <25 m 85.1% -> 85.1% | Median@S 10.9 -> 11.0 m | false accepts 0 -> 0
  04_same   C18  <100 m 94.6% -> 94.6% | <25 m 85.1% -> 85.1% | Median@S 10.9 -> 11.0 m | false accepts 0 -> 0
  04_same   vs_c17: non-inferior (5 pp margin) -> non-inferior (5 pp margin)
  04_same   vs_c16: C18 worse than C16 -> C18 worse than C16
  04_cross  C16  <100 m 89.9% -> 89.2% | <25 m 83.1% -> 83.8% | Median@S 10.3 -> 10.4 m | false accepts 0 -> 0
  04_cross  C17  <100 m 64.9% -> 64.9% | <25 m 62.2% -> 60.8% | Median@S 10.1 -> 10.2 m | false accepts 0 -> 0
  04_cross  C18  <100 m 64.9% -> 64.9% | <25 m 62.2% -> 60.8% | Median@S 10.1 -> 10.2 m | false accepts 0 -> 0
  04_cross  vs_c17: non-inferior (5 pp margin) -> non-inferior (5 pp margin)
  04_cross  vs_c16: C18 worse than C16 -> C18 worse than C16
  01_same   C16  <100 m 74.8% -> 74.8% | <25 m 54.6% -> 52.1% | Median@S 18.0 -> 17.8 m | false accepts 0 -> 0
  01_same   C17  <100 m 69.3% -> 69.3% | <25 m 50.9% -> 51.5% | Median@S 17.0 -> 17.1 m | false accepts 0 -> 0
  01_same   C18  <100 m 69.3% -> 69.3% | <25 m 50.9% -> 51.5% | Median@S 17.0 -> 17.1 m | false accepts 0 -> 0
  01_same   vs_c17: non-inferior (5 pp margin) -> non-inferior (5 pp margin)
  01_same   vs_c16: C18 worse than C16 -> C18 worse than C16
  01_cross  C16  <100 m 60.4% -> 61.0% | <25 m 48.8% -> 48.2% | Median@S 15.6 -> 15.0 m | false accepts 0 -> 0
  01_cross  C17  <100 m 37.2% -> 39.0% | <25 m 28.7% -> 31.7% | Median@S 17.3 -> 17.4 m | false accepts 1 -> 0
  01_cross  C18  <100 m 37.2% -> 39.0% | <25 m 28.7% -> 31.7% | Median@S 17.3 -> 17.4 m | false accepts 1 -> 0
  01_cross  vs_c17: non-inferior (5 pp margin) -> non-inferior (5 pp margin)
  01_cross  vs_c16: C18 worse than C16 -> C18 worse than C16

==== C19   (paper -> re-run)
  04_same   C16  <100 m 100.0% -> 100.0% | <25 m 88.5% -> 89.9% | Median@S 10.4 -> 10.6 m | false accepts 0 -> 0
  04_same   C17  <100 m 95.3% -> 95.3% | <25 m 85.1% -> 85.1% | Median@S 10.9 -> 11.0 m | false accepts 0 -> 0
  04_same   C19  <100 m 98.6% -> 98.6% | <25 m 88.5% -> 88.5% | Median@S 10.9 -> 11.0 m | false accepts 0 -> 0
  04_same   vs_c17: non-inferior (5 pp margin) -> non-inferior (5 pp margin)
  04_same   vs_c16: non-inferior (5 pp margin) -> non-inferior (5 pp margin)
  04_cross  C16  <100 m 89.9% -> 89.2% | <25 m 83.1% -> 83.8% | Median@S 10.3 -> 10.4 m | false accepts 0 -> 0
  04_cross  C17  <100 m 64.9% -> 64.9% | <25 m 62.2% -> 60.8% | Median@S 10.1 -> 10.2 m | false accepts 0 -> 0
  04_cross  C19  <100 m 72.3% -> 72.3% | <25 m 69.6% -> 69.6% | Median@S 10.0 -> 10.0 m | false accepts 0 -> 0
  04_cross  vs_c17: C19 better than C17 -> C19 better than C17
  04_cross  vs_c16: C19 worse than C16 -> C19 worse than C16
  01_same   C16  <100 m 74.8% -> 74.8% | <25 m 54.6% -> 52.1% | Median@S 18.0 -> 17.8 m | false accepts 0 -> 0
  01_same   C17  <100 m 69.3% -> 69.3% | <25 m 50.9% -> 51.5% | Median@S 17.0 -> 17.1 m | false accepts 0 -> 0
  01_same   C19  <100 m 72.4% -> 72.4% | <25 m 52.8% -> 53.4% | Median@S 16.7 -> 17.0 m | false accepts 0 -> 0
  01_same   vs_c17: non-inferior (5 pp margin) -> non-inferior (5 pp margin)
  01_same   vs_c16: inconclusive -> inconclusive
  01_cross  C16  <100 m 60.4% -> 61.0% | <25 m 48.8% -> 48.2% | Median@S 15.6 -> 15.0 m | false accepts 0 -> 0
  01_cross  C17  <100 m 37.2% -> 39.0% | <25 m 28.7% -> 31.7% | Median@S 17.3 -> 17.4 m | false accepts 1 -> 0
  01_cross  C19  <100 m 51.2% -> 50.6% | <25 m 42.7% -> 42.1% | Median@S 16.0 -> 16.2 m | false accepts 0 -> 0
  01_cross  vs_c17: C19 better than C17 -> C19 better than C17
  01_cross  vs_c16: C19 worse than C16 -> C19 worse than C16

==== C20   (paper -> re-run)
  04_same   C16  <100 m 100.0% -> 100.0% | <25 m 88.5% -> 89.9% | Median@S 10.4 -> 10.6 m | false accepts 0 -> 0
  04_same   C20  <100 m 100.0% -> 100.0% | <25 m 41.2% -> 41.2% | Median@S 28.2 -> 28.4 m | false accepts 0 -> 0
  04_same   vs_c16: non-inferior (5 pp margin) -> non-inferior (5 pp margin)
  04_cross  C16  <100 m 89.9% -> 89.2% | <25 m 83.1% -> 83.8% | Median@S 10.3 -> 10.4 m | false accepts 0 -> 0
  04_cross  C20  <100 m 87.8% -> 87.2% | <25 m 42.6% -> 42.6% | Median@S 26.0 -> 26.4 m | false accepts 1 -> 1
  04_cross  vs_c16: inconclusive -> inconclusive
  01_same   C16  <100 m 74.8% -> 74.8% | <25 m 54.6% -> 52.1% | Median@S 18.0 -> 17.8 m | false accepts 0 -> 0
  01_same   C20  <100 m 74.2% -> 73.6% | <25 m 33.7% -> 36.8% | Median@S 26.3 -> 25.1 m | false accepts 0 -> 0
  01_same   vs_c16: non-inferior (5 pp margin) -> non-inferior (5 pp margin)
  01_cross  C16  <100 m 60.4% -> 61.0% | <25 m 48.8% -> 48.2% | Median@S 15.6 -> 15.0 m | false accepts 0 -> 0
  01_cross  C20  <100 m 57.3% -> 57.9% | <25 m 27.4% -> 29.3% | Median@S 25.5 -> 25.0 m | false accepts 0 -> 0
  01_cross  vs_c16: inconclusive -> inconclusive

==== C21   (paper -> re-run)
  flight 04: R@100 simulated 99.9% -> 99.9%, real 99.9% -> 99.9%, difference +0.0 -> +0.0 pts, non-inferior True -> True | VO dropout 0.0% -> 0.0%, step error median 12.8 -> 12.8 m
  flight 03: R@100 simulated 100.0% -> 100.0%, real 99.7% -> 100.0%, difference -0.3 -> +0.0 pts, non-inferior True -> True | VO dropout 0.3% -> 0.1%, step error median 5.7 -> 6.2 m
  flight 01: R@100 simulated 96.5% -> 95.2%, real 84.5% -> 83.7%, difference -12.0 -> -11.5 pts, non-inferior False -> False | VO dropout 24.1% -> 24.1%, step error median 11.8 -> 11.8 m

==== C22   (paper -> re-run)
  flight 03: offset 353.5 -> 353.7 deg, field of view 52.1 -> 52.0 deg, confident 13 -> 14, self-fixes within 50 m 13 -> 14, agrees with GT calibration True -> True
  flight 01: offset 348.0 -> 350.8 deg, field of view 49.6 -> 50.1 deg, confident 0 -> 4, self-fixes within 50 m 0 -> 4, agrees with GT calibration False -> True
  flight 04: offset 358.7 -> 359.0 deg, field of view 52.2 -> 52.2 deg, confident 15 -> 14, self-fixes within 50 m 15 -> 14, agrees with GT calibration True -> True
  flight 06: offset 0.1 -> 358.2 deg, field of view 21.0 -> 21.2 deg, confident 11 -> 11, self-fixes within 50 m 7 -> 7, agrees with GT calibration None -> None
  flight 10: offset 0.0 -> 0.0 deg, field of view 20.0 -> 20.0 deg, confident 0 -> 0, self-fixes within 50 m 0 -> 0, agrees with GT calibration None -> None
  H1 (primary): False -> True | H2 (secondary): False -> False

Per-photo agreement (same photos, same order): final outcome within 100 m, and map-stage verification
  c16 p_c16_single_01_cross                         outcome identical 163/164, map-stage verification identical 162/164
  c16 p_c16_single_01_same                          outcome identical 163/163, map-stage verification identical 162/163
  c16 p_c16_single_04_cross                         outcome identical 147/148, map-stage verification identical 148/148
  c16 p_c16_single_04_same                          outcome identical 148/148, map-stage verification identical 148/148
  c16 p_v2_single_01_cross_self_r200c280f_qv2       outcome identical 162/164, map-stage verification identical 161/164
  c16 p_v2_single_01_same_self_r200c280f_qv2        outcome identical 163/163, map-stage verification identical 162/163
  c17 p_c17_single_01_cross                         outcome identical 159/164, map-stage verification identical 161/164
  c17 p_c17_single_01_same                          outcome identical 163/163, map-stage verification identical 160/163
  c17 p_c17_single_04_cross                         outcome identical 148/148, map-stage verification identical 146/148
  c17 p_c17_single_04_same                          outcome identical 148/148, map-stage verification identical 148/148
  c18 p_c18_single_01_cross                         outcome identical 159/164, map-stage verification identical 161/164
  c18 p_c18_single_01_same                          outcome identical 163/163, map-stage verification identical 160/163
  c18 p_c18_single_04_cross                         outcome identical 148/148, map-stage verification identical 146/148
  c18 p_c18_single_04_same                          outcome identical 148/148, map-stage verification identical 148/148
  c19 p_c19_single_01_cross                         outcome identical 163/164, map-stage verification identical 162/164
  c19 p_c19_single_01_same                          outcome identical 163/163, map-stage verification identical 159/163
  c19 p_c19_single_04_cross                         outcome identical 148/148, map-stage verification identical 148/148
  c19 p_c19_single_04_same                          outcome identical 148/148, map-stage verification identical 147/148
  c20 p_c20_single_01_cross                         outcome identical 159/164, map-stage verification identical 161/164
  c20 p_c20_single_01_same                          outcome identical 162/163, map-stage verification identical 158/163
  c20 p_c20_single_04_cross                         outcome identical 147/148, map-stage verification identical 147/148
  c20 p_c20_single_04_same                          outcome identical 148/148, map-stage verification identical 148/148
```
