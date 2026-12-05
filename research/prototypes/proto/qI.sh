#!/bin/bash
# UAV-VisLoc flight 04 (ContinuLoc's Taizhou04): the flight-03 protocol unchanged
PY=../nbtest/venv/bin/python
export FL=04
THREADS=4 $PY p_v2_prep_fl.py > p_v2_prep_04.log 2>&1
THREADS=1 $PY p_null.py 200 > p_null200_04.log 2>&1 &
THREADS=1 $PY p_null.py 280 > p_null280_04.log 2>&1 &
THREADS=2 $PY q_v2_fl.py > q_v2_04.log 2>&1 &
wait
THREADS=4 LOST_N=10 REANCHOR=1 $PY p_v2_fl.py 0 cold _tb2 > p_v2_04_cold_s0_tb2.log 2>&1
export QFILE=cache/q04_v2.npy QTAG=_qv2
THREADS=2 $PY p_v2_single.py same self - 200+280 refine > p_v2_single_04_same_qv2.log 2>&1 &
THREADS=2 $PY p_v2_single.py cross self - 200+280 refine > p_v2_single_04_cross_qv2.log 2>&1 &
wait
HOPS=2 THREADS=2 $PY p_d2d.py same cache/p_v2_single_04_same_self_r200c280f_qv2.npy > p_d2d_04_same_hop2.log 2>&1 &
HOPS=2 THREADS=2 $PY p_d2d.py cross cache/p_v2_single_04_cross_self_r200c280f_qv2.npy > p_d2d_04_cross_hop2.log 2>&1 &
wait
echo done > qI.done
