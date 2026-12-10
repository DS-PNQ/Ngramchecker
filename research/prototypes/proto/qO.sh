#!/bin/bash
# C18 development collection (research/prereg_c18.md): the wrong-heading null near the label on flights 04 and 01
# (in parallel, 2 threads each), then freezing.
cd "$(dirname "$0")"
PY=../nbtest/venv/bin/python
(FL=04 THREADS=2 $PY p_c18_dev.py > c18_dev_04.log 2>&1; touch c18_dev_04.done) &
(FL=01 THREADS=2 $PY p_c18_dev.py > c18_dev_01.log 2>&1; touch c18_dev_01.done) &
wait
$PY c18_freeze.py 04 01 > c18_freeze.log 2>&1
touch qO.done
