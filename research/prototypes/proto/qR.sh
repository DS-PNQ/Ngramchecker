#!/bin/bash
# C20, C21, C22, each run once (research/prereg_c20.md, prereg_c21.md, prereg_c22.md). Starts after C19 (qQ.done).
# Two lanes of 2 threads each. Lane A: C20 (dev, descriptors, evaluation on 04 and 01), then C22 (five flights).
# Lane B: C21 (odometry on 04, 03, 01; then the filter with real odometry on each).
cd "$(dirname "$0")"
PY=../nbtest/venv/bin/python
until [ -f qQ.done ]; do sleep 60; done
laneA() {
  for FL in 04 01; do
    [ -f c20_dev_$FL.json ] || FL=$FL THREADS=2 $PY p_c20_dev.py > c20_dev_$FL.log 2>&1
    [ -f cache/q${FL}_v2_c20.npy ] || FL=$FL THREADS=2 $PY q_c20.py > q_c20_$FL.log 2>&1
    for SP in same cross; do
      [ -f p_c20_single_${FL}_$SP.json ] || FL=$FL THREADS=2 C20_TILT=1 TAG=p_c20_single $PY p_c16_single.py $SP > p_c20_single_${FL}_$SP.log 2>&1
      [ -f p_d2d_c16_p_c20_single_${FL}_${SP}_hop2.json ] || FL=$FL THREADS=2 C20_TILT=1 $PY p_c16_d2d.py $SP cache/p_c20_single_${FL}_$SP.npy > p_c20_d2d_${FL}_$SP.log 2>&1
    done
  done
  $PY c20_compare.py 04 01 > c20_compare.log 2>&1
  for FL in 03 01 04 06 10; do
    [ -f c22_selfcal_$FL.json ] || FL=$FL THREADS=2 $PY p_c22_selfcal.py > c22_selfcal_$FL.log 2>&1
  done
  $PY c22_score.py > c22_score.log 2>&1
  touch qR_A.done
}
laneB() {
  for FL in 04 03 01; do
    [ -f cache/vo_$FL.npz ] || FL=$FL THREADS=2 $PY p_c21_vo.py > c21_vo_$FL.log 2>&1
  done
  export THREADS=2 LOST_N=10 REANCHOR=1 VO_REAL=1
  [ -f p_v2_04_cold_s0_c21.json ] || FL=04 $PY p_v2_fl.py 0 cold _c21 > p_v2_04_cold_s0_c21.log 2>&1
  [ -f p_v2_cold_s0_c21.json ] || $PY p_v2.py 0 cold _c21 > p_v2_cold_s0_c21.log 2>&1
  [ -f p_v2_01_cold_s0_c21.json ] || FL=01 $PY p_v2_fl.py 0 cold _c21 > p_v2_01_cold_s0_c21.log 2>&1
  unset VO_REAL
  $PY c21_compare.py > c21_compare.log 2>&1
  touch qR_B.done
}
laneA & laneB & wait
touch qR.done
