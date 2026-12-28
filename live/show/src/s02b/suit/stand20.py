"""照「站正設定圖」做衣服（12-29 亞澤：先把立繪轉成正面站好的設定圖，再疊圖對尺寸）。
設定圖：joint/sheetF_<衣服>_*（全身、垂手）、joint/sheetU_<衣服>_*（右手舉起來）。這支負責座標換算，和做給 .11 重畫的底稿。
SUITN=plain python3 stand20.py → joint/ref22_rest_plain.png、ref22_wave_plain.png（hole 圖的範圍：畫布 X 683～1378、Y 253～1296）
座標：設定圖像素 → 畫布 X=C0+(x-FX)*SF、Y=597+(y-FY)*SF；(FX,FY)＝設定圖上的 V 領尖。身體、手臂、腿的中線在設定圖 x=AX（畫布 BX）"""
import cv2,numpy as np,sys
from paths import *
from kit import KIT
SHEETS={'plain':('sheetF_plain_c','sheetU_plain_b'),'black':('sheetF_black_c','sheetU_black_b'),'fox':('sheetF_fox_c','sheetU_fox_b')}
SF=1.063;C0=1031.;FX,FY=512.,411.;AX=508.5;BX=C0+(AX-FX)*SF
HZ=(4/3)/.905;H0=(512.,(316*4/3+85))                                  # hole 圖：每個畫布點幾像素、V 領尖在哪裡
cvx=lambda p:np.stack([C0+(np.asarray(p,float)[...,0]-FX)*SF,597+(np.asarray(p,float)[...,1]-FY)*SF],-1)      # 設定圖 → 畫布
hol=lambda p:np.stack([H0[0]+(np.asarray(p,float)[...,0]-C0)*HZ,H0[1]+(np.asarray(p,float)[...,1]-597)*HZ],-1)      # 畫布 → hole 圖
def hole(im): k=SF*HZ;return cv2.warpAffine(im,np.float64([[k,0,H0[0]-FX*k],[0,k,H0[1]-FY*k]]),(1024,1536),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)      # 設定圖放大到 hole 圖的範圍
# ---- 身體（沒有袖子）：帽子、胸口、口袋取垂手底圖，腋下到肚子取舉手底圖（腰寬照垂手），脖子取 .11 畫大的那張縮回來 → 草圖給 .11 重畫
# 下面的座標都是「離 V 領尖多遠」（舊設定圖像素：x 往右、y 是設定圖的 y），貼圖像素＝512+x*4/3、y*4/3+85
AXP=510.5                                                              # 左右對稱軸（貼圖像素）→ 畫布 1030，在臉的正下方
SHP=(1536,1024);tp=lambda p:np.stack([512+np.asarray(p,float)[...,0]*4/3,np.asarray(p,float)[...,1]*4/3+85],-1)
SEAM=[(-141,287),(-134,318),(-127,350),(-122,384),(-123,400),(-124.5,416),(-126,440),(-127.5,452),(-130.5,473),(-134,486),(-137.7,498),(-142,515.8),(-148.4,533.9),(-152.2,542.7),(-156.5,551.3),(-161.1,559.8),(-165.9,568.1),(-171,576.2),(-176.1,584.4),(-181.1,592.6),(-185.4,601.2),(-187.6,610.4),(-187.5,620),(-185.1,629.2),(-180.9,637.8),(-176,646)]      # 垂手時袖子跟身體的交界（那條線）
OUTL=[(-158,300),(-161,320),(-163,350),(-164,400),(-164,440),(-164.5,467),(-167,490),(-170.5,515),(-175,540),(-180.5,565),(-185,590),(-187.3,606),(-187.6,616),(-186.5,626),(-182.5,637),(-176,646.5)]      # 身體側邊（舉手時看得到的）：手臂底下 → 肚子鼓起來 → 下襬收口
HEMO=[(-176,646.5),(-177.5,656),(-180,667),(-183,682),(-181.5,687)]      # 下襬的側邊
def rd2(n): return rd(R+n+'.png').astype(np.float32)
def matte(q,lo=10,hi=150):   # 去綠底（草圖用）
    g=q[...,1]-np.maximum(q[...,0],q[...,2]);a=1-np.clip((g-lo)/(hi-lo),0,1);q=q.copy();q[...,1]=np.minimum(q[...,1],np.maximum(q[...,0],q[...,2])+2);return q,a.astype(np.float32)
def hand2body(U,b,ba=None):   # 舉手底圖的左腰推回垂手的寬度：每一列照外緣量，往裡面漸漸不動。ba：身體層的 alpha（冬裝直接照它的外緣，不另外寫一條線）
    h,w=b.shape;yb=688 if ba is None else (KIT['hem']-597)/.905+316-6;ys=(np.arange(h)-85)*.75;e=np.full(h,np.nan)
    for y in range(h):
        if ys[y]<508 or ys[y]>yb: continue
        r=(b[y,:512]>.5).astype(int);d=np.diff(np.r_[0,r,1]);st=[int(p) for p in np.nonzero(d==1)[0] if p>300-60*(ys[y]>522)];st and e.__setitem__(y,st[-1] if ys[y]<523 else min(st))
    g=~np.isnan(e);e=np.interp(np.arange(h),np.nonzero(g)[0],e[g]);L=np.array(OUTL+HEMO[1:]);want=512+np.interp(ys,L[:,1],L[:,0])*4/3;
    if ba is not None: n=np.array([(np.nonzero(r)[0][:1].tolist() or [np.nan])[0] for r in ba>.5],float);n=np.where((ys>300)&(ys<yb),n,np.nan);g=~np.isnan(n);want=np.interp(np.arange(h),np.nonzero(g)[0],n[g])
    d=(e-want)*np.clip((ys-440)/60,0,1);k=np.hanning(31)/np.hanning(31).sum();d=np.convolve(np.pad(d,15,'edge'),k,'valid')
    x=np.arange(w,dtype=np.float32)[None].repeat(h,0);t=np.clip(1-(x-want[:,None])/150,0,1);t=t*t*(3-2*t);t=np.where(x<want[:,None],1,t);mx=(x+d[:,None]*t).astype(np.float32);my=np.arange(h,dtype=np.float32)[:,None].repeat(w,1);return mx,my
def mir(q): return cv2.warpAffine(q,np.float64([[-1,0,2*AXP],[0,1,0]]),SHP[::-1],flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def pol(p,soft=1.2,grow=0):
    m=np.zeros((SHP[0]*2,SHP[1]*2),np.uint8);cv2.fillPoly(m,[((tp(p)+.5)*2*16).round().astype(np.int32)],255,cv2.LINE_8,4)
    if grow: e=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(abs(grow)*4)+1,)*2);m=(cv2.dilate if grow>0 else cv2.erode)(m,e)
    m=cv2.resize(m,SHP[::-1],interpolation=cv2.INTER_AREA).astype(np.float32)/255;return cv2.GaussianBlur(m,(0,0),soft) if soft else m
def cur(p,n=60):   # 平滑曲線
    from scipy.interpolate import splprep,splev
    t,_=splprep(np.array(p,float).T,s=0,k=min(3,len(p)-1));return np.stack(splev(np.linspace(0,1,n),t),1)
def draft():
    D,a=matte(rd2('hole_s22_down_plain_b'));U,b=matte(rd2('hole_s22_up_plain_b'));mx,my=hand2body(U,b);U,b=[cv2.remap(v,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE) for v in(U,b)];ys=((np.arange(SHP[0])-85)*.75)[:,None];xs=((np.arange(SHP[1])-512)*.75)[None]
    # 布的底色：每一列取胸口乾淨的地方
    col=np.stack([np.interp(ys[:,0],[300,360,430,500,560,610,650],v) for v in zip(*[np.median(D[int(y*4/3+85)-4:int(y*4/3+85)+5,int(512-112*4/3)-6:int(512-112*4/3)+7].reshape(-1,3),0) for y in(330,360,430,500,560,610,640)])],-1);z=np.repeat(col[:,None],SHP[1],1).astype(np.float32)
    side=cur(OUTL,120);full=np.concatenate([side,cur(HEMO,20)]);rt=full*[-1,1]+[(2*AXP-1024)*.75,0];body=np.concatenate([full,[(-120,700),(0,707),(120,700)],rt[::-1],[(120,280),(0,300),(-120,280)]])
    L=pol(np.concatenate([[(-240,470)],[(-240,700),(-150,700)],[(-150,640)],np.array(SEAM[::-1][4:])+[6,0],[(-118,455),(-150,470)]]),4.)      # 舉手底圖取哪裡：腋下以下、垂手交界線的外側
    arm=pol([(-300,200),(-300,540),(-262,520),(-242,522),(-220,518),(-200,510),(-184,498),(-172,484),(-160,466),(-150,441),(-141,411),(-131,377),(-150,300)],1.,8);w=(L*(1-arm))[...,None]
    def half(z): return z*(1-w)+U*w
    z=half(z);sh=np.clip(1-np.abs(xs-np.interp(ys[:,0],full[:,1],full[:,0])[:,None])/16,0,1)*np.clip((470-ys)/30,0,1)*np.clip((ys-380)/40,0,1);z=z*(1-.0*sh[...,None])
    m=np.where((np.arange(SHP[1])<AXP)[None,:,None],1.,0.);z=z*m+mir(z)*(1-m)
    inn=np.concatenate([np.array(SEAM)+[7,0],[(-170,654),(-172,668),(-176,686),(-120,705),(0,712)],((np.array(SEAM)+[7,0])*[-1,1]+[(2*AXP-1024)*.75,0])[::-1]*1.]);inn=np.concatenate([np.array(SEAM)+[7,0],[(-171,652),(-240,652),(-240,720),(240,720),(240,652)],((np.array(SEAM)+[7,0])*[-1,1]+[(2*AXP-1024)*.75,0])[::-1]]);k=(pol(inn,3.5)*np.where(ys>648,1,np.clip(a,0,1)))[...,None];z=z*(1-k)+D*k
    hm=pol(np.concatenate([cur(HEMO,20),[(-150,720),(150,720)],(cur(HEMO,20)*[-1,1]+[(2*AXP-1024)*.75,0])[::-1]]),.5,1);A=np.where(ys>646.5,a*hm,pol(body,.7))[...,None]      # 下襬：垂手底圖的形狀，兩邊的袖子不要
    # 輪廓線
    ln=np.zeros((SHP[0]*4,SHP[1]*4),np.uint8);[cv2.polylines(ln,[((tp(p[p[:,1]>302])+.5)*4*16).round().astype(np.int32)],False,255,15,cv2.LINE_AA,4) for p in(side,side*[-1,1]+[(2*AXP-1024)*.75,0])];ln=cv2.GaussianBlur(cv2.resize(ln,SHP[::-1],interpolation=cv2.INTER_AREA).astype(np.float32)/255,(0,0),.5)[...,None];z=z*(1-ln)+np.float32([62,30,40])*ln;A=np.maximum(A,ln)
    # 帽子：整圈用垂手底圖
    hood=pol([(-158,300),(-168,283),(-168,265),(-160,240),(-150,215),(-120,170),(0,160),(120,170),(150,215),(160,240),(168,265),(168,283),(158,300),(141,284),(90,297),(40,312),(0,318),(-40,312),(-90,297),(-141,284)],.8,2)[...,None]*a[...,None];z=z*(1-hood)+D*hood;A=np.maximum(A,hood)
    A=np.maximum(A,pol([(-168,290),(-150,284),(-120,290),(-120,330),(-161,330)],.7)[...,None]);A=np.maximum(A,mir(A[...,0])[...,None]*(ys<340)[...,None])      # 帽角底下補滿
    # 脖子、頸圈、鎖骨：畫大的那張縮回來（跟設定圖重合），往上接長，抬頭時不會露出缺口
    kk=.6225;M=np.float64([[kk,0,AXP-512*kk],[0,kk,404-362.5*kk]]);N,na=matte(rd2('hole_s22_body_plain_b'));P_=lambda v:cv2.warpAffine(v,M,SHP[::-1],flags=cv2.INTER_AREA,borderMode=cv2.BORDER_CONSTANT);N,na=P_(N*na[...,None]),P_(na);N=N/np.maximum(na,.02)[...,None]
    y0=372;N[325:y0]=N[y0][None];na[325:y0]=na[y0][None]      # 372 這一列以上整條往上接
    g=lambda p:(np.array(p,float)-[512,85])*[.75,.75];sk=pol(g([(470,325),(552,325),(552,372),(556,392),(555,412),(562,421),(582,430),(560,455),(511,506),(462,455),(440,430),(460,421),(467,412),(466,392),(470,372)]),.8,1.2)*np.clip(na,0,1);sk=sk[...,None]
    sh=np.clip((np.float32([452])[None]-np.arange(SHP[0])[:,None]-np.abs(np.arange(SHP[1])-AXP)[None]*.12)/10,0,1)[...,None];skin=(np.clip((N[...,2]-N[...,0]-6)/12,0,1)*np.clip((N[...,1]-150)/40,0,1))[...,None]*sh;N=N*(1-skin*(1-np.float32([.915,.885,.985])))      # 下巴落在脖子、鎖骨上的影子
    z=z*(1-sk)+N*sk;A=np.maximum(A,sk);return z,A
# ---- 冬黑、冬白的身體草圖：帽子、胸口、口袋、下襬用垂手底圖，側邊用第一輪的身體圖（下襬高度不對，先拉到位），脖子放進領口 → 給 .11 原位重畫乾淨
W_DRAFT={'black':dict(T='hole_s23_torso_black_a',D='hole_s24_down_black_a',hem=(760,955,33),
   seam=[(277,300),(279,372),(280,388),(278,409),(276.3,432),(274.6,458),(270.6,481),(265.4,509),(259.5,534),(251.5,565),(239.5,600),(231,628),(227,652),(229.4,669),(232,677),(231,683),(228.2,692),(225.3,702),(222.5,712),(221,717.5)],
   hood=[(243,309),(247.9,302.9),(255,297.1),(263.6,292.1),(269.3,291.4),(279.3,292.1),(290,295),(305,298.7),(320,303),(350,311),(380,320),(400,327),(409,331.5)],
   v=[(290,230),(300,235),(310,240),(320,245),(330,250),(340,257),(350,266),(360,273),(370,281),(380,290),(390,298),(400,307),(405,313),(410,318.5),(415,312),(420,305),(430,296),(440,288),(450,278),(460,270),(470,263),(480,256),(490,250),(500,244),(510,239),(520,233),(528,230)]),
 'fox':dict(T='hole_s23_torso_fox_a',D='hole_s24_down_fox_a',hem=(760,955,14),
   seam=[(262,300),(264,333),(269,355),(274,375),(275.5,395),(274.5,425),(275,445),(271,462),(267.5,480),(263.5,500),(259,515),(253,530),(248,545),(240.5,563),(233,580),(226,597),(221,613),(220.5,632),(225,646),(224,657),(220,672),(218.5,690),(219.5,700)],
   hood=[(216,322),(232,308),(247,297),(256,292),(275,294),(290,297),(300,299),(320,303),(340,310),(360,318),(380,326),(395,333),(406,337)],
   v=[(290,219),(300,222),(310,226),(320,231),(330,236),(340,242),(350,249),(360,262),(366,270),(374,280),(382,290),(390,298),(396,306),(401,312),(405.6,317),(411,309),(418,300),(426,290),(434,278),(440,272),(448,265),(454,257),(462,247),(471,239),(480,233),(490,228),(500,223),(510,220),(520,218)])}
def draft_winter(n):
    import shade20;W=W_DRAFT[n];D,a=matte(rd2(W['D']));T,b=matte(rd2(W['T']));u=lambda p:np.array(p,float)-[409,0];y0,y1,s=W['hem'];g=np.arange(SHP[0],dtype=np.float32);g=g-s*sm((g-y0-s*.5)/(y1-y0));xx=np.arange(SHP[1],dtype=np.float32)[None].repeat(SHP[0],0);w=lambda q:cv2.remap(q,xx,g[:,None].repeat(SHP[1],1),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE);z,A=w(T),w(b).clip(0,1)
    m=lambda p:np.array(p,float)*[-1,1]+[(2*AXP-1024)*.75,0];se=u(W['seam'])+[10,0];inn=np.concatenate([se,[(se[-1,0],780)],m([(se[-1,0],780)]),m(se)[::-1]]);k=(pol(inn,3.)*np.clip(a,0,1))[...,None]
    ys=((np.arange(SHP[0])-85)*.75)[:,None];z=z*(1-k)+D*k;A=np.where((ys>655)&(pol(inn,0)>.5),a,A)
    hd=u(W['hood']);hd=np.concatenate([[(-260,322)],hd,m(hd)[::-1],[(260,322),(260,60),(-260,60)]]);h=pol(hd,.8);z=z*(1-(h*a)[...,None])+D*(h*a)[...,None];A=np.where(h>.5,a,A);r=int(312*4/3+85);z[:r]=np.where(h[:r,:,None]>.5,z[:r],z[r][None]);A[int(285*4/3+85):r]=np.maximum(A[int(285*4/3+85):r],np.where(h[int(285*4/3+85):r]>.5,0,A[r][None]))      # 帽子整個用垂手底圖，帽角底下補滿
    vm=pol(u(W['v']+[(528,150),(290,150)]),.8);sk=((T[...,2]-T[...,0]>8)&(T[...,1]>120)&(b>.9)).astype(np.float32);sk=cv2.erode(sk,np.ones((3,3)));q=shade20.fill(T,sk);C0_=lambda p:(np.array(p,float)-[512,85])*[.75,.75]      # 領口裡：皮膚往外補滿，頸圈、脖子照原圖
    body=pol(C0_([(400,436),(440,429),(462,419),(468,400),(555,400),(561,419),(582,429),(622,436),(600,520),(511,540),(420,520)]),1.);neck=pol(C0_([(471,300),(551,300),(551,372),(557,390),(556,416),(566,424),(456,424),(466,416),(465,390),(471,372)]),.8)*b
    f=(body*vm)[...,None];z=z*(1-f)+q*f;f=(neck*np.maximum(vm,ys[...,None][...,0]<230))[...,None];z=z*(1-f)+T*f;A=np.maximum(A,neck);return z,A[...,None]
# ---- 整隻袖子（垂手）：設定圖裡肚子鼓起來的地方擋住了袖子內側，手一離開身體就看得到缺口 → 照蓬袖的弧線補完當草圖，給 .11 重畫
INNER=[(265,525.3),(262,537),(258.5,551),(255.5,565),(253.5,580),(252.5,595),(252,610),(251,625),(248.8,640),(245.3,654),(240.4,667),(234,679),(226,690),(217.5,699.5),(212,706.5)]      # 袖子內側（設定圖座標），接在 A_IN 的 y=525 後面
def draft_fur():   # 冬白：被肚子擋住的袖子內側，把旁邊的毛和毛圈鏡射過去補滿（毛圈順著原來的斜度接到邊），給 .11 重畫
    import arm20;from suit20_art import P,poly,OD
    w,c,ox=arm20.sleeves()['a'];z=np.zeros(SHP+(4,),np.float32);z[c[1]:c[1]+w.shape[0],c[0]:c[0]+w.shape[1]]=w;a=z[...,3]/255;q=z[...,:3]/np.maximum(a,.02)[...,None]
    I=cur([(248,545),(243.5,562),(241,574),(239,586),(237.5,598),(236.5,610),(235.5,622),(234.3,634),(232.6,646),(230.5,658),(228,670),(225,682),(221.5,693),(219,702)],90);L=np.array(arm20.A_IN,float);yy,xx=np.mgrid[0:SHP[0],0:SHP[1]].astype(np.float32);y=(yy-85)*.75;xe=((np.interp(y[:,0],L[:,1],L[:,0])-25)*4/3-9)[:,None];d=np.maximum(xx-xe,0)
    sl=np.interp(y[:,0],[520,560,620,660,700],[.55,.5,.5,.45,.3])[:,None];q2=cv2.remap(q,np.where(d>0,xe-d,xx).astype(np.float32),(yy-2*d*sl).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)      # xe：切邊裡面 9 像素；sl：毛圈往右下斜多少
    old=L[(L[:,1]>543)&(L[:,1]<704)];new=poly(SHP,P(np.concatenate([I,old[::-1]-[12,0]]),ox),.7,1.);k=np.clip(d/3,0,1)*((y>543)&(y<704));q=np.where(k[...,None]>0,q*(1-k[...,None])+q2*k[...,None],q);return q,np.maximum(a,new)[...,None]
def draft_sleeve():
    import arm20,shade20;from suit20_art import P,poly,OD
    w,c,ox=arm20.sleeves()['a'];z=np.zeros(SHP+(4,),np.float32);z[c[1]:c[1]+w.shape[0],c[0]:c[0]+w.shape[1]]=w;a=z[...,3]/255;q=z[...,:3]/np.maximum(a,.02)[...,None];I=cur(INNER,90)
    old=[p for p in arm20.A_IN if p[1]>524];new=poly(SHP,P(np.concatenate([I,old[::-1]]),ox),.7,1.5)      # 新的一塊：舊切邊到新弧線
    far=cv2.distanceTransform((poly(SHP,P(np.concatenate([np.array(old),np.array(old[::-1])+[60,0]]),ox),0)<.5).astype(np.uint8),cv2.DIST_L2,5);cloth=((a>.98)&(far>9)&(q.min(-1)>120)).astype(np.float32);z2=shade20.fill(q,cloth);k=np.clip((9-far)/4,0,1)*np.clip((np.arange(SHP[0])[:,None]/4*3-63.75-527)/14,0,1)*np.clip((702-(np.arange(SHP[0])[:,None]*.75-63.75))/8,0,1);k=np.where(new>.02,np.maximum(k,new*(a<.98)),k*(a>.5)).astype(np.float32)[...,None];q=q*(1-k)+z2*k;A=np.maximum(a,new)
    ln=np.zeros((SHP[0]*4,SHP[1]*4),np.uint8);cv2.polylines(ln,[((P(I,ox)+.5)*4*16).round().astype(np.int32)],False,255,10,cv2.LINE_AA,4);ln=cv2.resize(ln,SHP[::-1],interpolation=cv2.INTER_AREA).astype(np.float32)[...,None]/255;q=q*(1-ln)+np.float32([70,34,44])*ln;A=np.maximum(A,ln[...,0]);return q,A[...,None]
# ---- 匯出用：身體層、影子層（suit20.py 呼叫）
sm=lambda v:np.clip(v,0,1)**2*(3-2*np.clip(v,0,1))
def flip(q): return cv2.warpAffine(q,np.float32([[-1,0,2*AXP],[0,1,0]]),SHP[::-1])      # 右邊＝左邊鏡射
def arms(G,ox):   # 袖子的格點 → 遮罩（左手）。垂手的內側照切線：格點的內側是補完的弧線，會壓到肚子
    from suit20_art import poly,P,OD
    if ox==OD: import arm20,rows20;return poly(SHP,P(np.concatenate([G[:,0],G[-1],[G[rows20.KEYS.index('cp'),-1],(212,707)],np.array(arm20.A_IN)[::-1]]),ox))
    return poly(SHP,P(np.concatenate([G[:,0],G[-1],G[::-1,-1]]),ox))
def body_layer():
    """沒有袖子的身體：形狀、側邊、脖子用 torso 那張，胸口、口袋、帽子用垂手底圖的原像素（跟袖子同一張圖，接縫才看不出來）。回傳預乘 BGRA"""
    from suit20_art import key,flow,warp,tone,poly,P,OD,Z,KIT,rimtint,rimfluff;import skin20,rows20
    D,a=key(*KIT['down']);T,b=key(*KIT['body']);D,T=[rimtint(q,al) if KIT['dark'] else rimfluff(KIT[n][0],q,al) if KIT.get('tuft') else q for n,q,al in(('down',D,a),('body',T,b))];AL=arms(rows20.build()[0],OD);AR=flip(AL);A2=np.maximum(AL,AR);da=cv2.distanceTransform((A2<.5).astype(np.uint8),cv2.DIST_L2,5)/Z      # da：離袖子多遠
    neck=pol([(-112,196),(112,196),(97,236),(74,233),(4,313),(0,317),(-4,313),(-74,233),(-97,236)],3.)      # 帽子裡面、脖子、鎖骨
    y=((np.arange(SHP[0])-85)*.75)[:,None];vis=((a>.98)&(b>.98)&(da>8)&(neck<.02)&(y<690)).astype(np.float32);v=flow(T,D,vis,26);q,al=warp(T,v),warp(b,v).clip(0,1);d=tone(q,D,vis);q=(q+d*(1-neck[...,None])).clip(0,255);n=np.hypot(v[...,0],v[...,1])[vis>0]
    print('身體對垂手底圖：位移中位 %.2f 最大 %.2f，對色後剩 %.2f'%(np.median(n),n.max(),np.abs(q-D).max(-1)[vis>0].mean()))
    if 'chest' in KIT:   # 胸口的螢幕和貓：舉手底圖那張跟設定圖一樣，換過來（兩張底圖同一個位置，四周是素布）
        U,_=key(*KIT['up']);U=cv2.warpAffine(U,np.float32([[1,0,0],[0,1,0]]),SHP[::-1]);x0,y0,x1,y1=KIT['chest'];c=hol([(x0,y0),(x1,y0),(x1,y1),(x0,y1)]);m=np.zeros(SHP,np.float32);cv2.fillPoly(m,[c.round().astype(np.int32)],1);rg=cv2.dilate(m,np.ones((9,9)))-m;d=np.median((D-U)[(rg>0)&(D.max(-1)<80)&(U.max(-1)<80)],0);m=cv2.GaussianBlur(m,(0,0),2.5)[...,None];D=D*(1-m)+(U+d)*m;print('胸口換舉手底圖，布色差',d.round(1))
    k=sm((da-8)/22)*(1-neck);k=np.where(A2>.02,0,k).astype(np.float32);o=q*(1-k[...,None])+D*k[...,None];oa=al*(1-k)+a*k
    w=pol([(-60,170),(60,170),(60,240),(0,318),(-60,240)],3.);b_,g_,r_=[cv2.GaussianBlur(o[...,i].astype(np.float32),(0,0),1.2) for i in range(3)];w=w*np.clip((r_-b_-3)/9,0,1)*np.clip((r_-g_-5)/8,0,1)*np.clip((r_-120)/50,0,1);w=cv2.GaussianBlur(w.astype(np.float32),(0,0),1.);o=skin20.skin(o,oa,w=w);yy,xx=np.mgrid[0:SHP[0],0:SHP[1]].astype(np.float32);o=skin20.chin(o,w,1031+(xx-512)/1.4733,597+(yy-506.33)/1.4733).astype(np.float32)
    # 身體側邊的輪廓線：torso 那張畫得比別處粗兩個像素，從外面收掉，跟袖子的線一樣細
    big=cv2.resize(oa.astype(np.float32),None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC);d=cv2.resize(cv2.distanceTransform((big>.5).astype(np.uint8),cv2.DIST_L2,5),SHP[::-1],interpolation=cv2.INTER_AREA)/3;cut=KIT.get('thin',2.)*sm((y-296)/36)*sm((652-y)/14)*(1-sm((AXP-np.abs(np.arange(SHP[1])[None]-AXP)-330)/20));oa=np.where(cut>.02,np.minimum(oa,np.clip(d-cut+.5,0,1)),oa).astype(np.float32)
    if not KIT['js'].get('fold'): n_,l_,s_,_=cv2.connectedComponentsWithStats((oa>.012).astype(np.uint8),connectivity=8);oa=oa*(l_==1+np.argmax(s_[1:,4]))      # 綠底上畫出來的淡淡髒點：跟身體不相連的都清掉
    return np.dstack([o*oa[...,None],oa*255]).clip(0,255).astype(np.float32)
UNDER=[(911,640),(910.6,670),(910,690),(908.8,706),(905.6,716.5),(900.5,727),(893.5,740),(885.5,752.5),(876.5,766),(869.5,779),(863.5,788.5),(858,798)];UNDER_Y=(655,700)      # 舉手設定圖上，腋下那條陰影的右緣（畫布座標，由上到下）；從哪個高度開始漸入
def shades(body,Ag,Bg):
    """sdL/sdR：手垂著時袖子壓在身體旁的影子；suL/suR：手舉起來時腋下的折痕。都直接取底圖上看得到的布"""
    from suit20_art import key,poly,P,OD,OU,KIT,Z,R,SUITN;import shade20
    D,a=key(*KIT['down']);U,b=key(*KIT['up']);ba=body[...,3]/255;AL,BL=arms(Ag,OD),arms(Bg,OU);o={};rel=lambda p:tp(p)
    zl=pol([(-150,290),(-100,290),(-78,380),(-76,520),(-100,640),(-110,712),(-200,712),(-214,600),(-190,520),(-150,420)],0);o['sdL']=shade20.layer(D,OD,AL,np.zeros(SHP,np.float32),zl,ba,a,out=(16,50))
    FOLD=KIT['js'].get('fold');mx,my=hand2body(U,b,None if FOLD else ba);rm=lambda v:cv2.remap(v,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);U2,b2=rm(U),rm(b);arm=np.maximum(BL,rm(BL))
    zu=pol([(-160,300),(-112,318),(-84,400),(-84,520),(-104,620),(-150,652),(-196,652),(-204,580),(-196,470),(-160,400)],0);cv=lambda L:[((x-1031)/.905,316+(y-597)/.905) for x,y in L];st=pol(cv(UNDER+[(840,800),(840,640)]),0) if FOLD else np.zeros(SHP,np.float32);o['suL']=shade20.layer(U2,OU,arm,np.clip(rm(st.astype(np.float32)),0,1),zu,ba,b2,inn=(16,34),out=(22,66),line=66 if FOLD else None)      # st：貼著袖子那條陰影，下面另外畫，這裡不要再換算一份進來
    if KIT['dark']:   # 白毛下襬是身體自己的畫，黑布的影子不能蓋上去
        wh=(body[...,:3].max(-1)>105)&(ba>.9)&((np.arange(SHP[0])[:,None]-85)*.75>600);wh=1-cv2.GaussianBlur(cv2.dilate(cv2.morphologyEx(wh.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8)),np.ones((5,5),np.uint8)).astype(np.float32),(0,0),1.5);o={k_:v*wh[...,None] for k_,v in o.items()}
    if not FOLD: return {**o,'sdR':flip(o['sdL']),'suR':flip(o['suL'])}
    # 貼著袖子內緣那條陰影：袖子位置跟舉手設定圖一樣，直接取設定圖上的（不經過身體變窄的換算），往袖子底下延伸 30 點；身體自己的輪廓線留在上面
    d_=cv2.distanceTransform((BL<.5).astype(np.uint8),cv2.DIST_L2,5)/Z;S_=cv2.warpAffine(rd(R+f'joint/{SHEETS[SUITN][1]}.png').astype(np.float32),np.float32([[1.5661,0,512-512*1.5661],[0,1.5661,506.33-411*1.5661]]),SHP[::-1],flags=cv2.INTER_CUBIC);cl=(pol(cv([(912,650),(935,650),(935,700),(915,715)]),0)>.5)&(d_>8);S_+=np.median((U-S_)[cl],0)      # 高解析底圖這條陰影畫得比設定圖淺，顏色取設定圖（先對過布色）
    ok=((st>.5)&(d_>4.4)&(S_[...,1]>100)&(pol(cv([(866,640),(866,800),(950,800),(950,640)]),0)>.5)).astype(np.float32);C=shade20.fill(S_,ok)
    yy=597+(((np.arange(SHP[0])-85)/Z)-316)*.905;wy=np.clip((yy-UNDER_Y[0])/(UNDER_Y[1]-UNDER_Y[0]),0,1);wy=(wy*wy*(3-2*wy))[:,None];ed=-shade20.dist(ba);m=cv2.GaussianBlur(st.astype(np.float32),(0,0),.8)*wy*np.clip((ed-2.4)/1.4,0,1)*np.clip((cv2.distanceTransform((BL>.5).astype(np.uint8),cv2.DIST_L2,5)/Z<30)+0.,0,1);o['suL']=np.dstack([C*m[...,None],m*255]).astype(np.float32)+o['suL']*(1-m[...,None])
    for n in('sd','su'): o[n+'R']=flip(o[n+'L'])
    return o
# ---- 粉紅像素：設定圖上量的四個角（畫布座標，左上、右上、右下、左下）；顏色取設定圖
LED={'x':991.6,'y':621.9,'w':78.1,'h':28.5,'lh':43.2,'k':.905}      # 掛牌的黑色螢幕；lh＝換算成寬 118.5 時有多高
def box(cx,cy,w,h,a): c,s=np.cos(np.radians(a)),np.sin(np.radians(a));return [(cx+x*c-y*s,cy+x*s+y*c) for x,y in((-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2))]
SHOULDER=[((206,150,237),box(870.9,621.2,5.,11.2,22)),((244,185,249),box(877.2,625.3,5.9,11.2,22))]      # 肩膀斜條上兩顆（右邊鏡射）
POCKET=[((249,204,249),box(936.4,803.6,7.2,8.4,35.6)),((246,178,250),box(929.1,813.9,7.4,8.2,35.6)),((246,176,248),[(920.4,820.2),(926.6,824.4),(920.8,832.8),(914.6,828.8)]),((245,172,244),[(914.6,828.8),(923.7,834.8),(916,846.7),(907.1,839.4)]),((249,198,252),box(906.2,846.2,7.4,8.2,35.6))]      # 口袋左邊飾帶一串，由上到下
SHOULDER_C=([(870,602.9),(875.9,604),(871.2,611.3),(863.7,611.3)],[(878.8,604.5),(885.5,607.1),(880.7,615.1),(873.8,612)])      # 同兩顆在拍手設定圖上的四個角
def clap_pix(S):   # 往胸前彎的時候換成拍手設定圖的位置與斜度
    import pix20;F=pix20.fine(np.array(S['PC']).reshape(S['R'],S['C'],2));ax=2*S['mx']
    for i,t in enumerate(S['trio']):
        for v,p in zip(t,SHOULDER_C): p=np.float64(p);v['cl']=pix20.rigid(F,p if i==0 else np.stack([ax-p[:,0],p[:,1]],1)[[1,0,3,2]],1.,i>0,ax)
def clap_trio(S,k=.7):   # 冬黑袖口上的三格：往胸前彎時那段布變短，整組縮小、跟著布轉，才不會疊在一起；白方框也縮到拍手設定圖的大小
    import pix20;F=pix20.fine(np.array(S['PC']).reshape(S['R'],S['C'],2));ax=2*S['mx'];t=S['trio'][0];r,c,a=[float(np.mean([v[q] for v in t])) for q in('r','k','a')];G=np.mean([np.mean(p,0) for _,p in W_TL],0);u,w=pix20.at(F,r,c-.6),pix20.at(F,r,c+.6);d=np.arctan2(w[1]-u[1],w[0]-u[0])-a;Rt=np.array([[np.cos(d),-np.sin(d)],[np.sin(d),np.cos(d)]]);C1=pix20.at(F,r,c)
    for j,(_,p) in enumerate(W_TL):
        q=C1+k*(np.array(p,float)-G)@Rt.T
        for i in(0,1): S['trio'][i][j]['cl']=pix20.rigid(F,q if i==0 else np.stack([ax-q[:,0],q[:,1]],1)[[1,0,3,2]],1.,i>0,ax)
    S['box']['c']=.8
sh=lambda p:np.stack([(np.asarray(p,float)[...,0]-1031)/.905+409,(np.asarray(p,float)[...,1]-597)/.905+316],-1)      # 畫布 → 舊設定圖座標
def pixels(S,mA,K):
    import pix20;FA=pix20.fine(mA);cells=[c for c,_ in SHOULDER+POCKET];col=lambda c:[round(v/255,3) for v in c];ax=2*(AXP*.75+25);S['px']=len(cells);S['zig']=[]
    S['trio']=[[{'t':k,'c':col(c),**pix20.rigid(FA,sh(p) if i==0 else np.stack([ax-sh(p)[:,0],sh(p)[:,1]],1)[[1,0,3,2]],K,i>0,ax)} for k,(c,p) in enumerate(SHOULDER)] for i in(0,1)]
    S['chest']=[{'t':len(SHOULDER)+k,'c':col(c),'q':[[round(float(v),2) for v in q] for q in p]} for k,(c,p) in enumerate(POCKET)];S['hop']=[-4.6,6.6]      # 跳動時沿著飾帶往下
    return cells
# 冬黑的像素塊、白方框：設定圖 sheetF_black_c 上量的四個角（畫布座標，左上、右上、右下、左下）；p＝粉、c＝青
W_TL=[('p',[(800.3,893.5),(813.8,896.3),(810.7,911),(797,908.2)]),('p',[(785,905.4),(798.5,908),(795.5,922.2),(781.2,919.6)]),('p',[(809,910.8),(822.3,913.5),(819.1,927.5),(805,923.7)])]      # 右袖口上面三顆（上、左、右）
W_TR=[('p',[(1244,896),(1258,893.2),(1261,907.7),(1247.5,911)]),('p',[(1259.8,908.5),(1272.6,905.3),(1276,919.5),(1262,922.3)]),('p',[(1235.3,913.6),(1249.2,911),(1253,923.9),(1238.5,927.5)])]
W_UP=[('c',[(1200.3,695.3),(1208,693),(1211.8,703.2),(1204.2,705.2)]),('p',[(1197,707.3),(1204.6,705.2),(1208.3,713.3),(1200.3,715.8)]),('p',[(1201,716.2),(1215,712.6),(1217.8,721),(1203.3,725)]),('p',[(1211.8,723.8),(1219.5,721),(1224.7,731.3),(1216,734)]),
      ('c',[(1190,717),(1199.5,714.5),(1203,724.5),(1194.2,727.7)]),('c',[(1200,727),(1207.3,724.8),(1211,734.3),(1203.2,736.7)]),('c',[(1210,735),(1218,732.8),(1221.3,743),(1214,745)]),('c',[(1219.8,743.5),(1227.5,741.3),(1230.3,750.7),(1224,753.4)])]      # 左上臂
W_LOW=[('c',[(1226,789),(1235,786.2),(1239.4,796.7),(1230.5,799.3)]),('c',[(1218.7,802.7),(1231,799.2),(1235.5,810.5),(1223,814.5)]),('c',[(1230.3,812),(1241,809),(1245.3,820.3),(1234,823.2)]),('c',[(1236.3,823.5),(1246.7,820.7),(1251,832.3),(1240.6,835)])]      # 左小手臂
W_CH=[('p',[(1113.3,615.7),(1127.4,615.7),(1127.4,630.7),(1113.3,630.7)]),('p',[(1124,627.3),(1137,627.3),(1137.3,641.6),(1124,641.6)]),('c',[(1112.2,640.7),(1126.2,640.7),(1126.4,655.5),(1112.2,655.5)])]      # 胸口
W_BOX=dict(A=(828.9,822.9),B=(805.6,705.2),sA=(33.7,33.),sB=(31.4,29.1),tA=15.3,tB=-4.4)      # 右小手臂的白方框：垂手、舉手的中心、寬高、斜幾度
isheet=lambda p:np.stack([(np.asarray(p,float)[...,0]-C0)/SF+FX,(np.asarray(p,float)[...,1]-597)/SF+FY],-1)      # 畫布 → 設定圖像素
def winter_pixels(S,mA,mB,find,save):
    import pix20;K=.905;FA,FB=pix20.fine(mA),pix20.fine(mB);ax=2*(AXP*.75+25);pc=lambda c:[1,.51,.98] if c=='p' else [.14,.93,1];im=rd(R+f"joint/{SHEETS['black'][0]}.png").astype(np.float32);cells=W_TL+W_TR+W_UP+W_LOW+W_CH;S['px']=len(cells)
    S['trio']=[[{'t':k+3*i,'c':pc(c),**pix20.rigid(FA,sh(p),K,i>0,ax)} for k,(c,p) in enumerate(g)] for i,g in enumerate((W_TL,W_TR))];S['zig']=[{'t':6+k,'c':pc(c),**pix20.rigid(FA,sh(p),K,True,ax)} for k,(c,p) in enumerate(W_UP+W_LOW)];rk=sorted(range(len(S['zig'])),key=lambda k:abs(S['zig'][k]['r']-8.5))
    for k,v in enumerate(S['zig']): v['low']=int(v['r']>7.2);v['o']=rk.index(k);v['h']={7:.35,8:.45}.get(k,1)      # low：蓋到小手臂那張圖的，等小手臂畫完再畫；o：舉手時從手肘那端開始消失
    S['chest']=[{'t':6+len(W_UP+W_LOW)+k,'c':pc(c),'q':[[round(float(v),2) for v in q] for q in p]} for k,(c,p) in enumerate(W_CH)]
    CE,IN=pix20.CELL,pix20.IN;o=np.zeros((CE,CE*len(cells),4),np.float32);g=(CE-IN)//2
    for i,(_,p) in enumerate(cells): p=isheet(p);c=p.mean(0);p=c+(p-c)*.86;M=cv2.getPerspectiveTransform(np.float32([[0,0],[IN,0],[IN,IN],[0,IN]])-.5,p.astype(np.float32));o[g:g+IN,i*CE+g:i*CE+g+IN,:3]=cv2.warpPerspective(im,M,(IN,IN),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE);o[g:g+IN,i*CE+g:i*CE+g+IN,3]=255
    save('px',o,[0,0,len(cells),1])
    # 白方框：從設定圖轉正取下來（黑布當透明），貼的時候照布的橫線方向轉
    B=W_BOX;w=44.;n=3;t=np.radians(B['tA']);u=(np.arange(int(w*n))+.5)/n-w/2;xx,yy=np.meshgrid(u,u);q=isheet(np.stack([B['A'][0]+xx*np.cos(t)-yy*np.sin(t),B['A'][1]+xx*np.sin(t)+yy*np.cos(t)],-1)).astype(np.float32);z=cv2.remap(im,q[...,0],q[...,1],cv2.INTER_CUBIC);cl=np.median(z[:6].reshape(-1,3),0);al=np.clip((z.min(-1)-78)/(205-78),0,1);co=np.clip((z-(1-al)[...,None]*cl)/np.maximum(al,.15)[...,None],0,255);save('box',np.dstack([co*al[...,None],al*255]),[-w/2,-w/2,w,w])
    bu=(1132+(B['B'][0]-1031)/K,316+(B['B'][1]-597)/K);a,b=find(mA,sh(B['A'])),find(mB,bu);an=lambda F,v:np.arctan2(*(pix20.at(F,v[0],v[1]+.6)-pix20.at(F,v[0],v[1]-.6))[::-1]);aA=np.radians(B['tA'])-an(FA,a);aB=np.radians(B['tB'])-an(FB,b);aB=aA+((aB-aA+np.pi/2)%np.pi-np.pi/2)      # 方框轉半圈看起來一樣：取最近的角度
    S['box']={'A':a,'B':b,'w':w,'h':w,'a':[round(float(aA),4),round(float(aB),4)],'g':[round(B['sB'][i]/B['sA'][i],4) for i in(0,1)]};print('方框',S['box'])
WCELL=128      # 手錶貼圖每格多大
def watch_art():   # 兩格：正面（去掉外框線）、側面（左右兩側淺一點、上下兩側深一點）。厚度由畫面程式把側面那格一層層疊出來
    q=rd(R+KIT['watch']['img']+'.png').astype(np.float32);x0,y0,x1,y1=KIT['watch']['box'];q=cv2.resize(q[y0:y1,x0:x1],(WCELL*4,WCELL*4),interpolation=cv2.INTER_AREA);N=WCELL*4;r=int(N*.142);m=np.zeros((N,N),np.uint8)
    for e in(0,1): cv2.rectangle(m,(r*e+2,r*(1-e)+2),(N-3-r*e,N-3-r*(1-e)),255,-1)
    for a in(r+2,N-3-r):
        for b in(r+2,N-3-r): cv2.circle(m,(a,b),r,255,-1,cv2.LINE_AA)
    yy,xx=np.mgrid[:N,:N]/(N-1.)-.5;sc=((q[...,0]>190)&(q[...,2]<130)).astype(np.float32);sc=cv2.GaussianBlur(sc,(0,0),2)[...,None]      # 螢幕換成設定圖的色：中間亮、靠邊深一點
    e_=np.clip(np.maximum(abs(xx),abs(yy))/.36,0,1)[...,None]**4;q=q*(1-sc)+(np.float32([240,238,140])*(1-e_)+np.float32([226,214,92])*e_)*sc
    dk=(sc[...,0]>.5).astype(np.uint8);g1=cv2.GaussianBlur(cv2.dilate(dk,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(37,37))).astype(np.float32),(0,0),1.5)[...,None]*(1-sc);q=q*(1-g1)+np.float32([112,66,58])*g1      # 螢幕外圈的深色框
    di=cv2.distanceTransform(m,cv2.DIST_L2,5);rg=np.clip((17-di)/5,0,1)*(.55+.45*np.clip((yy-xx)*2.2+.35,0,1));q=q*(1-rg[...,None])+np.float32([226,206,212])*rg[...,None]      # 正面邊緣一圈亮邊，靠側面那兩邊比較亮
    lo,hi=np.float32([126,78,90]),np.float32([146,102,113]);k=np.clip((abs(xx)-abs(yy))/.03*.5+.5,0,1)[...,None];side=lo*(1-k)+hi*k;al=m[...,None]/255.
    o=np.concatenate([np.dstack([c*al,al*255]) for c in(q,side)],1).astype(np.float32);return cv2.resize(o,(WCELL*2,WCELL),interpolation=cv2.INTER_AREA)
def watch(S):   # 垂手、拍手兩張設定圖上正面的四個角（左上起順時針：靠身體的袖子側、外緣的袖子側、外緣的手側、靠身體的手側）→ 存成跟袖口中心的相對位置，袖口怎麼轉它就怎麼跟
    W=KIT['watch'];I={k:i for i,k in enumerate(S['keys'])};o={'r':round((I['cp']+I['rim'])/2,3)}
    for n,g in(('A','PA'),('C','PC')):
        P=np.array(S[g]).reshape(S['R'],S['C'],2)[[I['cp'],I['rim']]].mean(0);P[:,0]=2*S['mx']-P[:,0];e=P[4]-P[6];e/=np.hypot(*e);f=np.array([-e[1],e[0]]);L=lambda v:[round(float(v@e),3),round(float(v@f),3)]
        q=np.float64(W[n]);o[n]={'c':L(q.mean(0)-P[5]),'x':L((q[1]-q[0]+q[2]-q[3])/2),'y':L((q[3]-q[0]+q[2]-q[1])/2),'v':L(np.float64(W[n+'v']))}
    o['half']=round(float(np.hypot(*(P[1]-P[9]))/2),2);return o
def atlas(cells):   # 每格一塊素色，跟設定圖一樣左上亮、右下深一點
    n=32;o=np.zeros((n,n*len(cells),4),np.float32);y,x=np.mgrid[0:n,0:n];g=(1.03-.05*(x+y)/(2*n))[...,None]
    for i,c in enumerate(cells): o[2:-2,i*n+2:i*n+n-2,:3]=(np.float32(c[::-1])*g)[2:-2,2:-2];o[2:-2,i*n+2:i*n+n-2,3]=255
    return o.clip(0,255)
if __name__=='__main__':
    n=os.environ.get('SUITN','plain')
    for k,f in zip(('rest','wave'),SHEETS[n]): has(R+f'joint/{f}.png') and cv2.imwrite(R+f'joint/ref22_{k}_{n}.png',hole(rd(R+f'joint/{f}.png')).clip(0,255).astype(np.uint8));print('ref22_%s_%s'%(k,n))
    if 'draft' in sys.argv:
        z,A=draft() if n=='plain' else draft_winter(n);G=np.float32([0,255,0]);o=(z*A+G*(1-A)).clip(0,255);cv2.imwrite(R+f'joint/ref22_body_{n}.png',o.astype(np.uint8));print('草圖')
    if 'sleeve' in sys.argv:
        z,A=draft_sleeve() if n=='plain' else draft_fur();G=np.float32([0,255,0]);cv2.imwrite(R+f'joint/ref22_sleeve_{n}.png',(z*A+G*(1-A)).clip(0,255).astype(np.uint8));print('袖子草圖')
