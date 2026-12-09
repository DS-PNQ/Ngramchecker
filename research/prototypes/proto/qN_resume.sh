#!/bin/bash
# Resume of the one-shot C17 evaluation (qN.sh) after a container restart killed it on 2026-12-09.
# Same scripts, same frozen c17_params.json, same order. A step whose final output exists is skipped
# (it ran to completion); any interrupted step is rerun from its start. Each step is deterministic.
cd "$(dirname "$0")"
PY=../nbtest/venv/bin/python
run() {  # FL SPLIT
  SUF=_$1
  if [ ! -f p_c17_single${SUF}_$2.json ]; then
    FL=$1 THREADS=2 $PY p_c17_single.py $2 > p_c17_single${SUF}_$2.log 2>&1 || return
  fi
  if [ ! -f p_d2d_c17_p_c17_single${SUF}_$2_hop2.json ]; then
    FL=$1 THREADS=2 $PY p_c17_d2d.py $2 cache/p_c17_single${SUF}_$2.npy > p_c17_d2d${SUF}_$2.log 2>&1
  fi
  touch c17_eval_$1_$2.done
}
run 04 same & run 04 cross & wait
$PY c17_compare.py 04 > c17_compare_04.log 2>&1
run 01 same & run 01 cross & wait
$PY c17_compare.py 04 01 > c17_compare.log 2>&1
touch qN.done
