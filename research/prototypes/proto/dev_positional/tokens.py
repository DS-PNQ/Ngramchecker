"""Development on UAV-VisLoc flights with known positions (no AirLock+ data): patch tokens of the map tiles and of the
photos at 12 headings.  usage: FL=04 MODEL=dinov2 PX=224 STEP=6 tokens.py  -> c24dev/tok_{FL}_{MODEL}_{PX}_{map,q}.npy (fp16)"""
import sys, os, json, time
P = os.environ["PROTO"]; os.chdir(P); sys.path.insert(0, P); sys.path.insert(0, os.path.join(P, "../nbdev"))
import numpy as np, pandas as pd, torch, uavloc_utils as U, fine as F
torch.set_num_threads(int(os.environ.get("THREADS", "4")))
OUT = os.environ["OUT"]; FL = os.environ["FL"]; MODEL = os.environ.get("MODEL", "dinov2"); PX = int(os.environ.get("PX", "224")); STEP = int(os.environ.get("STEP", "6"))
name = {"dinov2": "vit_small_patch14_reg4_dinov2.lvd142m", "dinov3": "vit_small_patch16_dinov3.lvd1689m"}[MODEL]
import timm
model = timm.create_model(name, pretrained=True, num_classes=0, dynamic_img_size=True).eval(); NP = model.num_prefix_tokens
mean = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1); std = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)


@torch.inference_mode()
def tok(batch):
    x = torch.from_numpy(np.ascontiguousarray(batch)).permute(0, 3, 1, 2).float().div_(255)
    t = model.forward_features((x - mean) / std)
    return t[:, 0].half().numpy(), t[:, NP:].half().numpy()


RT = F.ROOTS[FL]; SUF = "" if FL == "03" else f"_{FL}"
cal = json.load(open(f"p_v2_prep{SUF}.json"))["calibration"]
gm, b = U.load_visloc_map(RT, FL, gsd=0.8, cache_dir="cache")
df = pd.read_csv(f"{RT}/{FL}/{FL}.csv"); df.columns = [c.strip() for c in df.columns]; T = len(df)
alt = df["height"].to_numpy(float); pitch, roll = df["Kappa"].to_numpy(float), -df["Omega"].to_numpy(float)
grid = U.RefGrid(gm, 280.0, 80.0); ks = np.arange(0, T, STEP); t0 = time.time()
tag = f"{OUT}/tok_{FL}_{MODEL}_{PX}"
if not os.path.exists(tag + "_map.npy"):
    c, t = [], []
    for i in range(0, len(grid), 32):
        a, bb = tok(np.stack([U.crop_north_up(gm, *grid.centers[j], 280.0, PX) for j in range(i, min(i + 32, len(grid)))])); c.append(a); t.append(bb)
    np.save(tag + "_map.npy", np.concatenate(t)); np.save(tag + "_mapcls.npy", np.concatenate(c)); print("map", len(grid), f"{time.time()-t0:.0f}s", flush=True)
if not os.path.exists(tag + "_q.npy"):
    c, t = [], []
    for k in ks:
        im = F.load_photo(FL, df["filename"][k], 4)
        a, bb = tok(np.stack([U.canonicalize_query(im, alt[k], h, 280.0, PX, cal["hfov"], pitch[k], roll[k]) for h in np.arange(12) * 30.0])); c.append(a); t.append(bb)
    np.save(tag + "_q.npy", np.stack(t)); np.save(tag + "_qcls.npy", np.stack(c)); np.save(tag + "_ks.npy", ks); print("q", len(ks), f"{time.time()-t0:.0f}s", flush=True)
