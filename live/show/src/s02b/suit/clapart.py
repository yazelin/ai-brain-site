"""拍手時袖子的第二份畫：同一張網格，只換布上的畫。
.11 照底稿（ref_clap.py）把手肘畫完整 → 這裡把它攤平回袖子的格子裡（suit_c_<衣服>），動作中途跟垂手那張漸換。
肩膀、袖口兩端沿用垂手那張；被小手臂蓋住的布也用垂手那張補，手肘打開一點也不會露出別的畫。
suit20.py 匯出時會自動做；單獨重做：python3 clapart.py black fox plain（先跑 clap20.py）；寫進 work/lab/assets"""
import sys,json
from suit20_art import *
from ref_clap import sub,H as hole,warp as tri,SH
import clap20
PICK={'black':('hole_s24_clap_black_a','g'),'fox':('hole_s24_clap_fox_a','g')} if os.environ.get('KITV')!='old' else {'black':('hole_s20_clap_black_b','b'),'fox':('hole_s20_clap_fox_b','g')};SHEET={'plain':'joint/sheetC_plain_a.png'};UP=8*4      # SHEET：有自己的拍手設定圖（整張照 PC 格點畫好的），直接從圖上攤平。 UP：這條橫線以前是上臂（先畫），以後是小手臂（疊在上面）
# 拍手圖上小手臂靠上臂那一側的輪廓（線的外緣，原圖的像素）。格線比袖子寬，線外面是上臂的毛：攤平時切掉，不然手抬到一半會有一小片翹在小手臂外面
EDGE={'black':[(229,664),(236,658),(251,649),(266,638),(280,628),(290,621),(300,613.2),(306,609),(312,604.5),(320,599.6),(326,596.2),(330,593.6),(337,588),(342,580),(347,572),(356,560)],'fox':[(222,661),(230,653.5),(240,644.5),(250,638),(260,632.5),(270,628.8),(280,624.8),(290,619.2),(300,613.8),(310,606.8),(320,598.6),(325,593.6),(330,589.8),(335,586.4),(340,583.5),(346,580.5),(352,578)]}
def keep(o):
    if o not in EDGE: return np.ones(SH,np.float32)
    E=EDGE[o];m=np.zeros(SH,np.uint8);cv2.fillPoly(m,[(np.float32(E+[(SH[1]+50,E[-1][1]),(SH[1]+50,SH[0]+50),(-50,SH[0]+50),(-50,E[0][1])])*8).round().astype(np.int32)],255,cv2.LINE_AA,3);return cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),.5)
pre=lambda z,a:np.dstack([z*a[...,None],a*255]).astype(np.float32)
def fill(src,S,D,shape,rows):   # 攤平：同一組三角形，從 src 的位置貼到 D 的位置（直接取代，不疊加）
    out=np.zeros(shape+(src.shape[2],),np.float32)
    for r in range(*rows):
        for c in range(S.shape[1]-1):
            for t in(((r,c),(r,c+1),(r+1,c)),((r,c+1),(r+1,c+1),(r+1,c))):
                d=np.float32([D[i] for i in t]);s=np.float32([S[i] for i in t]);x0,y0=np.floor(d.min(0)).astype(int)-1;x1,y1=np.ceil(d.max(0)).astype(int)+2;x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,shape[1]),min(y1,shape[0])
                M=cv2.getAffineTransform(np.float32(d-[x0,y0]),s).astype(np.float32);xx,yy=np.meshgrid(np.arange(x1-x0,dtype=np.float32),np.arange(y1-y0,dtype=np.float32));u,v=M[0,0]*xx+M[0,1]*yy+M[0,2],M[1,0]*xx+M[1,1]*yy+M[1,2]
                m=np.zeros((y1-y0,x1-x0),np.uint8);cv2.fillConvexPoly(m,((d-[x0,y0])*16).round().astype(np.int32),255,cv2.LINE_8,4);q=cv2.remap(src,u,v,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT);q=q[...,None] if q.ndim==2 else q;R_=out[y0:y1,x0:x1];R_[:]=np.where((m>0)[...,None],q,R_)
    return out
def fit(full,C,o,hold=None,kp=None):   # .11 重畫時手肘常常畫胖幾點：只看外形和毛圈（不看新畫的摺痕），用平滑的位移收回底稿的輪廓
    def lab(v): a=v[...,3]/255;c=v[...,:3]/np.maximum(v[...,3:],1)*255;w=np.clip((c.min(-1)-110)/60,0,1) if o=='black' else np.clip((c[...,0]-c[...,1]-40)/40,0,1);return cv2.GaussianBlur((a*(120+110*(w if o=='black' else -w*.6))).astype(np.float32),(0,0),1.8)
    A,B=lab(full),lab(C);d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);d.setFinestScale(1);y,x=np.mgrid[0:SH[0],0:SH[1]].astype(np.float32);v=np.zeros(SH+(2,),np.float32);wp=lambda q,m=cv2.INTER_LINEAR:cv2.remap(q,x+v[...,0],y+v[...,1],m);e0=np.abs(A-B)[:,:500].mean()
    for sg in(26,18,12,9): b=wp(B);f=np.clip(d.calc(A.clip(0,255).astype(np.uint8),b.clip(0,255).astype(np.uint8),None),-12,12);g=np.hypot(cv2.Sobel(A,cv2.CV_32F,1,0),cv2.Sobel(A,cv2.CV_32F,0,1));w=cv2.GaussianBlur(np.clip(g/60,0,1),(0,0),1.5)+1e-4;n=cv2.GaussianBlur(w,(0,0),sg);v+=np.stack([cv2.GaussianBlur(f[...,i]*w,(0,0),sg)/n for i in(0,1)],-1)
    if hold is not None: v*=(1-hold)[...,None]      # 袖口照拍手這張自己的圓形，不往底稿收
    print(o,'手肘外形對底稿：最大移 %.1f px，差 %.2f → %.2f'%(np.hypot(v[...,0],v[...,1])[A>60].max(),e0,np.abs(A-wp(B))[:,:500].mean()),flush=True);C=wp(C,cv2.INTER_CUBIC);C[...,3]=C[...,3].clip(0,255);C[...,:3]=np.minimum(C[...,:3].clip(0,255),C[...,3:]);return C,wp(kp)      # kp：遮罩跟著畫一起移
def make(o,J):
    f,col=PICK[o];Q=J['suit'][o];n='at' if os.path.exists(W+f'lab/assets/suit_at_{o}.webp') else 'a';q=cv2.imread(W+f'lab/assets/suit_{n}_{o}.webp',-1).astype(np.float32);A=pre(q[...,:3],q[...,3]/255);h,w=A.shape[:2]
    T=sub(np.array(Q['uvA']).reshape(Q['R'],Q['C'],2)*[w,h]);p=sub(hole(clap20.back(np.array(Q['PC']).reshape(Q['R'],Q['C'],2))))
    full=tri(A,T,p,SH,0,9*4);fore=tri(A,T,p,SH,UP);full=tri(A,T,p,SH,UP,None,full);z,a=key(f,col,40);z[...,1]=np.minimum(z[...,1],np.maximum(z[...,0],z[...,2])+2) if col=='g' else z[...,1];z=rimtint(z,a) if o=='black' else rimfluff(f,z,a) if o=='fox' else z
    if o=='black': mx=np.maximum(z[...,0],z[...,2]);z[...,1]=np.where(mx<110,np.minimum(z[...,1],mx*.78),z[...,1])      # 折縫的黑線裡殘留一點底色：照黑布的色相壓回紫黑
    # 對位：產圖會整隻偏一兩個像素，照底稿對回來
    x0,x1=0,500;m=cv2.dilate((full[...,3]>127).astype(np.uint8),np.ones((25,25),np.uint8));m[:,x1:]=0;g=lambda v,al:cv2.GaussianBlur((v@np.float32([.2,.5,.3]))+120*(1-al),(0,0),1.5).astype(np.float32);M=np.float32([[1,0,0],[0,1,0]])
    cc,M=cv2.findTransformECC(g(full[...,:3],full[...,3]/255),g(z*a[...,None],a),M,cv2.MOTION_TRANSLATION,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,80,1e-6),m,5)      # 只平移：毛尖每張不一樣，仿射會被騙去拉歪
    mv=np.abs(p@M[:,:2].T+M[:,2]-p).max();C=cv2.warpAffine(pre(z,a),M,SH[::-1],flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP);C[...,3]=C[...,3].clip(0,255);C[...,:3]=np.minimum(C[...,:3].clip(0,255),C[...,3:]);CF=bool(Q.get('stand'));hd_=np.zeros(SH,np.float32)
    if CF: cv2.fillConvexPoly(hd_,cv2.convexHull(p[int(4*15.7):].reshape(-1,2).astype(np.float32)).astype(np.int32),1.);hd_=cv2.GaussianBlur(cv2.dilate(hd_,np.ones((9,9),np.uint8)),(0,0),7)
    kp=np.ones(SH,np.float32)
    if CF: C,kp=fit(full,C,o,hd_,cv2.warpAffine(keep(o),M,SH[::-1],flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE))
    # 色差：條紋、布各自調回袖子原本的顏色。照網格的位置量（條紋列、布列），手肘有新折痕不列入
    er=lambda v:cv2.erode((v>250).astype(np.uint8),np.ones((5,5),np.uint8))>0;s=lambda v:v[...,:3]/np.maximum(v[...,3:],1)*255;ok=er(full[...,3])&er(C[...,3]);sf,sc=s(full),s(C)
    def band(L):
        v=np.zeros(SH,np.uint8);[cv2.fillConvexPoly(v,np.concatenate([p[r0,4:-4],p[r1,4:-4][::-1]]).round().astype(np.int32),1) for r0,r1 in L];return (v>0)&ok
    e=lambda a,b:(int(a*4),int(b*4));m1,m0=band([e(9.25,9.75),e(12.25,12.75)]),band([e(10.5,11.5),e(13.5,14.5)]);md=lambda v,q:np.median(v[q],0).astype(np.float32);c1,c0,f1,f0=md(sc,m1),md(sc,m0),md(sf,m1),md(sf,m0)
    ax=c1-c0;k=np.clip((((sc-c0)@ax)/(ax@ax)-.25)/.5,0,1).astype(np.float32);k=cv2.GaussianBlur(k,(0,0),.7)[...,None];C[...,:3]=np.minimum((C[...,:3]+((f1-c1)*k+(f0-c0)*(1-k))*C[...,3:]/255).clip(0,255),C[...,3:]);txt=(f'{o} 色差 條紋 {(f1-c1).round(1)} 布 {(f0-c0).round(1)}')
    # 攤平的格子：每一列的高、每一欄的寬取畫裡最長的那格，手肘外側的毛才不會糊掉
    ln=lambda v,ax:np.hypot(*np.moveaxis(np.diff(v,axis=ax),-1,0));hc,ht=ln(p,0),ln(T,0);rowh=np.maximum(hc[:,1:-1].max(1),ht[:,1:-1].max(1)).clip(2);colw=np.maximum(ln(p,1).max(0),ln(T,1).max(0)).clip(2);Y,X=np.r_[0,np.cumsum(rowh)]+3,np.r_[0,np.cumsum(colw)]+3;shp=(int(np.ceil(Y[-1]))+4,int(np.ceil(X[-1]))+4);D=np.stack(np.meshgrid(X,Y),-1)
    N=len(p)-1;c=fill(C,p,D,shp,(0,N));b=fill(A,T,D,shp,(0,N));yy=np.arange(shp[0],dtype=np.float32);rr=np.interp(yy,Y,np.arange(N+1)/4)
    kt=fill(kp[...,None],p,D,shp,(0,N))[...,0];ci=np.interp(np.arange(shp[1],dtype=np.float32),X,np.arange(len(X)));rw=np.clip((ci-16.3)/.6,0,1)[None]*np.clip((rr-UP/4-1)/.35,0,1)[:,None];c=c*(1-rw*(1-kt))[...,None]
    if o=='black': dk=(np.clip((ci-17.5)/.25,0,1)[None]*(np.clip((rr-8.2)/.1,0,1)*np.clip((9.15-rr)/.1,0,1))[:,None])[...,None];c[...,:3]=c[...,:3]*(1-dk)+np.minimum(c[...,:3],c[...,3:]*.14)*dk      # 折縫最裡面的格子被拉得很長，一條淡色邊會變成亮點：壓成黑線
    hid=cv2.GaussianBlur(cv2.erode((fore[...,3]>240).astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32),(0,0),.8)*cv2.dilate(kp,np.ones((5,5),np.uint8));hd=fill(hid[...,None],p,D,shp,(0,N))[...,0]*np.clip((UP/4-rr)/.15,0,1)[:,None]      # 上臂被小手臂蓋住的地方
    xm=np.interp(np.arange(shp[1],dtype=np.float32),X,np.linspace(-1,1,len(X)));ex=np.clip((12.8-rr)/.6,0,1)[:,None]*(n=='at');lim=cv2.dilate(b[...,3],np.ones((3,3),np.uint8))/255*(1-ex)+cv2.dilate(b[...,3],np.ones((17,17),np.uint8))/255*ex;inn=np.clip((xm-.1)/.2,0,1)[None];lim=np.maximum(lim,np.clip((rr-15.8)/.2,0,1)[:,None]) if CF else lim;c*=(1-inn+inn*np.clip(lim,0,1))[...,None]      # 靠身體那一側只留袖子本身：外面畫的是另一截手臂的布，手肘打開時不能一起帶走。毛衣服的邊是一根根毛尖，折縫附近兩邊各多留幾個像素的毛，才不會從毛尖之間透出背景
    end=np.maximum(np.clip((3.9-rr)/.7,0,1)[:,None],np.clip((rr[:,None]-14.1+.8*np.clip((xm[None]-.55)/.2,0,1))/.7,0,1)*(0 if CF else 1));wb=np.maximum(hd,end)[...,None];out=c*(1-wb)+b*wb
    a_=out[...,3:];st=np.dstack([np.clip(out[...,:3]*255/np.maximum(a_,1),0,255),a_.clip(0,255)]);nm=f'suit_c_{o}';cv2.imwrite(W+f'lab/assets/{nm}.webp',bleed(st),[cv2.IMWRITE_WEBP_QUALITY,101]);
    if CF:   # 袖口前緣另存一層，畫在手的前面：開口前緣（rim 那一列）以下整塊，再往上到淡紫開口之前的毛
        s_=st[...,:3];t_=np.clip((s_[...,0]-s_[...,1]-28)/20,0,1);wh=1-t_*t_*(3-2*t_);g0=np.clip((rr-15.9)/.06,0,1)*np.clip((17.03-rr)/.06,0,1);g1=np.clip((rr-15.9)/.06,0,1)*np.clip((17.45-rr)/.1,0,1);m=np.maximum(g0[:,None],g1[:,None]*cv2.GaussianBlur(wh.astype(np.float32),(0,0),.6)*np.clip((.52-np.abs(xm))/.16,0,1)[None]);z_=out*m[...,None]
        if o=='fox': sh=cv2.GaussianBlur(cv2.warpAffine(m.astype(np.float32),np.float32([[1,0,0],[0,1,4]]),m.shape[::-1]),(0,0),3.2)*.34*(1-m)*(out[...,3]/255)*np.clip((.74-np.abs(xm))/.2,0,1)[None];z_=z_+np.dstack([sh*168,sh*140,sh*214,sh*255])
        a2=z_[...,3:];cv2.imwrite(W+f'lab/assets/suit_rc_{o}.webp',bleed(np.dstack([np.clip(z_[...,:3]*255/np.maximum(a2,1),0,255),a2.clip(0,255)])),[cv2.IMWRITE_WEBP_QUALITY,101])
    txt+=(f'\n{o} 對位最多移 {mv:.1f} px（相似 {cc:.3f}），貼圖 {shp[1]}x{shp[0]}，{os.path.getsize(W+f"lab/assets/{nm}.webp")//1024} KB');return out,b,np.round(X/shp[1],5).tolist(),np.round(Y/shp[0],5).tolist(),txt
def make_sheet(o,J):
    """平常這套（12-29）：格點本來就是照拍手設定圖量的，袖子在圖上完全沒被擋住 → 直接攤平。左右兩緣找到輪廓線，線外面切掉"""
    Q=J['suit'][o];I={k:i for i,k in enumerate(Q['keys'])};n='at' if os.path.exists(W+f'lab/assets/suit_at_{o}.webp') else 'a';q=cv2.imread(W+f'lab/assets/suit_{n}_{o}.webp',-1).astype(np.float32);A=pre(q[...,:3],q[...,3]/255);h,w=A.shape[:2];im=rd(R+SHEET[o]).astype(np.float32)
    T=sub(np.array(Q['uvA']).reshape(Q['R'],Q['C'],2)*[w,h]);p=sub(hole(clap20.back(np.array(Q['PC']).reshape(Q['R'],Q['C'],2))));ln=lambda v,ax:np.hypot(*np.moveaxis(np.diff(v,axis=ax),-1,0))
    hc,ht=ln(p,0),ln(T,0);rowh=np.maximum(hc[:,1:-1].max(1),ht[:,1:-1].max(1)).clip(2);colw=np.maximum(ln(p,1).max(0),ln(T,1).max(0)).clip(2);Y,X=np.r_[0,np.cumsum(rowh)]+3,np.r_[0,np.cumsum(colw)]+3;shp=(int(np.ceil(Y[-1]))+4,int(np.ceil(X[-1]))+4);D=np.stack(np.meshgrid(X,Y),-1);N=len(p)-1
    c,b=fill(im,p,D,shp,(0,N)),fill(A,T,D,shp,(0,N));yy,xx=np.arange(shp[0],dtype=np.float32),np.arange(shp[1],dtype=np.float32);rr=np.interp(yy,Y,np.arange(N+1)/4);L=cv2.GaussianBlur(c.mean(2),(0,0),.6);al=np.ones(shp,np.float32);ok=(rr>I['b1p']-.9)&(rr<I['w3']+.97)
    from scipy.ndimage import median_filter as mf,gaussian_filter1d as gf
    for sd,ie,rows in((-1,2,ok),(1,len(X)-3,ok&(rr>I['b2m']-.4))):      # sd：哪一側；ie：那一側的邊在第幾欄；rows：有輪廓線的列（上臂靠身體那側沒有線，邊就是手肘折縫）
        e0=X[ie];s=np.arange(-7,11.01,.25);V=np.stack([np.interp(e0+sd*s,xx,L[y]) for y in range(shp[0])]);j=np.argmin(V[:,:57],1);m=mf(s[j],15,mode='nearest');hw=[]
        for y in np.where(rows)[0]:
            v=np.interp(m[y]+np.arange(0,5,.1),s,V[y]);k=np.where(v>(v[0]+v.max())/2)[0];hw.append(k[0]*.1 if len(k) else 2.)
        g=np.full(shp[0],np.median(hw),np.float32);y0=np.where(rows)[0];e=e0+sd*(gf(np.interp(yy,y0,m[y0]),4)+g.clip(1,2.6));t=(xx[None]-e[:,None])*sd;a1=np.clip(.5-t,0,1);on=np.interp(yy,[y0[0]-1,y0[0],y0[-1],y0[-1]+1],[0,1,1,0])[:,None];al*=1-(1-a1)*(on>.5)
        cx=np.clip(np.where(sd*(xx[None]-(e-sd*g)[:,None])>0,(e-sd*g)[:,None],xx[None]),0,shp[1]-1).astype(np.float32);cc=cv2.remap(c,cx,np.repeat(yy[:,None],shp[1],1).astype(np.float32),cv2.INTER_LINEAR);c=np.where(on[...,None]>.5,cc,c);print(o,'左右'[sd>0],'輪廓線半寬 %.2f 偏離格點 %.1f～%.1f'%(np.median(hw),m[y0].min(),m[y0].max()))      # 線的外半邊用線中間的顏色，不會沾到背景的灰
    up=(rr<=I['b2p'])&ok;lim=np.interp(rr,[I['b1p'],I['b1d'],I['e1'],I['b2p']],[4,6,11,16])[:,None];al*=np.where(up[:,None],np.clip((X[-3]+lim-xx[None])/1.5,0,1),1);al*=np.clip((X[-1]-1-xx[None])/1.5,0,1)*np.clip((xx[None]-X[0]-1)/1.5,0,1)      # 上臂往折縫底下多留一點布，手肘才不會裂一條縫；小手臂剛離開折縫那一小段沒有線，整片留著
    xm=np.interp(xx,X,np.linspace(-1,1,len(X)));md=lambda v,a_,L_:np.median(np.concatenate([v[(rr>r0)&(rr<r1)][:,abs(xm)<.45].reshape(-1,3) for r0,r1 in L_]),0).astype(np.float32);sb=b[...,:3]*255/np.maximum(b[...,3:],1)
    S1,S0=[(I['b1p']+.25,I['g1']-.25),(I['g2']+.25,I['b1d']-.25)],[(I['sh2']+.45,I['b1p']-.3),(I['g1']+.25,I['g2']-.25)];c1,c0,f1,f0=md(c,0,S1),md(c,0,S0),md(sb,0,S1),md(sb,0,S0);ax=c1-c0;k=np.clip((((c-c0)@ax)/(ax@ax)-.25)/.5,0,1).astype(np.float32)[...,None];c=(c+(f1-c1)*k+(f0-c0)*(1-k)).clip(0,255)
    top=(rr<2.1)[:,None];gd=np.abs(fill(im,p,D,shp,(0,N))-np.median(im[20:300,20:80].reshape(-1,3),0)).max(-1);m0=((gd<34)&top).astype(np.uint8);lb=cv2.connectedComponents(m0,connectivity=4)[1];sd_=np.unique(lb[(xm[None]<-.88)&(m0>0)]);bgm=np.isin(lb,sd_[sd_>0]).astype(np.uint8);ga=np.where(cv2.dilate(bgm,np.ones((3,3),np.uint8))>0,np.clip((gd-28)/20,0,1),1);al=np.where(top,ga*np.clip((xx[None]-X[0]-2)/1.5,0,1)*np.clip((yy-Y[0]-1)/1.,0,1)[:,None],al);c=np.where((top&(ga<.98)&(xm[None]<0))[...,None],np.float32([72,30,34]),c)      # 肩膀最上面那段：輪廓線跟橫線平行，直接去掉設定圖的灰底
    out=np.dstack([c*al[...,None],al*255]);xm_=np.clip((xm-.1)/.4,0,1)[None];end=np.maximum(np.clip((3.9-rr)/.6,0,1)[:,None]*(1-xm_)+np.clip((3.25-rr)/.15,0,1)[:,None]*xm_,np.clip((rr-I['cp']+.09)/.07,0,1)[:,None])[...,None];su=np.clip((I['sh']-.26-rr)/.08,0,1)[:,None,None];end=end*(1-su)+np.clip((xm-.55)/.3,0,1)[None,:,None]*su;out=(out*(1-end)+b*end*(1-su*np.clip((xm-.62)/.2,0,1)[None,:,None])).astype(np.float32)
    if SHEET: k_,l_,s_,_=cv2.connectedComponentsWithStats((out[...,3]>8).astype(np.uint8),connectivity=4);out*=(np.isin(l_,[i for i in range(1,k_) if s_[i,4]>300])|(out[...,3]<=0))[...,None]      # 不相連的零星小點清掉
    ci=np.interp(xx,X,np.arange(len(X)));m_=(np.clip((ci-15.8)/.8,0,1)[None]*(np.clip((rr-I['sh2']-.02)/.1,0,1)*np.clip((I['b1p']+.05-rr)/.25,0,1))[:,None])[...,None];out=out*(1-m_)+b*m_      # 上臂下緣往身體那個角：拍手圖在這裡把小手臂的上緣也畫進來了，小手臂還沒到線就先出現。這一小塊用垂手那張的畫
    af=f1-f0;pr=lambda v,v0,d:gf(((v-v0)@d)/(d@d),.8,axis=0);kc_,kb=pr(c,f0,af),pr(sb,f0,af);SB=[]      # 拍手時條紋比較彎：每一欄量四條條紋邊比垂手那張高低幾點，換成「細分後的幾列」。交替時先對齊（suit20.js 的 stripeFit），才不會看到兩條邊
    for nm,sg in(('b1p',1),('g1',-1),('g2',1),('b1d',-1)):
        y0=Y[I[nm]*4];ys=np.arange(-13,13.01,.25);dv=[]
        for x_ in X[3:17]:
            f=lambda v:np.interp(y0+ys,yy,v[:,int(round(x_))])*sg;q=[(lambda w:ys[np.where((w[:-1]<.5*sg)&(w[1:]>=.5*sg))[0]])(f(v)) for v in(kc_,kb)];q=[w[np.argmin(abs(w))] if len(w) else np.nan for w in q];dv.append(q[0]-q[1])
        dv=np.array(dv);g_=np.isfinite(dv);dv=gf(np.interp(np.arange(3,17),np.arange(3,17)[g_],dv[g_]),1) if g_.sum()>6 else np.zeros(14);dv=np.interp(np.arange(len(X)),np.arange(3,17),dv);sp=lambda d:(Y[I[nm]*4]-Y[I[nm]*4-1]) if d<0 else (Y[I[nm]*4+1]-Y[I[nm]*4]);SB.append([round(float(d/sp(d)),3) for d in dv]);print(o,nm,'條紋邊差（點）',dv.round(1).tolist())
    a_=out[...,3:];st=np.dstack([np.clip(out[...,:3]*255/np.maximum(a_,1),0,255),a_.clip(0,255)]);nm=f'suit_c_{o}';cv2.imwrite(W+f'lab/assets/{nm}.webp',bleed(st),[cv2.IMWRITE_WEBP_QUALITY,101])
    return out,b,np.round(X/shp[1],5).tolist(),np.round(Y/shp[0],5).tolist(),f'{o} 色差 條紋 {(f1-c1).round(1)} 布 {(f0-c0).round(1)}，貼圖 {shp[1]}x{shp[0]}，{os.path.getsize(W+f"lab/assets/{nm}.webp")//1024} KB',{'sb':SB}
def run(L):
    from multiprocessing import Pool
    from paths import has as got;has=lambda o:o in SHEET or(o in PICK and got(R+PICK[o][0]+'.png'))
    for o in L: has(o) or print(o,'還沒有拍手的手肘圖，先沿用垂手那張')
    L=[o for o in L if has(o)]
    if not L: return
    p_=W+'lab/assets/assets.json';J=json.load(open(p_));V=[]
    with Pool(len(L)) as P_: R_=[v.get() for v in[P_.apply_async(make_sheet if o in SHEET else make,(o,J)) for o in L]]      # 三套同時做；設定檔最後一次寫
    for o,(out,b,uc,vc,txt,*ex) in zip(L,R_):
        
        for nm in [f'suit_c_{o}']+([f'suit_rc_{o}'] if J['suit'][o].get('stand') and o not in SHEET else []): J['img'][nm]=nm+'.webp';J['at'][nm]=[0,0,1,1]
        J['suit'][o].update(uc=uc,vc=vc,**(ex[0] if ex else {}));print(txt);bg=np.float32([150,170,120]);V.append(np.hstack([v[...,:3]+bg*(1-v[...,3:]/255) for v in(out,b)]))
    json.dump(J,open(p_,'w'),ensure_ascii=False,separators=(',',':'));h=max(v.shape[0] for v in V);cv2.imwrite(W+'look/x.png',np.hstack([cv2.copyMakeBorder(v,0,h-v.shape[0],0,8,cv2.BORDER_CONSTANT) for v in V]).clip(0,255).astype(np.uint8))
if __name__=='__main__': run(sys.argv[1:] or ['black','fox','plain'])
