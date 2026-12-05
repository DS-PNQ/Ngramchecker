#!/bin/bash
# photo-to-photo fallback on the V2 cascade outputs, once they exist
PY=../nbtest/venv/bin/python
export THREADS=1 QFILE=cache/q03_v2.npy
until [ -f qB2.done ]; do sleep 30; done
$PY p_d2d.py cross cache/p_v2_single_cross_self_r200c280f_qv2.npy > p_d2d_cross_qv2.log 2>&1
$PY p_d2d.py same cache/p_v2_single_same_self_r200c280f_qv2.npy > p_d2d_same_qv2.log 2>&1
echo done > qD2.done
