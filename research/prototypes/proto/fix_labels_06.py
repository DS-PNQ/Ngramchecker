"""UAV-VisLoc, flight 06: a copy of the dataset directory in which the shifted stretch of the flight's table is repaired (c26_labels.py).

The photos of rows 98 to 183 (06_0099.JPG to 06_0184.JPG, taken 10:43:23 to 10:48:25) show the places that the table logs six rows further on.
In the copy, rows 98 to 177 take the latitude and longitude of the row six further on; rows 178 to 183, whose own positions the table does not
hold, keep theirs. Everything else is linked, nothing in the source is changed.
usage: fix_labels_06.py SRC DST      then run any scoring script with VISLOC_ZERO=DST"""
import csv, os, sys

src, dst = map(os.path.abspath, sys.argv[1:3]); os.makedirs(f"{dst}/06", exist_ok=True)
for d, n in [(src, n) for n in os.listdir(src) if n != "06"] + [(f"{src}/06", n) for n in os.listdir(f"{src}/06") if n != "06.csv"]:
    p = d.replace(src, dst, 1) + "/" + n
    if not os.path.lexists(p):
        os.symlink(f"{d}/{n}", p)
with open(f"{src}/06/06.csv", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.reader(f))
h = [x.strip() for x in rows[0]]; body = rows[1:]; la, lo = h.index("lat"), h.index("lon"); assert len(body) == 344 and body[98][h.index("filename")].strip() == "06_0099.JPG", "not the table this repair was made for"
new = [list(r) for r in body]
for i in range(98, 178):
    new[i][la], new[i][lo] = body[i + 6][la], body[i + 6][lo]
with open(f"{dst}/06/06.csv", "w", encoding="utf-8", newline="") as f:
    csv.writer(f).writerows([rows[0]] + new)
print("rows changed:", sum(a != b for a, b in zip(body, new)))
