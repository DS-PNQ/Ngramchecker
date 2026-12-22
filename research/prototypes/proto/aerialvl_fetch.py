"""Fetches what C25 needs of AerialVL (He et al., IEEE RA-L 2024; CC BY 4.0; hmf21/AerialVL on Hugging Face) without its 57.8 GB:
the two maps and N evenly spaced frames of each sequence of the validation archive, by range reads of the split zip. Frames are
stored as JPEG under neutral names. The original names, which hold the positions, go to truth.json: only `truth` in aerialvl.py
reads it, and nothing here prints them.
usage: aerialvl_fetch.py OUT_DIR [N=49]"""
import sys, os, json, struct, subprocess, zlib, collections
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
cv2.setNumThreads(1)
HUB, DIR = "https://huggingface.co", "images/VAL"; BASE = f"{HUB}/datasets/hmf21/AerialVL/resolve/main/{DIR}/VAL.zip.%03d"; OUT, N = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 49
curl = lambda *a: subprocess.run(["curl", "-sSfL", "--retry", "5", "--retry-delay", "2", *a], capture_output=True, check=True).stdout
size = {x["path"]: x["size"] for x in json.loads(curl(f"{HUB}/api/datasets/hmf21/AerialVL/tree/main/{DIR}")) if ".zip." in x["path"]}
size = [size[f"{DIR}/VAL.zip.{i + 1:03d}"] for i in range(len(size))]; start = [sum(size[:i]) for i in range(len(size))]; total = sum(size)


def rng(a, b):
    """bytes [a, b) of the parts put end to end"""
    out = b""
    for i, (s, n) in enumerate(zip(start, size)):
        lo, hi = max(a, s), min(b, s + n)
        if lo < hi:
            r = curl("-r", f"{lo - s}-{hi - s - 1}", BASE % (i + 1)); assert len(r) == hi - lo; out += r
    return out


def index():
    """(name, compression, packed size, size, offset) of every file, from the archive's central directory (zip64)"""
    t = rng(total - 70000, total); p, q = t.rfind(b"PK\x05\x06"), t.rfind(b"PK\x06\x06")
    cs, co = struct.unpack("<QQ", t[q + 40:q + 56]) if q >= 0 else struct.unpack("<II", t[p + 12:p + 20]); cd = rng(co, co + cs); i, out = 0, []
    while cd[i:i + 4] == b"PK\x01\x02":
        meth = struct.unpack("<H", cd[i + 10:i + 12])[0]; v = list(struct.unpack("<II", cd[i + 20:i + 28])) + [struct.unpack("<I", cd[i + 42:i + 46])[0]]; nl, xl, cl = struct.unpack("<HHH", cd[i + 28:i + 34])
        name = cd[i + 46:i + 46 + nl].decode("utf-8", "replace"); x = cd[i + 46 + nl:i + 46 + nl + xl]; j = 0
        while j + 4 <= len(x):
            tag, ln = struct.unpack("<HH", x[j:j + 4]); o = j + 4
            for k in (1, 0, 2) if tag == 1 else ():                  # zip64: size, packed size, offset, each only where the short field is full
                if v[k] == 0xFFFFFFFF:
                    v[k] = struct.unpack("<Q", x[o:o + 8])[0]; o += 8
            j += 4 + ln
        out.append((name, meth, v[0], v[1], v[2])); i += 46 + nl + xl + cl
    return out


def member(e):
    name, meth, csz, usz, off = e; b = rng(off, min(off + 30 + len(name.encode()) + 600 + csz, total)); assert b[:4] == b"PK\x03\x04"
    p = 30 + sum(struct.unpack("<HH", b[26:30])); b = b[p:p + csz] if len(b) >= p + csz else b[p:] + rng(off + len(b), off + p + csz); r = b if meth == 0 else zlib.decompress(b, -15); assert len(r) == usz
    return r


ents = index(); os.makedirs(OUT, exist_ok=True); seqs = collections.defaultdict(list); truth, jobs = {}, []
for i, e in enumerate(sorted((e for e in ents if e[0].endswith(".tif")), key=lambda e: e[3])):       # map_0: the small map; map_1: the large one, which C25 uses
    if not os.path.exists(f"{OUT}/map_{i}.tif"):
        open(f"{OUT}/map_{i}.tif", "wb").write(member(e))
for e in ents:
    if e[0].endswith(".png"):
        seqs[e[0].split("/")[1]].append(e)
for s, L in sorted(seqs.items()):
    L.sort(key=lambda e: e[0].rsplit("/", 1)[1]); idx = [int(i) for i in np.unique(np.linspace(0, len(L) - 1, N).round().astype(int))]; os.makedirs(f"{OUT}/{s}", exist_ok=True)
    truth[s] = dict(n=len(L), idx=idx, names=[L[i][0].rsplit("/", 1)[1] for i in idx]); jobs += [(f"{OUT}/{s}/{i:05d}.jpg", L[i]) for i in idx]
json.dump(truth, open(f"{OUT}/truth.json", "w"))


def get(job):
    f, e = job
    if not os.path.exists(f):
        cv2.imwrite(f + ".tmp.jpg", cv2.imdecode(np.frombuffer(member(e), np.uint8), cv2.IMREAD_COLOR), [cv2.IMWRITE_JPEG_QUALITY, 95]); os.rename(f + ".tmp.jpg", f)


with ThreadPoolExecutor(6) as ex:
    list(ex.map(get, jobs))
print(len(seqs), "sequences,", len(jobs), "frames")
