#!/bin/bash
# two-hop fallback (label propagation) on the V2 outputs; these were run by hand after qD2.sh, with these exact settings
PY=../nbtest/venv/bin/python
HOPS=2 THREADS=2 QFILE=cache/q03_v2.npy $PY p_d2d.py same cache/p_v2_single_same_self_r200c280f_qv2.npy > p_d2d_same_qv2_hop2.log 2>&1
HOPS=2 THREADS=2 QFILE=cache/q03_v2.npy $PY p_d2d.py cross cache/p_v2_single_cross_self_r200c280f_qv2.npy > p_d2d_cross_qv2_hop2.log 2>&1
