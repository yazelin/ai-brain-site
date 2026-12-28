"""袖子兩張圖（垂手、舉手）的外緣離格點邊線多遠：兩邊差越多，抬手換圖時就越看得到兩條輪廓線。
SUITN=plain python3 check/edge20.py → 每條橫線之間四等分，列出左右兩緣的距離差（設定圖像素，1 約等於畫布 0.9 點）"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..')
import numpy as np,cv2,arm20,rows20,pix20
from suit20_art import Z
At,Ag,Bt,Bg=rows20.build();sl=arm20.sleeves();K=rows20.KEYS
def al(n): w,c,ox=sl[n];z=np.zeros((1536,1400),np.float32);z[c[1]:c[1]+w.shape[0],c[0]:c[0]+w.shape[1]]=w[...,3]/255;return z,ox
def edge(P,z,ox):   # 每一列左右端往外走，走到透明為止
    F=pix20.fine(P);o=[]
    for r in F:
        e=[]
        for a,b in((r[0],r[2]),(r[-1],r[-3])):
            n=(a-b)/np.hypot(*(a-b));s=np.arange(-8,14,.1);q=arm20.P(a+s[:,None]*n,ox).astype(np.float32);v=cv2.remap(z,q[None,:,0],q[None,:,1],cv2.INTER_LINEAR)[0];i=np.where(v>.5)[0];e.append(s[i.max()] if len(i) else np.nan)
        o.append(e)
    return np.array(o)
za,oa=al("at" if "at" in sl else "a");zb,ob=al("bt");ea,eb=edge(At,za,oa),edge(Bt,zb,ob);d=ea-eb;i0=K.index("b2d")*4;zu,ou=al("bu");eu=edge(Bt,zu,ou)
if __name__=='__main__':
    for i in range(i0,(len(K)-3)*4+1): print('%-5s'%(K[i//4] if i%4==0 else ''),'外緣 垂%5.1f 舉%5.1f 差%5.1f ｜ 內緣 垂%5.1f 舉%5.1f 差%5.1f'%(ea[i,0],eb[i,0],d[i,0],ea[i,1],eb[i,1],d[i,1]))
    print('最大差',np.nanmax(np.abs(d[i0:(len(K)-3)*4+1]),0).round(1))
    print('上臂內緣（靠身體）：垂手圖、舉手圖');print([(K[i//4] if i%4==0 else '',round(float(ea[i,1]),1),round(float(eu[i,1]),1)) for i in range(K.index('sh')*4,K.index('b2p')*4+1)])
