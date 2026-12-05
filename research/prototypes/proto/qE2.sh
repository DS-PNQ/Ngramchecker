#!/bin/bash
PY=../nbtest/venv/bin/python
until [ -f qA2.done ]; do sleep 30; done
export THREADS=2 LOST_N=10 REANCHOR=1
[ -f p_v2_prep_01.json ] || FL=01 $PY p_v2_prep_fl.py > p_v2_prep_01.log 2>&1
[ -f p_null200_01.json ] || FL=01 $PY p_null.py 200 > p_null200_01.log 2>&1
FL=01 $PY p_v2_fl.py 0 cold _tb2 > p_v2_01_cold_s0_tb2.log 2>&1
echo done > qE2.done
