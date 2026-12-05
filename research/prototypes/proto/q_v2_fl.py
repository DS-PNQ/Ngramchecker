"""V2 query descriptors for any flight (same recipe as flight 03, chosen there by cross-validation on self-labels):
photo warped with the calibrated camera and logged attitude, ViT-S descriptors of crops of side 250, 280, 320 m, averaged."""
import sys, os, json, time; sys.path.insert(0, "../nbdev")
import numpy as np, pandas as pd, torch, uavloc_utils as U
import fine as F
torch.set_num_threads(int(os.environ.get("THREADS", "2")))
FL = os.environ.get("FL", "03"); RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]; T = len(df)
cal = json.load(open(f"p_v2_prep{SUF}.json"))["calibration"]
alt = df["height"].to_numpy(float); head = (df["Phi1"].to_numpy(float) + cal["offset"]) % 360
pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
D = U.DinoDescriptor("vit_small_patch14_reg4_dinov2.lvd142m", "cpu", 224)
_, imgs = U.load_visloc_frames(RT, FL, step=1, reduce=4)
t0 = time.time(); m = 0
for side in (250.0, 280.0, 320.0):
    Qs = U.embed_sharded([D], lambda ii: np.stack([U.canonicalize_query(imgs[k], alt[k], head[k], side, 224, cal["hfov"], pitch[k], roll[k]) for k in ii]), T, 32)
    np.save(f"cache/q{FL}_v1_{int(side)}.npy", Qs); m = m + Qs; print("side", side, f"{time.time()-t0:.0f}s", flush=True)
np.save(f"cache/q{FL}_v2.npy", m / np.linalg.norm(m, axis=1, keepdims=True))
print("wrote", f"cache/q{FL}_v2.npy")
