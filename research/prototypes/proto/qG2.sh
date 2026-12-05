#!/bin/bash
PY=../nbtest/venv/bin/python
export THREADS=1 LOST_N=10 REANCHOR=1
$PY p_v2.py 3 cold _tb2 > p_v2_cold_s3_tb2.log 2>&1
echo done > qG2.done
