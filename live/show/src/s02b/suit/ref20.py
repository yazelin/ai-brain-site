"""補圖用的底稿：SUITN=plain python3 ref20.py。從設定圖裁出單獨一件，放大 4/3，跟冬黑 ref20_* 同一個座標 → joint/ref20_{down,up}_<衣服>.png"""
import cv2,numpy as np,os
from paths import R,rd
from kit import KIT,SUITN
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/../joint');Z=4/3
def one(f,ox,x0,x1,out):
    im=rd(R+'joint/'+f);h,w=im.shape[:2];b=cv2.GaussianBlur(im,(3,3),0);m=np.zeros((h+2,w+2),np.uint8)
    for p in((2,2),(w-3,2),(2,h-3),(w-3,h-3),(w//2,3),(748,500),(748,900),(755,120)): cv2.floodFill(b.copy(),m,p,0,(2,2,2),(2,2,2),cv2.FLOODFILL_MASK_ONLY|(255<<8)|4)
    fg=(m[1:-1,1:-1]==0).astype(np.uint8);n,l,s,_=cv2.connectedComponentsWithStats(fg);oth=np.zeros_like(fg)
    for i in range(1,n):
        c=s[i,0]+s[i,2]/2
        if not(x0<c<x1): oth|=(l==i).astype(np.uint8)
    print(f,[tuple(s[i]) for i in range(1,n) if s[i,4]>2000]);bg=np.median(im[:30].reshape(-1,3),0);o=cv2.dilate(oth,np.ones((9,9),np.uint8));q=im.astype(np.float32);k=cv2.GaussianBlur(o.astype(np.float32),(0,0),1.2)[...,None];q=q*(1-k)+cv2.GaussianBlur(np.full_like(q,bg),(0,0),1)*k
    M=np.float64([[Z,0,-ox*Z],[0,Z,85.]]);r=cv2.warpAffine(q,M,(1024,1536),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT,borderValue=tuple(bg)).clip(0,255).astype(np.uint8);cv2.imwrite(out,r);return r
a=one(KIT['sd'],25,0,768,f'ref20_down_{SUITN}.png');b=one(KIT['su'],750,745,1536,f'ref20_up_{SUITN}.png');c=cv2.imread('ref20_up.webp')
cv2.imwrite('../suit/work/look/ref20.png',np.hstack([cv2.resize(x,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA) for x in(a,b,c)]))
