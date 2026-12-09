#!/bin/bash
# C16 pre-registered evaluation (research/prereg_c16.md), run once after c16_params.json is committed.
# Two chains of 2 threads each. C15 on flight 01 uses exactly the flight 04 recipe (qI.sh).
PY=../nbtest/venv/bin/python
c15_01() {  # split
  FL=01 QFILE=cache/q01_v2.npy QTAG=_qv2 THREADS=2 $PY p_v2_single.py $1 self - 200+280 refine > p_v2_single_01_$1_qv2.log 2>&1
  FL=01 QFILE=cache/q01_v2.npy HOPS=2 THREADS=2 $PY p_d2d.py $1 cache/p_v2_single_01_$1_self_r200c280f_qv2.npy > p_d2d_01_$1_hop2.log 2>&1
}
c16() {  # flight split
  FL=$1 THREADS=2 $PY p_c16_single.py $2 > p_c16_single_$1_$2.log 2>&1
  FL=$1 HOPS=2 THREADS=2 $PY p_c16_d2d.py $2 cache/p_c16_single_$1_$2.npy > p_c16_d2d_$1_$2.log 2>&1
}
( c16 04 same; c15_01 same; c16 01 cross ) &
( c16 04 cross; c16 01 same; c15_01 cross ) &
wait
$PY c16_compare.py 01 04 > c16_compare.log 2>&1
echo done > qK.done
