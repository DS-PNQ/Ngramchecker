import sys, json; sys.path.insert(0, "../nbdev")
import numpy as np, pandas as pd, torch, uavloc_utils as U, uavloc_conn as C
torch.set_num_threads(1)
gm,b=U.load_visloc_map('../visloc','03',gsd=0.8,cache_dir='cache')
df=pd.read_csv('../visloc/03/03.csv'); df.columns=[c.strip() for c in df.columns]; T=len(df)
gt=U.visloc_latlon_to_en(gm,b,df['lat'],df['lon'])
cal=json.load(open('p_v2_prep.json'))['calibration']
head=(df['Phi1'].to_numpy(float)+cal['offset'])%360; lever=U.lever_offset(head,cal['fwd'],cal['right'])
grid=U.RefGrid(gm,280.0,80.0); G=np.load('cache/grid_280_80.npy'); Q=np.load('cache/q03_s1.npy')
mu,W=U.fit_whitening(G,0.5); G=U.apply_whitening(G,mu,W); Q=U.apply_whitening(Q,mu,W)
z=np.load('cache/p_v2_cold_s0.npz'); fix=dict(zip(z['fix_k'].tolist(),z['fix_pos']))
def nms(cands,K,sep=400):
    out=[]
    for c in cands:
        if all(np.hypot(*(c-o))>sep for o in out): out.append(c)
        if len(out)==K: break
    return np.array(out)
for KK in (5,10):
  for split,test in [("same",np.arange(2,T,5)),("cross",np.arange(int(0.8*T),T))]:
      train=np.setdiff1d(np.arange(T),test); keys=np.array([k for k in train if k in fix])
      lab={int(k):int(np.argmin(np.sum((grid.centers-(fix[k]+lever[k]))**2,1))) for k in keys}
      f=C.fit_adapter(Q[keys],G[[lab[k] for k in keys]],"nce",G_all=G,steps=150,tau=0.05,lr=2e-3,lam=1.0)
      S=f(Q[test])@G.T
      D=np.array([np.min(np.linalg.norm(nms([grid.centers[j] for j in np.argsort(S[i])[::-1][:400]],KK)-(gt[k]+lever[k]),axis=1)) for i,k in enumerate(test)])
      print(KK, split, {r: round(float(np.mean(D<r)),3) for r in [200,250,300,350,400,500]}, "misses:", [(int(k), int(d)) for k,d in zip(test, D) if d>=150])
