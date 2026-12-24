import csv, gzip, json, os, re, numpy as np, torch
from transformers import AutoTokenizer, AutoModel
torch.set_num_threads(4)
D="/tmp/umar/data"
P="/root/.cache/huggingface/hub/models--ProsusAI--finbert/snapshots/0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031"
tok=AutoTokenizer.from_pretrained(P); mod=AutoModel.from_pretrained(P).eval()
lm={}
for r in csv.DictReader(open("/usr/local/lib/python3.13/site-packages/pysentiment2/static/LM.csv")):
    lm[r["Word"].lower()]=(r["Negative"]!="0",r["Uncertainty"]!="0",r["Litigious"]!="0",int(r["Syllables"] or 0))
def emb(texts,maxlen):
    out=[]
    for i in range(0,len(texts),16):
        x=tok(texts[i:i+16],truncation=True,max_length=maxlen,padding=True,return_tensors="pt")
        with torch.no_grad(): h=mod(**x).last_hidden_state
        m=x["attention_mask"].unsqueeze(-1); out.append(((h*m).sum(1)/m.sum(1)).numpy())
    return np.vstack(out) if out else np.zeros((0,768))
def lmfeat(t):
    w=re.findall(r"[a-z]+",t.lower()); n=max(len(w),1)
    neg=unc=lit=cx=0
    for x in w:
        e=lm.get(x)
        if e:
            neg+=e[0];unc+=e[1];lit+=e[2];cx+=e[3]>=3
    sents=max(len(re.findall(r"[\.\!\?]\s",t)),1)
    fog=0.4*(n/sents+100*cx/n)
    return [neg/n,unc/n,lit/n,fog,np.log(n)]
CAMBOILER=re.compile(r"(?is)^critical audit matters?.*?(?:to which (?:it|they) relates?\.|on the accounts or disclosures to which (?:it|they) relates?\.)")
def camclean(c):
    c=CAMBOILER.sub("",c.strip(),count=1); return c.strip()
rows=list(csv.DictReader(open(f"{D}/docs_needed.csv")))
sample={(r["cik"],r["fy"]) for r in csv.DictReader(open(f"{D}/sample3200.csv"))}
res={}
texts=[];keys=[];camt=[];camk=[]
for r in rows:
    k=f"{r['cik']}_{r['fy']}"; p=f"{D}/text/{k}.json.gz"
    if not os.path.exists(p): continue
    d=json.load(gzip.open(p,"rt"))
    if "err" in d: continue
    c=camclean(d.get("cam",""))
    res[k]={"has_mdna":len(d["mdna"])>3000,"has_cam":len(c)>200,"n_cam":len(re.findall(r"(?i)(?:^|\n)\s*description of the matter",d.get("cam",""))) }
    if c: camt.append(c[:6000]); camk.append(k)
    if (r["cik"],r["fy"]) in sample and len(d["mdna"])>3000:
        m=d["mdna"]; res[k]["lm"]=lmfeat(m)
        L=len(m); chunks=[m[int(L*j/4):int(L*j/4)+2500] for j in range(4)]
        texts+=chunks; keys.append(k)
print("mdna",len(keys),"cam",len(camk),flush=True)
E=emb(camt,512); np.save(f"{D}/cam_emb.npy",E); json.dump(camk,open(f"{D}/cam_keys.json","w"))
print("cam done",flush=True)
E=emb(texts,256).reshape(len(keys),4,768).mean(1); np.save(f"{D}/mdna_emb.npy",E); json.dump(keys,open(f"{D}/mdna_keys.json","w"))
json.dump(res,open(f"{D}/text_meta.json","w"))
print("done",flush=True)
