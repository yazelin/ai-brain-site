"""設定圖 → 畫布座標（四張標準都用這裡的換算）"""
import numpy as np,cv2
from paths import *;R+='joint/'
K=.905;VX,VY=1031.,597.          # 帽子 V 尖端在畫布上的位置
FIG={'down':('sheet_black_a.png',(409,316),(0,768)),'upL':('sheet_black_a.png',(1135,316),(745,1500)),'upR':('sheetR_black_c.png',(403,316),(0,745)),'upB':('sheetR_black_c.png',(1132,316),(745,1536))}
def cut(name):   # 去掉灰底，回傳 BGRA（預乘前）
    f,v,(x0,x1)=FIG[name];im=rd(R+f);m=np.zeros((im.shape[0]+2,im.shape[1]+2),np.uint8);b=cv2.GaussianBlur(im,(3,3),0)
    for p in((2,2),(im.shape[1]-3,2),(2,im.shape[0]-3),(im.shape[1]-3,im.shape[0]-3),(im.shape[1]//2,3),(748,500),(748,900),(755,120)):
        cv2.floodFill(b.copy(),m,p,0,(2,2,2),(2,2,2),cv2.FLOODFILL_MASK_ONLY|(255<<8)|4)
    fg=(m[1:-1,1:-1]==0).astype(np.uint8);n,l,s,_=cv2.connectedComponentsWithStats(fg);k=np.zeros_like(fg)
    for i in range(1,n):
        if s[i,4]>2500 and x0<s[i,0]+s[i,2]/2<x1:k|=(l==i).astype(np.uint8)
    a=cv2.GaussianBlur(cv2.erode(k*255,np.ones((3,3),np.uint8)),(3,3),0);return np.dstack([im,a]),v
def canvas(name,W=1500,H=1180,Z=1.,X0=0.,Y0=0.):
    q,v=cut(name);q=q.astype(np.float32);q[...,:3]*=q[...,3:]/255
    M=np.float64([[K*Z,0,(VX-v[0]*K-X0)*Z],[0,K*Z,(VY-v[1]*K-Y0)*Z]]);return cv2.warpAffine(q,M,(int(W*Z),int(H*Z)),flags=cv2.INTER_AREA if K*Z<1 else cv2.INTER_CUBIC).clip(0,255)
if __name__=='__main__':
    o=[]
    for n in FIG:
        c=canvas(n);cv2.imwrite(W+f'look/std_{n}.png',np.dstack([(c[...,:3]*255/np.maximum(c[...,3:],1)).clip(0,255),c[...,3]]).astype(np.uint8));o.append((c[...,:3]+np.array([90,160,90])*(1-c[...,3:]/255)).astype(np.uint8)[380:1160,640:1420])
    cv2.imwrite(W+'look/x.png',np.vstack([np.hstack(o[:2]),np.hstack(o[2:])]))
