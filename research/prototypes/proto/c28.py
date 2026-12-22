"""C28 (research/prereg_c28.md): the scripts of C26 and C27 as they are, on XIAN-VisLoc. The data module visloc_zero is replaced by
xian.py, and nothing else changes. Run it in a directory of its own, because the outputs have the names of C26's and C27's.
usage there: FL=01 PART=0/2 c28.py p_c26.py      SET=visloc KEY=01 c28.py p_c27.py      c28.py c27_score.py visloc"""
import os, runpy, sys
P = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, P)
import xian
sys.modules["visloc_zero"] = xian; sys.argv = sys.argv[1:]; runpy.run_path(os.path.join(P, sys.argv[0]), run_name="__main__")
