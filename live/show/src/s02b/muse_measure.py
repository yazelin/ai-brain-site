import cv2,numpy as np,json
# 量：手（膚色）中心、袖口、下一條白帶、上臂白框；座標換成引擎座標（x+85）
R=cv2.imread('f2/002.png');out=[]
sq=cv2.cvtColor(R[610:690,745:810],cv2.COLOR_BGR2GRAY)
for i in range(1,97):
    im=cv2.imread(f'f2/{i:03d}.png');f=im.astype(int);b,g,r=f[...,0],f[...,1],f[...,2]
    A=np.zeros(im.shape[:2],bool);A[250:,380:880]=1
    skin=(r>225)&(r-b>14)&(g>170)&(r-g>14)&A;skin[:,800:]&=False
    wt=(f.min(2)>205)&(abs(r-b)<34)&A;wt=cv2.morphologyEx((wt&~skin).astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5)))
    n,l,s,c=cv2.connectedComponentsWithStats(cv2.dilate(skin.astype(np.uint8),np.ones((5,5))));k=[j for j in range(1,n) if s[j,4]>1500];h=None
    if k:
        j=max(k,key=lambda j:s[j,4]);h=c[j]
    n,l,s,c=cv2.connectedComponentsWithStats(wt);B=[]
    for j in range(1,n):
        if s[j,4]>500 and h is not None:
            p=np.argwhere(l==j)[:,::-1].astype(np.float32);(cx,cy),(w,hh),a=cv2.minAreaRect(p);B.append((float(np.hypot(cx-h[0],cy-h[1])),round(cx+85),round(cy),s[j,4]))
    B.sort();g_=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY);best=(-1,)
    for a in range(-40,41,4):
        t=cv2.warpAffine(sq,cv2.getRotationMatrix2D((32,40),a,1),(65,80))[14:66,8:57];q=cv2.minMaxLoc(cv2.matchTemplate(g_[540:720,680:850],t,cv2.TM_CCOEFF_NORMED))
        if q[1]>best[0]: best=(q[1],a,q[3][0]+680+24+85,q[3][1]+540+26)
    rec=dict(i=i,hand=None if h is None else [round(h[0]+85),round(h[1])],b=B[:3],sq=[round(best[0],2)]+list(best[1:]));out.append(rec)
    if i<34 or i>68: print(i,rec['hand'],[x[1:] for x in B[:2]],rec['sq'])
json.dump(out,open('meas.json','w'),default=float)
