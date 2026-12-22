"""C32 (research/prereg_c32.md): the scripts of C26 and C27 as they are, on every photo of the seven flights. Run it in a directory of its own.
usage: FL=02 PART=0/10 p_c32.py p_c26.py      SET=visloc KEY=02 p_c32.py p_c27.py      FL=02 p_c32.py raster      (the token raster of the flight's map)"""
import os, runpy, sys
P = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, P)
import visloc_full
sys.modules["visloc_zero"] = visloc_full
if sys.argv[1] == "raster":
    import scalefield as SF
    fl = os.environ["FL"]; gm, _ = visloc_full.load_map(fl); SF.ScaleField(gm, f"cache/tf_visloc_{fl}.npz"); m = visloc_full.missing(fl); assert not m, (fl, len(m), "photos missing", m[:5]); open(f"cache/ready_{fl}", "w").write("ok"); print("raster", fl)
else:
    sys.argv = sys.argv[1:]; runpy.run_path(os.path.join(P, sys.argv[0]), run_name="__main__")
