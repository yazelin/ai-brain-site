"""往外打開（介紹）跟設定圖差幾點：python3 check/openfit20.py [衣服…] [--lab lab夾]。12-29 亞澤：手肘那塊布是扭的、跟設定圖不一樣。
只量上臂寬度抓不到這種錯，所以量整隻袖子（u24、f−31 靜止時）：①輪廓每一點離設定圖多遠 ②手肘最低點 ③每一圈毛（條紋）的中心與斜度"""
import os,sys,subprocess;H=os.path.dirname(os.path.abspath(__file__))+'/..';os.chdir(H);sys.path.insert(0,H)
import cv2,numpy as np
from paths import R,rd
ar=sys.argv[1:];LAB='work/lab'
if '--lab' in ar: i=ar.index('--lab');LAB=ar[i+1];del ar[i:i+2]
SE={'plain':'sheetE_plain_a','black':'sheetE_black_b','fox':'sheetE_fox_a'};OUT='work/look/open/';os.makedirs(OUT,exist_ok=True)
BOX=(600,540,940,840);Z=2;LIM=dict(out=3.,p95=6.,low=4.,band=6.5,tilt=6.)      # 合格線（畫布點、度）；上臂那圈跟垂手共用位置，本來就差 5 點上下
def figure(F):
    bg=np.median(F[5:60,5:60].reshape(-1,3),0);d=np.abs(cv2.GaussianBlur(F,(0,0),.8).astype(np.float32)-bg).max(-1);m=(d>13).astype(np.uint8);n=cv2.connectedComponentsWithStats(m);m=(n[1]==1+np.argmax(n[2][1:,4])).astype(np.uint8);inv=cv2.connectedComponentsWithStats(1-m);b=np.zeros_like(m)
    for i in range(1,inv[0]):
        s=inv[1]==i
        if inv[2][i][4]>400 and np.abs(F[s].astype(np.float32)-bg).max(-1).mean()<9: b|=s.astype(np.uint8)
    return 1-b
def warp(q,s,ox,oy): x0,y0,x1,y1=BOX;return cv2.warpAffine(q,np.float32([[s*Z,0,(ox-x0)*Z],[0,s*Z,(oy-y0)*Z]]),((x1-x0)*Z,(y1-y0)*Z),flags=cv2.INTER_CUBIC)
def sheet(o): F=rd(R+'joint/'+SE[o]+'.png');m=figure(F);return warp(np.dstack([F.astype(np.float32)*m[...,None],m*255.]).astype(np.float32),1.063,1031-512*1.063,597-411*1.063)
def now(p): q=cv2.imread(p,-1).astype(np.float32);q[...,:3]*=q[...,3:]/255;return warp(q,1,0,0)
def edge(q):                                                       # 袖子的外輪廓：手腕以上（手掌）不算、身體那側不算
    m=(q[...,3]>128).astype(np.uint8);C=max(cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0].astype(np.float32)/Z+BOX[:2];return C[(C[:,0]>BOX[0]+3)&(C[:,1]>BOX[1]+45)&(C[:,1]<BOX[3]-8)&(C[:,0]<885)&((C[:,0]<846)|(C[:,1]<770))&((C[:,0]<826)|(C[:,1]<808))]
def bands(o,q):                                                    # 每一圈毛／條紋：中心、斜度、長
    if o=='plain': return []                                       # 平常那套小手臂沒有條紋
    b=cv2.GaussianBlur((q[...,:3]+0.).clip(0,255).astype(np.uint8),(0,0),1.6);h=cv2.cvtColor(b,cv2.COLOR_BGR2HSV);a=q[...,3]>200
    m={'black':h[...,2]>165,'fox':(h[...,1]>88)&(h[...,0]>130)&(h[...,0]<150)}[o]&a;m=m.astype(np.uint8);m[int((700-BOX[1])*Z):,int((850-BOX[0])*Z):]=0      # 袖子跟身體中間的陰影不算
    m=cv2.morphologyEx(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((13,13),np.uint8)) if o=='fox' else m,cv2.MORPH_OPEN,np.ones((7,7),np.uint8));n=cv2.connectedComponentsWithStats(m);r=[]
    for i in range(1,n[0]):
        x,y,w,hh,s=n[2][i]
        if s<900*Z*Z/4 or n[3][i][0]/Z+BOX[0]>915 or y<4: continue      # 碰到上緣的是袖口、帽子
        ys,xs=np.nonzero(n[1]==i);(c,(w2,h2),t)=cv2.minAreaRect(np.column_stack([xs,ys]).astype(np.float32));t=t if w2>=h2 else t+90;L=max(w2,h2);W=min(w2,h2)
        if L/max(W,1)<1.6: continue                                # 白方框、像素塊不算
        r.append((np.array([c[0]/Z+BOX[0],c[1]/Z+BOX[1]]),(t+90)%180-90,L/Z))
    return r
if __name__=='__main__':
    O=ar or ['plain','black','fox'];J=[subprocess.Popen(['node','check/uf20.cjs',OUT+o,'open:24,-31'],env={**os.environ,'SUITN':o,'LABD':os.path.abspath(LAB)},stdout=subprocess.DEVNULL) for o in O];[j.wait() for j in J];bad=0
    for o in O:
        A,B=sheet(o),now(OUT+o+'_open.png');a,b=edge(A),edge(B);D=np.sqrt(((a[::2,None]-b[None,::2])**2).sum(-1)).min(1);la,lb=(c[np.argmax(c[:,1])] for c in(a,b));E=bands(o,B);T=[]
        for c,t,l in bands(o,A):
            if not E: break
            k=min(E,key=lambda e:np.hypot(*(e[0]-c)));E=[e for e in E if e is not k];T.append((np.hypot(*(k[0]-c)),abs((k[1]-t+90)%180-90),c,k[0]))
        f=[D.mean()>LIM['out'],np.percentile(D,95)>LIM['p95'],abs(la[1]-lb[1])>LIM['low']]+[v[0]>LIM['band'] or v[1]>LIM['tilt'] for v in T];bad+=any(f) and o!='plain'
        print(o.ljust(6),f'輪廓平均差 {D.mean():.1f}、95% 在 {np.percentile(D,95):.1f} 內、最多 {D.max():.1f}；手肘最低點 設定圖 {la[1]:.0f}、現在 {lb[1]:.0f}；',' '.join(f'第{i+1}圈 差 {v[0]:.1f} 點 斜 {v[1]:.0f}°' for i,v in enumerate(sorted(T,key=lambda v:v[2][1]))),'只報數（12-29 亞澤：平常那套是對的）' if o=='plain' else '←不合格' if any(f) else '合格')
    sys.exit(bad>0)
