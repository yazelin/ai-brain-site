"""匯出一套衣服的素材：[SUITN=fox] python3 suit20.py → work/lab/assets/suit_*_<衣服>.webp、assets.json 的 suit.<衣服>
手形（suit_h_*）三套共用，只在做冬黑時匯出"""
import sys,os;HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE)
from suit20_art import *
import body20,arm20,bag20,rows20,shade20,pix20
OUT=W+'lab/assets';A6=json.load(open(OUT+'/assets.json'));MAIN=SUITN=='black'
mine=lambda n:n.startswith('suit_') and (n.endswith('_'+SUITN) or MAIN and n.startswith('suit_h_'))
for n in [n for n in A6['img'] if mine(n)]: os.path.exists(f'{OUT}/{n}.webp') and os.remove(f'{OUT}/{n}.webp')
for k in('img','at'): A6[k]={n:v for n,v in A6[k].items() if not mine(n)}
SH=(1536,1024);r3=lambda v:np.round(np.asarray(v,float),3).tolist();r5=lambda v:np.round(np.asarray(v,float),5).tolist()
cv_=lambda p,v:np.stack([VX+(np.asarray(p,float)[...,0]-v)*K,VY+(np.asarray(p,float)[...,1]-316)*K],-1)      # 設定圖 → 畫布
def bleed(q,n=6):   # 透明處也填上旁邊的顏色，縮放時不會有黑邊
    a=q[...,3:]>8;c=q[...,:3].astype(np.float32)*a;w=a.astype(np.float32)
    k=(cv2.blur(c,(2*n+1,)*2),cv2.blur(w,(2*n+1,)*2)[...,None]);o=np.where(a,q[...,:3],k[0]/np.maximum(k[1],1e-3));return np.dstack([o.clip(0,255),q[...,3]]).astype(np.uint8)
def crumbs(pre):   # 長毛去背後跟主體斷開的小毛屑：清掉，不然抬手時會飄在空中
    a=pre[...,3];c=cv2.connectedComponentsWithStats((a>70).astype(np.uint8),connectivity=8);main=np.zeros(a.shape,np.uint8);bad=main.copy()
    for i in range(1,c[0]): (bad if c[2][i,4]<60 else main)[c[1]==i]=1
    if not bad.any(): return pre
    d=(cv2.dilate(bad,np.ones((7,7),np.uint8))>0)&(cv2.dilate(main,np.ones((3,3),np.uint8))==0);return np.where(d[...,None],0,pre)
def save(nm,pre,at,q=101):   # pre：預乘 BGRA（0-255）；at：畫布上的位置 [x,y,w,h]
    pre=crumbs(pre) if KIT.get('tuft') and nm!='bag' and not nm.startswith(('h_','s')) else pre;a=pre[...,3:];z=np.dstack([np.clip(pre[...,:3]*255/np.maximum(a,1),0,255),a.clip(0,255)]);n=f'suit_{nm}' if nm.startswith('h_') else f'suit_{nm}_{SUITN}';cv2.imwrite(f'{OUT}/{n}.webp',bleed(z),[cv2.IMWRITE_WEBP_QUALITY,q]);A6['img'][n]=n+'.webp';A6['at'][n]=r3(at);print(nm.ljust(8),pre.shape[1],pre.shape[0],'%d KB'%(os.path.getsize(f'{OUT}/{n}.webp')//1024))
def crop(pre,ox,v,box=None,pad=3):   # 貼圖座標裁切＋換算畫布位置
    ys,xs=np.nonzero(pre[...,3]>3) if box is None else (None,None)
    x0,y0,x1,y1=(max(0,xs.min()-pad),max(0,ys.min()-pad),min(pre.shape[1],xs.max()+pad+1),min(pre.shape[0],ys.max()+pad+1)) if box is None else box
    a,b=[cv_([(p[0]/Z+ox,(p[1]-85)/Z)],v)[0] for p in((x0,y0),(x1,y1))];return pre[y0:y1,x0:x1],[a[0],a[1],b[0]-a[0],b[1]-a[1]]
S=dict(KIT['js'])
# ---- 身體
D,body,_=body20.body_layer();q,at=crop(body,OD,VD);save('body',q,at)
S['side']={'cx':r3(VX+body20.CXR*K),'y':r3([VY+(y-316)*K for y in body20.YU]),'d':r3([x*K for x in body20.XU])}
# ---- 背帶包包
T=np.float32([[1,0,-(VD-OD)*Z+(VU-OU)*Z],[0,1,0]]);bg=bag20.bag(cv2.warpAffine(body[...,3],T,(SH[1],SH[0]))/255);q,at=crop(bg,OU,VU);save('bag',q,at)
# ---- 袖子：貼圖、格點
sl=arm20.sleeves();At,Ag,Bt,Bg=rows20.build();MG=14.
# ---- 影子與折痕
for n,z in shade20.build(body,bg[...,3]/255,Ag,Bg).items():
    ox,v=(OD,VD) if n[1]=='d' else (OU,VU);q,at=crop(z,ox,v);q=q[:q.shape[0]//4*4,:q.shape[1]//4*4];at[2]=q.shape[1]/Z*K;at[3]=q.shape[0]/Z*K;save(n,cv2.resize(q,None,fx=.75,fy=.75,interpolation=cv2.INTER_AREA),at)
def margin(P):   # 兩側各多一欄，白毛伸出輪廓的部分也畫得到
    a,b=P[:,0]-P[:,1],P[:,-1]-P[:,-2];a/=np.hypot(*a.T)[:,None]+1e-6;b/=np.hypot(*b.T)[:,None]+1e-6;return np.concatenate([(P[:,0]+a*MG)[:,None],P,(P[:,-1]+b*MG)[:,None]],1)
def uv(P,n): w,c,ox=sl[n];p=arm20.P(margin(P),ox)-c;return r5(np.stack([p[...,0]/w.shape[1],p[...,1]/w.shape[0]],-1).reshape(-1))
rim={}
for n,ref,ox,v in((('at',At,OD,VD),) if 'at' in sl else ())+(('a',At,OD,VD),('au',At,OD,VD),('bu',Bt,OU,VU),('bs',Bt,OU,VU),('bf',Bt,OU,VU),('bt',Bt,OU,VU),('bq',Bt,OU,VU)):
    w,c,_=sl[n];save(n,w,[0,0,1,1])
    if n in('a','bf'):   # 袖口前緣：手畫好以後再疊一次，手腕才會在袖口裡面
        I={k:i for i,k in enumerate(rows20.KEYS)};cp,rm=ref[I['cp']],ref[I['rim']];e=lambda p,d:p+np.array(d)
        up=n=='a';far=[e(cp[0],(-16 if up else 16,0)),e(cp[-1],(16 if up else -16,0))];pts=np.concatenate([rm,[e(rm[-1],(14 if up else -14,0)),e(cp[-1],(14 if up else -14,-22 if up else 22)),e(cp[0],(-14 if up else 14,-22 if up else 22)),e(rm[0],(-14 if up else 14,0))]])
        cut_=lambda v:v[c[1]:c[1]+w.shape[0],c[0]:c[0]+w.shape[1]]
        if KIT.get('rimfur'):   # 白毛袖口：前緣是白毛、開口裡面是淡紫，照顏色分界蓋住手腕，絨毛才會壓在手上；下面再落一點影子
            d=4.5 if up else -4.5;p2=pts.copy();p2[:len(rm)+1]+=[0,d];p2[-1]+=[0,d];s_=w[...,:3]/np.maximum(w[...,3:],1)*255;t_=np.clip((s_[...,0]-s_[...,1]-30)/22,0,1);wh=1-t_*t_*(3-2*t_);m=cut_(poly(SH,P(p2,ox),0,.7))*cv2.GaussianBlur(wh.astype(np.float32),(0,0),.6)
            sh=cv2.GaussianBlur(cv2.warpAffine(m,np.float32([[1,0,0],[0,1,4 if up else -4]]),m.shape[::-1]),(0,0),3.2)*.34*(1-m)*(w[...,3]/255);z=w*m[...,None]+np.dstack([sh*168,sh*140,sh*214,sh*255])
        else: m=cut_(poly(SH,P(pts,ox),.6,.7));z=w*m[...,None]
        save('r'+n[0],z,[0,0,1,1])
S.update(R=len(rows20.KEYS),C=At.shape[1]+2,keys=rows20.KEYS,mx=r3(VX-6*K),uvA=uv(At,'a'),uvU=uv(Bt,'bu'),uvF=uv(Bt,'bf'),PA=r3(cv_(margin(Ag),VD).reshape(-1)),PB=r3(cv_(margin(Bg),VU).reshape(-1)))
# ---- 袖子上的像素與白方框：設定圖位置 → 格點上的 [列, 欄, 相對角度]
def find(Pm,pt):   # 在格點上找最接近的參數位置
    R,C=Pm.shape[:2];f=np.array([[(1-a)*((1-b)*Pm[r,c]+b*Pm[r,c+1])+a*((1-b)*Pm[r+1,c]+b*Pm[r+1,c+1]) for b in np.linspace(0,1,21) for a in np.linspace(0,1,21)] for r in range(R-1) for c in range(C-1)]);d=np.hypot(*(f-pt).transpose(2,0,1));i=np.unravel_index(d.argmin(),d.shape);r,c=divmod(i[0],C-1);b,a=divmod(i[1],21);return [round(r+a/20,3),round(c+b/20,3)]
if KIT['pix']:
    mA,mB=margin(Ag),margin(Bg);mirA=lambda x,y:(806-x,y);dn=D
    PINK,CYAN=[1,.51,.98],[.14,.93,1];col=lambda x,y,c='p':PINK if c=='p' else CYAN
    FA=pix20.fine(mA);PX=pix20.TL+pix20.TR+pix20.UP+pix20.LOW+pix20.CH;pc=lambda c:[round(v,3) for v in (PINK if c=='p' else CYAN)]
    S['px']=len(PX);S['trio']=[[{'t':k+3*i,'c':pc(c),**pix20.rigid(FA,p,K,i>0)} for k,(c,p) in enumerate(g)] for i,g in enumerate((pix20.TL,pix20.TR))]
    S['zig']=[{'t':6+k,'c':pc(c),**pix20.rigid(FA,p,K,True)} for k,(c,p) in enumerate(pix20.UP+pix20.LOW)]
    rk=sorted(range(len(S['zig'])),key=lambda k:abs(S['zig'][k]['r']-8.5))
    for k,v in enumerate(S['zig']): v['low']=int(v['r']>7.2);v['o']=rk.index(k);v['h']={7:.35,8:.45}.get(k,1)      # low：蓋到小手臂那張圖的，等小手臂畫完再畫；o：舉手時從手肘那端開始消失
    at_=pix20.atlas(PX);save('px',at_,[0,0,len(PX),1])
    S['chest']=[{'t':6+len(pix20.UP+pix20.LOW)+k,'c':pc(c),'q':r3([cv_(v,VD) for v in p])} for k,(c,p) in enumerate(pix20.CH)]
    bA,bB=KIT.get('boxat',((163,575),(805,442)));S['box']={'A':find(mA,bA),'B':find(mB,bB),'w':44*K,'h':50*K}
    c0=arm20.P([(141,550),(185,600)],OD).round().astype(int);z=(D if MAIN else sheet('sheet_black_a.png',OD,SH))[c0[0,1]:c0[1,1],c0[0,0]:c0[1,0]];cl=np.float32([52,48,56]);al=np.clip((z.min(-1)-78)/(205-78),0,1);al=cv2.GaussianBlur(al,(0,0),.4);co=np.clip((z-(1-al)[...,None]*cl)/np.maximum(al,.15)[...,None],0,255);co=co*np.float32(KIT.get('box',(255,255,255)))/255;save('box',np.dstack([co*al[...,None],al*255]),[-22*K,-25*K,44*K,50*K])
    if KIT.get('stripe'):   # 乾淨的圓角方框（設定圖的樣子），顏色跟條紋一樣
        k=8;w_,h_=44*2,50*2;g_=np.zeros((h_*k,w_*k),np.uint8);rr=lambda s,r,v:[cv2.rectangle(g_,(int(w_*k/2-s*k+r*k*e),int(h_*k/2-s*k+r*k*(1-e))),(int(w_*k/2+s*k-r*k*e),int(h_*k/2+s*k-r*k*(1-e))),v,-1) for e in(0,1)]+[cv2.circle(g_,(int(w_*k/2+a*(s-r)*k),int(h_*k/2+b*(s-r)*k)),int(r*k),v,-1) for a in(-1,1) for b in(-1,1)]
        rr(36,9,255);rr(21,3,0);al=cv2.resize(g_,(w_,h_),interpolation=cv2.INTER_AREA).astype(np.float32);save('box',np.dstack([np.float32(KIT['box'])*(al/255)[...,None],al]),[-22*K,-25*K,44*K,50*K])
else: S.update(px=0,trio=[[],[]],zig=[],chest=[])
S['led']={'x':r3(VX+(351.5-VD)*K),'y':r3(VY+(336.5-316)*K),'w':r3(118.5*K),'h':r3(39*K),'k':K}
S['cat']={'at':r3(cv_((1197.9,580.1),VU)),'a':-.3133,'k':K}
# ---- 背帶分段（設定圖座標 → 畫布）：扣環、粉、藍、青、下端
seg=[(1013.5,341.5,.2),(1036,406.5,.5),(1051.5,443.5,.65),(1068,480,.8)];S['strap']={'top':r3(cv_((995,284),VU)),'seg':[r3(cv_((x,y),VU))+[w] for x,y,w in seg],'ring':r3(cv_((1110,566),VU)),'side':r3(cv_((1300,545),VU))}
# ---- 手：hole_s20h_* 原圖像素 → 畫布
H=json.load(open('hand20.json'));cm=lambda M,v:np.float64([[K,0,VX-v*K],[0,K,VY-316*K],[0,0,1]])@np.vstack([M,[0,0,1]])
MB=(cm(H['upL'],1135.)+cm(H['upB'],1132.))/2;MA=cm(H['down_b'],409.)
def hands():
    # 膚色：重畫的揮手手掌跟設定圖同位置，逐像素求換算（3x3＋位移），所有手形都套這一組
    RF=rd(R+'joint/ref20_wave.png').astype(np.float32);qw,aw=key('hole_s20h_wave_e','b');yy=np.arange(1536)[:,None]
    ms=((aw>.99)&(RF[...,0]-np.maximum(RF[...,1],RF[...,2])<40)&(qw.max(-1)>215)&(RF.max(-1)>215)&(yy<560)).astype(np.uint8);ms=cv2.erode(ms,np.ones((9,9),np.uint8));bl=lambda z:cv2.blur(z,(5,5))[ms>0]
    Xs=np.c_[bl(qw)/255,np.ones(ms.sum())];Ys=bl(RF)/255;lam=np.diag([30.,30.,30.,.1]);I0=np.vstack([np.eye(3),np.zeros((1,3))]);AS=np.linalg.solve(Xs.T@Xs+lam,Xs.T@Ys+lam@I0);print('膚色換算 前',(np.abs(Xs[:,:3]-Ys).mean(0)*255).round(1),'後',(np.abs(Xs@AS-Ys).mean(0)*255).round(1))
    def skinmap(q): l=np.clip((q.max(-1)-120)/90,0,1)[...,None];c=(np.dstack([q/255,np.ones(q.shape[:2])])@AS*255).clip(0,255).astype(np.float32);return q+(c-q)*l
    def hand(nm,f,M,flip=False,keep=None,top=None,dy=0,std=None):   # dy：手腕畫低了多少；std：拿揮手的膚色中位數對齊
        q,a=key(f,'b');q=np.dstack([np.minimum(q[...,0],q[...,1]+.3*np.maximum(q[...,2]-q[...,1],0)+4),q[...,1:3]])   # 指縫透出的藍底：藍不超過同色紅線該有的量
        if flip:q,a=q[:,::-1].copy(),a[:,::-1].copy()
        q=skinmap(q)
        if nm=='wave': q=np.clip(q+tone(q,RF,ms.astype(np.float32),14)*np.clip((q.max(-1)-120)/90,0,1)[...,None],0,255)
        m=(a>.95)&(q.max(-1)>200);t=np.median(q[m],0)
        if std is not None: l=np.clip((q.max(-1)-120)/90,0,1)[...,None];q=(q+(np.float32(std)-t)*l).clip(0,255)
        if keep is not None:a=a*np.clip((keep-np.arange(1536))/8,0,1)[:,None]
        if top is not None:a=a*np.clip((np.arange(1536)-top)/16,0,1)[:,None]
        pre=np.dstack([q*a[...,None],a*255]).astype(np.float32);ys,xs=np.nonzero(a>.05);x0,y0,x1,y1=max(0,xs.min()-4)//2*2,max(0,ys.min()-4)//2*2,min(1024,xs.max()+6)//2*2,min(1536,ys.max()+6)//2*2
        save('h_'+nm,cv2.resize(pre[y0:y1,x0:x1],None,fx=(.25 if nm=="rest" else .52),fy=(.25 if nm=="rest" else .52),interpolation=cv2.INTER_AREA),[x0,y0-dy,x1-x0,y1-y0]);return t.round().tolist()
    NAMES=['wave','rise0','rise1b','rise1a','ease','down1','one','thumb','okside','talk','fist','peace'];tn={}
    for n in NAMES:
        f='hole_s20h_wave_e' if n=='wave' else f'hole_s20h_{n}_a'
        if os.path.exists(R+f+'.png'): tn[n]=hand(n,f,MB,n=='peace',700)
    for n,v in(('point','a'),('think','a'),('whisper','a'),('wipe','a'),('wait','a'),('pray','a'),('present','a')):   # 後補的 8 個動作：手腕畫在 y=640，標準是 540
        if os.path.exists(R+f'hole_s20h_{n}_{v}.png') or os.path.exists(R+f'hole_s20h_{n}_{v}.webp'): tn[n]=hand(n,f'hole_s20h_{n}_{v}',MB,False,800,None,100,tn['wave'])
    iA=np.linalg.inv(MA);i_=rows20.KEYS.index;cz=cv_((Ag[i_('rim'),4]+Ag[i_('cp'),4])/2,VD);cut=float((iA@[cz[0],cz[1]-9*K,1])[1]);tn['rest']=hand('rest','hole_s20_hand_black_b',MA,top=cut);print('膚色',tn)
if MAIN: hands()
S['hand']={'MB':r5(MB[:2]),'MA':r5(MA[:2]),'W':[500,608],'T':[450,330]};A6.setdefault('suit',{})[SUITN]=S
json.dump(A6,open(OUT+'/assets.json','w'),ensure_ascii=False);print(SUITN,'格點',S['R'],S['C'],'方框',S.get('box'),'像素塊',S['px'])
