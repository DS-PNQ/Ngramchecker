# Pre-registration: C16, error-controlled verification

Written and committed on 2026-12-09, before any C16 development or evaluation run. The commit that adds this file is
its timestamp; the scripts it names are committed with it, in `research/prototypes/proto/`. After that commit,
nothing below changes. If a bug is found later (the code not doing what this document says), the fix and the
results before and after it are both reported.

## Why

C15 accepts a map registration when its inlier count reaches `max(40, 2 × the largest count at 96 wrong places)`,
with a loose geometric gate (scale 0.85–1.18, rotation within 15°). Facts known before this document:

- The threshold is set by a single sample. On flight 04, 2 of 96 wrong-place registrations passed the gate at
  ±200 m and 3 of 96 at ±280 m; the largest of them (35 and 80 inliers) set the thresholds at 70 and 160.
- The wrong places are chosen with ground truth (600–1500 m from the true position), which C16 avoids.
- The independent GPU re-run moved these thresholds (70 → 74, 160 → 152) and the single-photo results
  (100% → 99.3% same-area, 82.4% → 79.7% cross-area on flight 04).
- On flight 04 cross-area, C15's map stage verified 76% of the test photos.

## What was known about the evaluation flights when this was written

- **Flight 01:** never run on the single-photo protocol, by C15 or anything else. Its sequential C15 run and
  self-labels exist; I know its sequential results. This is the only blind evaluation.
- **Flight 04:** not blind. C15's aggregate results are known (same-area 100%, cross-area 82.4%), and its per-photo
  decisions were looked at during the leakage test and the GPU comparison.
- **Flight 03:** the development flight of C15 (100%, 100%), so it is not evidence. It is an optional non-regression
  check only.

## Hypothesis

H1: an error-controlled acceptance rule raises single-photo R@100 where C15 leaves photos unverified, without raising
false accepts above the budget. The rule is a geometric gate calibrated on positives, plus an inlier threshold from a
fitted null tail at a per-photo false-accept budget of α = 0.01, and it tries 10 candidates per pass instead of 5.

## Method

The method is fixed by `c16.py`, `p_c16_dev.py`, `c16_freeze.py`, `p_c16_single.py` and `p_c16_d2d.py`.

**Unchanged from C15:**
- camera calibration;
- V2 query descriptors;
- the self-labels and the InfoNCE retrieval adapter trained on them;
- candidate peaks (separated by at least 400 m);
- the matcher, rendering and RANSAC;
- the two passes at ±200 m and then ±280 m, taking the first candidate accepted;
- refinement at ±100 m (kept if it has at least 40 inliers);
- the photo-to-photo fallback procedure with label propagation (`HOPS=2`).

**Changed:**

1. **Candidates:** 10 per pass (C15: 5).
2. **Map gate, per flight**, from the positives:
   - Positives are development registrations that land within 50 m of their self-label.
   - Use the positives with fewer than 100 inliers if there are at least 30 of them; otherwise use all positives.
   - The rotation bound is the larger magnitude of the two ends of the [0.5th, 99.5th] percentile interval, after
     widening that interval by 20% of its width on each side.
   - The ln(scale) bounds are that widened interval itself.
   - The result is intersected with C15's gate, so it is never looser.
3. **Map threshold, per flight and search radius:**
   - Model the gated null inlier count X as P(X ≥ θ) = p · S(θ), where p is the pass rate and S is an exponential
     tail of the excess over 8.
   - Use 95% one-sided bounds: Clopper–Pearson for p, and the chi-square upper bound on the exponential mean.
   - θ is the smallest integer with bound ≤ α / (2 passes × 10 candidates) = 5·10⁻⁴, with a floor of 30.
   - If a radius has fewer than 5 passes, the tail shape is pooled over both radii and both flights.
4. **Tail-model switch, decided by a rule fixed now:**
   - Fit point estimates on the null of the even-indexed development photos and count exceedances on the odd ones,
     then swap.
   - Do this at a per-registration level of 0.01, for each radius and for the fallback.
   - If any held-out exceedance exceeds 0.03, that flight uses a Pareto tail instead (a Hill estimator with a 95%
     lower bound on the index).
5. **Fallback threshold:**
   - The same tail rule on the fallback null, with C15's gate kept.
   - The level is α / 5 = 2·10⁻³ (5 candidate photos).
   - This replaces 2 × the largest of 96 pairs.

### Amendment 1

Added on 2026-12-09, before any development record was collected. The only records seen at that point were a
two-photo smoke test, in which most look-alike nulls returned fewer than 8 matches.

The rules above did not cover a null whose passes are too few to fit a tail even after pooling (fewer than 5). In
that case, that threshold falls back to C15's rule, `max(40, 2 × the largest gated null count)`, applied to the C16
null. This is the conservative choice: it can only make that threshold stricter than the floor of 30. The
fallback-null threshold is handled the same way.

### Amendment 2

Added on 2026-12-09, also before any development record was collected.

A synthetic test of the Pareto switch (rule 4: 10 passes in 240 with counts 9–40) gave a threshold of 2144 inliers,
against 89 for the exponential tail. With a lower-bounded Pareto index below 1, extrapolated to 5·10⁻⁴, the switch
would accept nothing, so it is not a usable fallback. Rule 4 is therefore changed: if the held-out check fails for a
flight, that flight's thresholds use C15's rule on the C16 null (as in amendment 1), instead of a Pareto tail.

### Amendment 3

Added on 2026-12-09, before any development record was collected. This is the last change to the rules.

Rule 2 calibrated the gate on positives with fewer than 100 inliers. That set includes registrations with 1–29
inliers, which no threshold here can accept (the floor is 30), and whose rotation and scale are close to random. The
gate is now calibrated on positives with 30–99 inliers, if there are at least 30 of them, and otherwise on all
positives with at least 30 inliers.

## Development data

These are ground-truth-free and use no test photos.

- **Flights:** 01 and 04.
- **Photos per flight:** 80 photos with a self-label, drawn with seed 16 from the photos that are training photos in
  both splits (k mod 5 ≠ 2 and k < 0.8 T).
- **Labels:** self-labels are the fixes the sequential system accepted. That run, as in C15, saw every photo's image
  but no ground truth.
- **Per photo and per radius:**
  - one positive, at the label plus a uniform offset within 0.6 r;
  - three nulls, at the best look-alike retrieval peaks (raw descriptors, no adapter) at least r + 600 m from the
    label.
- **Fallback null:** each photo against its 4 most similar pool photos whose labels are at least 1 km away.
- **Freezing:** `c16_freeze.py 01 04` writes `c16_params.json`, which is committed before the evaluation. Flight 03
  development data is collected only if the optional flight 03 check is run; it is then added to the parameter
  file without changing the 01 and 04 entries.

## Evaluation (run once)

- **C16:** flights 01 and 04, both splits (same-area: k mod 5 = 2; cross-area: the last 20%). Map stage, then the
  fallback.
- **C15 on flight 01, both splits:** exactly the flight 04 recipe (`qI.sh`): the 200+280 cascade, refine, V2 queries,
  fallback with `HOPS=2`. C15's flight 04 numbers are the ones already reported (CPU).
- **Metrics:**
  - primary: R@100;
  - also R@50, R@25, R@10, median error of the successes, share verified, false accepts (photos accepted but more
    than 100 m from the truth) and registrations.
- **Decision rule:**
  - Per flight and split, compare C16 and C15 paired, on the same photos.
  - An exact two-sided McNemar test with p < 0.05 gives "better" or "worse"; otherwise the verdict is "no detectable
    difference".
  - Against ContinuLoc on flight 04, the two-sample standard-error rule of the verification notebook applies.
- **Reporting:** every flight and split is reported, including regressions. C16 is adopted as the system only if it
  is not worse on any flight or split and is better on at least one. Otherwise C15 stays the system, and C16 is
  reported as a negative or neutral result.

## Known limitations

- One seed, CPU only.
- The tail model can be checked on development data only at levels near 10⁻²; the operating level (5·10⁻⁴) is an
  extrapolation of the fitted tail.
- Flight 04 is not blind. Flight 01's camera calibration (C15's, 24 known-position frames) registered only 12 of 24
  frames, so flight 01 may be hard for both systems.
