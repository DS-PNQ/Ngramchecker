"""C31 (research/prereg_c31.md): the scripts of C26 and C27 as they are, on other photos or other maps, as c28.py does for XIAN-VisLoc. The data
module visloc_zero is replaced by the one named first. For austin and offmap the plain registrations by three matchers are recorded beside
C25's own (c31.py). Run it in a directory of its own.
usage: FL=y2008-1003 PART=0/2 p_c31.py austin p_c26.py        SET=visloc KEY=y2008-1003 p_c31.py austin p_c27.py        (also offmap, xian_rest)"""
import importlib, os, runpy, sys
P = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, P); name = sys.argv[1]; assert name in ("austin", "offmap", "xian_rest")
data = importlib.import_module(name)
if name != "xian_rest":
    import c31
    c31.install()
sys.modules["visloc_zero"] = data; sys.argv = sys.argv[2:]; runpy.run_path(os.path.join(P, sys.argv[0]), run_name="__main__")
