# does compete() control the share of wrong answers when wrong photos and their mirror images are exchangeable?
import numpy as np, c25
rng=np.random.default_rng(0)
def one(n1,n0,p0,scale,sym):
    null=lambda n: np.where(rng.random(n)<p0, 8+rng.exponential(scale,n).astype(int), 0)
    x=np.concatenate([null(n0),np.maximum(8+rng.gamma(4,15,n1).astype(int),0)]); d=np.concatenate([null(n0),np.where(rng.random(n1)<sym,8+rng.exponential(20,n1).astype(int),null(n1))]); return x,d,np.arange(n0+n1)<n0
for n1,n0,p0,scale,sym in ((200,50,0.5,10,0.0),(200,50,0.5,10,0.2),(150,100,0.9,15,0.2),(60,190,0.3,5,0.0)):
    r={q:[] for q in (0.01,0.05,0.1)}
    for _ in range(1500):
        x,d,w=one(n1,n0,p0,scale,sym)
        for q in r:
            t,a=c25.compete(x,d,q); r[q].append((a[w].sum()/max(a.sum(),1),a[~w].mean()))
    print((n1,n0,p0,scale,sym),{q:'wrong share %.4f, right photos accepted %.2f'%tuple(np.mean(v,0)) for q,v in r.items()})
