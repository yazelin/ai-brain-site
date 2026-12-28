"""手勢底稿：把原姿勢圖的手轉正（小手臂朝正下）、放到標準手形的位置，存成 joint/ref20h_<手勢>.webp，給 gen_joint.py 重畫成高解析。
右手的手勢先左右翻，程式畫右手時會再翻回來，所以最後跟原圖同一隻手。"""
import os;os.chdir(os.path.dirname(os.path.abspath(__file__))+'/..')
import cv2,numpy as np
BL=np.float32([255,0,0])
def key(im):   # 綠底 → 不透明度；邊緣的綠去掉
    f=im.astype(np.float32);b,g,r=f[...,0],f[...,1],f[...,2];a=1-np.clip((g-np.maximum(r,b)-8)/70,0,1);f[...,1]=np.minimum(g,np.maximum(r,b));return f,a
def big(m): n,l,s,_=cv2.connectedComponentsWithStats(m.astype(np.uint8));return l==1+np.argmax(s[1:,4])
def put(nm,src,W,D,k,flip,box=None,to=(496,640),cut=None):   # W：手腕；D：小手臂往手肘的方向；k：放大；cut：只留這條線以上
    q,a=key(cv2.imread(src));m=big(a>.5)
    if box: x0,y0,x1,y1=box;z=np.zeros_like(a);z[y0:y1,x0:x1]=1;a=a*z
    skin=(q[...,2]>150)&(q[...,2]>q[...,0]+9)&(a>.5);sk=m
    if box:   # 白毛袖口偏藍、皮膚偏紅：只留皮膚，補回指尖的白色亮光和描線
        z=cv2.morphologyEx(big(cv2.morphologyEx(skin.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8))).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((13,13),np.uint8));c,_=cv2.findContours(z,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);sk=np.zeros_like(z);cv2.drawContours(sk,c,-1,1,-1);sk=cv2.dilate(sk,np.ones((5,5),np.uint8))
    a=a*sk
    W=np.float64(W);D=np.float64(D)/np.hypot(*D);f=-1. if flip else 1.;th=np.arctan2(D[0]*f,D[1]);c,s=np.cos(th),np.sin(th);R=np.float64([[c,-s],[s,c]])@np.diag([f,1])*k;t=np.float64(to)-R@W;M=np.hstack([R,t[:,None]])
    p=np.dstack([q*a[...,None],a*255]);o=cv2.warpAffine(p,M,(1024,1536),flags=cv2.INTER_CUBIC).clip(0,255);A=o[...,3:]/255
    if cut: A=A*np.clip((cut-np.arange(1536))/6,0,1)[:,None,None];o=np.dstack([o[...,:3]*np.clip((cut-np.arange(1536))/6,0,1)[:,None,None],o[...,3]])
    r=o[...,:3]+BL*(1-A);cv2.imwrite(f'joint/ref20h_{nm}.webp',r.clip(0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,101]);return r
def axis(src):   # 小手臂中線：最窄處以下各列中點
    q,a=key(cv2.imread(src));m=big(a>.5);ys,xs=np.nonzero(m);y0,y1=ys.min(),ys.max();w=np.array([m[y].sum() for y in range(y0,y1+1)]);c=np.array([np.nonzero(m[y])[0].mean() for y in range(y0,y1+1)]);h=y1-y0;i=int(h*.45)+np.argmin(w[int(h*.45):int(h*.78)]);r=np.arange(i,int(h*.88));k=np.polyfit(r,c[r],1);return (float(np.polyval(k,i)),float(y0+i)),(float(k[0]),1.)
if __name__=='__main__':
    o=[]
    for n,fl in(('point',1),('think',1),('whisper',1),('wipe',1),('present',0)):
        s=f'joint/hand_{n}_black.png';W,D=axis(s);print(n,'手腕',np.round(W),'方向',np.round(D,2));o.append(put(n,s,W,D,2.33,fl))
    o.append(put('wait','arms/wait_black.png',(505,836),(0,1),1.62,0,box=(180,480,680,842)))
    o.append(put('pray','arms/prayL_black.png',(722,632),(-.72,.69),2.33,0,box=(690,410,767,668)))
    cv2.imwrite('suit/work/look/href.png',np.hstack([cv2.resize(v,None,fx=.33,fy=.33,interpolation=cv2.INTER_AREA) for v in o]))
