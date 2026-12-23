"""C33 (research/prereg_c33.md): the system of C24, unchanged, on the test photos that ContinuLoc released for UAV-VisLoc flights 03 and 04.
Runs p_c24.py's eval with another list of photos; no position is read. Photos of flight 03 that C24 has already answered are not run again.

usage: DATA=visloc:03|visloc:04 PART=i/n CONTINUSCENES=DIR p_c33.py  -> c24_eval_visloc_{fl}_c33_token_partIofN.json"""
import os, sys, runpy
import numpy as np
import c24_data, continuloc_splits as C

_open = c24_data.open_flight


def open_flight(spec):
    f = _open(spec); ks = set(C.test_photos(f.fl, "same").tolist()) | set(C.test_photos(f.fl, "cross").tolist()); d = c24_data.merged(f"eval_{f.key}_token")
    f.test = np.array(sorted(ks - ({int(r["k"]) for r in d["records"]} if d else set()))); f.key += "_c33"; return f


if __name__ == "__main__":
    c24_data.open_flight = open_flight; sys.argv = ["p_c24.py", "eval"]; runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "p_c24.py"), run_name="__main__")
