"""拍手時袖子的第二份畫：同一張網格，只換布上的畫。
.11 照底稿（ref_clap.py）把手肘畫完整 → 這裡把它攤平回袖子的格子裡（suit_c_<衣服>），動作中途跟垂手那張漸換。
肩膀、袖口兩端沿用垂手那張；被小手臂蓋住的布也用垂手那張補，手肘打開一點也不會露出別的畫。
suit20.py 匯出時會自動做；單獨重做：python3 clapart.py black fox plain（先跑 clap20.py）；寫進 work/lab/assets"""
import sys,json
from suit20_art import *
from ref_clap import sub,H as hole,warp as tri,SH
import clap20
PICK={'black':('hole_s20_clap_black_b','b'),'fox':('hole_s20_clap_fox_b','g'),'plain':('hole_s20_clap_plain_b','g')};UP=8*4      # UP：這條橫線以前是上臂（先畫），以後是小手臂（疊在上面）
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
def make(o,J):
    f,col=PICK[o];Q=J['suit'][o];n='at' if os.path.exists(W+f'lab/assets/suit_at_{o}.webp') else 'a';q=cv2.imread(W+f'lab/assets/suit_{n}_{o}.webp',-1).astype(np.float32);A=pre(q[...,:3],q[...,3]/255);h,w=A.shape[:2]
    T=sub(np.array(Q['uvA']).reshape(Q['R'],Q['C'],2)*[w,h]);p=sub(hole(clap20.back(np.array(Q['PC']).reshape(Q['R'],Q['C'],2))))
    full=tri(A,T,p,SH,0,9*4);fore=tri(A,T,p,SH,UP);full=tri(A,T,p,SH,UP,None,full);z,a=key(f,col);z=rimtint(z,a) if o=='black' else rimfluff(f,z,a) if o=='fox' else z
    # 對位：產圖會整隻偏一兩個像素，照底稿對回來
    x0,x1=0,500;m=cv2.dilate((full[...,3]>127).astype(np.uint8),np.ones((25,25),np.uint8));m[:,x1:]=0;g=lambda v,al:cv2.GaussianBlur((v@np.float32([.2,.5,.3]))+120*(1-al),(0,0),1.5).astype(np.float32);M=np.float32([[1,0,0],[0,1,0]])
    cc,M=cv2.findTransformECC(g(full[...,:3],full[...,3]/255),g(z*a[...,None],a),M,cv2.MOTION_TRANSLATION,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,80,1e-6),m,5)      # 只平移：毛尖每張不一樣，仿射會被騙去拉歪
    mv=np.abs(p@M[:,:2].T+M[:,2]-p).max();C=cv2.warpAffine(pre(z,a),M,SH[::-1],flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP);C[...,3]=C[...,3].clip(0,255);C[...,:3]=np.minimum(C[...,:3].clip(0,255),C[...,3:])
    # 色差：條紋、布各自調回袖子原本的顏色。照網格的位置量（條紋列、布列），手肘有新折痕不列入
    er=lambda v:cv2.erode((v>250).astype(np.uint8),np.ones((5,5),np.uint8))>0;s=lambda v:v[...,:3]/np.maximum(v[...,3:],1)*255;ok=er(full[...,3])&er(C[...,3]);sf,sc=s(full),s(C)
    def band(L):
        v=np.zeros(SH,np.uint8);[cv2.fillConvexPoly(v,np.concatenate([p[r0,4:-4],p[r1,4:-4][::-1]]).round().astype(np.int32),1) for r0,r1 in L];return (v>0)&ok
    e=lambda a,b:(int(a*4),int(b*4));m1,m0=band([e(9.25,9.75),e(12.25,12.75)]),band([e(10.5,11.5),e(13.5,14.5)]);md=lambda v,q:np.median(v[q],0).astype(np.float32);c1,c0,f1,f0=md(sc,m1),md(sc,m0),md(sf,m1),md(sf,m0)
    ax=c1-c0;k=np.clip((((sc-c0)@ax)/(ax@ax)-.25)/.5,0,1).astype(np.float32);k=cv2.GaussianBlur(k,(0,0),.7)[...,None];C[...,:3]=np.minimum((C[...,:3]+((f1-c1)*k+(f0-c0)*(1-k))*C[...,3:]/255).clip(0,255),C[...,3:]);txt=(f'{o} 色差 條紋 {(f1-c1).round(1)} 布 {(f0-c0).round(1)}')
    # 攤平的格子：每一列的高、每一欄的寬取畫裡最長的那格，手肘外側的毛才不會糊掉
    ln=lambda v,ax:np.hypot(*np.moveaxis(np.diff(v,axis=ax),-1,0));hc,ht=ln(p,0),ln(T,0);rowh=np.maximum(hc[:,1:-1].max(1),ht[:,1:-1].max(1)).clip(2);colw=np.maximum(ln(p,1).max(0),ln(T,1).max(0)).clip(2);Y,X=np.r_[0,np.cumsum(rowh)]+3,np.r_[0,np.cumsum(colw)]+3;shp=(int(np.ceil(Y[-1]))+4,int(np.ceil(X[-1]))+4);D=np.stack(np.meshgrid(X,Y),-1)
    N=len(p)-1;c=fill(C,p,D,shp,(0,N));b=fill(A,T,D,shp,(0,N));yy=np.arange(shp[0],dtype=np.float32);rr=np.interp(yy,Y,np.arange(N+1)/4)
    hid=cv2.GaussianBlur(cv2.erode((fore[...,3]>240).astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32),(0,0),.8);hd=fill(hid[...,None],p,D,shp,(0,N))[...,0]*np.clip((UP/4-rr)/.15,0,1)[:,None]      # 上臂被小手臂蓋住的地方
    xm=np.interp(np.arange(shp[1],dtype=np.float32),X,np.linspace(-1,1,len(X)));ex=np.clip((12.8-rr)/.6,0,1)[:,None]*(n=='at');lim=cv2.dilate(b[...,3],np.ones((3,3),np.uint8))/255*(1-ex)+cv2.dilate(b[...,3],np.ones((17,17),np.uint8))/255*ex;inn=np.clip((xm-.1)/.2,0,1)[None];c*=(1-inn+inn*np.clip(lim,0,1))[...,None]      # 靠身體那一側只留袖子本身：外面畫的是另一截手臂的布，手肘打開時不能一起帶走。毛衣服的邊是一根根毛尖，折縫附近兩邊各多留幾個像素的毛，才不會從毛尖之間透出背景
    end=np.maximum(np.clip((3.9-rr)/.7,0,1),np.clip((rr-14.1)/.7,0,1))[:,None];wb=np.maximum(hd,end)[...,None];out=c*(1-wb)+b*wb
    a_=out[...,3:];st=np.dstack([np.clip(out[...,:3]*255/np.maximum(a_,1),0,255),a_.clip(0,255)]);nm=f'suit_c_{o}';cv2.imwrite(W+f'lab/assets/{nm}.webp',bleed(st),[cv2.IMWRITE_WEBP_QUALITY,101]);txt+=(f'\n{o} 對位最多移 {mv:.1f} px（相似 {cc:.3f}），貼圖 {shp[1]}x{shp[0]}，{os.path.getsize(W+f"lab/assets/{nm}.webp")//1024} KB');return out,b,np.round(X/shp[1],5).tolist(),np.round(Y/shp[0],5).tolist(),txt
def run(L):
    from multiprocessing import Pool
    for o in set(L)-set(PICK): print(o,'還沒有拍手的手肘圖，先沿用垂手那張')
    L=[o for o in L if o in PICK]
    if not L: return
    p_=W+'lab/assets/assets.json';J=json.load(open(p_));V=[]
    with Pool(len(L)) as P_: R_=P_.starmap(make,[(o,J) for o in L])      # 三套同時做；設定檔最後一次寫
    for o,(out,b,uc,vc,txt) in zip(L,R_):
        nm=f'suit_c_{o}';J['img'][nm]=nm+'.webp';J['at'][nm]=[0,0,1,1];J['suit'][o].update(uc=uc,vc=vc);print(txt);bg=np.float32([150,170,120]);V.append(np.hstack([v[...,:3]+bg*(1-v[...,3:]/255) for v in(out,b)]))
    json.dump(J,open(p_,'w'),ensure_ascii=False,separators=(',',':'));h=max(v.shape[0] for v in V);cv2.imwrite(W+'look/x.png',np.hstack([cv2.copyMakeBorder(v,0,h-v.shape[0],0,8,cv2.BORDER_CONSTANT) for v in V]).clip(0,255).astype(np.uint8))
if __name__=='__main__': run(sys.argv[1:] or ['black','fox','plain'])
