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
z=np.load('cache/p_v2_cold_s0.npz'); fk,fp=z['fix_k'],z['fix_pos']
def peaks(s,K,sep=400):
    out=[]
    for j in np.argsort(s)[::-1]:
        c=grid.centers[j]
        if all(np.hypot(*(c-o))>sep for o in out): out.append(c)
        if len(out)==K: break
    return np.array(out)
for split,test in [("same",np.arange(2,T,5)),("cross",np.arange(int(0.8*T),T))]:
    train=np.setdiff1d(np.arange(T),test); use=np.isin(fk,train)
    lab={int(k):int(np.argmin(np.sum((grid.centers-(p+lever[k]))**2,1))) for k,p in zip(fk[use],fp[use])}
    keys=np.array(sorted(lab))
    for name,steps in [("none",0),("nce150",150),("nce400",400)]:
        if steps:
            f=C.fit_adapter(Q[keys],G[[lab[k] for k in keys]],"nce",G_all=G,steps=steps,tau=0.05,lr=2e-3,lam=1.0); S=f(Q[test])@G.T
        else: S=Q[test]@G.T
        r={K:float(np.mean([np.min(np.linalg.norm(peaks(S[i],K)-(gt[k]+lever[k]),axis=1))<150 for i,k in enumerate(test)])) for K in [1,5,10,20,40]}
        print(split,name,r,flush=True)
