#!/bin/bash
# C18 evaluation, run once (research/prereg_c18.md), only if c18_freeze.py changed a threshold: C17's scripts with
# c18_params.json, flight 04 then flight 01; the two splits of a flight in parallel (2 threads each); each split's
# fallback runs right after its map stage. Outputs: p_c18_single_*, p_d2d_c17_p_c18_single_*.
cd "$(dirname "$0")"
PY=../nbtest/venv/bin/python
run() {  # FL SPLIT
  SUF=_$1
  if [ ! -f p_c18_single${SUF}_$2.json ]; then
    FL=$1 THREADS=2 C17_PARAMS=c18_params.json TAG=p_c18_single $PY p_c17_single.py $2 > p_c18_single${SUF}_$2.log 2>&1 || return
  fi
  if [ ! -f p_d2d_c17_p_c18_single${SUF}_$2_hop2.json ]; then
    FL=$1 THREADS=2 C17_PARAMS=c18_params.json $PY p_c17_d2d.py $2 cache/p_c18_single${SUF}_$2.npy > p_c18_d2d${SUF}_$2.log 2>&1
  fi
  touch c18_eval_$1_$2.done
}
run 04 same & run 04 cross & wait
$PY c18_compare.py 04 > c18_compare_04.log 2>&1
run 01 same & run 01 cross & wait
$PY c18_compare.py 04 01 > c18_compare.log 2>&1
touch qP.done
