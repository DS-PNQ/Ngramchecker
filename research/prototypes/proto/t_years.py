import sys; sys.path.insert(0, "../nbdev")
import numpy as np, uavloc_utils as U
ims = {y: U.fetch_swissimage(47.0575, 7.6280, 1500, y, 17, "../cache").img.astype(float) for y in ["2018", "2019", "2020", "2021", "2022", "current"]}
for a in ims:
    print(a, " ".join(f"{b}:{np.abs(ims[a]-ims[b]).mean():5.1f}" for b in ims))
