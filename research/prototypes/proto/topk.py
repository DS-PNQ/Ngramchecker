import sys; sys.path.insert(0, "../nbdev")
import numpy as np, pandas as pd, uavloc_utils as U
gm,b=U.load_visloc_map('../visloc','03',gsd=0.8,cache_dir='cache')
df=pd.read_csv('../visloc/03/03.csv'); df.columns=[c.strip() for c in df.columns]
gt=U.visloc_latlon_to_en(gm,b,df['lat'],df['lon'])
grid=U.RefGrid(gm,280.0,80.0); G=np.load('cache/grid_280_80.npy'); Q=np.load('cache/q03_s1.npy')
mu,W=U.fit_whitening(G,0.5); S=U.apply_whitening(Q,mu,W)@U.apply_whitening(G,mu,W).T
def peaks(s,K,sep=400):
    out=[]
    for j in np.argsort(s)[::-1]:
        c=grid.centers[j]
        if all(np.hypot(*(c-o))>sep for o in out): out.append(c)
        if len(out)==K: break
    return np.array(out)
for K in [1,3,5,10,20,40]:
    hit=[np.min(np.linalg.norm(peaks(S[k],K)-gt[k],axis=1))<150 for k in range(0,768,5)]
    print(K, round(float(np.mean(hit)),3))
