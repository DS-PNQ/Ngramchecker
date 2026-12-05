import io, re, sys, zipfile, collections, requests

class HttpRangeFile(io.RawIOBase):
    """Seekable read-only view of a remote file served with HTTP Range support."""
    def __init__(self, url, session=None, block=16 << 20):
        self.url, self.s, self.block = url, session or requests.Session(), block
        r = self.s.get(url, headers={"Range": "bytes=0-0"}, timeout=60, stream=True)
        r.raise_for_status()
        self.size = int(r.headers["Content-Range"].split("/")[-1]); r.close()
        self.pos, self.buf_start, self.buf = 0, -1, b""
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = {0: off, 1: self.pos + off, 2: self.size + off}[whence]; return self.pos
    def _fill(self, start, n):
        end = min(self.size, start + max(n, self.block)) - 1
        r = self.s.get(self.url, headers={"Range": f"bytes={start}-{end}"}, timeout=120)
        assert r.status_code == 206, r.status_code
        self.buf_start, self.buf = start, r.content
    def read(self, n=-1):
        if n is None or n < 0: n = self.size - self.pos
        n = min(n, self.size - self.pos)
        if n <= 0: return b""
        if not (self.buf_start <= self.pos and self.pos + n <= self.buf_start + len(self.buf)):
            self._fill(self.pos, n)
        o = self.pos - self.buf_start
        out = self.buf[o:o + n]; self.pos += len(out); return out
    def readinto(self, b):
        d = self.read(len(b)); b[:len(d)] = d; return len(d)

def gdrive_url(file_id, s):
    r = s.get("https://drive.usercontent.google.com/download", params=dict(id=file_id, export="download"), timeout=60)
    m = re.search(r'name="uuid" value="([^"]+)"', r.text)
    return (f"https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t"
            + (f"&uuid={m.group(1)}" if m else ""))

s = requests.Session()
f = HttpRangeFile(gdrive_url(sys.argv[1], s), s)
print("size", f.size)
z = zipfile.ZipFile(f)
infos = z.infolist()
dirs = collections.defaultdict(lambda: [0, 0])
for i in infos:
    d = "/".join(i.filename.split("/")[:-1]); dirs[d][0] += 1; dirs[d][1] += i.file_size
for d, (c, b) in sorted(dirs.items()): print(f"{d!r:40s} {c:5d} files {b/1e9:6.2f} GB")
for i in infos:
    if not i.filename.lower().endswith(".jpg") and not i.filename.endswith("/"):
        print(i.filename, i.file_size, i.compress_type)
