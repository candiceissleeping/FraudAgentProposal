import csv, json, numpy as np, warnings; warnings.filterwarnings("ignore")
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from xgboost import XGBClassifier
D="/tmp/umar/data"; EPS=1e-6
import sys
MODE=sys.argv[1] if len(sys.argv)>1 else "strict"
S=list(csv.DictReader(open(f"{D}/sample3200.csv")))
strict=json.load(open(f"{D}/strict_pos.json"))
if MODE=="strict": S=[r for r in S if not (r["restate"]=="1" and strict[f"{r['cik']}_{r['fy']}"]==0)]
rat={f"{r['cik']}_{r['fy']}":r for r in csv.DictReader(open(f"{D}/ratios.csv"))}
meta=json.load(open(f"{D}/text_meta.json"))
me=np.load(f"{D}/mdna_emb.npy"); mk={k:i for i,k in enumerate(json.load(open(f"{D}/mdna_keys.json")))}
ce=np.load(f"{D}/cam_emb.npy"); ck={k:i for i,k in enumerate(json.load(open(f"{D}/cam_keys.json")))}
RC=[c for c in next(iter(rat.values())) if c not in("cik","fy")]
keys=[f"{r['cik']}_{r['fy']}" for r in S]; y=np.array([int(r["restate"]) for r in S]); fy=np.array([int(r["fy"]) for r in S])
def fnum(v): return np.nan if v in("",None) else float(v)
FIN=np.array([[fnum(rat[k][c]) if k in rat else np.nan for c in RC] for k in keys])
FIN=np.clip(FIN,*np.nanpercentile(FIN,[1,99],axis=0))
MD=np.array([me[mk[k]] if k in mk else np.full(768,np.nan) for k in keys])
LMF=np.array([meta[k]["lm"] if k in meta and "lm" in meta[k] else [np.nan]*5 for k in keys])
def prev(k): c,f=k.split("_"); return f"{c}_{int(f)-1}"
CE=np.array([ce[ck[k]] if k in ck else np.full(768,np.nan) for k in keys])
cos=np.array([float(np.dot(ce[ck[k]],ce[ck[prev(k)]])/np.linalg.norm(ce[ck[k]])/np.linalg.norm(ce[ck[prev(k)]])) if k in ck and prev(k) in ck else np.nan for k in keys])
droa=FIN[:,RC.index("d_roa")]
div=(1-np.nan_to_num(cos,nan=1.0))*(np.nan_to_num(droa)<0)
ncam=np.array([meta.get(k,{}).get("n_cam",0) for k in keys]); hascam=np.array([int(meta.get(k,{}).get("has_cam",False)) for k in keys])
tr,ca,te=fy<=2021,fy==2022,fy==2023
def fill(X,m=None):
    m=np.nanmean(X[tr],0) if m is None else m; X=np.where(np.isnan(X),m,X); return X
# Text agent: FinBERT (PCA 32) + LM/readability -> GBM -> Platt
mdmiss=np.isnan(MD[:,0]).astype(float)
Xt=np.hstack([PCA(32,random_state=0).fit(fill(MD)[tr]).transform(fill(MD)),fill(LMF),mdmiss[:,None]])
gbm=GradientBoostingClassifier(n_estimators=200,max_depth=3,learning_rate=0.05,subsample=0.8,random_state=0).fit(Xt[tr],y[tr])
def platt(s):
    lr=LogisticRegression().fit(s[ca].reshape(-1,1),y[ca]); return lr.predict_proba(s.reshape(-1,1))[:,1]
p_text=platt(gbm.predict_proba(Xt)[:,1])
# Financial agent: XGBoost -> isotonic
xgb=XGBClassifier(n_estimators=300,learning_rate=0.05,max_depth=6,subsample=0.8,colsample_bytree=0.8,random_state=0,eval_metric="logloss").fit(FIN[tr],y[tr])
sf=xgb.predict_proba(FIN)[:,1]; iso=IsotonicRegression(out_of_bounds="clip",y_min=0,y_max=1).fit(sf[ca],y[ca]); p_fin=iso.predict(sf)
# CAM agent: FinBERT CAM (PCA 16) + YoY cos + divergence -> logistic -> Platt
Xc=np.hstack([PCA(16,random_state=0).fit(fill(CE)[tr]).transform(fill(CE)),np.nan_to_num(cos,nan=1.0)[:,None],div[:,None],ncam[:,None],hascam[:,None]])
sc=StandardScaler().fit(Xc[tr]); cl=LogisticRegression(C=0.1,max_iter=2000).fit(sc.transform(Xc[tr]),y[tr])
p_cam=platt(cl.predict_proba(sc.transform(Xc))[:,1])
# Dempster-Shafer
def ent(p):
    p=np.clip(p,EPS,1-EPS); return -(p*np.log(p)+(1-p)*np.log(1-p))/np.log(2)
def bpa(p):
    u=ent(p); p=np.clip(p,EPS,1-EPS); return np.stack([p*(1-u),(1-p)*(1-u),u],1)
def comb(a,b):
    K=a[:,0]*b[:,1]+a[:,1]*b[:,0]
    H=a[:,0]*b[:,0]+a[:,0]*b[:,2]+a[:,2]*b[:,0]; L=a[:,1]*b[:,1]+a[:,1]*b[:,2]+a[:,2]*b[:,1]; T=a[:,2]*b[:,2]
    return np.stack([H,L,T],1)/(1-K)[:,None],K
def ds(ps):
    ms=[bpa(p) for p in ps]; m=ms[0]; Ks=[]
    for i in range(len(ms)):
        for j in range(i+1,len(ms)): Ks.append(comb(ms[i],ms[j])[1])
    for b in ms[1:]: m,_=comb(m,b)
    return m[:,0]+m[:,2]/2, np.max(Ks,0)
p_umar,Kstar=ds([p_text,p_fin,p_cam])
# baselines
ALL=np.hstack([FIN,Xt,Xc])
lr=LogisticRegression(C=0.1,max_iter=5000).fit(StandardScaler().fit(fill(ALL)[tr]).transform(fill(ALL)[tr]),y[tr])
p_lr=lr.predict_proba(StandardScaler().fit(fill(ALL)[tr]).transform(fill(ALL)))[:,1]
p_xall=XGBClassifier(n_estimators=300,learning_rate=0.05,max_depth=6,subsample=0.8,random_state=0,eval_metric="logloss").fit(ALL[tr],y[tr]).predict_proba(ALL)[:,1]
p_rf=RandomForestClassifier(500,max_depth=8,random_state=0,n_jobs=4).fit(fill(ALL)[tr],y[tr]).predict_proba(fill(ALL))[:,1]
res={"UMAR (D-S)":p_umar,"avg fusion":(p_text+p_fin+p_cam)/3,"text agent":p_text,"fin agent":p_fin,"CAM agent":p_cam,
     "UMAR w/o text":ds([p_fin,p_cam])[0],"UMAR w/o fin":ds([p_text,p_cam])[0],"UMAR w/o CAM":ds([p_text,p_fin])[0],
     "LogReg all":p_lr,"XGBoost all":p_xall,"RandomForest all":p_rf}
rng=np.random.default_rng(0); idx=np.where(te)[0]
def ci(p):
    a=[]
    for _ in range(1000):
        b=rng.choice(idx,len(idx))
        if y[b].sum()>0: a.append(roc_auc_score(y[b],p[b]))
    return np.percentile(a,[2.5,97.5])
out=[]
print(f"train {tr.sum()} ({y[tr].sum()} pos), calib {ca.sum()} ({y[ca].sum()}), test {te.sum()} ({y[te].sum()})")
for n,p in res.items():
    lo,hi=ci(p); out.append((n,roc_auc_score(y[te],p[te]),lo,hi,average_precision_score(y[te],p[te]),brier_score_loss(y[te],np.clip(p[te],0,1))))
    print(f"{n:18s} AUROC {out[-1][1]:.3f} [{lo:.3f},{hi:.3f}]  PR-AUC {out[-1][4]:.3f}  Brier {out[-1][5]:.4f}")
# Sonnet direct subset
import os
key=list(csv.DictReader(open("/tmp/umar/llm/key.csv"))); kidx={k:i for i,k in enumerate(keys)}
sub=[(kidx[f"{r['cik']}_{r['fy']}"],float(json.load(open(f"/tmp/umar/llm/out/{r['id']}.json"))["p_restate"])) for r in key if f"{r['cik']}_{r['fy']}" in kidx]
ii=np.array([a for a,b in sub]); pl=np.array([b for a,b in sub])
print(f"\nSonnet subset n={len(ii)} pos={y[ii].sum()}")
print(f"{'Sonnet direct':18s} AUROC {roc_auc_score(y[ii],pl):.3f}  PR-AUC {average_precision_score(y[ii],pl):.3f}")
for n in ["UMAR (D-S)","avg fusion","fin agent","text agent","CAM agent","XGBoost all"]:
    print(f"{n:18s} AUROC {roc_auc_score(y[ii],res[n][ii]):.3f}  PR-AUC {average_precision_score(y[ii],res[n][ii]):.3f}")
np.save(f"/tmp/umar/sub_{MODE}.npy",np.stack([ii,pl]))
json.dump({"keys":keys,"y":y.tolist(),"fy":fy.tolist(),**{n:p.tolist() for n,p in res.items()},"Kstar":Kstar.tolist()},open(f"/tmp/umar/umar_scores_{MODE}.json","w"))
# conflict patterns on test
hi=lambda p: p>np.percentile(p[ca],90)
for nm,m in [("all high",hi(p_text)&hi(p_fin)&hi(p_cam)),("all low",~hi(p_text)&~hi(p_fin)&~hi(p_cam)),("K*>0.3",Kstar>0.3)]:
    mm=m&te; print(nm, mm.sum(), y[mm].mean() if mm.sum() else None)
