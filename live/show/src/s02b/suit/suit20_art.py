"""第二十版素材：直接用冬黑設定圖的樣子拆層（12-28 亞澤：標準就是設定圖）。
沒舉手＝sheet_black_a 左件；舉手＝sheet_black_a 右件／sheetR_black_c。被手臂、背帶蓋住的地方用 .11 照同一張設定圖重畫的底圖（hole_s20_*）。
貼圖座標＝(設定圖座標 - 原點) * Z；畫布座標＝1031 + (x - V尖端x) * K、597 + (y - 316) * K"""
import cv2,numpy as np,json,os
from paths import *
from kit import KIT,SUITN
Z=4/3;K=.905;VX,VY=1031.,597.
VD,VU=409.,1132.                 # V 尖端：sheet_black_a 左件、sheetR_black_c 右件
OD,OU=25.,KIT.get('OU',750.)       # hole 圖的 x 原點（設定圖座標），y 原點 -63.75（85/Z）
def key(f,col,least=400):   # 去藍底／綠底，修掉邊緣染色；回傳 float32 直通色 + alpha(0-1)
    q=rd(R+f+'.png').astype(np.float32);c={'b':0,'g':1}[col];o=[i for i in(0,1,2) if i!=c];g=q[...,c]-np.maximum(q[...,o[0]],q[...,o[1]])
    lab=cv2.connectedComponentsWithStats((g>95).astype(np.uint8));big=np.isin(lab[1],[i for i in range(1,lab[0]) if lab[2][i,4]>least])   # 包包的藍紫反光不是底色：只認大塊連通的底色
    near=cv2.dilate(big.astype(np.uint8),np.ones((9,9),np.uint8))>0;t=np.percentile(g[big],50);a=1-np.clip((g-10)/(t-22),0,1);a=np.where(near,a,1.);a[a<.04]=0
    bg=np.median(q[big],0);z=(q-(1-a)[...,None]*bg)/np.maximum(a,.06)[...,None];z=np.where(near[...,None],z,q).clip(0,255);rim=cv2.GaussianBlur((cv2.dilate((a<.98).astype(np.uint8),np.ones((5,5),np.uint8))*near).astype(np.float32),(0,0),1.)   # 邊緣兩三個像素：底色那個色版壓到不超過另外兩色（毛邊原本是淡紫灰）
    lim=np.minimum(z[...,o[0]],z[...,o[1]])+(1 if c==1 else 14);z[...,c]=np.where(near,np.minimum(z[...,c],lim*rim+z[...,c]*(1-rim)),z[...,c]);z[...,c]=np.where(near,np.minimum(z[...,c],np.maximum(z[...,o[0]],z[...,o[1]])+(2 if c==1 else 14)),z[...,c]);return z.astype(np.float32),a.astype(np.float32)
def bleed(q,n=6):   # 透明處也填上旁邊的顏色，縮放時不會有黑邊
    a=q[...,3:]>8;c=q[...,:3].astype(np.float32)*a;w=a.astype(np.float32)
    k=(cv2.blur(c,(2*n+1,)*2),cv2.blur(w,(2*n+1,)*2)[...,None]);o=np.where(a,q[...,:3],k[0]/np.maximum(k[1],1e-3));return np.dstack([o.clip(0,255),q[...,3]]).astype(np.uint8)
def rimtint(z,a,k=1.,thin=0.):   # 透明邊緣兩三個像素：明暗留著，色相照裡面的白毛、黑布，不留藍底洗出來的粉褐邊
    i=(cv2.erode((a>.99).astype(np.uint8),np.ones((5,5),np.uint8))).astype(np.float32);l=lambda q:q@np.float32([.2,.5,.3]);c=np.dstack([z*i[...,None],i]);b=cv2.GaussianBlur(c,(0,0),4);b=b[...,:3]/np.maximum(b[...,3:],1e-3);r=b/np.maximum(l(b),1)[...,None]
    L=l(z)[...,None];fur=np.clip((l(b)-120)/40,0,1)[...,None];t=L*r;M=L+(236-L).clip(0)*thin;t=t*(1-fur)+(M+(np.float32([27,-13,-1])+np.float32([10,-6,8])*np.clip((165-M)/70,0,1))*np.clip((246-M)/40,0,1))*fur      # 白毛外緣那圈細線：照設定圖量到的紫灰色還原
    w=cv2.GaussianBlur(((a>.02)&(i<.5)).astype(np.float32),(0,0),.8)[...,None]*k;return z*(1-w)+np.clip(t,0,255)*w
def rimfluff(f,z,a):   # 淺色長毛的邊：被綠底染到的像素換成旁邊乾淨的毛色，只留一點明暗。不然去綠以後會剩一圈深藍灰
    q=rd(R+f+'.png').astype(np.float32);near=cv2.dilate((a<.5).astype(np.uint8),np.ones((13,13),np.uint8)).astype(np.float32);dirty=np.clip((q[...,1]-q[...,2]-3)/8,0,1)*near
    i=cv2.erode((a>.99).astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32)*(1-dirty);l=lambda v:v@np.float32([.2,.5,.3]);t=z
    for s in(6.,2.5):
        b=cv2.GaussianBlur(np.dstack([z*i[...,None],i]),(0,0),s);k=np.clip(b[...,3:]/.02,0,1);t=t*(1-k)+b[...,:3]/np.maximum(b[...,3:],1e-4)*k
    d=(l(t)-l(z)).clip(0,90)[...,None]*.2;t=t-d*np.float32([.5,1.3,1.]);w=np.maximum(cv2.GaussianBlur(((a>.02)&(cv2.erode((a>.99).astype(np.uint8),np.ones((5,5),np.uint8))<1)).astype(np.float32),(0,0),.8),dirty)[...,None];return (z*(1-w)+t*w).clip(0,255)
def sheet(f,ox,shape,old=False):   # 設定圖放大到 hole 圖的座標；old：半身的舊設定圖（包包還是用那張）
    im=rd(R+'joint/'+f)
    if KIT.get('stand') and not old: import stand20;return stand20.hole(im).astype(np.float32)
    M=np.float64([[Z,0,-ox*Z],[0,Z,85.]]);return cv2.warpAffine(im,M,(shape[1],shape[0]),flags=cv2.INTER_CUBIC).astype(np.float32)
def P(pts,ox): p=np.asarray(pts,float);return np.stack([(p[...,0]-ox)*Z,p[...,1]*Z+85],-1)
def poly(shape,pts,grow=0.,soft=.5):   # 多邊形遮罩，四倍取樣；grow＝往外幾個貼圖像素
    p=np.float32(pts);n=6+int(abs(grow));x0,y0=np.maximum(np.floor(p.min(0)).astype(int)-n,0);x1,y1=np.minimum(np.ceil(p.max(0)).astype(int)+n,[shape[1],shape[0]]);out=np.zeros(shape[:2],np.float32)
    if x1<=x0 or y1<=y0:return out
    m=np.zeros(((y1-y0)*4,(x1-x0)*4),np.uint8);cv2.fillPoly(m,[((p-[x0,y0])*4*16).round().astype(np.int32)],255,cv2.LINE_8,4)
    if grow: r=int(round(abs(grow)*4));e=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1));m=(cv2.dilate if grow>0 else cv2.erode)(m,e)
    m=cv2.resize(m,(x1-x0,y1-y0),interpolation=cv2.INTER_AREA).astype(np.float32)/255;out[y0:y1,x0:x1]=cv2.GaussianBlur(m,(0,0),soft) if soft else m;return out
def tone(src,dst,mask,sg=26):   # 低頻色差：src 調成跟 dst 一樣（只用 mask 內量，往外平滑延伸）
    w=cv2.GaussianBlur(mask,(0,0),sg)+1e-4;d=np.stack([cv2.GaussianBlur((dst[...,i]-src[...,i])*mask,(0,0),sg)/w for i in range(3)],-1);w2=cv2.GaussianBlur(mask,(0,0),sg*4)+1e-4;far=np.stack([cv2.GaussianBlur((dst[...,i]-src[...,i])*mask,(0,0),sg*4)/w2 for i in range(3)],-1);k=np.clip(w/.05,0,1)[...,None];return d*k+far*(1-k)
def even(src,dst,mask):   # 色差整片一樣：淺色布用。低頻色差會把折痕的深淺也算進去，肩膀旁邊會偏綠
    m=(mask>.95)&(src.min(-1)>200)&(dst.min(-1)>200);return np.median(dst[m]-src[m],0).astype(np.float32)[None,None]
def flow(src,dst,mask,sg=14):   # dst 像素 → src 位置的位移（平滑過）
    f=lambda q:cv2.GaussianBlur(cv2.cvtColor(q.clip(0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY),(0,0),1.2);d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);d.setFinestScale(1)
    a=np.where(mask>.5,f(dst),0).astype(np.uint8);b=np.where(mask>.5,f(src),0).astype(np.uint8);v=d.calc(a,b,None);v=np.clip(v,-9,9);g=cv2.GaussianBlur(np.hypot(cv2.Sobel(a,cv2.CV_32F,1,0),cv2.Sobel(a,cv2.CV_32F,0,1)),(0,0),3);w=mask*np.clip(g/40,0,1)+mask*.02
    n=cv2.GaussianBlur(w,(0,0),sg)+1e-4;return np.stack([cv2.GaussianBlur(v[...,i]*w,(0,0),sg)/n for i in(0,1)],-1)
def warp(q,v): h,w=q.shape[:2];y,x=np.mgrid[0:h,0:w].astype(np.float32);return cv2.remap(q,x+v[...,0].astype(np.float32),y+v[...,1].astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
