# Self-review of `main.tex` (research-paper-writing skill)

This review follows the workflow in `.claude/skills/research-paper-writing`
(`references/paper-review.md`). Each item is marked **pass**,
**needs revision** (fixed in this round unless noted) or **needs new
experiment**.

## Story (backward reasoning)

- **Problem.** A GNSS-denied localizer must decide which match to trust, when
  to re-localize and how to adapt retrieval, without ground truth.
- **Why it is unsolved.** Fixed thresholds ignore the look-elsewhere effect.
  Adaptation needs labels that the drone lacks.
- **Insight.** A running localizer already holds two references: places it
  knows to be wrong (null distributions) and positions it trusts (labels).
- **Contributions.**
  - C8/C12: a corrected and calibrated recovery gate.
  - C9/C13: the filter as teacher.
  - C15: verified registration.
  - Negative results.

## Reverse outline of the revised Introduction

| Paragraph | Topic sentence | Maps to thesis |
|---|---|---|
| 1 | Real flights are harder than the retrieval benchmarks | task and gap |
| 2 | Sequential filtering helps, but AMCL recovery causes the catastrophic errors | failure of prior method |
| 3 | The root issue is statistical (look-elsewhere), and adaptation lacks labels | technical challenge |
| 4 | **New:** a running localizer can calibrate itself from wrong places and trusted positions | insight |
| 5 | Five contributions, each with its evidence | contributions |
| 6 | Against ContinuLoc: matches or beats, with an honest split by test set | experiments |

Before this round, paragraph 4 was missing. The contributions list never
named the idea that unifies them, and the paper's title ("Verify, Then Trust")
was not explained in the introduction.

## Five-dimension checklist

### 1. Contribution

- **New knowledge: pass.** Null distributions and labels from the filter
  itself calibrate three decisions. Negative results are also reported.
- **Non-trivial failure case: pass.** AMCL drives 21% of frames more than
  500 m off on flight 03.
- **Non-obvious idea: needs revision (done).** The unifying insight is now
  stated explicitly in the abstract, the introduction and the conclusion.
  Novelty of C15 alone is low to medium: it is null-calibrated geometric
  verification. The paper says so in the report and does not oversell it.

### 2. Writing clarity

- **Reproducibility: pass.**
  - The appendix lists the hyperparameters.
  - The prototypes and their README give the exact run order.
- **Motivation per module: pass.** Each method subsection opens with the
  failure it addresses.
- **Consistent terms: pass.** "Fix", "verified", "null study",
  "Median@Success", "same-area" and "cross-area" are used the same way
  throughout.
- **One message per paragraph: needs revision (done).**
  - The abstract was rewritten in the challenge → insight → contribution
    form.
  - The old last paragraph of the introduction mixed flight 03, flight 04
    and protocol caveats. It is now one comparison paragraph.
  - The conclusion is split into four paragraphs: answer, evidence,
    negative results, and boundaries with next steps.

### 3. Experimental strength

- **Meaningful gains over strong baselines: partly.** On flight 03, recall
  against ContinuLoc with GIM is within noise (one photo is 0.7 points).
  The real gains are:
  - accuracy: a median 5–8× smaller than ContinuLoc reports before GIM;
  - flight 04 same-area: 100% against 88.03%.
- **Consistent across settings: partly.** On flight 04 cross-area, single
  photos only tie (82.4% against 81.12%). The paper states this in the
  abstract, the introduction, Section 7 and the limitations.
- **Failure cases reported: pass.**
  - Flight 01.
  - The flight 04 cross-area misses.
  - Three negative results.
  - The DINOv2 fallback.

### 4. Evaluation completeness

- **Ablations: pass.**
  - Drift tracking, AMCL only when lost, and re-anchoring (Table 6).
  - Attitude assignments.
  - Search radius and cascade.
  - V0, V1 and V2 queries, chosen by cross-validation without ground truth.
  - The fallback with and without label propagation.
- **Fair baselines: needs new experiment (not possible here).**
  - (Corrected 2026-12-23: ContinuLoc's code and test splits are public now, see `../continuloc_check.md`.) They were not when we ran, so we use stand-ins
    of the same size.
  - (Updated 2026-12-24: its Zurich and Zuchwil photos are public now. C34 runs the zero-shot system on its own test photos there, see `../prereg_c34.md`.)
  - Running GIM itself on our stand-ins would make the recall comparison
    exact on our photos. This is the most valuable missing experiment.
- **Standard metrics: pass.** ContinuLoc's own metrics: recall within
  100 m and Median@Success.
- **Hard enough data: pass.** Three real flights, one weakly calibrated, and
  a cold start over a map of 52–64 km².

### 5. Method design soundness

- **Realistic setting: needs revision (stated).**
  - Simulated VIO.
  - Logged heading and attitude.
  - 24 positioned calibration photos.

  All are in the limitations and in the conclusion's last paragraph.
- **Robust without retuning: pass.** Flight 04 was run with every setting
  fixed on flight 03. Only the camera calibration and the null studies, which
  are automatic, were redone.
- **Net benefit: pass.** Verification costs about 2 s per registration on a
  CPU. That cost buys the removal of all catastrophic errors.

## Claim-evidence map (abstract and introduction)

| Claim | Evidence | Status |
|---|---|---|
| Fixed thresholds accept more false peaks the larger the window (30–100%) | Fig. 2 and Section 6.1: 30–41% at 0.5 km, 99–100% at 4–8 km | supported |
| The conformal gate keeps false acceptance close to nominal from 0.5 to 7 km | Table 3: 1.3–8.1% at α = 0.05 (reduced scale) | supported after weakening from "matches the nominal rate at every size" |
| A self-trained adapter matches a ground-truth one | Table 4: 50 m and 74% against 51 m and 73% (flight 03) | supported |
| ~~The registration null reached at most 22 inliers~~ (round 3: that window partly contained the true place). Now: no place clear of the true one passed the gate, against a median of 244 inliers at right places | Sections 6.5 and 6.6, `c15_null_overlap.json` | supported (corrected in round 3) |
| Every photo within 100 m in all four seeds, median 5.9 m (flight 03) | Table 6, four seeds | supported, now labelled as the development flight; the frozen design reaches 92.3% |
| Single photos: 100% on both stand-ins, against 99.33% and 98.00% | Table 8; the gap is within noise, as the paper states | supported, framed as a match |
| Median 5–8× smaller than ContinuLoc before GIM | 4.5–5.7 m against 30.98–36.30 m | supported; no GIM medians exist, as the paper states |
| Flight 04: 100% and 82.4% against 88.03% and 81.12% | Table 9, one seed | supported, framed as a gain and a tie |
| Filter on flight 04: all but the first photo within 100 m | Section 6.5, one seed | supported |
| C8 cuts frames more than 500 m off from 21% to 3% | Section 6.1, full scale | supported |
| No labels from the flight beyond 24 calibration photos | Method: the adapter and fallback use self-labels | supported |

## Changes made in this round

1. **Abstract** rewritten in the challenge → insight → contributions form,
   with one claim per sentence. The overclaim about the conformal gate was
   removed, and the negative results are named.
2. **Introduction:**
   - The insight paragraph ("verify, then trust") was added.
   - The statistical paragraph now covers registration thresholds and labels,
     not only recovery.
   - The C12 claim was weakened to match Table 3.
   - The C15 bullet was trimmed.
   - The comparison paragraph was rewritten.
3. **Section 7** opens with a topic sentence that states the result and its
   qualification.
4. **Conclusion** follows the template: problem and idea, evidence, insight
   from the negative results, then boundaries and next steps.

## Round 2: development set and held-out flight

A check for test-set tuning found no ground truth in any runtime decision.
It did find that four parts of C15 were added after inspecting flight 03 test
results, so flight 03 is a development set.

- **Fixed in the paper.**
  - The abstract, introduction, Section 7, limitations and conclusion now
    present flight 03 as development and flight 04 as held out.
  - Section 7 lists the four test-informed changes.
- **New experiment.** The design as first frozen was rerun on flight 03, on
  both single-photo splits and four filter seeds:
  - single photos: 94.8% and 97.4% within 100 m, against 100% and 100% for
    the final design;
  - filter: 92.3% within 100 m, against 100%;
  - last 20%: 72.4%, against 100%.

  The frozen design would not have beaten ContinuLoc with GIM on flight 03.
- **Claim corrected after checking the data.** The first draft said seeds 2
  and 3 failed because fixes were sparse. The data shows accurate fixes on
  most failing photos and a collapsed particle cloud, so the text now says
  that.
- **Leakage test, new.** Every logged position of flight 04 was replaced by
  a wrong one (1.5–4 km away) and the single-photo stage was re-run. Every
  decision on all 296 test photos was identical, including the fallback's
  choices for the 48 photos that used it. The reported errors changed. The
  Kaggle notebook `research/notebooks/uav_c15_verify_kaggle.ipynb` repeats
  this test.
- **Independent re-run, new.** The Kaggle notebook re-ran flight 04 on GPUs.
  - Filter: reproduced.
  - Leakage test: passed.
  - Single photos: 99.3% and 79.7%, against 100% and 82.4% here.

  Small numerical differences moved the null-study maxima, and therefore the
  inlier thresholds, by about 5%. The cross-area claim is now stated as "no
  winner, either way across runs". A new limitation covers how sensitive the
  thresholds are.
- **Experimental strength, revised.** The fair evidence against the state of
  the art is flight 04: a clear gain on same-area, a tie on cross-area, one
  run.

## Round 3: pre-registered improvement (C16)

- **Why.** The user asked for a better method without tuning to the test set.
  C16 was pre-registered in `research/prereg_c16.md` and committed before any
  development or evaluation run. That file defines the method, the rules that
  set every parameter from data without ground truth, the flights, the
  metrics and the decision rule. Three amendments were added, each with its
  reason, all before any development record existed. The evaluation ran once.
- **Development finding.** No look-alike wrong place passed the gate (0 of 480
  per flight). There was no tail to fit, so the pre-registered fallback set
  the map thresholds at 40.
- **Post-hoc finding, after freezing.** C15's null windows partly overlapped
  the true place. All 6 null passes on flights 01, 03 and 04 came from such
  windows, so C15's thresholds of 70, 160 (flight 04) and 44 (flight 03) were
  set by partial true matches.
- **Results (Table 8), paired against C15 with exact McNemar:**
  - flight 01 same-area: 74.8 vs 74.2, no detectable difference;
  - flight 01 cross-area: 60.4 vs 56.7, better, 6/0, p = 0.031;
  - flight 04 same-area: 100 vs 100;
  - flight 04 cross-area: 89.9 vs 82.4, better, 11/0, p = 0.001;
  - no false accepts in any run.

  C16 is adopted under the pre-registered rule.
- **Claim-evidence check of the new claims.**
  - "Just beyond two standard errors above ContinuLoc with GIM" (abstract):
    +8.7 points against a 2-SE margin of 8.2 points, so less than one photo
    beyond the margin. The text says so, and says that flight 04 was not
    blind for C16. **pass**
  - "Improves the cross-area split on a flight never used before" (abstract):
    p = 0.031, and it would not survive a Bonferroni correction over the four
    comparisons. This is stated in Section 6.6 and in the limitations.
    **pass, with the qualification in the text**
  - "Most of the gain comes from the longer candidate list" (contribution 5):
    exploratory, and labelled as such. 14 of the 18 gains were accepted at
    ranks 6–10. **pass**
  - "Error-controlled" in the name: the tail model was never fitted. The
    limitations say the error control is not established and give the
    1.2% upper bound. **pass (name kept because it is what was
    pre-registered)**
- **Not done, and why.**
  - Flight 03 (the optional non-regression check) was not run; it is the
    development flight and saturated at 100%.
  - No GPU re-run of C16.

## Open items (not fixable by writing)

- Run GIM on our stand-in test sets, or obtain ContinuLoc's splits.
- Test on real VIO.
- Heading without the logged yaw: C17 measured the cost (Round 5). Still open:
  a null for the best-of-12 score, a null of reversed headings near the
  photo's own label, a rotation-invariant retrieval descriptor, a coarse
  heading prior, and a run without the yaw for training photos and the
  filter as well.
- Run the full-scale GPU notebook. So far it is only smoke-tested on a CPU.
- Run more seeds on flight 04, and a third held-out flight. Single photos:
  done in C23 (Round 10). For the filter it is still open.
- Pre-register and test a lower map threshold (the photos C16 misses often
  register correctly with 9–39 inliers; no wrong place exceeded 8) on a new
  flight. This applies only while the heading is known: without it, C17
  accepted a wrong place at exactly 40.
- Re-run C16 on GPUs to see whether it is steadier than C15 across hardware.

## Round 4: external critique (methodology and experiments)

| Point | Verdict | Action |
|---|---|---|
| Logged yaw/attitude makes the problem 2-DoF, unlike ContinuLoc's 4-DoF; magnetometers are disturbed under jamming | valid | limitation strengthened |
| 24 known-position calibration photos; flights 06 and 10 dropped (selection bias) | valid (5 of UAV-VisLoc's 11 flights were downloaded) | limitation strengthened |
| VIO simulated from the true track, never fails | valid (2–4% scale bias, 2% noise, 0.5°/photo heading walk, no dropouts) | limitation made explicit |
| Self-labels come from a filter that passed through test photos | checked by experiment. The filter is causal, so cross-area labels cannot depend on test photos. Same-area: the flight 04 filter was re-run without looking at any test photo (`qL.sh`); single photos 93.9% (map) and 100% (fallback), against 93.2% and 100% | added to Section 7 |
| Same-area 100% relies on overlapping training photos | valid, already disclosed | unchanged |
| Stand-in test sets; flight 04 not blind for C16 | valid, already disclosed | unchanged |
| Conformal exchangeability violated (fixes on easy terrain, recovery on hard; sequential calibration) | valid | limitation sharpened |
| C16's tail model never fitted; gain from top-10; Bonferroni p_adj = 0.125 (0.03125 × 4; earlier written 0.124) | valid, already reported | p_adj stated |
| C12 and C13 not in the final system; paper reads as a development log | valid | new limitation |

## Round 5: heading search instead of the logged yaw (C17)

- **Why.** The user asked for heading search instead of the logged yaw. It
  answers the strongest point of Round 4: our search is over position only,
  while ContinuLoc's also covers heading. C17 was pre-registered in
  `research/prereg_c17.md` and committed before any C17 record. One amendment
  followed a two-photo smoke test, before any record. The evaluation ran
  once. A container restart interrupted it, and the interrupted steps were
  re-run from their start (deterministic; logged in the pre-registration).
- **Result (Table 9).** The hypothesis (flight 04 within 5 points of C16 on
  both splits, with no false accepts) does not hold. C17 is worse on every
  split of both flights by exact McNemar:
  - flight 04 same-area: 95.3 vs 100, 0/7, p = 0.016;
  - flight 04 cross-area: 64.9 vs 89.9, 2/39, p < 0.001;
  - flight 01 same-area: 69.3 vs 74.8, 2/11, p = 0.022;
  - flight 01 cross-area: 37.2 vs 60.4, 4/42, p < 0.001.

  Flight 01's cross-area split has one false accept. It is a nearly reversed
  match 205 m from the truth, at exactly the threshold; C16 placed the photo
  within 4 m. Heading is recovered to a median of 2.1–6.4°, and Median@Success
  is unchanged.
- **Claims changed because of this round.**
  - "Makes no false accepts" was drafted for C17 from the flight 04 results
    before flight 01 finished. It was removed from the abstract, the
    contribution list, Section 6.7 and the conclusion. Each now states the
    false accept.
  - "Recovers heading to a median of about two degrees" (abstract) became
    "2 to 6 degrees": flight 01's cross-area split has a median of 6.4°.
  - "The matcher is not the limit" is now restricted to flight 04. On
    flight 01, 4 and 7 lost photos failed stage 1 at a near heading.
  - The SOTA section, Table 11, the limitations and the conclusion now say
    that every result before C17 uses the test photo's logged yaw. Without it,
    the cross-area split of flight 04 falls clearly below ContinuLoc with GIM
    (−16.3 points, 2 SE 10.2), though it stays above ContinuLoc without GIM.
- **Claim-evidence check of the new claims.**
  - "The single-photo results depend on the heading log": every split is
    "C17 worse" under the pre-registered rule. **pass**
  - "The loss is in retrieval": exploratory and labelled so, with ground
    truth on test photos. On flight 04, 30 of 39 cross-area losses are
    place-retrieval losses. On flight 01, 19 of 42 are heading-retrieval
    losses, and 7 failed stage 1. The text gives both mixes. **pass**
  - "Neither the null nor the development data could have priced it" (the
    false accept). The null starts at r + 600 m by design. In development,
    photos warped by 180° at their own label reached at most 6 gated
    inliers. This was checked after the fact and is stated as such. **pass**
  - "One false accept among 391 accepted photos does not measure a rate":
    stated, with no rate claimed. **pass**
- **Not done, and why.**
  - No GPU re-run of C17.
  - Training photos, self-labels and the filter still use the logged yaw, so
    a drone with a poor heading log for the whole flight is untested.
  - The follow-ups are listed in the open items. Each needs its own
    pre-registration; choosing them from these test results would be
    fitting the test set.

## Round 6: wrong-heading null near the label (C18)

- **What was run.** Pre-registered; the null was collected and the thresholds
  frozen and committed before the evaluation. One threshold changed (flight
  04, ±200 m, 40 → 48). The evaluation ran once on both flights.
- **Claim-evidence check of the new claims.**
  - "H fails": photo 743 is still a false accept on flight 01 cross-area. The
    paper states that this was known at freezing, not discovered at
    evaluation. **pass**
  - "Non-inferior to C17 on every split": the paired 95% interval's lower end
    is −2.0 points on flight 04 same-area, above the −5 margin; the other
    splits are identical. **pass**
  - "The pipeline is deterministic": flight 01 changed 0 decisions with
    identical parameters. **pass**
  - "The raised threshold removed an accepted registration that may have been
    a wrong match": stated as "may", because the logged position cannot tell
    a wrong heading at the right place from a right one at 46 inliers. **pass**
  - The Lean exclusion argument assumes the logged heading of training photos
    is within 56° (flight 04) / 47° (flight 01) of the truth; stated in the
    method. **pass**
- **Not done, and why.** Headings 30–90° off and wrong places between the two
  nulls are not sampled. A coarse heading prior and a rotation-invariant
  descriptor need their own pre-registrations.

## Round 7: external critique (sensors, structure, statistics)

| point | verdict | action |
|---|---|---|
| Yaw dependence; C17 loses 25.0 / 23.2 points cross-area; C18 did not fix the reversed false accept | valid, already reported | C19 (coarse ±30° heading prior) pre-registered and running |
| Pitch/roll dependence | partly valid: jamming corrupts yaw (magnetometer), while pitch/roll come from gyro + gravity and stay bounded; but our pitch/roll are logged GNSS-aided values and their tolerance is unmeasured | new limitation "Attitude without the magnetometer" |
| VIO simulated, never fails | valid, already a limitation | needs real frame-to-frame VO (not done) |
| Calibration needs 24 positioned photos; flights 06/10 dropped (selection) | valid, already a limitation | none beyond the statement |
| Internal labels C8–C19 hard to read | valid | Table 1 "rounds at a glance": descriptive name, scale, in final system or not |
| Final system does not integrate C10/C12/C13 | valid, already a limitation | Table 1 makes it visible up front |
| C16's tail model never fitted; α = 0.01 control not established | valid, already a limitation, but the method section said "controls" and the heading said "error-controlled" | method sentence now "designed to control … not established"; section renamed "Null-calibrated verification of ten candidates" |
| No multiplicity correction; flight 01 gain does not survive Bonferroni | valid, already in the evaluation text and limitations, but not in the abstract, contributions, intro or Table 8 | all four now state it. Adjusted p corrected from 0.124 to 0.125 (0.03125 × 4) |
| (from the writing-standards report) photos within a flight are correlated, so per-photo McNemar is optimistic | valid | new limitation "Paired tests treat photos as independent" |

## Round 8: C19 results

- Claims checked against `c19_results.json`:
  - "H1 holds": verdicts vs C17 are better / better on both cross-area splits,
    non-inferior / non-inferior on same-area. **pass**
  - "H2 fails": verdicts vs C16 are worse on both cross-area splits. **pass**
  - "Photo 743 no longer a false accept": stated together with "by
    construction, not evidence". **pass**
  - Heading error 6.4° on flight 01 cross-area: the cause is stated as not
    analysed; the earlier draft's mechanism was removed as unsupported. **pass**
  - "The cross-area loss sits in retrieval": supported by place-only rank-1
    retrieval 39.9% vs 47.3% (flight 04); flight 01 shows the same direction
    (27.4% vs 36.0%). **pass**
- Generator bug: `collect_c19.py` wrote literal `\n` and a macro name with a
  digit; fixed before the macros were used.

## Round 9: C20–C22 results

- Claims checked against `c20_results.json`, `c21_results.json`, `c22_results.json`:
  - C20 "H fails": verdicts non-inferior / inconclusive / non-inferior /
    inconclusive, one false accept (photo 733, 108 m, via the fallback). **pass**
  - C20 "median error rises from 10–18 m to 25–28 m": Median@S 10.4/10.3/18.0/15.6
    → 28.2/26.0/26.3/25.5. A first draft said "about 10 to 26–28 m", which was
    wrong for flight 01; corrected. **pass**
  - C20 "h·tan δ": a first-order geometric estimate (median 22 m at 540 m);
    stated "of the order of", not as a bound (a draft of the report said
    "bounded below"; corrected). **pass**
  - C21 "H fails": +0.0 / −0.3 / −12.0 points; dropout 0.0 / 0.3 / 24.1%. **pass**
  - C21 post hoc dropout analysis labelled as not pre-registered. A draft said
    the cloud "spreads over kilometres"; unsupported, removed. A draft of the
    report gave "low-texture farmland" as the cause for flight 01; unsupported,
    removed. **pass**
  - C22 "H1 fails, H2 fails": 03 and 04 agree (−1.5°, −0.6°; ratio 1.001,
    0.996), 01 fails (−3.8°, 0.979), 06 fails (7 of 11 within 50 m), 10 fails
    (no confident photo). **pass**
  - C22 flight 06: the four far self-fixes (340–372 m) are not explained by
    heading (both survey headings affected); cause stated as not analysed. **pass**
- Process: the session restarted mid-queue; two runs that had written nothing
  were re-run from scratch. Flights 10 and 06 of C22 ran in a parallel lane; the
  queue's duplicate 06 run was stopped and it scored once without 06 (that
  partial output was seen); scoring was re-run with all five flights. All logged
  in the pre-registrations.

## Round 10: C23 results

- Claims checked against the stored notebook (`collect_c23.py`,
  `c23/c23_printed.json`):
  - "Both hypotheses fail": 67 of 719 accepted photos are false accepts (9.3%,
    upper bound 11.3%), and 366 of 891 same-area photos are within 100 m
    (41.1%). Rates, bound and sums recomputed. **pass**
  - "Neither verdict can change" without the shifted stretch of flight 06:
    bounds over every split of the printed counts, 7.8 to 9.5% and 39.9 to
    41.9%. **pass**
  - Flight 11's false accepts are "probably right places with a wrongly
    computed position": after the fact and labelled so. The evidence is C26's
    registrations and the logged tilts (`c23_after.py`), not C23's photos.
    **needs the per-photo outputs of the run** (`full_outputs.zip`)
- Claims corrected because of C23:
  - "The evidence of safety is empirical: no false accept in the evaluation"
    (limitations) held for flights 01 and 04 only. The item now says that the
    error control fails on new flights.
  - The C16 contribution and the conclusion said "no false accepts" and the
    abstract did not mention new flights. All three now report C23.
  - "The flights we could not use" (C26) became "seven more flights": C16 runs
    on four of them.
