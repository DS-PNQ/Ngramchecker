import sys, math
sys.path.insert(0, "../nbdev")
import numpy as np, torch
import uavloc_utils as U
torch.set_num_threads(4)
gm = U.GeoMap(np.load("cache/visloc_03_map_0.80.npz")["img"], 0.8)
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
e, n = 4000.0, 3500.0
for true_h, assumed_h, true_f, assumed_f in [(30, 40, 60, 60), (30, 20, 60, 60), (30, 30, 70, 60), (30, 30, 50, 60)]:
    v = U.render_uav_view(gm, e, n, 466, true_h, 0, 0, true_f, 896)
    q = U.canonicalize_query(v, 466, assumed_h, 238, 238, assumed_f)
    r = U.crop_north_up(gm, e, n, 350, 350)
    M, ni, *_ = U.dense_similarity(D, q, r)
    print(f"true h {true_h} assumed {assumed_h} | true fov {true_f} assumed {assumed_f} -> rot {math.degrees(math.atan2(M[1,0], M[0,0])):+.1f}  scale {math.hypot(M[0,0], M[1,0]):.3f}  inliers {ni}"
          f"  | tan ratio {math.tan(math.radians(true_f/2))/math.tan(math.radians(assumed_f/2)):.3f}")
