import sys, time
sys.path.insert(0, "../nbdev")
import uavloc_utils as U
t0 = time.time()
U.visloc_fetch("../visloc_full", flight="10", source="full")
print(f"fetched in {time.time()-t0:.0f}s")
t0 = time.time()
U.visloc_fetch("../visloc_full", flight="10", source="full")   # second call should skip existing files
print(f"re-run (cached) in {time.time()-t0:.0f}s")
print(U.find_visloc_root(["../visloc_full"], "10"))
print(U._read_geotiff_bounds("../visloc_full/10/satellite10.tif"))
