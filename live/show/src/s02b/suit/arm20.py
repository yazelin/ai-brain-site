from suit20_art import *
SH=(1536,1024)
A_IN=[(250.8,281),(249,300),(248.3,322),(253,340),(258,360),(261,380),(262.3,400),(263,420),(262,440),(260,460),(258,480),(255,505),(251,535),(249,550),(246,570),(241,600),(236,628),(231,650),(224,683),(220,700),(213.5,730),(208.5,748)]
A_OUT=[(250.8,281),(240,281.5),(232,286),(225,294),(218,303),(212,313),(207,322),(202,333)]
B_OUT=[(973.5,281),(965,281.3),(956,288),(947.5,297),(940,306.5),(931,318),(928,322)]
B_IN=[(973.5,281),(972,300),(971.5,320),(976.5,343),(981,366),(982.6,386),(981.8,400),(980.8,412),(978.3,433),(975.3,453),(971.7,465),(967.5,478),(961.7,490),(955,500),(946.7,508.3),(938.3,515.8),(928.3,520.8),(921.7,523.7)]
F_R=[(905.5,353),(903.5,358),(901.5,363),(903.5,370),(904.8,377),(904.3,383),(902,390),(902.3,400),(905,411),(907.3,422),(907.8,432),(909.5,440),(911.3,446),(910.8,455),(909.3,466),(905.5,474)]   # 小手臂右緣（擋在上臂前面）
F_T=[(905.5,353),(903.5,358),(901.5,363),(903.5,370),(904.8,377),(904.3,383),(902,390),(901.2,400),(902.5,411),(904.5,422),(905.8,430),(907.6,436),(909.3,446),(909,455),(907,465),(902,476)]   # 還沒折好時用：只到白毛為止，不帶旁邊那條暗線
F_TOP=[(909,347),(911.5,338),(911.5,322),(910,308),(912,240)]      # 小手臂右上角：走在它跟上臂中間的空隙
A_END=[(195.5,830),(196.5,766),(200,757.5),(206.8,750.2)]      # 垂手袖口下角：走在袖子跟身體中間的空隙
F_E=(11,[(903,440),(890,451)])      # 上臂那張沿著小手臂右緣切到第幾點、再從哪裡轉進去
F_LOW=[(745,240),(745,505),(783,499),(800,503),(820,507),(840,508),(865,503),(885,495),(900,483),(908,470)]      # 小手臂那張的下界
U_LOW=[(870,463),(850,469),(825,472),(800,469),(785,463),(770,457),(745,452),(745,600),(905,560),(915,527)]      # 上臂那張在小手臂底下的下界
U_GAP=[(916,336),(906.5,352.5)]
for k_ in('A_IN','A_OUT','B_IN','B_OUT','F_R','F_T','F_TOP','A_END','F_LOW','U_LOW'):
    if k_ in KIT: globals()[k_]=list(KIT[k_])      # 這套衣服自己的切線（縫線位置跟冬黑差幾個像素）
STAND=KIT.get('stand');FOLD=KIT['js'].get('fold')      # STAND：照站正設定圖的尺寸；FOLD：淺色布、線清楚，手肘折縫另外處理
F_E=KIT.get('F_E',F_E);U_GAP=[] if STAND else U_GAP
if not isinstance(F_E[0],tuple): F_E=((0,F_E[0]),F_E[1])
if KIT.get('trim'):   # 白毛：背帶的深色邊線不能帶到袖子上
    tr_=KIT['trim'];tr_=tr_ if isinstance(tr_,tuple) else ((tr_,tr_),(tr_,tr_))      # 垂手、舉手最上面兩個點各收多少
    for t_,L,M_ in zip(tr_,(A_IN,B_IN),(A_OUT,B_OUT)):
        for i in(0,1): L[i]=(L[i][0]-t_[i],L[i][1])
        M_[0]=(M_[0][0]-t_[0],M_[0][1])
def tufts(line,grow=1.3):   # 切邊往袖子裡面咬出一根一根的毛尖；line 從肩膀往袖口走，袖子在畫面左邊
    d,w=KIT['tuft'];p=np.asarray(line,float);s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];u=np.arange(0,s[-1],.5);q=np.stack([np.interp(u,s,p[:,i]) for i in(0,1)],1);t=np.gradient(q,axis=0);t/=np.hypot(*t.T)[:,None]+1e-6;n=np.stack([-t[:,1],t[:,0]],1)
    r=np.random.RandomState(7);x=0.;k=np.zeros(len(u))
    while x<u[-1]:                                                     # 每根毛：先貼著邊走，再一口氣收進去（往袖口方向倒）
        a=w*(.6+.9*r.rand());h=d*(.55+.6*r.rand());i=(u>=x)&(u<x+a);z=(u[i]-x)/a;k[i]=h*np.where(z<.72,(1-z/.72)**1.5,(z-.72)/.28*.25);x+=a
    fade=np.clip(u/18,0,1)*np.clip((u[-1]-u)/18,0,1);return q+n*(k*fade)[:,None]-n*grow
def dust(w):   # 綠底上淡淡的髒點：跟袖子不相連、又小又淡的清掉
    n,l,s,_=cv2.connectedComponentsWithStats((w[...,3]>2).astype(np.uint8),connectivity=8);bad=[i for i in range(1,n) if s[i,4]<60 and w[...,3][l==i].max()<140];return w*(~np.isin(l,bad))[...,None] if bad else w
s_ok=lambda K:'soft' in K and K['soft'][3]>10      # 手臂跟身體的交界線從某個高度才開始畫：上面那段切邊漸淡
def match(z,m,ref,mr):   # 打開那張的布、毛圈（條紋）各自調到跟垂手那張一樣的顏色
    g1=lambda v:cv2.GaussianBlur(v.astype(np.float32),(0,0),1.2);hi=(lambda v:np.clip((v.min(-1)-110)/60,0,1)) if KIT['dark'] else (lambda v:np.clip((v[...,0]-v[...,1]-24)/22,0,1)) if KIT.get('tuft') else (lambda v:np.clip((150-v[...,1])/35,0,1))
    a_,b_=hi(g1(z)),hi(g1(ref));md=lambda v,w:np.median(v[w>.5],0);c1=md(ref,(b_>.95)*mr)-md(z,(a_>.95)*m);ys,xs=np.nonzero(m>.9);top=np.zeros(m.shape,np.float32);h=ys.min()+(ys.max()-ys.min())*.42;top[:int(h)]=1      # 布只比上半截：平常那套越往手肘越紫
    ys2=np.nonzero(mr>.9)[0];t2=np.zeros(mr.shape,np.float32);t2[:int(ys2.min()+(ys2.max()-ys2.min())*.2)]=1;c0=md(ref,(b_<.05)*mr*t2)-md(z,(a_<.05)*m*top);print('打開那張調色 條紋',c1.round(1),'布',c0.round(1));return (z+c1*a_[...,None]+c0*(1-a_[...,None])).clip(0,255)
def sleeves():
    D=sheet(KIT['sd'],OD,SH);U=sheet(KIT['su'],OU,SH);q,a=key(*KIT['down']);u,b=key(*KIT['up']);q,u=(rimtint(q,a),rimtint(u,b)) if KIT['dark'] else (rimfluff(KIT['down'][0],q,a),rimfluff(KIT['up'][0],u,b)) if KIT.get('tuft') else (q,u);p=lambda v:P(v,OD);r=lambda v:P(v,OU);out={}
    # 色差：各自調回設定圖的黑布、白毛
    clo=lambda z,m:np.median(z[(m>.9)&(z.max(-1)<80)],0);ma=poly(SH,p(A_OUT+[(150,420),(90,600),(80,700),(190,750)]+A_IN[::-1]),-4);mb=poly(SH,r([(972,290),(930,322),(910,350),(900,320),(800,320),(775,430),(800,520),(860,545),(935,515),(978,420)]),-4)
    if STAND and not FOLD:   # 冬裝：垂手、舉手兩張底圖各自照設定圖重畫，舉手那張的布和毛圈各自調到跟垂手一樣
        am,bm=poly(SH,p(A_OUT+[(150,333),(40,420),(40,830)]+A_END+A_IN[::-1]),-3)*(a>.98),poly(SH,r([(760,240),(1020,240),(1020,520),(760,520)]),0)*(b>.98);g1=lambda z:cv2.GaussianBlur(z.astype(np.float32),(0,0),1.2)
        hi=(lambda z:np.clip((z.min(-1)-110)/60,0,1)) if KIT['dark'] else (lambda z:np.clip((z[...,0]-z[...,1]-24)/22,0,1));mq,mu=hi(g1(q)),hi(g1(u));md=lambda z,w:np.median(z[w>.5],0);d1=md(q,(mq>.95)*am)-md(u,(mu>.95)*bm);d0=md(q,(mq<.05)*am)-md(u,(mu<.05)*bm);print('舉手調成垂手 毛圈',d1.round(1),'布',d0.round(1));u=(u+d1*mu[...,None]+d0*(1-mu[...,None])).clip(0,255)
    elif STAND:   # 底圖就是照設定圖重畫的，布色差 5 以內不動；只把舉手圖的深條紋調到跟垂手一樣
        dk=lambda z,m:np.median(z[(m>.5)&(z[...,1]<112)&(z[...,1]>70)&(z[...,0]>115)],0);am,bm=poly(SH,p(A_OUT+[(150,333),(40,420),(40,830)]+A_END+A_IN[::-1]),-3)*(a>.98),poly(SH,r([(760,240),(1020,240),(1020,520),(760,520)]),0)*(b>.98);ka,kb=dk(q,am),dk(u,bm);print('深條紋 垂手',ka.round(),'舉手',kb.round());u=(u+(ka-kb)*(np.clip((150-u[...,1])/35,0,1)*np.clip((u[...,0]-60)/50,0,1))[...,None]).clip(0,255)
    elif KIT['dark']: da,db=clo(D,ma)-clo(q,ma),clo(U,mb)-clo(u,mb);print('袖子布調 垂手',da.round(1),'舉手',db.round(1));lum=lambda z:np.clip((110-z.max(-1))/40,0,1)[...,None];q=q+da*lum(q);u=u+db*lum(u)
    else:   # 整隻都是毛：低頻色差照設定圖
        mz=lambda z,m:np.median(z[m>.9],0).round(1);print('袖子毛色差 垂手',mz(D-q,ma),'舉手',mz(U-u,mb));tn=even if KIT.get('stripe') else lambda s,d,m:tone(s,d,m,24);q=(q+tn(q,D,ma*(a>.98))).clip(0,255);u=(u+tn(u,U,mb*(b>.98))).clip(0,255)
    A=poly(SH,p(A_OUT+[(150,333),(40,420),(40,830)]+A_END+A_IN[::-1]),1.3,.45)*a
    up=poly(SH,r(B_OUT+U_GAP+F_R[F_E[0][0]:F_E[0][1]]+F_E[1]+U_LOW+B_IN[::-1]),.9,.45)*b
    fo=poly(SH,r(F_LOW+F_R[::-1]+F_TOP),.2,.45)*b
    if 'soft' in KIT:   # 交界線從某個高度才開始畫的衣服：上面只有軟折痕，切邊漸淡，跟身體那張接起來
        yy=((np.arange(SH[0])-85)/Z)[:,None]
        for M_,L_,f_,(s0,s1) in((A,A_IN,p,KIT['soft'][:2]),(up,B_IN,r,KIT['soft'][2:])): ed_=cv2.distanceTransform((poly(SH,f_(L_+[(x+70,y) for x,y in L_[::-1]]),0,0)<.5).astype(np.uint8),cv2.DIST_L2,5);t_=np.clip((s1-yy)/(s1-s0),0,1);M_*=(1-t_)+t_*np.clip((ed_-.5)/10,0,1)
    # 柔邊版：上臂貼著小手臂那條切邊往裡面漸淡，跟底下那層接起來；折好（舉到定位）才換成硬邊
    ed=cv2.distanceTransform((poly(SH,r([(x-60,y) for x,y in F_R[::-1]]+[(x-.6,y) for x,y in F_R]),0,0)<.5).astype(np.uint8),cv2.DIST_L2,5);us=up*np.clip((ed-2.5)/9.5,0,1)      # 整條都淡，不留硬邊：硬邊在小手臂還沒蓋過來時會露出一根小刺。輪廓線由墊在底下的垂手那張接上（suit20.js 的 armUpper）
    if FOLD:   # 小手臂壓在上臂上的影子（折縫旁約 10 點）拿掉、另存一層 bh 跟著小手臂走；上臂的布順著條紋方向（KIT['ext']：高度、斜率）往小手臂底下延伸，小手臂轉開時底下仍是完整的布
        from scipy.ndimage import distance_transform_edt as edt
        bo=cv2.distanceTransform((b>.5).astype(np.uint8),cv2.DIST_L2,5);in_=(up>.98)&(ed>13)&(bo>6);d_,ix=edt(~in_,return_indices=True);ex=(d_>0)&(bo>6);E=u[ix[0],ix[1]].astype(np.float32);gy,gx=np.mgrid[0:SH[0],0:SH[1]].astype(np.float32);ys=(gy-85)/Z;xt=KIT['ext'];sp=np.interp(ys,[v[0] for v in xt],[v[1] for v in xt]);rem=ex&(ys>xt[0][0])&(ys<xt[-1][0])&(d_<70);tt=np.zeros(SH,np.float32)
        for t in range(1,75):
            X=np.minimum(gx+t,SH[1]-1).astype(int);Y=np.clip((gy+sp*t).round(),0,SH[0]-1).astype(int);hit=rem&in_[Y,X];tt[hit]=t+1;rem&=~hit
        along=cv2.remap(u.astype(np.float32),gx+tt,(gy+sp*tt).astype(np.float32),cv2.INTER_LINEAR);E=np.where((tt>0)[...,None],along,E);UB=np.where(ex[...,None],cv2.GaussianBlur(np.where(ex[...,None],E,u).astype(np.float32),(0,0),1.),u);wt=np.clip((KIT['crease']+18-ys)/18,0,1);wt=(wt*wt*(3-2*wt))[...,None];UB=u+(UB-u)*wt      # 折縫尾端（crease 這個高度以下）是布自己的折痕，留在上臂這張
        ux=np.maximum(us,np.clip((bo-6)/3,0,1)*(np.maximum(fo,up)>.5)*np.maximum(np.clip((36-d_)/7,0,1)*np.clip((ys-KIT['gapy'])/8,0,1),np.clip((21-d_)/4,0,1)*np.clip((ys-KIT.get('gapt',KIT['gapy']))/6,0,1)));mn=(u/np.maximum(UB,1)).min(-1).clip(0,1);hs=1-mn;hc=((u-mn[...,None]*UB)/np.maximum(hs,.02)[...,None]).clip(0,255);hs=hs*np.clip((16-ed)/4,0,1)*(ed>0)*(up>.5)*(bo>6)
        m_=cv2.morphologyEx(mn.astype(np.float32),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)));fr=(ed>3)&(up>.5)&(bo>6);gs=lambda v:cv2.GaussianBlur(v.astype(np.float32),(0,0),3);m_=gs((1-m_)*fr)/np.maximum(gs(fr*1.),.05);hw=np.clip((ed-2.5)/2,0,1);h2=m_*np.clip((16-ed)/9,0,1)*(up>.5)*(bo>6)*(ed>0);c2=gs(hc*(hs*fr)[...,None])/np.maximum(gs(hs*fr),.004)[...,None];hc=hc*(1-hw[...,None])+c2*hw[...,None];hs=hs*(1-hw)+h2*hw      # 輪廓線以外只留柔和的陰影：條紋邊、縫線留在影子裡的話，小手臂一轉開就變成幾條短線
        # 影子＝原圖÷去掉影子的布，兩層疊回來就是原圖
    ft=poly(SH,r([(745,240),(745,505),(783,499),(800,503),(820,507),(840,508),(865,503),(885,494),(897,483)]+F_T[::-1]+F_TOP),.2,.45)*b if not STAND else fo.copy() if FOLD else poly(SH,r(F_LOW+F_T[::-1]+F_TOP),.2,.45)*b
    e2=cv2.distanceTransform((poly(SH,r(F_T+[(x+60,y) for x,y in F_T[::-1]]),0,0)<.5).astype(np.uint8),cv2.DIST_L2,5);fq=ft*(np.clip((e2-1.5)/10,0,1) if not FOLD else 1)      # 漸入時用：靠手肘那條切邊漸淡，不會在垂手圖的白毛上壓出一條線。照站正設定圖的衣服上臂、小手臂是同一張底圖，不必淡，淡了反而透出垂手圖的顏色
    # 底層：垂手圖的上臂只留外側那一條（舉手圖裡被小手臂遮住的地方）
    import rows20;At=rows20.build()[0];C=At.shape[1];e0=At[:,0]+(At[:,0]-At[:,1])/np.maximum(np.hypot(*(At[:,0]-At[:,1]).T)[:,None],1e-3)*16;e1=At[:,0]+(At[:,4]-At[:,0])*.8;t0_=rows20.KEYS.index('sh2') if STAND and KIT['dark'] else 0;AU=A*cv2.GaussianBlur(poly(SH,p(np.concatenate([e0[t0_:rows20.KEYS.index('b2m')+1],e1[t0_:rows20.KEYS.index('b2m')+1][::-1]])),0,0),(0,0),7)
    AT=A;BX=KIT.get('bx',755);bA,bU,bF=KIT.get('boxA',(60,268,272,815)),KIT.get('boxU',(BX,268,992,560)),KIT.get('boxF',(BX,250,925,515))      # 舉手素材的左邊界：毛尖伸得比較外面的衣服要往左放
    if KIT.get('tuft'): tl=tufts(p(A_IN),-3.2);AT=A*(1-poly(SH,np.concatenate([tl,[tl[-1]+[90,0],tl[0]+[90,0]]]),0,.45))      # 手離開身體以後用的：避開貼著身體那條深色縫，邊緣是毛尖
    if KIT.get('sleeve'):   # 手離開身體以後用的：袖子內側被肚子擋住的那塊，取 .11 補完整的那張；看得到的地方仍是原來的像素
        s0,s1=KIT.get('slv',(508,716));s_,sa=key(*KIT['sleeve']);s_=rimtint(s_,sa) if KIT['dark'] else rimfluff(KIT['sleeve'][0],s_,sa) if KIT.get('tuft') else s_;dc=cv2.distanceTransform((poly(SH,p(A_IN+[(x+70,y) for x,y in A_IN[::-1]]),0,0)<.5).astype(np.uint8),cv2.DIST_L2,5);yy=((np.arange(SH[0])-85)/Z)[:,None];ve=(A>.99)&(sa>.98)&(dc>14);v_=flow(s_,q,ve.astype(np.float32),26);s_,sa=warp(s_,v_),warp(sa,v_).clip(0,1);rt=lambda m,j:np.where(m[j]>.5)[0].max();j0=int(s0*Z+85);dx=np.median([rt(A,j)-rt(sa,j) for j in range(j0-8,j0+9)]);t0=np.clip((yy-s0)/60,0,1);sb=KIT.get('slvb');jb=int(sb*Z+85) if sb else 0;db=np.median([rt(A,j)-rt(sa,j) for j in range(jb,jb+8)]) if sb else 0.;tb=np.clip((yy-sb+36)/36,0,1) if sb else 0.;mx_=(np.arange(SH[1])[None]-dx*(1-t0*t0*(3-2*t0))-db*tb*tb*(3-2*tb)).astype(np.float32);my_=np.arange(SH[0],dtype=np.float32)[:,None].repeat(SH[1],1);s_,sa=[cv2.remap(v.astype(np.float32),mx_,my_,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE) for v in(s_,sa)];s_=s_+tone(s_,q,ve.astype(np.float32));t_=np.clip((yy-s0)/22,0,1)*np.clip((s1-yy)/8,0,1);kn=(np.clip((22-dc)/14,0,1)*t_).astype(np.float32);kn=np.where((A<.5)&(yy>s0)&(yy<s1),np.maximum(kn,t_),kn);mid=np.array([(np.where(r)[0].min()+np.where(r)[0].max())/2 if r.any() else 0 for r in A>.5]);kn=np.where(np.arange(SH[1])[None]>mid[:,None],kn,0).astype(np.float32);AT=A*(1-kn)+sa*kn;QT=(q*(A*(1-kn))[...,None]+s_*(sa*kn)[...,None])/np.maximum(AT,1e-3)[...,None]
    if 'open' in KIT:   # 手臂往外打開的底圖。平常：整條上臂加手肘，靠折縫那一邊漸淡，底下墊垂手圖的外緣（au）。冬裝（rowsE 寫到袖口）：整隻袖子連袖口都照這張，分成上臂 be、小手臂 bo 兩片，折縫那裡小手臂壓在上臂上面
        f_=f'hole_s25_openfit_{SUITN}';e_,ea=key(f_,'g');e_=rimtint(e_,ea) if KIT['dark'] else rimfluff(f_,e_,ea) if KIT.get('tuft') else e_;SE=ea.shape;OE=KIT.get('OE',OU);rE=lambda v:P(v,OE);whole='rim' in KIT['rowsE'];BE=KIT.get('boxE',(800,288,1016,552));ct=KIT['E_TOP']+(KIT['E_F'] if whole else KIT['E_CR'])+KIT['E_LOW']+KIT['E_IN'][::-1]
        me=poly(SE,rE(ct),.6,.45)*ea;s0,s1=KIT['soft'][2:] if s_ok(KIT) else (330,345);yy=((np.arange(SE[0])-85)/Z)[:,None];ein=KIT['E_IN'];ed_=cv2.distanceTransform((poly(SE,rE(ein+[(x+70,y) for x,y in ein[::-1]]),0,0)<.5).astype(np.uint8),cv2.DIST_L2,5);t_=np.clip((s1-yy)/(s1-s0),0,1);me=me*((1-t_)+t_*np.clip((ed_-.5)/10,0,1));e_=match(e_,me,q,poly(SH,p(A_OUT+[(150,333),(40,420),(40,830)]+A_END+A_IN[::-1]),-3)*(a>.98))
        if whole:   # 上臂那片往小手臂底下多墊幾點同色的布，邊緣漸淡；小手臂那片從手肘那圈毛（b2p）往手肘多留約 10 點，畫的時候由網格切齊
            from scipy.ndimage import distance_transform_edt as edt
            FL=P(KIT['E_F'],OE);dl=cv2.distanceTransform(1-cv2.polylines(np.zeros(SE,np.uint8),[FL.round().astype(np.int32)],False,1,1),cv2.DIST_L2,5);ex=poly(SE,rE(KIT['E_X']),0,.4);src=(me>.97)&(ex<.02)&(dl>3.2);ix=edt(~src,return_distances=False,return_indices=True);fill=cv2.GaussianBlur(e_[ix[0],ix[1]].astype(np.float32),(0,0),1.);near=np.clip(1.6-dl,0,1)*(poly(SE,rE(KIT['E_X']),3,0)>.5);w_=np.maximum(ex,near)[...,None];eu=e_*(1-w_)+fill*w_;mu=np.maximum(me,ex*np.clip((7.5-dl)/5,0,1)*(cv2.GaussianBlur(ea.astype(np.float32),(0,0),1)>.5))
            bo=poly(SE,rE(KIT['E_BO']+KIT['E_F']),.3,.45)*ea;OPEN=(('be',eu,mu.astype(np.float32),OE,BE),('bo',e_,bo.astype(np.float32),OE,KIT['boxO']))
        else: cr=KIT['E_CR'];sd=poly(SE,rE([(x-60,y) for x,y in cr[::-1]]+cr),0,0);ds=cv2.distanceTransform((sd<.5).astype(np.uint8),cv2.DIST_L2,5);yk=((np.arange(SE[0])-85)/Z)[:,None];ed2=np.clip((ds-1.5)/5,0,1);ed2=1-(1-ed2)*np.clip((yk-cr[0][1]-2)/6,0,1)*np.clip((cr[-1][1]-yk)/14,0,1);ea2=(me*ed2).astype(np.float32);OPEN=(('be',e_,ea2,OU,BE),)
        if FOLD:   # bg＝同一張往小手臂再延伸一段，離接縫越遠越淡、靠近輪廓線也淡掉：兩張圖下緣的陰影厚薄不同，蓋上去才不會留一條斜線
            def lg(k): v=np.array(r(KIT['rowsE'][k]),np.float32);n0,n1=v[0]-v[1],v[-1]-v[-2];return np.concatenate([[v[0]+n0/np.hypot(*n0)*40],v,[v[-1]+n1/np.hypot(*n1)*40]]).round().astype(np.int32)      # 兩端往外延長，漸變才會一路到布的邊緣
            dl=lambda k:cv2.distanceTransform(1-cv2.polylines(np.zeros(SH,np.uint8),[lg(k)],False,1,2),cv2.DIST_L2,5);d0,d1=dl('b2p'),dl('b2d');t_=np.clip(d0/np.maximum(d0+d1,1e-3)/.92,0,1);t_=1-t_*t_*(3-2*t_);bn=cv2.dilate(cv2.fillPoly(np.zeros(SH,np.uint8),[np.concatenate([lg('b2p'),lg('b2d')[::-1]])],1),np.ones((9,9),np.uint8));t_=t_*bn;ei=cv2.distanceTransform((ea>.5).astype(np.uint8),cv2.DIST_L2,5);OPEN+=(('bg',e_,(ea*t_*np.clip((ei-5)/12,0,1)).astype(np.float32),OU,BE),)
    else: OPEN=()
    if 'A_CUT' in KIT: ec=p(KIT['A_CUT']);AT=AT*(1-poly(SH,np.concatenate([ec,[[ec[-1][0],-9],[-9,-9],[-9,ec[0][1]]]]),0,.45))      # 肩膀外緣多帶到的帽緣：垂手時帽子蓋著看不到，抬起來會露出一小片
    for n,z,m,ox,box in((('at',QT,AT,OD,bA),) if KIT.get('sleeve') else (('at',q,AT,OD,bA),) if KIT.get('tuft') else ())+(('a',q,A,OD,bA),('au',q,AU,OD,bA),('bu',u,up,OU,bU),('bs',u,us,OU,bU),('bf',u,fo,OU,bF),('bt',u,ft,OU,bF),('bq',u,fq,OU,bF))+((('bx',UB,ux,OU,bU),('bh',hc,hs,OU,bF),) if FOLD else ())+OPEN:
        c=P([(box[0],box[1]),(box[2],box[3])],ox).round().astype(int);w=np.dstack([z*m[...,None],m*255])[c[0,1]:c[1,1],c[0,0]:c[1,0]].clip(0,255);w=dust(w) if STAND and not FOLD else w;out[n]=(w,c[0],ox)
    return out
if __name__=='__main__':
    o=sleeves();bg=np.float32([120,190,120]);f=lambda v:(np.clip(v/255.,0,1)**.6*255).astype(np.uint8);H=max(v[0].shape[0] for v in o.values());t=[]
    for n,(w,c,ox) in o.items(): k=f(w[...,:3]+bg*(1-w[...,3:]/255));k=cv2.resize(k,None,fx=1.6,fy=1.6,interpolation=cv2.INTER_CUBIC);t.append(np.vstack([k,np.zeros((int(H*1.6)+2-k.shape[0],k.shape[1],3),np.uint8)]))
    cv2.imwrite(W+'look/x.png',np.hstack(t));print([v[0].shape for v in o.values()])
