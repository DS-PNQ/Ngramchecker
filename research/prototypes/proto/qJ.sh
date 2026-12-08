#!/bin/bash
# Flight 03 with the earliest frozen C15 design (before any choice informed by flight-03 test results):
# single photo = V0 queries, one +-200 m pass over the top 5, no refinement, no fallback (labels from the no-drift-tracking filter run);
# filter = no drift tracking, C8-gated AMCL on every photo without a fix, no re-anchoring. Four seeds.
PY=../nbtest/venv/bin/python
export QTAG=_frz
THREADS=2 $PY p_v2_single.py same self > p_v2_single_same_frz.log 2>&1 &
THREADS=2 $PY p_v2_single.py cross self > p_v2_single_cross_frz.log 2>&1 &
wait
export TRACK_BIAS=0 LOST_N=0 REANCHOR=0
for pair in "0 1" "2 3"; do
  for s in $pair; do THREADS=2 $PY p_v2.py $s cold _frz > p_v2_cold_s${s}_frz.log 2>&1 & done
  wait
done
echo done > qJ.done
