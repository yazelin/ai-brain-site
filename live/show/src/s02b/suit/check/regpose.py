# 改前（正式版 lab）、改後（work/rel）同一個手勢逐格相減，沒改到的手勢要是 0：python3 regpose.py <衣服> <手勢,…>
import json,subprocess,os,sys,cv2,numpy as np
O=sys.argv[1];G=sys.argv[2].split(',');D=os.path.dirname(os.path.abspath(__file__))+'/';H=os.path.abspath(D+'../../../..')+'/'
P=[]
for k,lab in(('old',H+'lab'),('new',H+'src/s02b/suit/work/rel')):
    L=[dict(o=f'rg_{O}_{k}_{g}',r=[10,82,6],b=[560,300,1500,1080],z=.4,c=6,js=f"if(i===8)S.pose='{g}';if(i===59)S.pose=null") for g in G]
    P.append(subprocess.Popen(['node','sh20.cjs',json.dumps(L)],cwd=D,env={**os.environ,'SUITN':O,'LABD':lab},stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True))
for p in P:
    t=p.communicate()[0]
    if 'rror' in t: print(t[:300])
o=[]
for g in G:
    a,b=[cv2.imread(D+f'../work/look/rg_{O}_{k}_{g}.png').astype(int) for k in('old','new')];d=np.abs(a-b).max(-1);o.append(f'{g} {int((d>12).sum())}')
print(O,' ｜ '.join(o))
