"""C31 data: the 743 photos of XIAN-VisLoc's official unseen-city test that C28 left out (research/prereg_c31.md). xian.py with other photos.
usage: xian_rest.py fetch DIR      fetches them into the directory of C28's photos
       xian_rest.py merge FLIGHT   joins C28's first pass of a flight and the parts of the rest in this directory -> c26_{flight}.json"""
import glob, json, os, sys
import xian
from xian import *

FLIGHTS = xian.FLIGHTS


def frames(fl):
    n = len(table(fl)); done = set(pick(n)); return [i for i in range(n) if i not in done]


def fetch(dest):
    import requests, zipfile, concurrent.futures as cf
    import uavloc_utils as U
    xian.ROOT = dest

    def some(job):
        rf = U.HttpRangeFile(URL, requests.Session()); info = {i.filename: i for i in zipfile.ZipFile(rf).infolist()}
        for fl, n in job:
            to = f"{dest}/{fl}/drone/{n}"
            if not os.path.exists(to):
                U._extract_member_remote(rf, info[f"{BASE}/drone/{fl}/drone/{n}"], dest, None); os.replace(f"{dest}/{BASE}/drone/{fl}/drone/{n}", to)
    todo = [(fl, table(fl)[i]["file_name"].strip()) for fl in FLIGHTS for i in frames(fl)]
    with cf.ThreadPoolExecutor(4) as ex:
        list(ex.map(some, [todo[k::4] for k in range(4)]))
    print("fetched", len(todo), "photos", flush=True)


def merge(fl):
    old, new = (sorted(glob.glob(f"{d}c26_{fl}_part*of*.json")) for d in (os.path.dirname(os.path.abspath(__file__)) + "/c28/", "")); R = []
    for src in (old, new):
        d = [json.load(open(f)) for f in src]; assert d and all(x["complete"] for x in d) and len(d) == d[0]["part"][1], src; R += [r for x in d for r in x["records"]]
    assert sorted(r["i"] for r in R) == list(range(len(table(fl)))); json.dump(dict(flight=fl, source=[len(old), len(new)], complete=True, records=sorted(R, key=lambda r: r["i"])), open(f"c26_{fl}.json", "w")); print("merged", fl, len(R))


if __name__ == "__main__":
    dict(fetch=fetch, merge=merge)[sys.argv[1]](sys.argv[2])
