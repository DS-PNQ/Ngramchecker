"""C17 rotation-search query descriptors: the V2 recipe (q_v2_fl.py: ViT-S descriptors of crops of side 250, 280,
320 m, averaged) computed at 12 heading hypotheses 0, 30, ..., 330 deg instead of the logged heading.
Pitch, roll and height still come from the log (IMU and barometer); the logged yaw is not read.

usage: FL=04 q_rot_fl.py   -> cache/q{FL}_rot12.npy, shape (T, 12, D), each row L2-normalised"""
import sys, os, json, time; sys.path.insert(0, "../nbdev")
import numpy as np, pandas as pd, torch, uavloc_utils as U
import fine as F
torch.set_num_threads(int(os.environ.get("THREADS", "4")))
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]; T = len(df)
cal = json.load(open(f"p_v2_prep{SUF}.json"))["calibration"]
alt = df["height"].to_numpy(float)
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
HYP = np.arange(12) * 30.0
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
_, imgs = U.load_visloc_frames(RT, FL, step=1, reduce=4)
t0 = time.time(); out = []
for h in HYP:
    m = 0
    for side in (250.0, 280.0, 320.0):
        m = m + U.embed_sharded([D], lambda ii: np.stack([U.canonicalize_query(imgs[k], alt[k], h, side, 224, cal["hfov"], pitch[k], roll[k]) for k in ii]), T, 32)
    out.append(m / np.linalg.norm(m, axis=1, keepdims=True))
    print("heading", h, f"{time.time()-t0:.0f}s", flush=True)
np.save(f"cache/q{FL}_rot12.npy", np.stack(out, 1).astype(np.float32))
print("wrote", f"cache/q{FL}_rot12.npy")
