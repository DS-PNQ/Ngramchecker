#!/bin/bash
PY=../nbtest/venv/bin/python
export THREADS=1 QFILE=cache/q03_v2.npy QTAG=_qv2
$PY p_v2_single.py cross self - 200+280 refine > p_v2_single_cross_self_r200c280f_qv2.log 2>&1
$PY p_v2_single.py same self - 200+280 refine > p_v2_single_same_self_r200c280f_qv2.log 2>&1
echo done > qB2.done
