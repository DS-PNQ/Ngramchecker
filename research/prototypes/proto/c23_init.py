"""C23 initial calibration guess for one flight (research/prereg_c23.md). Env FL. Reads no position.
Rule: C22's self-calibration (c22_selfcal_FL.json) if its final pass has >= 6 confident photos, else the 03/04 camera
(offset 356.0 deg, field of view 52.8 deg).  -> c23_init_FL.json"""
import os, json

FL = os.environ["FL"]
DEFAULT = (356.0, 52.8)
MIN_CONF = 6
init = dict(offset=DEFAULT[0], hfov=DEFAULT[1], source="default (03/04 camera)")
f = f"c22_selfcal_{FL}.json"
if os.path.exists(f):
    c = json.load(open(f))["calibration"]
    init["c22_confident_final"] = int(c["confident_final"])
    if c["confident_final"] >= MIN_CONF:
        init.update(offset=float(c["offset"]), hfov=float(c["hfov"]), source="C22 self-calibration")
else:
    init["c22_confident_final"] = None
json.dump(init, open(f"c23_init_{FL}.json", "w"), indent=1)
print(FL, init)
