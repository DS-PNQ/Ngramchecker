#!/bin/bash
PY=../nbtest/venv/bin/python
export THREADS=2 LOST_N=10 REANCHOR=1
$PY p_v2.py 0 cold _tb2 > p_v2_cold_s0_tb2.log 2>&1
echo done > qA2.done
