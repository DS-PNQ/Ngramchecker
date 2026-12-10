"""C20 query descriptors: the V2 recipe (q_v2_fl.py) with the perturbed pitch and roll of the test photos (c20.py).
Rows of training photos are copied from cache/qFL_v2.npy unchanged.  -> cache/qFL_v2_c20.npy"""
import sys, os, json, time; sys.path.insert(0, "../nbdev")
import numpy as np, pandas as pd, torch, uavloc_utils as U
import fine as F, c20
torch.set_num_threads(int(os.environ.get("THREADS", "2")))
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]; T = len(df)
cal = json.load(open(f"p_v2_prep{SUF}.json"))["calibration"]
alt = df["height"].to_numpy(float); head = (df["Phi1"].to_numpy(float) + cal["offset"]) % 360
test = c20.test_union(T)
pitch, roll = c20.perturb(df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float), test)
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
_, imgs = U.load_visloc_frames(RT, FL, step=1, reduce=4)
t0 = time.time(); m = 0
for side in (250.0, 280.0, 320.0):
    Qs = U.embed_sharded([D], lambda ii: np.stack([U.canonicalize_query(imgs[test[i]], alt[test[i]], head[test[i]], side, 224, cal["hfov"],
                                                                        pitch[test[i]], roll[test[i]]) for i in ii]), len(test), 32)
    m = m + Qs; print("side", side, f"{time.time()-t0:.0f}s", flush=True)
Q = np.load(f"cache/q{FL}_v2.npy").copy()
Q[test] = m / np.linalg.norm(m, axis=1, keepdims=True)
np.save(f"cache/q{FL}_v2_c20.npy", Q)
print("wrote", f"cache/q{FL}_v2_c20.npy", len(test), "test rows replaced")
