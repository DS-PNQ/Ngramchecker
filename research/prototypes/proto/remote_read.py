import sys, zipfile, requests
sys.argv = sys.argv[:1] + ["1xYODANyilEMM3CfWh85APwkTHQeLTcCT"]
exec(open("remote_zip_test.py").read().split("s = requests.Session()")[0])
s = requests.Session()
z = zipfile.ZipFile(HttpRangeFile(gdrive_url("1xYODANyilEMM3CfWh85APwkTHQeLTcCT", s), s))
print(z.read("README_dataset.txt").decode(errors="replace")[1500:4200])
print("-----"); print(z.read("satellite_ coordinates_range.csv").decode())
for fl in ["01", "02", "04", "05", "06", "07", "08", "09", "10", "11"]:
    t = z.read(f"{fl}/{fl}.csv").decode(errors="replace").splitlines()
    print(fl, len(t) - 1, "rows |", t[0], "|", t[1])
