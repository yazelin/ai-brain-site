"""把 .11 重畫的底圖對回站正設定圖的位置（12-29）：.11 單獨重畫一件衣服時常會自己放大一兩成，樣式對、位置不對。
先用特徵點縮回原來的大小，再用很平滑的位移把毛圈、外緣補到設定圖上；背帶、包包、像素、頭髮、手擋住的地方不比，位移從旁邊接過來。
python3 regist20.py joint/ref22_rest_black hole_s23_down_black_a [輸出圖]  → 改寫 hole_s23_down_black_a.png 旁邊的 hole_s24_down_black_a.png（原圖不動）"""
import cv2,numpy as np,sys
from paths import *
lo=lambda q,s=1.6:cv2.GaussianBlur((q@np.float32([.2,.5,.3])).astype(np.float32),(0,0),s)
def affine(im,ref,m2):   # 特徵點 → 縮放、平移（各方向分開，容許一點點歪）
    gr=(im[...,1]-np.maximum(im[...,0],im[...,2]))>60;a=im.copy();a[gr]=170;s=cv2.SIFT_create(8000,contrastThreshold=.008);u8=lambda q:lo(q,1.5).clip(0,255).astype(np.uint8)
    k1,d1=s.detectAndCompute(u8(a),(~gr).astype(np.uint8)*255);k2,d2=s.detectAndCompute(u8(ref),(m2>.5).astype(np.uint8)*255);M=cv2.BFMatcher().knnMatch(d1,d2,k=2);P=[(k1[p.queryIdx].pt,k2[p.trainIdx].pt) for p,q in M if p.distance<.8*q.distance];A,B=np.float32([p[0] for p in P]),np.float32([p[1] for p in P])
    H,i=cv2.estimateAffine2D(A,B,ransacReprojThreshold=7,maxIters=8000,confidence=.999);r=np.hypot(*((A@H[:,:2].T+H[:,2])-B).T)[i[:,0]>0];print('特徵點 %d 對、合用 %d，原本放大 %.3f×%.3f，殘差中位 %.2f'%(len(P),int(i.sum()),1/H[0,0],1/H[1,1],np.median(r)));return H
def mask(ref,extra=()):   # 可以比的地方：黑布、白毛、灰底、衣服本身；顏色飽和的（背帶、像素、頭髮、皮膚、裙子）不比
    sat=(ref.max(-1)-ref.min(-1))>58;m=1-cv2.dilate(cv2.GaussianBlur(sat.astype(np.float32),(0,0),2),np.ones((13,13),np.uint8)).clip(0,1);m[:330]=0
    b=np.zeros(m.shape,np.uint8);cv2.fillPoly(b,[np.int32([(318,430),(402,430),(432,560),(470,640),(505,770),(545,845),(620,822),(742,800),(775,960),(600,1015),(540,975),(475,880),(415,790),(370,700),(325,590)])],1)
    for p in extra: cv2.fillPoly(b,[np.int32(p)],1)
    return (m*(1-b)).astype(np.float32)
def gray(q): g=np.clip(((q[...,1]-np.maximum(q[...,0],q[...,2]))-30)/80,0,1)[...,None];return q*(1-g)+np.float32([176,172,166])*g      # 綠底換成灰底
def sleeve_mask():   # 垂手底圖上看得到的袖子（離身體那條交界線 6 點以上）
    from suit20_art import poly,P,OD;import arm20 as a;return poly((1536,1024),P(np.concatenate([a.A_OUT,[(150,333),(40,420),(40,830)],a.A_END,np.array(a.A_IN)[::-1]]),OD),-8,0)
def slide(im):   # 單獨一隻袖子特徵點太少：量每圈毛、袖口的上下緣差多少，沿著手臂方向逐段平移
    import rows20 as r;from kit import KIT;L=r.lum(im,1-np.clip((im[...,1]-np.maximum(im[...,0],im[...,2])-24)/120,0,1));K_=KIT['rowsA'];ax=np.array([150-265,730-300.]);ax/=np.hypot(*ax);U,D=[],[]
    LD=r.lum(rd(R+KIT['down'][0]+'.png').astype(np.float32),np.ones(L.shape,np.float32));t_=np.arange(-46,46.01,.25);pr=lambda M,c:cv2.remap(M,*[r.px(c+t_[:,None]*ax,r.OA)[None,:,i].astype(np.float32) for i in(0,1)],cv2.INTER_LINEAR)[0].clip(0,235)
    for k,s in r.FUR.items():
        p=r.curve(K_[k],r.N);d=[]
        for c in p[2:-2]:      # 同一條邊在兩張圖上各自的位置：暗到亮、亮到暗要同方向，看前後 4 點的平均差
            e=[];
            for M,w in((LD,8),(L,34)): v=pr(M,c);g=(np.convolve(v,np.r_[np.ones(16),0,-np.ones(16)]/16,'same')*s-abs(t_)*.4)*(abs(t_)<=w);e.append(t_[g.argmax()])
            d.append(e[1]-e[0])
        U.append(float(np.median(p@ax)));D.append(float(np.median(d)))
    print('沿手臂差幾點',dict(zip(r.FUR,np.round(D,1))));g=np.float32(np.mgrid[0:1536,0:1024][::-1]).transpose(1,2,0);u=(g[...,0]*.75+25)*ax[0]+(g[...,1]-85)*.75*ax[1];i=np.argsort(U);U,D=np.array(U)[i],np.array(D)[i];t=np.linspace(U[0]-120,U[-1]+60,400);d=np.interp(t,np.r_[U[0]-110,U],np.r_[0,D]);k=np.hanning(41)/np.hanning(41).sum();d=np.convolve(np.pad(d,20,'edge'),k,'valid');d=np.interp(u,t,d)*4/3
    return cv2.remap(im,(g[...,0]+d*ax[0]).astype(np.float32),(g[...,1]+d*ax[1]).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT,borderValue=(0,255,0)).clip(0,255)
def run(rn,n,out=None,sleeve=None):
    ref=rd(R+rn+'.png').astype(np.float32);im=rd(R+n+'.png').astype(np.float32)
    if sleeve: ref=gray(ref);m=sleeve_mask()
    else: m=mask(ref)
    bot=np.zeros(m.shape,np.float32);bot[330:1080,40:990]=1;im=slide(im) if sleeve else (lambda H:cv2.warpAffine(im,H,(1024,1536),flags=cv2.INTER_AREA,borderValue=(0,255,0)))(affine(im,ref,m*bot));bg=np.median(ref[1100:1500,20:120].reshape(-1,3),0)
    gr=np.clip(((im[...,1]-np.maximum(im[...,0],im[...,2]))-30)/80,0,1)[...,None];A,B=lo(ref),lo(im*(1-gr)+bg*gr);own=cv2.dilate((gr[...,0]<.5).astype(np.uint8),np.ones((25,25),np.uint8)).astype(np.float32);ms=cv2.GaussianBlur(m*own,(0,0),2);yy,xx=np.mgrid[0:1536,0:1024].astype(np.float32);v=np.zeros((1536,1024,2),np.float32)
    d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);d.setFinestScale(1);wp=lambda q,mode=cv2.INTER_LINEAR,**k:cv2.remap(q,xx+v[...,0],yy+v[...,1],mode,**k)
    for sg in(60,40,26,18) if sleeve else (90,60,40,26,18,18):   # 由粗到細；不能比的地方填目前自己的樣子，才不會被遮罩的邊騙去不動
        C=wp(B,borderMode=cv2.BORDER_REPLICATE);A2=A*ms+C*(1-ms);f=np.clip(d.calc(A2.clip(0,255).astype(np.uint8),C.clip(0,255).astype(np.uint8),None),-10,10);f=f*np.minimum(1,(4 if sg<30 else 10)/np.maximum(np.hypot(f[...,0],f[...,1]),1e-3))[...,None];e=cv2.GaussianBlur(np.hypot(cv2.Sobel(A2,cv2.CV_32F,1,0),cv2.Sobel(A2,cv2.CV_32F,0,1)),(0,0),3);w=(ms**2*np.clip(e/40,0,1)+ms*.004).astype(np.float32);g=cv2.GaussianBlur(w,(0,0),sg)+1e-5;v+=np.stack([cv2.GaussianBlur(f[...,i]*w,(0,0),sg)/g for i in(0,1)],-1)*np.clip(cv2.GaussianBlur(own,(0,0),30)*3,0,1)[...,None]
    q=(ms>.9)&(e>20);h=np.hypot(v[...,0],v[...,1])[q];print('補的位移 中位 %.2f 九成 %.2f 最大 %.2f；邊緣亮度差 %.1f → %.1f'%(np.median(h),np.percentile(h,90),h.max(),np.abs(A-B)[q].mean(),np.abs(A-wp(B))[q].mean()))
    o=wp(im,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT,borderValue=(0,255,0)).clip(0,255);cv2.imwrite(R+n.replace('_s23_','_s24_')+'.png',o.astype(np.uint8))
    if out:
        g2=np.clip(((o[...,1]-np.maximum(o[...,0],o[...,2]))-30)/80,0,1)[...,None];z=o*(1-g2)+bg*g2;c=lambda q:q[330:1060,50:970];cv2.imwrite(out,np.vstack([np.hstack([c(ref),c(z)]),np.hstack([c(np.dstack([lo(ref),lo(ref),lo(z)])),c(ref*.5+z*.5)])]).clip(0,255).astype(np.uint8))
if __name__=='__main__': run(*sys.argv[1:5])
