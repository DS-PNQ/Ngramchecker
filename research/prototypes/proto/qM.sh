#!/bin/bash
# C17 development collection: flight 04 now, flight 01 once its rotation descriptors exist (in parallel, 2 threads each)
cd "$(dirname "$0")"
PY=../nbtest/venv/bin/python
(FL=04 THREADS=2 $PY p_c17_dev.py > c17_dev_04.log 2>&1; touch c17_dev_04.done) &
until [ -f q_rot.done ]; do sleep 30; done
(FL=01 THREADS=2 $PY p_c17_dev.py > c17_dev_01.log 2>&1; touch c17_dev_01.done) &
wait
touch qM.done
