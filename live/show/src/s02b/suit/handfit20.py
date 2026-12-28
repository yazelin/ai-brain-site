"""手的大小與角度對到這套衣服自己的站正設定圖（12-29）：拿手圖的輪廓去疊設定圖的手，算出相似變換（只有等比縮放、旋轉、平移）。
SUITN=plain python3 handfit20.py → handfit.json 的 <衣服>：MB（舉手）、MA（垂手）：手圖原圖像素 → 畫布"""
import json,cv2,numpy as np
from scipy.optimize import minimize
from suit20_art import *
import stand20 as sd
# 舉手：張開的手指每張圖角度不同，疊輪廓會卡在錯的位置，改用對應點（指尖 5、指縫 4、手掌根 2）：手圖原圖像素、設定圖上的畫布位置
HANDPT=[(268,238),(316,141),(372,92),(470,98),(685,268),(385,330),(433,296),(492,281),(593,365),(420,525),(572,533)]
SHEETPT={'plain':[(736,504),(750,470.5),(769,453),(800,453),(848,490),(771,523),(784,511),(801,504),(825,521),(784,567),(829,565)]}
BOX={'plain':{'MB':(725,440,860,564),'MA':(755,1005,830,1112)}};PIC={'MB':'hole_s20h_wave_e','MA':'hole_s20_hand_black_b'};SRC={'MB':1,'MA':0};Q=4      # Q：每個畫布點幾像素
def points(k):
    a,b=np.array(HANDPT,float),np.array(SHEETPT[SUITN],float);A,B=a-a.mean(0),b-b.mean(0);n=(A**2).sum();c,s_=(A*B).sum()/n,(A[:,0]*B[:,1]-A[:,1]*B[:,0]).sum()/n;L=np.array([[c,-s_],[s_,c]]);t=b.mean(0)-L@a.mean(0);T=np.c_[L,t]
    print(k,'縮放 %.4f 轉 %.1f 度，各點差 %s'%(np.hypot(c,s_),np.degrees(np.arctan2(s_,c)),np.hypot(*((a@L.T+t)-b).T).round(1)));x0,y0,x1,y1=BOX[SUITN][k];y1+=30;w,h=(x1-x0)*Q,(y1-y0)*Q;z=cv2.warpAffine(rd(R+PIC[k]+'.png'),np.float64([[T[0,0]*Q,T[0,1]*Q,(T[0,2]-x0)*Q],[T[1,0]*Q,T[1,1]*Q,(T[1,2]-y0)*Q]]),(w,h),flags=cv2.INTER_AREA).astype(np.float32)
    im=rd(R+f"joint/{sd.SHEETS[SUITN][SRC[k]]}.png");s=sd.SF*Q;q=cv2.warpAffine(im,np.float32([[s,0,(sd.C0-sd.FX*sd.SF-x0)*Q],[0,s,(597-sd.FY*sd.SF-y0)*Q]]),(w,h),flags=cv2.INTER_CUBIC).astype(np.float32);cv2.imwrite(W+f'look/hf_{k}.png',np.hstack([q,z,q*.5+z*.5]).clip(0,255).astype(np.uint8));return np.round(T,6).tolist()
def fit(k):
    if k=='MB': return points(k)
    x0,y0,x1,y1=BOX[SUITN][k];im=rd(R+f"joint/{sd.SHEETS[SUITN][SRC[k]]}.png");s=sd.SF*Q;w,h=(x1-x0)*Q,(y1-y0)*Q;q=cv2.warpAffine(im,np.float32([[s,0,(sd.C0-sd.FX*sd.SF-x0)*Q],[0,s,(597-sd.FY*sd.SF-y0)*Q]]),(w,h),flags=cv2.INTER_CUBIC).astype(np.float32)
    d=np.abs(q-np.median(q[:6].reshape(-1,3) if k=='MB' else q[-6:].reshape(-1,3),0)).max(-1);m=cv2.GaussianBlur((d>16).astype(np.float32),(0,0),1.2);n=cv2.connectedComponentsWithStats((m>.5).astype(np.uint8));m=m*cv2.dilate((n[1]==1+np.argmax(n[2][1:,4])).astype(np.uint8),np.ones((3,3),np.uint8))
    a=cv2.GaussianBlur(key(PIC[k],'b')[1],(0,0),2.);old=np.array(json.load(open(W+'lab/assets/assets.json'))['suit']['black']['hand'][k]);sc=float(np.hypot(*old[:,0]));
    def M(p): c,n_=p[0]*np.cos(p[1]),p[0]*np.sin(p[1]);return np.float64([[c,-n_,p[2]-c*500+n_*P0[1]],[n_,c,p[3]-n_*500-c*P0[1]]])      # 手圖上 (500,P0) 這一點落在 (p2,p3)
    P0=(500,560 if k=='MB' else 560);ref=(805,566) if k=='MB' else (792,1004)
    def cost(p): T=M(p);T=np.float64([[T[0,0]*Q,T[0,1]*Q,(T[0,2]-x0)*Q],[T[1,0]*Q,T[1,1]*Q,(T[1,2]-y0)*Q]]);z=cv2.warpAffine(a,T,(w,h),flags=cv2.INTER_AREA);return float(np.abs(z-m).sum()/m.sum())
    best=None
    for r in(-.12,0,.12):
        for z in(.85,.95):
            o=minimize(cost,[sc*z,r,*ref],method='Nelder-Mead',options=dict(xatol=1e-4,fatol=1e-5,maxiter=500,initial_simplex=np.array([[sc*z,r,*ref],[sc*z*1.05,r,*ref],[sc*z,r+.06,*ref],[sc*z,r,ref[0]+3,ref[1]],[sc*z,r,ref[0],ref[1]+3]])))
            if best is None or o.fun<best.fun: best=o
    p=best.x;print(k,'縮放 %.4f（冬黑 %.4f，%.1f%%） 轉 %.1f 度 位置 %.1f,%.1f 輪廓差 %.3f'%(p[0],sc,p[0]/sc*100,np.degrees(p[1]),p[2],p[3],best.fun));T=M(p)
    z=cv2.warpAffine(rd(R+PIC[k]+'.png'),np.float64([[T[0,0]*Q,T[0,1]*Q,(T[0,2]-x0)*Q],[T[1,0]*Q,T[1,1]*Q,(T[1,2]-y0)*Q]]),(w,h),flags=cv2.INTER_AREA);cv2.imwrite(W+f'look/hf_{k}.png',np.hstack([q.clip(0,255),z,(q*.5+z*.5).clip(0,255)]).astype(np.uint8));return np.round(T,6).tolist()
if __name__=='__main__':
    p=HERE+'/handfit.json';J=json.load(open(p)) if os.path.exists(p) else {};J[SUITN]={k:fit(k) for k in('MB','MA')};json.dump(J,open(p,'w'),indent=1)
