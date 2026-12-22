"""C23 step 0 (amendment 1 of research/prereg_c23.md). Env FL. Reads the column names of the flight's CSV only.
C16 needs the logged yaw, pitch and roll of every photo. A flight whose CSV has no such columns (flight 07: num,
filename, date, lat, lon, height) cannot be calibrated or run: it is recorded as a calibration failure, so that it
stays in H2's denominator with none of its photos localized, exactly like a flight whose GT calibration fails.
  -> c23_check_FL.json, and p_v2_prep_FL_failed.json when a column is missing"""
import os, json, csv
import fine as F

FL = os.environ["FL"]; NEED = ("Omega", "Kappa", "Phi1")
with open(f"{F.ROOTS[FL]}/{FL}/{FL}.csv", newline="") as f:
    cols = [c.strip() for c in next(csv.reader(f))]
missing = [c for c in NEED if c not in cols]
if missing:
    json.dump(dict(failed=True, reason=f"the CSV has no {', '.join(missing)}: no logged attitude", registered=0),
              open(f"p_v2_prep_{FL}_failed.json", "w"), indent=1)
json.dump(dict(flight=FL, columns=cols, missing=missing, attitude=not missing), open(f"c23_check_{FL}.json", "w"), indent=1)
print(FL, "attitude columns", "present" if not missing else f"MISSING {missing}: recorded as a calibration failure")
