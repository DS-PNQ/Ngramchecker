# Pre-registration: C18, a null of wrong headings near the true place

Written and committed on 2026-12-10, before any C18 development or evaluation run. The commit that adds this file is
its timestamp; the scripts it names are committed with it, in `research/prototypes/proto/`. After that commit,
nothing below changes. If a bug is found later, the fix and the results before and after it are both reported, as
amendments below.

## Why

C17 (heading search instead of the test photo's logged yaw, [`prereg_c17.md`](prereg_c17.md)) made one false accept.
Photo 743 of flight 01's cross-area split was accepted 205 m from the truth, at a heading 172° from the logged one,
with exactly the threshold (40 inliers in both stages). C17 had ranked the right place with three headings, about
155°, 35° and 5° from the truth, tried the first and accepted it.

C17's thresholds come from a null of look-alike places at least r + 600 m from the photo's label. That distance keeps
the true place out of the null (C16's lesson: C15's null windows partly overlapped the true place). It also means
that a wrong heading near the true place, a trial that only a heading search makes, is never sampled.

Near the label, a wrong heading can be sampled without that risk. Take a hypothesis at least 90° from the true
heading. To be the true alignment, a registration would need a stage-1 rotation of about 90° or more, but C17's frozen
stage-1 bound is 24.4° (flight 04) or 28.6° (flight 01). Stage 2 then starts at least 61° from the truth, beyond C16's
gate (9.4° and 13.6°). Every registration that passes these gates is therefore a wrong match near the true place.

C18 asks whether a ground-truth-free null of such trials prices this failure, and what it costs.

## What is known when this is written

- C17's results on flights 04 and 01, both splits (paper Section 6.7, Table 9), including the false accept above and
  the exploratory loss analysis.
- C17's per-photo logs, which hold the statistic of every accepted photo. Beyond the paper's analyses, we have looked
  at them only for photo 743.
- C17's development records (`c17_dev_FL.json`, kind `tol`): at δ = 90° and 180° near the label (offset within
  120 m, searched at ±200 m; 40 photos per δ per flight), no registration had 8 or more inliers within the stage-1
  gate; the best had 6. We looked at this after C17's evaluation.
- So flights 04 and 01 are **not blind** for this question. On flight 01's cross-area split, whether C18 rejects
  photo 743 follows from its frozen ±200 m threshold alone (rejected if and only if that threshold exceeds 40). It is
  reported, but it is not evidence.

## Hypotheses

- **D (descriptive, no ground truth):** the wrong-heading null's pass count and largest statistic, per flight and
  radius, against C17's look-alike null (0 of 960 checks per flight passed stage 1).
- **H (C18):** with thresholds that also cover the wrong-heading null, C18 makes no false accept on any split of
  flights 04 and 01, and is non-inferior to C17 (5-point margin, C17's rule) on every split.
- **If no threshold changes,** C18 is C17. No evaluation is run, H fails (C17's false accept stands), and the result
  is that this null, at this size, does not price the failure.

## Method

Fixed by `p_c18_dev.py`, `c18_freeze.py`, `c18_compare.py`, `qO.sh` and `qP.sh`, with C17's `p_c17_single.py` and
`p_c17_d2d.py` and the shared `c16.py` and `c17.py`. The only change to C17's scripts is an output-name option in
`p_c17_single.py` (`TAG`, default unchanged), so that C18's outputs do not overwrite C17's.

**What changes from C17:** only the map thresholds, per flight and radius:

- thr(C18) = max(thr(C17), T_wrong);
- T_wrong comes from `c16.tail_threshold` applied to the wrong-heading null:
  - the statistic is C17's: the smaller of the two stages' gated counts under C17's frozen gates;
  - the level is C17's per-registration level, α/20 = 0.0005 with α = 0.01 per photo;
  - the positive values are pooled over both flights and both radii;
  - the tail model is the flight's frozen C16 model (exponential on both flights);
  - the fallbacks are those of C16's amendments 1 and 2: with fewer than 5 pooled passes, the threshold is
    max(40, 2 × the largest statistic).

Everything else stays C17's frozen value: τ, sign, hypotheses per place (m = 3), gates, 10 candidates per pass,
passes at ±200 m then ±280 m, and the fallback with its threshold. The fallback's own null is not extended (see
limitations).

With about 500 checks per flight and radius, a level of 0.0005 cannot be resolved by counting. The threshold rests
on the tail model's upper confidence bounds or on the C15 rule. A handful of passes can therefore raise it steeply.
In a test of `c18_freeze.py` on synthetic records with a 1% pass rate, it rose to 73–145.

## Development data (`p_c18_dev.py`, flights 04 and 01)

Ground-truth-free and test-photo-free. The photos are C16's and C17's 80 development photos per flight (training
photos in both splits, drawn with seed 16). Self-labels give positions, and the training photos' logged yaw is the
heading reference.

- **Wrong-heading null.**
  - Photos: all 80, at both radii (±200 and ±280 m).
  - Hypotheses: every one of C17's 12 that is at least 90° from the logged heading (6 or 7 per photo).
  - Window: a separate one for each hypothesis, centred at the label plus an offset drawn uniformly in a disc of
    radius 200 m (seed 18). A disc of 200 m matches the paper's definition of the right place.
  - Check: C17's two-stage check with C17's frozen sign, recorded raw. Stage 2 runs whenever stage 1 has at least 8
    inliers within the scale gate, at any rotation, as in C17's development. The frozen stage-1 gate is applied at
    freezing.
- **Also reported, not used:**
  - passes among hypotheses at least 135° off (nearly reversed);
  - passes among hypotheses ranked in the top 3 at the label's cell (raw descriptors, no adapter), the ones C17
    would be likely to try;
  - a ground-truth-free cost: C17's development positives (`c17_dev_FL.json`, kind `pos`) accepted at C17's
    thresholds and at C18's.
- **Smoke test.** After this commit, one run with `LIMIT=1` on flight 04 checks that the code runs. Its output is
  deleted without reading the records; only the run time and the record count are looked at.
- **Freezing.** `c18_freeze.py 04 01` writes `c18_params.json` and `c18_freeze.json`. Both are committed before any
  evaluation.

## Evaluation (run once, only if a threshold changed)

- **Runs (`qP.sh`).** For each split, `p_c17_single.py` with `c18_params.json` (`TAG=p_c18_single`), then
  `p_c17_d2d.py` on its unverified photos. Order: 04 same, 04 cross, 01 same, 01 cross.
- **Comparison (`c18_compare.py`).** C18 against C17 (primary) and against C16, paired on the same photos:
  - Exact two-sided McNemar on R@100: p < 0.05 gives "worse" or "better".
  - Otherwise, the 95% paired bootstrap interval of the difference (10,000 resamples, seed 18): a lower end above
    −5 points gives "non-inferior (5-point margin)", else "inconclusive".
  - Also reported: false accepts (and which photos), R@50, R@25, R@10, Median@Success, map and fallback shares,
    registrations, the heading error of accepted photos, and, on flight 04, ContinuLoc with GIM by the
    two-standard-error rule.
- **Reading H.** As stated above. If H holds, the paper says the wrong-heading null removes this failure on these
  flights at the measured cost. If not, it reports what remains.

## Known limitations

- **Not blind.** Flights 04 and 01 are not blind for this question. A blind test needs a new flight.
- **Rare events.** C17 made one false accept among 391 accepted photos. About 620 test photos cannot show that a
  false-accept rate went down, only whether any false accept remains.
- **Coverage of the nulls.** The null covers headings at least 90° off within about 200 m + r of the true place. Other
  trials are left as they were:
  - Wrong places beyond r + 600 m: C17's look-alike null.
  - Headings 30–90° off at the right place: only the gates.
  - Wrong places between these two ranges: not sampled at any heading.
- **The fallback** (photo to photo) is unchanged. Its null pairs photos at least 1 km apart.
- **Size and setup.** 80 photos per flight, one seed, CPU only.

## Run log (not an amendment)

- 2026-12-10, after the commit of this file: smoke test with `LIMIT=1` on flight 04 (12 records, 28 s, exit 0); its
  output was deleted unread.
- 06:46–07:39 UTC: `qO.sh` collected the null (960 checks per flight; 6 hypotheses per photo throughout) and froze.
  Thresholds changed on flight 04 at ±200 m only (40 → 48, from C16's fallback rule, max(40, 2 × 24), because
  fewer than 5 passes were pooled). Flight 01's parameters are identical to C17's, so the evaluation of flight 01
  must reproduce C17's results exactly; it is run anyway, as pre-registered, and serves as a determinism check.
  `c18_params.json` and `c18_freeze.json` are committed before the evaluation starts.
- 07:40 UTC to 12:09 UTC: `qP.sh` ran the evaluation once (flight 04, then flight 01; map stage, then the fallback),
  then `c18_compare.py`. A background waiter of the session timed out during the run; the run itself was not
  interrupted. Flight 01 reproduced C17 decision for decision on both splits (0 decisions changed), as required.
  Outputs are in `prototypes/proto/c18/`.
- 2026-12-18 (after the fact): in a full re-run on 2× T4 (`notebooks/runs/full_rerun_2026-12-17.md`), photo 743 of flight 01 (accepted at exactly the 40-inlier threshold here) was not accepted, so the re-run has no false accept. With it, H holds in that re-run (0 false accepts, non-inferior to C17 on all four splits). The pre-registered result stays "H fails"; the paper reports it as on the edge.
