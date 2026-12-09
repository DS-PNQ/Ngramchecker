#!/bin/bash
# C17 evaluation, run once (research/prereg_c17.md): flight 04 then flight 01; the two splits of a flight in parallel
# (2 threads each); each split's fallback runs right after its map stage.
cd "$(dirname "$0")"
PY=../nbtest/venv/bin/python
run() {  # FL SPLIT
  SUF=_$1
  FL=$1 THREADS=2 $PY p_c17_single.py $2 > p_c17_single${SUF}_$2.log 2>&1 && \
  FL=$1 THREADS=2 $PY p_c17_d2d.py $2 cache/p_c17_single${SUF}_$2.npy > p_c17_d2d${SUF}_$2.log 2>&1
  touch c17_eval_$1_$2.done
}
run 04 same & run 04 cross & wait
$PY c17_compare.py 04 > c17_compare_04.log 2>&1
run 01 same & run 01 cross & wait
$PY c17_compare.py 04 01 > c17_compare.log 2>&1
touch qN.done
