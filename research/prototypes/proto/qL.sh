#!/bin/bash
# Same-area labels free of test photos: filter on flight 04 never looks at k % 5 == 2, then C15 single photo + fallback.
PY=../nbtest/venv/bin/python
export FL=04
THREADS=4 SKIP_SAME=1 LOST_N=10 REANCHOR=1 $PY p_v2_fl.py 0 cold _tb2_skipsame > p_v2_04_cold_s0_tb2_skipsame.log 2>&1
QFILE=cache/q04_v2.npy QTAG=_qv2_skipsame THREADS=4 $PY p_v2_single.py same self cache/p_v2_04_cold_s0_tb2_skipsame.npz 200+280 refine > p_v2_single_04_same_skipsame.log 2>&1
RUN_NPZ=cache/p_v2_04_cold_s0_tb2_skipsame.npz QFILE=cache/q04_v2.npy HOPS=2 THREADS=4 $PY p_d2d.py same cache/p_v2_single_04_same_self_r200c280f_qv2_skipsame.npy > p_d2d_04_same_skipsame.log 2>&1
echo done > qL.done
