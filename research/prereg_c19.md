# Pre-registration: C19, a coarse heading prior

Written and committed on 2026-12-10, before any C19 development or evaluation run. The commit that adds this file is
its timestamp; the scripts it names are committed with it, in `research/prototypes/proto/`. After that commit,
nothing below changes. If a bug is found later, the fix and the results before and after it are both reported, as
amendments below.

## Why

C17 ([`prereg_c17.md`](prereg_c17.md)) stopped reading the test photo's logged yaw and searched all 12 heading
hypotheses (0°, 30°, …, 330°). It recovered heading well on the photos it placed. But it placed fewer photos than
C16 (logged yaw) on every split of flights 04 and 01, and it made one false accept (photo 743, at a heading 172°
from the logged one). C18 ([`prereg_c18.md`](prereg_c18.md)) raised one threshold and removed neither problem.

The exploratory loss analysis of C17 put most of the loss in retrieval. Taking the best of 12 headings at every map
cell is a look-elsewhere effect of its own:

- Flight 04, cross-area: 30 of 39 lost photos were place-retrieval losses.
- Flight 01, cross-area: 19 of 42 were heading-retrieval losses, and 7 failed stage 1.

A GNSS-denied drone rarely has no heading information at all. A magnetometer disturbed by motors, power lines or the
jamming hardware still gives a coarse heading. C19 asks what such a source is worth: how much of the gap between
C17 and C16 a heading known to within ±30° recovers.

## What is known when this is written

- C16's, C17's and C18's results on flights 04 and 01, both splits, including C17's exploratory loss analysis and the
  false accept above (paper, results sections on C16, C17 and C18).
- Photo 743's false accept used a hypothesis 172° from the logged heading. Under C19, every hypothesis tried is within
  75° of the logged heading (below). So C19 cannot repeat that accept, by construction. If it is gone, that is
  reported, but it is not evidence.
- Flights 04 and 01 are **not blind** for this question: C19 was chosen after seeing where C17 lost photos.
- No C19 record (development or evaluation) exists.

## The prior

- **Source (simulated).** prior = logged yaw + calibrated mount offset (C15's) + e, with e uniform in [−30°, +30°].
  e is drawn once for every photo of the flight, independently, with seed 19 (`c19.prior_headings`). It does not
  depend on the split.
- **Bound.** E = 30° is a scenario, chosen before any C19 run: a compass that is disturbed but not useless. It is not
  a measured magnetometer error.
- **Window.** Only hypotheses within E + 15° = 45° of the prior are tried. Since the nearest hypothesis is within 15°
  of any heading, three facts follow (checked in Lean, `research/paper/lean/PaperMath/Heading.lean`):
  - `prior_window_covers`: if |e| ≤ E, the hypothesis nearest the logged heading is always in the window;
  - `prior_window_bound`, `prior_excludes_far`: every hypothesis tried is within 2E + 15° = 75° of the logged
    heading, so no hypothesis 90° or more off is ever tried;
  - `prior_window_span`: the window holds at most 4 hypotheses (3 except when the prior is exactly halfway between
    two hypotheses, which has probability zero).

## Hypotheses

- **D (descriptive, no ground truth, computed before the evaluation):** on the 80 development photos of each flight,
  with raw descriptors, the share whose right (place, heading) pair is ranked first and the share for which it is
  among the 10 candidates, for C17's ranking and for C19's. A right pair has its place within 200 m of the
  self-label and the hypothesis nearest the logged heading. Also reported: the share with the right place among the
  10 at any hypothesis. No parameter depends on D.
- **H1 (primary):** C19 is better than C17 on both cross-area splits (flights 04 and 01), and not worse on either
  same-area split, by the rule below.
- **H2 (secondary):** C19 is non-inferior to C16 (logged yaw) on all four splits: its verdict against C16 is
  "non-inferior (5-point margin)" or "C19 better".

## Method

Fixed by `c19.py`, `p_c19_dev.py`, `c19_compare.py` and `qQ.sh`, with C17's `p_c17_single.py` and `p_c17_d2d.py`
and the shared `c16.py` and `c17.py`. The only change to C17's scripts is an option `C19_PRIOR=1`, off by default,
that masks the scores of hypotheses outside the window.

**What changes from C17:** only the set of heading hypotheses for each test photo:

- At the map stage, the scores of the 12 hypotheses at every map cell are masked to the window before ranking. A
  place's score is therefore the best over the window, and the candidates are its best (place, hypothesis) pairs.
- In the photo-to-photo fallback, the similarity to each training photo is the best over the window, and that
  hypothesis is the one tried.

**What stays C17's frozen value (`c17_params.json`):** τ, the sign, 3 hypotheses per place, the stage-1 and stage-2
gates, 10 candidates per pass, passes at ±200 m then ±280 m, the map thresholds (40 on both flights and radii), and
the fallback with its threshold. Training photos keep their logged yaw, as in C17.

**Why the thresholds are not recalibrated.** C19 makes at most as many map registrations per photo as C17 (10 per
pass, 2 passes), so the per-photo budget behind the per-registration level (α/20 with α = 0.01) is unchanged. C19
makes no new kind of trial:

- a wrong place at some hypothesis (C17's look-alike null);
- the right place at a hypothesis 15° to 75° off, which C17 also tried, and which the gates must reject.

It removes one kind: the right place at 90° or more off (C18's null). A null collected for the window would
therefore sample trials that C17's thresholds already cover. This departs from the suggestion in
[`lacuna_next_directions.md`](lacuna_next_directions.md) to recalibrate on the window's own null. The reason is to
keep exactly one change against C17, so that the comparison measures the prior alone.

## Development data (`p_c19_dev.py`, flights 04 and 01)

Retrieval only, with no registration. Ground-truth-free and test-photo-free: C16's and C17's 80 development photos
(training photos in both splits, seed 16), with self-labels and the training photos' logged yaw as the reference.
Their prior uses the same draw (seed 19). The output `c19_dev_FL.json` is committed before the evaluation starts.

## Smoke test

After this commit, one run of `p_c17_single.py` with `C19_PRIOR=1` and `LIMIT=1` on flight 04 checks that the code
runs. Its output is deleted without reading the records; only the run time and the record count are looked at.

## Evaluation (run once)

- **Runs (`qQ.sh`).** For each split, `p_c17_single.py` with `C19_PRIOR=1` and `c17_params.json`
  (`TAG=p_c19_single`), then `p_c17_d2d.py` with `C19_PRIOR=1` on its unverified photos. Order: flight 04 (both splits
  in parallel), then flight 01.
- **Comparison (`c19_compare.py`).** C19 against C17 (primary) and against C16, paired on the same photos:
  - Exact two-sided McNemar on R@100: p < 0.05 gives "worse" or "better".
  - Otherwise, the 95% paired bootstrap interval of the difference (10,000 resamples, seed 19): a lower end above −5
    points gives "non-inferior (5-point margin)", else "inconclusive".
  - Also reported:
    - the share of C17's loss recovered, (R@100(C19) − R@100(C17)) / (R@100(C16) − R@100(C17));
    - false accepts (and which photos), R@50, R@25, R@10, Median@Success, map and fallback shares, registrations;
    - the heading error of accepted photos;
    - on flight 04, ContinuLoc with GIM by the two-standard-error rule;
    - an implementation check: every map-stage hypothesis tried lies in its photo's window.
- **Reading H1 and H2.**
  - If H1 holds, the paper says that a heading known to ±30° recovers the stated share of C17's loss on these flights.
  - If H2 also holds, a coarse compass matches the logged yaw here, within the margin.
  - If either fails, the paper reports by how much.

## Known limitations

- **Simulated prior.** The prior is derived from the logged yaw, with independent uniform errors. A real disturbed
  compass has errors that are correlated in time and can exceed 30°. Then the window can miss the true heading, and
  the map stage can only fail or accept a wrong match. This study does not test that case.
- **One scenario.** One bound (E = 30°) and one draw of the errors (seed 19).
- **Not blind.** Flights 04 and 01 are not blind for this question (above). A blind test needs a new flight.
- **Unchanged from C17.** Training photos, self-labels and the filter still use the logged yaw; pitch and roll are
  logged values; 80 development photos per flight; one seed; CPU only.

## Run log (not an amendment)

- 2026-12-10, 14:01 UTC, after the commit of this file: smoke test with `C19_PRIOR=1 LIMIT=1` on flight 04, same-area
  (1 record, 1 registration-log row, 33 s, exit 0). Its output and log were deleted unread.
- Development check (`p_c19_dev.py`, retrieval only, no ground truth), D on the 80 development photos per flight:

  | flight | ranking | top 1 right | right pair among the 10 | right place among the 10 |
  |---|---|---|---|---|
  | 04 | C17 (12 hypotheses) | 18.8% | 40.0% | 68.8% |
  | 04 | C19 (window) | 27.5% | 66.2% | 77.5% |
  | 01 | C17 (12 hypotheses) | 12.5% | 40.0% | 65.0% |
  | 01 | C19 (window) | 23.8% | 70.0% | 76.2% |

  The hypothesis nearest the logged heading was in the window for all 160 photos, as `prior_window_covers` requires.
  `c19_dev_04.json` and `c19_dev_01.json` (in `prototypes/proto/c19/`) are committed before the evaluation starts.
- 2026-12-10, ~18:20 UTC: `qQ.sh` finished (flight 04 then flight 01, no errors). `c19_compare.py 04 01`:
  H1 holds, H2 fails. Outputs copied to `prototypes/proto/c19/` (per-photo arrays in `c19/per_photo/`).
