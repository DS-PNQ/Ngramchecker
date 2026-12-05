#!/bin/bash
PY=../nbtest/venv/bin/python
export THREADS=1 LOST_N=10 REANCHOR=1
$PY p_v2.py 1 cold _tb2 > p_v2_cold_s1_tb2.log 2>&1
echo done > qC2.done
