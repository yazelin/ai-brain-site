"""只重算舉手、打開兩組格點，不重匯出素材（調 kit.py 的 rowsB、rowsE 時用）：python3 open20.py → 寫進 work/lab/assets/assets.json 的 PB、PE、uvU、uvE、uvO"""
import json,os,subprocess,sys
import numpy as np
F='work/lab/assets/assets.json'
if len(sys.argv)<2:
    for o in('plain','black','fox'): subprocess.run([sys.executable,__file__,o],check=True,env={**os.environ,'SUITN':o})
    subprocess.run([sys.executable,'edge20.py'],check=True,stdout=subprocess.DEVNULL)      # 格點變了，袖子邊緣的位置要重量
    raise SystemExit
import rows20;from suit20_art import *
K=.905;MG=14.;o=sys.argv[1]
def margin(P):
    a,b=P[:,0]-P[:,1],P[:,-1]-P[:,-2];a/=np.hypot(*a.T)[:,None]+1e-6;b/=np.hypot(*b.T)[:,None]+1e-6;return np.concatenate([(P[:,0]+a*MG)[:,None],P,(P[:,-1]+b*MG)[:,None]],1)
cv_=lambda p,v:np.stack([1031.+(p[...,0]-v)*K,597.+(p[...,1]-316)*K],-1);A=json.load(open(F));S=A['suit'][o];q,u=np.array(S['PB']).reshape(-1,2),np.array(S['uvU']).reshape(-1,2)
fit=[np.polyfit(q[:,i],u[:,i],1) for i in(0,1)];print(o,'貼圖座標換算誤差 %.1e'%max(np.abs(np.polyval(fit[i],q[:,i])-u[:,i]).max() for i in(0,1)))
At,Ag,Bt,Bg=rows20.build();f=lambda P:cv_(margin(P),VU).reshape(-1);p=f(Bt).reshape(-1,2)
Et,Eg=rows20.opened(Bt,Bg);S['PB']=np.round(f(Bg),3).tolist();S['PE']=np.round(f(Eg),3).tolist()
if 'uvE' in S:   # 貼圖左上角、大小照 KIT['boxE']
    OE=KIT.get('OE',OU);e=P(margin(Et),OE)
    for k,x in(('uvE',KIT.get('boxE',(800,288,1016,552))),('uvO',KIT.get('boxO'))):
        if k in S: b=P([x[:2],x[2:]],OE).round();S[k]=np.round(((e-b[0])/(b[1]-b[0])).reshape(-1),5).tolist()
S['uvU']=np.round(np.stack([np.polyval(fit[i],p[:,i]) for i in(0,1)],1).reshape(-1),5).tolist();json.dump(A,open(F,'w'),ensure_ascii=False,separators=(',',':'))
