"""C31 data: the photos of the three image-and-map sets against a map of another city (research/prereg_c31.md). Every answer is wrong by
construction, whatever the logged positions say. Same interface as visloc_zero.py.

keys   "avl-{sequence}"    a sequence of AerialVL (Qingdao) on the map of XIAN-VisLoc (Weinan)
       "vis-{flight}"      a flight of UAV-VisLoc on the map of AerialVL
       "xian-{flight}"     a flight of XIAN-VisLoc on the map of AerialVL
The photos are those of C25, C26 and C28. There is no truth to read: the module has no such function."""
import aerialvl as A, visloc_zero as V, xian as X

DEV = "2023-03-16-16-58-43"
FLIGHTS = tuple(f"avl-{s}" for s in A.sequences() if s != DEV) + tuple(f"vis-{f}" for f in V.FLIGHTS) + tuple(f"xian-{f}" for f in X.FLIGHTS)


def frames(key):
    s, k = key.split("-", 1); return A.frames(k)[::2] if s == "avl" else V.frames(k) if s == "vis" else X.frames(k)


def photo(key, i, reduce=2):
    s, k = key.split("-", 1); return (A if s == "avl" else V if s == "vis" else X).photo(k, i, reduce)


def load_map(key):
    return X.load_map(X.MAP) if key.startswith("avl-") else A.load_map(cache="cache/aerialvl_map1_080.npz")
