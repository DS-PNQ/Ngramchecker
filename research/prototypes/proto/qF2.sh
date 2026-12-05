#!/bin/bash
PY=../nbtest/venv/bin/python
until [ -f qC2.done ]; do sleep 30; done
export THREADS=1 LOST_N=10 REANCHOR=1
$PY p_v2.py 2 cold _tb2 > p_v2_cold_s2_tb2.log 2>&1
echo done > qF2.done
