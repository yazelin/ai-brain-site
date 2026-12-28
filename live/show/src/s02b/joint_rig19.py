"""第十六版：身體拆成空的衣服（torso17，畫到下擺）、背帶包包（bag17，自己一層會晃）、左右上手臂；手改修長（slim）；左右手各自獨立；包包貓臉由程式畫。第十五版：同一隻手臂共用上臂與袖子，只換手形（揮手、靈機一動、比讚、OK、說話）。第十四版：照整件衣服設定圖 sheet_black_a；像素塊由程式畫。上一版說明：照原本抬手圖，上臂往外開、1 圈白毛，小手臂 2 圈＋像素＋方框。三層。完整的側身 → 整隻上臂（原本垂手的位置，輪廓完整）→ 帽子。上臂從頭到尾同一張，只繞肩膀轉幾度；小手臂繞手肘轉。冬黑揮手。"""
import re,json,sys,os
HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE);old=open('joint_rig.py').read();LJ=HERE+'/lab.js'
src=open('body_rig.py').read();cut=re.search(r"\n(if __name__|with .*Pool|jobs? *=|TODO *=)",src).start();sys.argv=['x','black'];exec(src[:cut])
R='/home/ct/ai-brain-site-xmas/live/show/src/s02b/';A6=json.load(open(OUT+'/assets.json'))
exec(old[old.index('def keyblue'):old.index('gen=keyblue')])
full=lambda M:np.vstack([M,[0,0,1.]])
raw=key(cv2.imread(R+'../s02w/body_D.png'));body=canvas('body_black');M,n=fit(raw,body)
pm=lambda z:np.dstack([z[...,:3]*(z[...,3:]/255.),z[...,3]]).astype(np.float32)
def un(c): a=c[...,3:];return np.dstack([np.clip(c[...,:3]*255/np.maximum(a,1),0,255),a.clip(0,255)]).astype(np.uint8)
save_=[]
def save(nm,z,Z=1):
    ys,xs=np.nonzero(z[...,3]>4);x0,y0=max(0,xs.min()-2),max(0,ys.min()-2);q=bleed(z[y0:ys.max()+3,x0:xs.max()+3]);cv2.imwrite(f'{OUT}/{nm}.webp',q,[cv2.IMWRITE_WEBP_QUALITY,101]);A6['img'][nm]=nm+'.webp';A6['at'][nm]=[round(v/Z,3) for v in (int(x0),int(y0),q.shape[1],q.shape[0])]
save('wh_wave_black',body);ZB=1.25;tw=np.zeros((int(body.shape[0]*ZB),int(body.shape[1]*ZB),4),np.float32)
cb=key(cv2.imread(R+'joint/bodyclean_black_a.png'));Mc,nc=fit(cb,raw);print('乾淨身體對位',nc)
b0=cv2.resize(pm(body),(tw.shape[1],tw.shape[0]),interpolation=cv2.INTER_CUBIC).clip(0,255)
def mask(p,sg):
    m=np.zeros(tw.shape[:2],np.uint8);cv2.fillPoly(m,[(np.float32(p)*ZB*8).astype(np.int32)],255,cv2.LINE_AA,3);return cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),sg*ZB)[...,None]
bz=cv2.warpAffine(cv2.GaussianBlur(pm(cb),(0,0),.45),(np.diag([ZB,ZB,1.])@full(M)@full(Mc))[:2].astype(np.float32),(tw.shape[1],tw.shape[0]),flags=cv2.INTER_CUBIC).clip(0,255)
HOOD_=[[904,553.5],[893,549.5],[880,553.5],[868,565],[854,589],[838,600],[828,560]]
sc_=mask([[990,593],[1101,593],[1101,639],[990,639]],.8);bz=bz*(1-sc_)+b0*sc_
al=(b0[...,3]>128).astype(np.uint8);eg=cv2.distanceTransform(al,cv2.DIST_L2,5);eg=np.clip(1-(eg-5)/3,0,1)[...,None];hd=mask([[760,440],[1400,440],[1400,520],[1230,575],[1170,560],[1046,620],[935,566]]+HOOD_[::1]+[[760,600]],2)
ke=np.maximum(eg*(1-mask([[1196,628],[1222,628],[1242,664],[1216,664]],1.5)),hd);bz=bz*(1-ke)+b0*ke   # 外緣和帽子沿用原本的（已去綠邊）
cc=bz.copy();cc[...,1]=np.minimum(cc[...,1],np.maximum(cc[...,0],cc[...,2]));bz=bz*(1-eg)+cc*eg   # 螢幕用原本的空螢幕，字由程式畫
HOOD=[[904,553.5],[893,549.5],[880,553.5],[868,565],[854,589],[838,600],[828,560],[830,440]]   # 帽子下緣，照原本身體圖
kO=mask([[1400,440],[1400,760],[965,760],[953,705],[946,680],[941,652],[938,634],[930,616],[923,603],[919,588],[912,571]]+HOOD,.6)   # 右界走在背帶左緣：原本手臂的邊線不留在胸口
kH=mask([[1400,440],[1400,760],[965,760],[953,705],[946,680],[941,652],[938,634],[930,616],[923,603],[919,588],[912,571],[903,549.5],[890,547],[862,547],[862,440]],.6)   # 最上層只有帽子正面和背帶；帽子左緣在肩膀後面，跟原圖一樣
def gkey(im):   # 綠底反推透明度：細黑邊線不會被吃掉
    q=im.astype(np.float32);g=q[...,1]-np.maximum(q[...,0],q[...,2]);a=1-np.clip((g-8)/(np.percentile(g,95)-14),0,1);a[a<.03]=0
    c=(q-(1-a)[...,None]*np.float32([0,252,0]))/np.maximum(a,.05)[...,None];c=c.clip(0,255);e=cv2.dilate((a<1).astype(np.uint8),np.ones((5,5)))>0;c[...,1]=np.where(e,np.minimum(c[...,1],np.maximum(c[...,0],c[...,2])),c[...,1]);return np.dstack([c,a*255]).astype(np.uint8)
CX=1034.;HT=1100;mir=np.float64([[-1,0,2*CX],[0,1,0],[0,0,1]])
def mk(p,sg):
    m=np.zeros((int(HT*ZB),int(1440*ZB)),np.uint8);cv2.fillPoly(m,[(np.float32(p)*ZB*8).astype(np.int32)],255,cv2.LINE_AA,3);return cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),sg*ZB)[...,None]
W=lambda q,m:cv2.warpAffine(cv2.GaussianBlur(pm(q),(0,0),.45),(np.diag([ZB,ZB,1.])@m)[:2].astype(np.float32),(int(1440*ZB),int(HT*ZB)),flags=cv2.INTER_CUBIC).clip(0,255)
t17=cv2.imread(R+'joint/torso17_black_b.png');up=np.full((1024,1536,3),(0,255,0),np.uint8);up[560:]=t17[:464];Mt,nt=fit(key(up),raw);print('空衣服對位',nt,Mt.round(3).tolist())
Tm=full(M)@full(Mt)@np.float64([[1,0,0],[0,1,560],[0,0,1]]);tt=W(gkey(t17),Tm)
md=lambda z:np.median(z.reshape(-1,3)[z.reshape(-1,3).max(1)<80],0);bx=(slice(int(640*ZB),int(700*ZB)),slice(int(1095*ZB),int(1140*ZB)));sh=md(bz[bx][...,:3])-md(tt[bx][...,:3]);print('空衣服布調',sh.round(1))
l=tt[...,:3].max(2);tt[...,:3]=np.clip(tt[...,:3]+sh*(tt[...,3:]/255)*np.clip((95-l)/35,0,1)[...,None],0,255)
def waist(im):   # 腰身照設定圖 sheetR_black_c 收：每一列量輪廓，胸口圖案（中間 ±82）不動，只收兩側
    h,w=im.shape[:2];ys=np.arange(h)/ZB;al=im[...,3]>128;want=np.interp(ys,[585,620,660,700,750,800,850,900,930,955,975,1100],[0,340,338,336,337,346,363,384,388,378,356,356])
    lo=np.full(h,np.nan);hi=lo.copy()
    for y in range(h):
        x=np.nonzero(al[y])[0]
        if len(x): lo[y],hi[y]=x[0]/ZB,x[-1]/ZB
    ok=~np.isnan(lo);lo=np.interp(np.arange(h),np.flatnonzero(ok),lo[ok]);hi=np.interp(np.arange(h),np.flatnonzero(ok),hi[ok]);g=lambda v:cv2.GaussianBlur(v.astype(np.float32).reshape(-1,1),(1,0),1,sigmaY=5*ZB).ravel() if 0 else np.convolve(np.pad(v,12,'edge'),np.ones(25)/25,'valid')
    lo,hi=g(lo),g(hi);cx=(lo+hi)/2;hf=(hi-lo)/2;k=np.clip((ys-600)/50,0,1);k=k*k*(3-2*k);ht=hf+(np.minimum(want/2,hf)-hf)*k;c=82.
    X=(np.arange(w)/ZB)[None,:].repeat(h,0);d=X-cx[:,None];ad=np.abs(d);f=((hf-c)/np.maximum(ht-c,1))[:,None];src=cx[:,None]+np.sign(d)*np.where(ad<=c,ad,c+(ad-c)*f)
    return cv2.remap(im,(src*ZB).astype(np.float32),np.arange(h,dtype=np.float32)[:,None].repeat(w,1),cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT)
tt=np.clip(waist(tt),0,255)
save('ahL_waveT_black',un(tt),ZB)
kH=mk([[1100,1000],[1100,580],[1133,570],[1160,557.5],[1171,549],[1198,547],[1198,440],[862,440],[862,547],[890,547],[903,549.5],[924,571],[931,588],[935,603],[942,616],[950,634],[953,652],[958,680],[965,705],[977,760],[977,1000]],.6);save('ahL_waveH_black',un(tt*kH),ZB)   # 左界走在背帶正下方，包包晃動時不會露出接線
kR=mk([[1080,440],[1080,586],[1133,570],[1160,557.5],[1171,549],[1198,547],[1198,440]],.6);save('ahL_waveK_black',un(tt*kR),ZB)   # 右肩最上端塞進帽子下緣
bg=W(gkey(cv2.imread(R+'joint/bag17_black_a.png')),full(M)@full(Mc)@np.float64([[1/2.56,0,530],[0,1/2.56,750],[0,0,1]]))
kB=mk([[860,549],[900,550.5],[921,554],[945,563],[1046,600],[1400,600],[1400,1050],[860,1050]],.6);tail=np.maximum(mk([[700,440],[1130,440],[1130,1100],[700,1100]],1),tt[...,3:]/255);save('ahL_waveB_bag_black',un(bg*kB*tail),1.25)
cloth=np.median(body[640:700,930:960,:3].reshape(-1,3),0);ref=cv2.imread(R+'joint/ref_arm_wave_black.png')[700:1300].reshape(-1,3).astype(np.float32);dark=np.median(ref[ref.max(1)<75],0)
def part(f,Mp,Z=1.25):
    f0=.242/np.hypot(Mp[0,0],Mp[1,0]);ko=max(3,int(round(9*f0))|1)   # 修毛邊的寬度照圖的比例算
    g=keyblue(cv2.imread(R+f));q=g[...,:3].astype(np.float32);l=q.max(2);dk=np.clip((95-l)/35,0,1)[...,None];p=q[(g[...,3]>250)&(l<75)];s=dark-np.median(p,0);print(f,'黑布調',s.round(1));q=q+s*dk*np.clip(l/50,0,1)[...,None]
    op=(g[...,3]>20).astype(np.uint8);dp=cv2.distanceTransform(op,cv2.DIST_L2,5);fur=cv2.morphologyEx(((q.min(2)>205)&(q[...,0]>=q[...,2]-4)&(dp>5*f0)).astype(np.uint8),cv2.MORPH_OPEN,np.ones((ko,ko)))   # 白毛外緣褐點
    _,lb=cv2.distanceTransformWithLabels(1-fur,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);d=cv2.distanceTransform(1-fur,cv2.DIST_L2,5);ys,xs=np.nonzero(fur);lt=np.zeros((lb.max()+1,3),np.float32);lt[lb[ys,xs]]=q[ys,xs]*.965
    rim=(op>0)&(dp<10*f0)&(d<11*f0)&(q.max(2)<225)&(np.arange(q.shape[0])[:,None]>(520 if 'hole' in f else 0));w=cv2.GaussianBlur(rim.astype(np.float32),(0,0),.8)[...,None];q=q*(1-w)+lt[lb]*w
    sc=np.hypot(Mp[0,0],Mp[1,0])*Z;p_=cv2.GaussianBlur(pm(np.dstack([q.clip(0,255),g[...,3]])),(0,0),.42/sc*.9);return un(cv2.warpAffine(p_,(np.diag([Z,Z,1.])@Mp)[:2].astype(np.float32),(int(1440*Z),int(920*Z)),flags=cv2.INTER_CUBIC)),Z
Mg=np.float64([[383/1024,0,275],[0,574/1536,500],[0,0,1]]);Mf=full(cv2.invertAffineTransform(cv2.invertAffineTransform(M[:2])))@Mg if 0 else np.float64([[0.647,-0.002,530.03],[0.002,0.647,58.496],[0,0,1]])@Mg
Mr=mir@Mf@np.float64([[-1,0,1023],[0,1,0],[0,0,1]])
SL={'wave':'fore_black_c','waveB':'rise0_black_a','waveD':'rise1b_black_a','waveE':'rise1a_black_a','waveF':'ease_black_b','waveG':'down1_black_b','jone':'one_black_a','jthumb':'thumb_black_a','jokside':'okside_black_a','jtalk':'talk_black_b','jfist':'fist_black_a'}
for nm,f in SL.items(): a,Z=part(f'hole_slim_{f}.png',Mf);save(f'ahL_{nm}_black',a,Z)
SR={'waveB':'slimR_rise0_black_a','waveE':'slimR_rise1a_black_a','waveF':'slimR_ease_black_a','waveG':'slimR_down1_black_a','jone':'slimR_one_black_a','jtalk':'slimR_talk_black_a','jfist':'slimR_fist_black_a','jpeace':'slimR_peace_black_a','wave':'foreR_plain_black_b'}
for nm,f in SR.items(): a,Z=part(f'hole_{f}.png',Mr);save(f'ahR_{nm}_black',a,Z)
Mu=np.float64([[.415,0,524.5],[0,.415,427],[0,0,1]])
for k,m in (('L',Mu),('R',mir@Mu)):
    a,Z=part('joint/upper13_black_b.png',m);save(f'ah{k}_waveU_black',a,Z)
    yy,xx=np.mgrid[0:a.shape[0],0:a.shape[1]]/Z;ux=xx if k=='L' else 2*CX-xx;vv=(ux-895)*-.519+(yy-575)*.855;e=a.astype(np.float32);e[...,3]*=np.clip((vv-88)/6,0,1)*np.clip((158-vv)/26,0,1);save(f'ah{k}_waveV_black',e.astype(np.uint8),Z)
    xx=xx if k=='L' else 2*CX-xx;sa=cv2.GaussianBlur(a[...,3].astype(np.float32)/255,(0,0),3.2*Z);sa=np.clip(sa*2.6,0,1)*np.clip((573-yy)/12,0,1)*np.clip((912-xx)/8,0,1)
    save(f'ah{k}_waveS_black',np.dstack([np.full(sa.shape,38),np.full(sa.shape,14),np.full(sa.shape,20),sa*225]).astype(np.uint8),Z)
t=np.zeros((720,1440,4),np.uint8);t[500:504,900:904,3]=5;save('afL_wave_black',t)
pt=lambda x,y:(Mf@[x,y,1])[:2].round(1).tolist();E,W,T=pt(384,1170),pt(500,600),pt(450,330);print('小手臂手肘',E,'手腕',W)
json.dump(A6,open(OUT+'/assets.json','w'),ensure_ascii=False)
L=open(LJ).read()
def rep(x,y):
    global L
    assert L.count(x)==1,x[:60];L=L.replace(x,y)
rep("function handMove(q) {\n","""// 第六版（12-28 照動作參考逐格量）：上臂繞肩往外抬、手肘跟著出來，小手臂再繞手肘轉；角度單位是度，時間是 1/24 秒
const WAVE = { E: %s, W: %s, T: %s, P: [895, 575], L: 283, K: 1.08,
  u: [[0, 0], [4, 4], [7, 9], [9, 14], [11, 20], [13, 25], [15, 28], [18, 26], [22, 24]],
  f: [[0, -167], [2, -139], [3, -114], [4, -97], [5, -80], [6, -61], [7, -42], [8, -26], [9, -14], [10, -4], [11, 4], [12, 11], [13, 17], [14, 21], [15, 22], [16, 21], [18, 15], [20, 7], [22, 1]],
  du: [[0, 24], [3, 21], [6, 14], [8, 9], [11, 4], [13, 0]], df: [[0, 8], [2, 3], [4, -6], [6, -18], [8, -31], [10, -50], [11, -65], [12, -80], [13, -97], [15, -126], [18, -167]] };
const track = (K, x) => { let i = 0; while (i < K.length - 2 && x > K[i + 1][0]) i++; const v = (j) => K[Math.max(0, Math.min(K.length - 1, j))], a = v(i), b = v(i + 1), k = clamp((x - a[0]) / (b[0] - a[0])), s = (p, q) => (q[1] - p[1]) / Math.max(1e-6, q[0] - p[0]), h = b[0] - a[0], m0 = i ? s(v(i - 1), b) * h : 0, m1 = i < K.length - 2 ? s(a, v(i + 2)) * h : 0, k2 = k * k, k3 = k2 * k; return a[1] * (2 * k3 - 3 * k2 + 1) + m0 * (k3 - 2 * k2 + k) + b[1] * (3 * k2 - 2 * k3) + m1 * (k3 - k2); };
const CX2 = 2068, mirX = (x) => CX2 - x, mirP = (p) => [CX2 - p[0], p[1]];   // 右手＝左手的動作左右鏡射
const JOINT = [new Set(['wave', 'one', 'thumb', 'okside', 'talk', 'cheer', 'palms']), new Set(['one', 'talk', 'ganba', 'peace', 'cheer', 'palms'])];    // 冬黑左右手：上臂、袖子共用，只換手形
const SHAPE = { wave: 'wave', palms: 'wave', cheer: 'jfist', ganba: 'jfist' };
const HOLD = {                                                     // 舉好以後的動作：f 小手臂角度、u 上臂多抬一點、h 手腕
  wave: (t) => ({ f: 8 + 9 * Math.sin((t - 0.86) * -7.2) }),
  one: (t) => ({ f: 5 + 3 * Math.sin(t * 4.4), u: 1.5 * Math.max(0, Math.sin(t * 4.4)), h: 3 * Math.sin(t * 4.4 - 0.8) }),
  thumb: (t) => { const p = Math.abs(Math.sin(t * 3.6)); return { f: 8 - 6 * p, u: 3 * p, h: 5 * p }; },
  okside: (t) => ({ f: 6 + 3 * Math.sin(t * 3), h: 4 * Math.sin(t * 3 - 0.8) }),
  ganba: (t) => { const p = Math.max(0, Math.sin(t * 6)); return { f: 10 - 12 * p, u: 3 * p, h: -4 * p }; },
  cheer: (t) => { const p = Math.abs(Math.sin(t * 6)); return { f: 8 - 13 * p, u: 3 * p, h: -4 * p }; },
  palms: (t) => ({ f: 7 + 6 * Math.sin(t * 17), h: 7 * Math.sin(t * 17 - 0.9) }),
  peace: (t) => ({ f: 7 + 3 * Math.sin(t * 3.2), h: 5 * Math.sin(t * 3.2 - 0.7) }),
  talk: (t) => ({ f: 1 + 2.5 * Math.sin(t * 2.3) - 9 * RB.beat, u: 2 * RB.beat, h: 5 * RB.beat + 3 * Math.sin(t * 2.3 - 0.8) }) };
const WORD = { wave: '^_^', one: '!!', okside: 'OK', thumb: 'GG', talk: 'bars', ganba: 'GO', cheer: 'YAY', palms: '?!', peace: '♥♥' };   // 袖口像素排什麼；S.cuff 可以蓋過
function waveNow(m) {                                              // 每格算一次；換手勢、放下途中又抬起時，從現在的角度接過去
  if (m.w && m.wt === S.t) return m.w; const n = wavePure(m), key = (m.r0 || 0) + '|' + m.want + '|' + m.T?.use;
  if (m.w && S.t - m.wt > 0 && S.t - m.wt < 0.3 && m.key !== key) m.off = { t: S.t, u: m.w.u - n.u, f: m.w.f - n.f, h: m.w.h - n.h }; else if (!(S.t - m.wt < 0.3)) m.off = null;
  if (m.off) { const c = 1 - smooth((S.t - m.off.t) / 0.3); n.u += m.off.u * c; n.f += m.off.f * c; n.h += m.off.h * c; }
  m.key = key; m.wt = S.t; return (m.w = n);
}
function wavePure(m) {
  const G = WAVE, at = (t, d) => {
    const x = t * 24, H = (HOLD[m.T?.use] || HOLD.wave)(t), sw = H.f, on = smooth((t - 0.66) / 0.24); let u = track(G.u, x) + on * (H.u || 0), f = track(G.f, x) * (1 - on) + sw * on;
    if (d >= 0) { const y = d * 28, w = smooth(y / 5); u = u * (1 - w) + track(G.du, y) * w; f = f * (1 - w) + track(G.df, y) * w; }
    return [u, f]; };
  const use = m.T?.use || 'wave', t = Math.max(0, S.t - (m.r0 ?? m.t0)), d = m.want ? -1 : Math.max(0, S.t - m.d0), [u, f] = at(t, d), g = at(Math.max(0, t - 0.06), d < 0 ? -1 : Math.max(0, d - 0.06))[1];
  const soft = S.armDeg != null || use !== 'wave' ? 0 : smooth((t - 0.6) / 0.3) * (d < 0 ? 1 : 1 - smooth(d / 0.2)), ph = (t - 0.86) * -7.2; return { u, tip: soft * 6 * Math.sin(ph + 1.7), f: S.armDeg ?? f, h: S.armDeg != null ? 0 : Math.max(-20, Math.min(18, (g - f) * 0.55)) + soft * 8 * Math.sin(ph + 0.9) + (use === 'wave' ? 0 : (HOLD[use](t).h || 0) * smooth((t - 0.6) / 0.3) * (d < 0 ? 1 : 1 - smooth(d / 0.2))), hand: m.old && m.k > 0.2 && m.k < 0.7 ? 'E' : d < 0 ? (t < 0.33 ? 'B' : t < 0.4 ? 'D' : t < 0.47 ? 'E' : '') : d < 0.05 ? '' : d < 0.11 ? 'E' : d < 0.18 ? 'F' : 'G' };
}
const SLIM = 0.13;                                                 // 袖子照設定圖的寬度收（12-28 量過：原本比設定圖寬一成多）
const DROP = 18;                                                   // 垂手時手臂沒有往前縮短，手肘比舉手時低一點
const armTurn = (x, y, c, a) => { const s = Math.sin(a), k = Math.cos(a), dx = x - c[0], dy = y - c[1]; return [c[0] + dx * k - dy * s, c[1] + dx * s + dy * k]; };
const IN = 13, LONG = 0, OUT = 2, ELBOW = [828, 705], FELB = [795, 682], AX = [-0.519, 0.855];   // 圖＝抬手的樣子（手肘往外、朝前所以看起來短）；垂手＝同一張往身體收 7 度、毛帶以下伸長
const armQ = (up, x, y) => { const G = WAVE, dn = 1 - up, v = (x - G.P[0]) * AX[0] + (y - G.P[1]) * AX[1], p = (y - G.P[1]) * -AX[0] + (x - G.P[0]) * AX[1], e = 18 * dn * smooth((v - 2) / 48), c = (5 + 6 * smooth(v / 70) - p) * (SLIM * smooth((v - 15) / 40) + 0.12 * dn * smooth((v - 85) / 55)), q = armTurn(x + AX[0] * e + AX[1] * c, y + AX[1] * e - AX[0] * c, G.P, (OUT * up - IN * dn) * Math.PI / 180); return q; };
const armMove = (up, i = 0) => (x, y) => { const q = i ? mirP(armQ(up, mirX(x), y)) : armQ(up, x, y); return bodyMove(q[0], q[1]); };
// 背帶包包自己一層。包包是硬的：整塊只會平移、轉動，不會變形；掛在扣環（BPIN）上擺。會彎的只有背帶和右邊繞到背後的那段帶子
const BPIN = [1024, 733], BREST = 1.5 * Math.PI / 180;             // BREST：照核可的設定圖 sheetR_black_c 放平一點
function bagPose() {
  if (BPIN.t === S.t && BPIN.o === RB.bag) return BPIN.v; BPIN.t = S.t; BPIN.o = RB.bag;
  const h = S.hop, at = (x, y) => body(...torso(x, y)), p = at(...BPIN); S.hop = -9; const u = at(960, 640), v = at(1090, 640); S.hop = h;
  const ax = v[0] - u[0], ay = v[1] - u[1], z = Math.hypot(ax, ay) / 130, a = Math.atan2(ay, ax) + BREST + cap6(RB.bag, 7) * 0.0085 + 0.006 * Math.sin(S.t * 1.3);
  return (BPIN.v = [p[0] + cap6(RB.strap * 1.5, 7) + cap6(RB.bag * 0.6, 4), p[1] + cap6(RB.bagy || 0, 6), Math.cos(a) * z, Math.sin(a) * z]);
}
// 沿背帶量的位置 v；每段 [起, 迄, 中心x, 中心y, 晃動比例]：扣具、粉、藍、青。段內是硬的，只有段與段之間的布會彎
const BSEG = [[950, 980, 942, 599, 0.25], [1001.5, 1030.5, 964.8, 645.6, 0.55], [1031.5, 1062.5, 978, 671, 0.72], [1063.5, 1089, 992.3, 696.8, 0.88]], BEND = [1015, 723], bagV = (x, y) => 0.46 * x + 0.888 * y;
const rigid = (q, x, y) => { const dx = x - q.c[0], dy = y - q.c[1]; return [q.p[0] + dx * q.k - dy * q.s, q.p[1] + dx * q.s + dy * q.k]; };
function strapPose() {
  const b = bagPose(); if (BSEG.b === b) return BSEG.v; BSEG.b = b; const z = Math.hypot(b[2], b[3]), at = (x, y) => body(...torso(x, y)), bag = { c: BPIN, p: [b[0], b[1]], k: b[2], s: b[3] }, pin = at(...BPIN), sw = [b[0] - pin[0], b[1] - pin[1]];
  const C = [[925, 565], ...BSEG.map((g) => [g[2], g[3]]), BEND], M = [at(925, 565), ...BSEG.map((g) => { const q = at(g[2], g[3]); return [q[0] + sw[0] * g[4], q[1] + sw[1] * g[4]]; }), rigid(bag, ...BEND)];
  const seg = BSEG.map((g, i) => { const a = Math.atan2(M[i + 2][1] - M[i][1], M[i + 2][0] - M[i][0]) - Math.atan2(C[i + 2][1] - C[i][1], C[i + 2][0] - C[i][0]); return { a: g[0], b: g[1], c: C[i + 1], p: M[i + 1], k: Math.cos(a) * z, s: Math.sin(a) * z }; });
  return (BSEG.v = { seg, bag });
}
function bagMove(x, y) {
  const { seg, bag } = strapPose(), v = bagV(x, y), mix = (a, b, w) => [a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w], cloth = () => body(...torso(x, y));
  if (x > 1035 || v >= 1103) { const w = smooth((x - 1181) / 26), R = rigid(bag, x, y); return w > 0 ? mix(R, cloth(), w) : R; }
  let lo = null, a0 = 915; for (const q of [...seg, { ...bag, a: 1103, b: 9999 }]) { if (v < q.a) { const w = clamp((v - a0) / (q.a - a0)); return mix(lo ? rigid(lo, x, y) : cloth(), rigid(q, x, y), w); } if (v <= q.b) return rigid(q, x, y); lo = q; a0 = q.b; }
}
function waveBody(a, look) {                                       // 上臂從頭到尾同一張圖、同一組網格；左右手各自獨立
  const q = [a.find((v) => v.i === 0), a.find((v) => v.i === 1)], up = q.map((v) => (v ? waveNow(v.m).u / 24 : 0)), o = { n: 44, m: 36, ...look }, d = (n, move) => draw(TEX[n], A.at[n], { move, ...o });
  d('ahL_waveT_black', bodyMove); d('ahL_waveS_black', armMove(up[0])); d('ahL_waveU_black', armMove(up[0])); clothPix('arm', armMove(up[0]), look, 0, 1 - pixGo(up[0])); if (!q[0]) restFore(0, look); d('ahL_waveH_black', bodyMove); clothPix('chest', bodyMove, look);
  draw(TEX.ahL_waveB_bag_black, A.at.ahL_waveB_bag_black, { move: bagMove, ...look, n: 90, m: 76 }); bagCat(look);
  d('ahR_waveS_black', armMove(up[1], 1)); d('ahR_waveU_black', armMove(up[1], 1)); sleevePix(); clothPix('sleeve', armMove(up[1], 1), look, 0, 1 - pixGo(up[1])); if (!q[1]) restFore(1, look); d('ahL_waveK_black', bodyMove);
}
const RESTW = { u: 0, f: -167, h: 0, tip: 0 };
function restFore(i, look) { const n = i ? 'ahR_wave_black' : 'ahL_wave_black'; draw(TEX[n], A.at[n], { move: foreMove(RESTW, i), n: 44, m: 36, ...look }); foreTop(i, RESTW, look); }
function foreTop(i, w, look) {                                     // 小手臂上面那層：右袖的藍色像素、手肘接縫
  const up = w.u / 24, k = smooth((-w.f - 95) / 45); if (k > 0) { const n = i ? 'ahR_waveV_black' : 'ahL_waveV_black'; draw(TEX[n], A.at[n], { move: armMove(up, i), n: 44, m: 36, ...look, alpha: k }); }
  if (i && k > 0.25) clothPix('sleeve', armMove(up, 1), look, 0, 1 - pixGo(up));
  if (i) clothPix('foreR', foreMove(w, 1), look, 0, 1 - pixGo(up));
}
function sleevePix() {                                             // 右袖像素的座標是照垂手畫的，換算到抬手樣子的圖上（只算一次）
  const G = CPIX.sleeve; if (G.done) return; G.done = true; G.a -= IN * Math.PI / 180;
  G.c = G.c.map(([x, y, s, col], i) => { if (i > 0) { x += 3; y += 37; } let p = [mirX(x), y]; for (let k = 0; k < 30; k++) { const f = armQ(0, p[0], p[1]); p = [p[0] - (f[0] - mirX(x)), p[1] - (f[1] - y)]; } return [mirX(p[0]), p[1], s, col, i < 1 ? 0 : i < 8 ? 1 : 2]; });
}
// 包包上的像素貓：輪廓固定，眼睛和嘴巴照她的狀態換；自己會眨眼、左右看
const BCAT = { at: [1106.5, 748], a: -0.335, s: 4.3, line: ['XX.............XX', 'X.X...........X.X', 'X..XXXXXXXXXXX..X', 'X...............X', 'X...............X', 'X...............X', 'X...............X', 'X...............X', 'X...............X', '.X.............X.', '..XXXXXXXXXXXXX..'],
  eye: { open: ['XX', 'XX', 'XX'], shut: ['..', '..', 'XX'], happy: ['.XX.', 'X..X', '....'], wide: ['XXX', 'X.X', 'XXX'], cry: ['XXX', '.X.', '.X.'], angryL: ['X..', 'XX.', 'XXX'], angryR: ['..X', '.XX', 'XXX'], love: ['X.X', 'XXX', '.X.'], star: ['.X.', 'XXX', '.X.'] },
  mouth: { flat: ['XXX'], w: ['X.X.X', '.X.X.'], open: ['XXX', 'XXX'], talk: ['.XX.', '.XX.'], frown: ['.XXX.', 'X...X'] } };
const BCAT_FACE = { smile: ['happy', 'w'], laugh: ['happy', 'open'], happy: ['happy', 'w'], star: ['star', 'open'], love: ['love', 'w'], surprise: ['wide', 'open'], shock: ['wide', 'open'], angry: ['angry', 'frown'], rage: ['angry', 'open'], sad: ['cry', 'frown'], cry: ['cry', 'frown'], worry: ['cry', 'flat'], sleepy: ['shut', 'flat'], smug: ['open', 'w'], focus: ['angry', 'flat'], wry: ['shut', 'w'], holdlaugh: ['happy', 'w'], mischief: ['open', 'w'] };
function bagCat(look) {
  const C = BCAT, want = BCAT_FACE[S.cat] || BCAT_FACE[S.expr || POSE_FACE[S.pose] || ARM_FACE[S.pose]] || (S.gaze === 'happy' ? BCAT_FACE.happy : null) || ['open', 'flat'], t = S.t + 0.35, bl = (t %% 4.3 < 0.13) || (t %% 4.3 > 0.26 && t %% 13 < 0.4 && t %% 4.3 < 0.38), gz = Math.sin(S.t * 0.7) > 0.75 ? 1 : Math.sin(S.t * 0.7) < -0.8 ? -1 : 0;
  let [e, mo] = want; if (e === 'open' && bl) e = 'shut'; if (S.talk && RB.beat > 0.22 && mo !== 'frown') mo = 'talk'; const cells = [], put = (rows, cx, cy, g) => rows.forEach((row, y) => [...row].forEach((v, x) => { if (v === 'X') cells.push([cx - (row.length - 1) / 2 + x, cy + y, g]); }));
  put(C.line, 8, 0, 0); const eg = e === 'open' ? gz : 0; put(C.eye[e === 'angry' ? 'angryL' : e], 4.5 + eg, 4, 1); put(C.eye[e === 'angry' ? 'angryR' : e], 11.5 + eg, 4, 1); put(C.mouth[mo], 8 + eg * 0.5, 7, 1);
  const key = e + mo + eg; if (CPIX.cat.key !== key) { CPIX.cat.key = key; const ca = Math.cos(C.a), sa = Math.sin(C.a); CPIX.cat.c = cells.map(([x, y, g]) => { const dx = (x - 8) * C.s, dy = (y - 5) * C.s; return [C.at[0] + dx * ca - dy * sa, C.at[1] + dx * sa + dy * ca, C.s * 1.06, g ? [1, 1, 1] : [0.84, 0.97, 1], 0]; }); }
  clothPix('cat', bagMove, look, S.talk ? RB.beat * 0.6 : 0);
}
// 衣服上的像素塊由程式畫（12-28 亞澤）：[x, y, 邊長, 顏色]，a＝斜度；會閃、偶爾整格跳開再歸位，揮手時袖口那組亮一下
const CPIX = {
  chest: { hard: 1, a: 0, c: [[1122.5, 600, 8, [1, 0.6, 1]], [1128.8, 608, 7, [0.86, 0.68, 0.96]], [1122, 616, 8, [0.36, 0.84, 1]]] },
  arm: { hard: 1, a: 0.36, c: [[869.4, 583.5, 11, [1, 0.62, 1]], [855.9, 590.4, 11, [1, 0.62, 1]], [873.6, 596.7, 11, [1, 0.62, 1]]] },
  sleeve: { hard: 1, a: -0.27, c: [[1193.3, 600.4, 7.4, [1, 0.5, 0.98]], [1210.4, 635.4, 7.6, [0.57, 0.74, 0.97]], [1207.6, 644, 7.6, [0.74, 0.71, 0.95]], [1211.2, 650.2, 7.6, [0.8, 0.7, 0.96]], [1218.8, 649, 7.6, [0.94, 0.64, 0.98]], [1224.4, 655.4, 7.6, [0.97, 0.63, 0.99]], [1200.4, 653.4, 7.6, [0.35, 0.82, 0.98]], [1208.6, 657.4, 7.6, [0.4, 0.78, 0.95]]] },
  foreR: { hard: 1, a: -0.05, c: [[1279, 642, 7.4, [0.25, 0.88, 0.95]], [1286.4, 634.6, 7.4, [0.2, 0.92, 0.98]], [1286.4, 627, 7.4, [0.25, 0.88, 0.95]], [1293.8, 619.6, 7.4, [0.2, 0.92, 0.98]]] },
  cuff: { a: 0.1, c: [], halo: 0.3 }, cat: { a: -0.28, c: [], halo: 0.1, edge: [0.3, 0.16, 0.62], glow: [0.55, 0.62, 1] } };
// 小手臂的像素排成字：上手臂熄掉第幾格，字就亮第幾段。S.cuff 可以換字
const GLYPH = { '^': ['..X..', '.XXX.', 'XX.XX', 'X...X', '.....'], _: ['...', '...', '...', '...', 'XXX'], H: ['X.X', 'X.X', 'XXX', 'X.X', 'X.X'], I: ['XXX', '.X.', '.X.', '.X.', 'XXX'], B: ['XX.', 'X.X', 'XX.', 'X.X', 'XX.'], Y: ['X.X', 'X.X', '.X.', '.X.', '.X.'], E: ['XXX', 'X..', 'XX.', 'X..', 'XXX'], G: ['XXX', 'X..', 'X.X', 'X.X', 'XXX'], K: ['X.X', 'X.X', 'XX.', 'X.X', 'X.X'], 4: ['X.X', 'X.X', 'XXX', '..X', '..X'], O: ['.XX.', 'X..X', 'X..X', 'X..X', '.XX.'], '?': ['XXX', '..X', '.XX', '...', '.X.'], A: ['.X.', 'X.X', 'XXX', 'X.X', 'X.X'], '♥': ['.X.X.', 'XXXXX', 'XXXXX', '.XXX.', '..X..'], '!': ['XX.', 'XX.', 'XX.', '...', 'XX.'] };
function cuffWord(word, i = 0) {
  const cx = i ? CX2 - 809.5 : 809.5; if (CPIX.cuff.i !== i) CPIX.cuff.word = null; CPIX.cuff.i = i; CPIX.cuff.a = i ? -0.1 : 0.1;
  if (word === 'bars') {                                           // 說話：五條像素跟著聲音高低跳
    const a = CPIX.cuff.a, s = 5.2, c = []; CPIX.cuff.word = null;
    for (let i = 0; i < 5; i++) { const h = 1 + Math.round(clamp(RB.beat * 1.7 * (0.75 + 0.35 * Math.sin(S.t * (9 + i * 2.3) + i * 2.1))) * 3.4); for (let y = 0; y < h; y++) { const dx = (i - 2) * s * 1.55, dy = (2 - y) * s; c.push([cx + dx * Math.cos(a) - dy * Math.sin(a), 584 + dx * Math.sin(a) + dy * Math.cos(a), s * 0.92, [1, 0.6, 1], Math.min(2, Math.floor(i * 0.6))]); } }
    CPIX.cuff.c = c; return;
  }
  if (CPIX.cuff.word === word) return; const wid = [...word].map((ch) => (GLYPH[ch] || ['...'])[0].length), cols = wid.reduce((p, v) => p + v + 1, -1), s = Math.min(4.7, 64 / cols), a = CPIX.cuff.a, c = []; CPIX.cuff.word = word;
  [...word].forEach((ch, k) => (GLYPH[ch] || []).forEach((row, y) => [...row].forEach((v, x) => { if (v !== 'X') return; const q = wid.slice(0, k).reduce((p, v) => p + v + 1, 0) + x, dx = (q - (cols - 1) / 2) * s, dy = (y - 2) * s; c.push([cx + dx * Math.cos(a) - dy * Math.sin(a), 584 + dx * Math.sin(a) + dy * Math.cos(a), s * 0.94, [1, 0.6, 1], Math.min(2, Math.floor((q / cols) * 3))]); })));
  CPIX.cuff.c = c;
}
const pixGo = (up) => clamp((up - 0.45) / 0.4);   // 像素從上手臂跑到小手臂的進度
function clothPix(name, move, look, hot = 0, on = 1, first = 0) {   // on：1 全亮，往 0 一格一格熄；first＝1 時第一格先亮，跟另一組剛好一格換一格
  if (!WHITE) { const c = document.createElement('canvas'); c.width = c.height = 2; const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 2, 2); WHITE = texture(c); }
  const G = CPIX[name], C = Math.cos(G.a), Z = Math.sin(G.a), T = look.tint || [1, 1, 1], n = G.c.length, ph = name.length * 1.7, beat = (S.t + ph) / 3.4, who = Math.floor(beat) %% n, k = (beat %% 1) * 3.4, hop = k < 0.5 ? Math.round(Math.sin((k / 0.5) * Math.PI) * 2) / 2 : 0;
  if (G.edge) G.c.forEach(([x0, y0, s]) => { const e = s * 0.5 + 1.7; draw(WHITE, [x0 - e, y0 - e, e * 2, e * 2], { move: (px, py) => { const dx = px - x0, dy = py - y0; return move(x0 + dx * C - dy * Z, y0 + dx * Z + dy * C); }, n: 1, tint: G.edge.map((v, j) => v * T[j]) }); });
  for (const lit of [1, 0]) G.c.forEach(([x0, y0, s, col], i) => {   // 先畫全部光暈，再畫方塊
    const g = G.c[i][4] ?? i, m = G.c[i][4] == null ? n : 3, ord = first ? g : m - 1 - g, lv = on >= 1 ? 1 : on * m > ord + 0.5 ? 1 : 0; if (!lv) return; const h = i === who && G.c[i][4] == null ? hop * s * 0.6 : 0, dir = i %% 2 ? -1 : 1, x = x0 + C * h * dir, y = y0 + Z * h * dir, tw = 0.98 + 0.05 * Math.sin(S.t * 2.6 + i * 1.9 + ph) + hot * 0.12, b = col.map((v, j) => Math.min(1, v * tw) * T[j]);
    const hard = G.hard && (() => { const o = move(x, y), a = move(x + 6 * C, y + 6 * Z), b = move(x - 6 * C, y - 6 * Z), l = Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, z = Math.min(1.05, l / 12); return [o, ((a[0] - b[0]) / l) * z, ((a[1] - b[1]) / l) * z]; })();   // 方塊永遠是正方形，不跟著布拉長
    const turn = (px, py) => { const dx = px - x, dy = py - y; if (hard) { const [o, c, z] = hard; return [o[0] + dx * c - dy * z, o[1] + dx * z + dy * c]; } return move(x + dx * C - dy * Z, y + dx * Z + dy * C); }, r = s * (1.7 + hot * 0.4) * lv, e = (s / 2) * lv;
    if (lit) draw(haloTex(), [x - r, y - r, r * 2, r * 2], { move: turn, n: 1, additive: true, alpha: (G.halo || 0.8) + 0.15 * Math.sin(S.t * 2.6 + i * 1.9 + ph) + hot * 0.2, tint: col.map((v, j) => G.glow ? G.glow[j] * T[j] : (col[0] > 0.7 ? [1, 0.12, 0.92] : [0, 0.72, 0.9])[j] * T[j]) });
    else draw(WHITE, [x - e, y - e, s, s], { move: turn, n: 1, ...look, tint: b });
  });
}
function foreMove(w, i = 0) {
  const G = WAVE, up = w.u / 24, dn = clamp(1 - up), ex = ELBOW[0] - 0.512 * DROP * dn - 6 * clamp(up), ey = ELBOW[1] + 0.859 * DROP * dn + 9 * clamp(up), J = i ? mirP(armMove(up, 1)(mirX(ex), ey)) : armMove(up)(ex, ey), rest = smooth((-w.f - 70) / 80), a = ((w.f - 10 - 7 * clamp(up)) * Math.PI) / 180, h = (w.h * Math.PI) / 180, bx = G.T[0] - G.W[0], by = G.T[1] - G.W[1], B = Math.hypot(bx, by);
  const go = (x0, y) => { const wide = 1 - 0.3 * rest * smooth((y - 648) / 50), xc = 797 + (665 - y) * 0.17, x = xc + (x0 - xc) * wide * (1 - 0.1 * smooth((y - 520) / 45)), k = smooth((((x - G.W[0]) * bx + (y - G.W[1]) * by) / B + 2) / 26), far = ((x - G.W[0]) * bx + (y - G.W[1]) * by) / B, q = armTurn(x, y, [G.W[0] + bx / B * 45, G.W[1] + by / B * 45], (w.tip * Math.PI / 180) * smooth((far - 30) / 80)), p = armTurn(q[0], q[1], G.W, h * k), r0 = Math.max(0, G.E[1] - 14 - p[1]) * 0.2 * rest, r = armTurn(p[0] + bx / B * r0, p[1] + by / B * r0, FELB, a); return [J[0] + (r[0] - FELB[0]) * G.K, J[1] + (r[1] - FELB[1]) * G.K]; };   // 兩截袖子的圓底中心（ELBOW、FELB）永遠疊在同一點＝手肘
  return i ? (x, y) => mirP(go(mirX(x), y)) : go;
}
const jointWave = (q) => q && JOINT[q.i].has(q.m.T?.use) && (S.outfit || '') === 'black' && TEX.ahL_waveU_black && TEX.body_black;
function jointTex(q) { const h = waveNow(q.m).hand, u = (q.m.old && q.m.k < 0.42 ? q.m.old : q.m.T).use; return 'ah' + q.k + '_' + (h ? 'wave' + (q.i && h === 'D' ? 'E' : h) : SHAPE[u] || 'j' + u) + '_black'; }
function handMove(q) {
  if (jointWave(q)) return foreMove(waveNow(q.m), q.i);
"""%(E,W,T))
rep("if (!a.length) draw(TEX['body' + R.s]","if (jointWave(a[0]) || (!a.length && S.outfit === 'black' && TEX.ahL_waveU_black)) waveBody(a, look); else if (!a.length) draw(TEX['body' + R.s]")
rep("const hn = 'ah' + q.k + '_' + q.w + R.s, o =","const hn = jointWave(q) ? jointTex(q) : 'ah' + q.k + '_' + q.w + R.s, o =")
rep("sl = smooth((out - 125) / 70) * smooth((y - 575) / 130)","sl = (S.outfit === 'black' && JOINT[i].has(RB.arm[i]?.T?.use) && raised(i) ? 1 - smooth(RB.arm[i].up / 0.35) : 1) * smooth((out - 125) / 70) * smooth((y - 575) / 130)")
rep("m.up > (m.want ? 0.28 : 0.62) ? 1 : 0","m.up > (JOINT[i].has(m.T.use) && S.outfit === 'black' ? 0 : m.want ? 0.28 : 0.62) ? 1 : 0")
rep("const up = Math.max(0, Math.sin((S.t * 6.283) / 5.2 + ph)) ** 6","const up = (1 - clamp(Math.max(RB.arm[0]?.up || 0, RB.arm[1]?.up || 0))) * Math.max(0, Math.sin((S.t * 6.283) / 5.2 + ph)) ** 6")
rep("if (TEX[hn]) draw(TEX[hn], A.at[hn], { move: handMove(q), ...o }); }","if (TEX[hn]) draw(TEX[hn], A.at[hn], { move: handMove(q), ...o }); if (jointWave(q)) foreTop(q.i, waveNow(q.m), look), cuffWord(S.cuff || WORD[q.m.T.use], q.i), clothPix('cuff', handMove(q), look, Math.max(0, Math.sin((S.t - q.m.t0) * 7.2)) * 0.8, pixGo(waveNow(q.m).u / 24), 1); }")
rep("window.LAB = { live: liveApi,","window.LAB = { bm: (x, y) => bodyMove(x, y), am: (x, y) => { const q = armsUp()[0]; return q ? handMove(q)(x, y) : [0, 0]; }, live: liveApi,")
rep("m.t0 = m.d0 = S.t; m.T = T;","if (!m.T || m.up < 0.05 || !m.want || !JOINT[i].has(m.T.use)) m.r0 = S.t; m.t0 = m.d0 = S.t; m.T = T;")
rep("const nm = 'af' + q.k + '_' + q.w + R.s;","const nm = jointWave(q) ? '' : 'af' + q.k + '_' + q.w + R.s;")
rep("  let a = [0, 1].map((i) => (raised(i) ? armNow(i) : null));","  if (S.outfit === 'black' && TEX.ahL_waveU_black) { const v = [0, 1].map((i) => (raised(i) ? armNow(i) : null)).filter(Boolean); if (v.every(jointWave)) return v; }\n  let a = [0, 1].map((i) => (raised(i) ? armNow(i) : null));")
rep("  // 說話手勢：開口 0.5 秒後才抬手","  { const by = lift * -0.9 + RB.dip * 0.5 + G.y * 0.5; RB.bagy = spring('bagy', by, 9, 0.16, dt) - by; }\n  // 說話手勢：開口 0.5 秒後才抬手")
rep("Y + 6 * smooth((y - 702) / 18)]","Y + 6 * smooth((y - CHT + 18) / 18)]")
rep("const PET_ONLY = !!window.LAB_PET;","const CHT = window.LAB_PET ? Math.max(H, $(window.LAB_CANVAS || 'c').height) : H; const PET_ONLY = !!window.LAB_PET;")
rep("1.-p.y/360.,0,1);}'","1.-p.y/' + (CHT / 2).toFixed(1) + ',0,1);}'")
rep("gl.viewport(0, 0, CW, H); gl.clearColor(0, 0, 0, PET_ONLY","gl.viewport(0, 0, CW, CHT); gl.clearColor(0, 0, 0, PET_ONLY")
open(LJ,'w').write(L)
