"""Development only (UAV-VisLoc 01 and 04, the photos on which C24 was developed): does removing the positional component of the
tokens, as Lens does, help the token-field search? The component is the span of the first k left singular vectors of the token map
of an image without content (all pixels at the encoder's mean), spatial mean removed. Tokens are projected before the differences.
usage: FL=01 SUB=2 OUT=.../c24dev PROTO=... pos_dev.py 0 16 64 128"""
import sys, os, time
sys.argv, args_ = [sys.argv[0], "none"], sys.argv[1:]
exec(open(os.path.join(os.environ["OUT"], "retr.py")).read().split("\nrr = {}")[0])
import tokenfield as TF
T, G, Q4, HALF, TK, DIM = TF.Tokens(), TF.G, TF.Q4, TF.HALF, TF.TK, TF.DIM; nz = torch.nn.functional.normalize


def raw(batch):
    x = torch.from_numpy(np.ascontiguousarray(batch)).permute(0, 3, 1, 2).float() / 255
    return nz(T.m.forward_features((x - T.mean) / T.std)[:, T.np:].float(), dim=-1).reshape(len(batch), G, G, -1)


E = nz(T.m.forward_features(torch.zeros(1, 3, TF.PX, TF.PX))[:, T.np:].float(), dim=-1)[0].T; E = E - E.mean(1, keepdim=True); Us, Sv, _ = torch.linalg.svd(E, full_matrices=False)
print("energy of the positional map in its first 1, 4, 16, 64, 128 directions:", " ".join(f"{float((Sv[:k]**2).sum()/(Sv**2).sum()):.3f}" for k in (1, 4, 16, 64, 128)), flush=True)
t0 = time.time(); st = TK * HALF; nx, ny = int((gm.width_m - TF.TILE) // st) + 1, int((gm.height_m - TF.TILE) // st) + 1; todo = [(i, j) for i in range(ny) for j in range(nx)]; A = []
for a in range(0, len(todo), 32):
    A.append(raw(np.stack([U.crop_north_up(gm, TF.TILE / 2 + j * st, gm.height_m - TF.TILE / 2 - i * st, TF.TILE, TF.PX) for i, j in todo[a:a + 32]]))[:, Q4 - 1:Q4 + HALF + 1, Q4 - 1:Q4 + HALF + 1].half())
A = torch.cat(A); print("map tokens", tuple(A.shape), f"{time.time()-t0:.0f}s", flush=True)
for k in map(int, args_):
    B = Us[:, :k]; pr = (lambda x: nz(x - (x @ B) @ B.T, dim=-1)) if k else (lambda x: x); R = torch.zeros(ny * HALF, nx * HALF, 2 * D)
    for a in range(0, len(todo), 64):
        p = pr(A[a:a + 64].float()); d = nz(torch.cat([p[:, 1:-1, 2:] - p[:, 1:-1, :-2], p[:, 2:, 1:-1] - p[:, :-2, 1:-1]], -1), dim=-1)
        for (i, j), x in zip(todo[a:a + 64], d):
            R[i * HALF:(i + 1) * HALF, j * HALF:(j + 1) * HALF] = x
    X = R.reshape(-1, 2 * D); r = torch.randperm(len(X), generator=torch.Generator().manual_seed(0))[:60000]; Pp = torch.linalg.eigh(X[r].T @ X[r] / len(r))[1][:, -DIM:]
    c = f"{os.path.dirname(os.path.abspath(__file__))}/tmp_{FL}_{k}.npz"; np.savez(c, Z=nz(X @ Pp, dim=-1).reshape(ny * HALF, nx * HALF, DIM).half().numpy(), P=Pp.numpy()); tf = TF.TokenField(gm, c, tokens=T); os.remove(c); res = []; t0 = time.time()
    for i, q in enumerate(ks):
        t = pr(nz(torch.from_numpy(np.asarray(Qt[i * SUB]).astype(np.float32)), dim=-1)).reshape(12, 16, 16, -1); p = torch.nn.functional.pad(t.permute(0, 3, 1, 2), (1, 1, 1, 1), mode="replicate")
        d = nz(torch.cat([p[:, :, 1:-1, 2:] - p[:, :, 1:-1, :-2], p[:, :, 2:, 1:-1] - p[:, :, :-2, 1:-1]], 1).permute(0, 2, 3, 1), dim=-1)
        pp = tf.pairs(tf.field(nz(d.reshape(12, 256, -1) @ tf.P, dim=-1)), 10); g_ = gt[q] + lev[q]; res.append([(np.hypot(e - g_[0], n - g_[1]), abs(float(c17.wrap(h - head[q]))), s) for e, n, h, s in pp])
    a = np.array(res); pl = a[..., 0] < 160; ok = pl & (a[..., 1] <= 45); np.save(f"{os.path.dirname(os.path.abspath(__file__))}/pos_{FL}_{k}.npy", a)
    print(f"{FL} n={len(a)} k={k:3d} place and heading " + " ".join(f"@{n}:{ok[:, :n].any(1).mean():.3f}" for n in (1, 3, 5, 10)) + " | place " + " ".join(f"@{n}:{pl[:, :n].any(1).mean():.3f}" for n in (1, 3, 5, 10)) + f" | {(time.time()-t0)/len(a):.1f} s per photo", flush=True)
