"""C32 data: every photo of the seven UAV-VisLoc flights of C26 (research/prereg_c32.md). visloc_zero.py with all rows of the tables instead of 36
evenly spaced ones. EVERY=k and LIMIT=n (tests only) take every k-th row and the first n of them."""
import os
import visloc_zero
from visloc_zero import *

FLIGHTS = tuple(os.environ.get("FULL_FLIGHTS", ",".join(visloc_zero.FLIGHTS)).split(","))      # tests only


def frames(fl):
    return list(range(len(table(fl))))[::int(os.environ.get("FULL_EVERY", "1"))][:int(os.environ.get("FULL_LIMIT", "1000000"))]


def missing(fl):
    """photos to process that are not on disk"""
    t = table(fl); return [r["filename"].strip() for r in (t[i] for i in frames(fl)) if not os.path.exists(f"{visloc_zero.ROOT}/{fl}/drone/{r['filename'].strip()}")]
