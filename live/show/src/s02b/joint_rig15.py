"""第十五版：同一隻手臂共用上臂與袖子，只換手形（揮手、靈機一動、比讚、OK、說話）。第十四版：照整件衣服設定圖 sheet_black_a；像素塊由程式畫。上一版說明：照原本抬手圖，上臂往外開、1 圈白毛，小手臂 2 圈＋像素＋方框。三層。完整的側身 → 整隻上臂（原本垂手的位置，輪廓完整）→ 帽子。上臂從頭到尾同一張，只繞肩膀轉幾度；小手臂繞手肘轉。冬黑揮手。"""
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
save('ahL_waveH_black',un(bz*kH),ZB)
# 身體層的側身：沒有手臂的完整身體（另外畫好的），墊在手臂後面；不拉伸布料，淺色或有花紋的衣服也能照做
to=key(cv2.imread(R+'joint/side13clean_black_a.png'));Mo,no=fit(to,raw);print('側身對位',no,Mo.round(4).tolist())
tt=cv2.warpAffine(cv2.GaussianBlur(pm(to),(0,0),.45),(np.diag([ZB,ZB,1.])@full(M)@full(Mo))[:2].astype(np.float32),(tw.shape[1],tw.shape[0]),flags=cv2.INTER_CUBIC).clip(0,255)
q=tt[int(600*ZB):,int(860*ZB):int(945*ZB),:3];w=bz[int(645*ZB):int(700*ZB),int(1095*ZB):int(1150*ZB),:3];md=lambda z:np.median(z.reshape(-1,3)[z.reshape(-1,3).max(1)<80],0);sh=md(w)-md(q);print('側身布調',sh.round(1));tt[...,:3]=np.clip(tt[...,:3]+sh*(tt[...,3:]/255),0,255)
mT=mask([[850,560],[1000,560],[1000,760],[850,760]],1);save('ahL_waveT_black',un(tt*mT*(1-kO)+bz*kO),ZB)
cloth=np.median(body[640:700,930:960,:3].reshape(-1,3),0);ref=cv2.imread(R+'joint/ref_arm_wave_black.png')[700:1300].reshape(-1,3).astype(np.float32);dark=np.median(ref[ref.max(1)<75],0)
def part(f,Mp,Z=1.25):
    f0=.242/np.hypot(Mp[0,0],Mp[1,0]);ko=max(3,int(round(9*f0))|1)   # 修毛邊的寬度照圖的比例算
    g=keyblue(cv2.imread(R+f));q=g[...,:3].astype(np.float32);l=q.max(2);dk=np.clip((95-l)/35,0,1)[...,None];p=q[(g[...,3]>250)&(l<75)];s=dark-np.median(p,0);print(f,'黑布調',s.round(1));q=q+s*dk*np.clip(l/50,0,1)[...,None]
    op=(g[...,3]>20).astype(np.uint8);dp=cv2.distanceTransform(op,cv2.DIST_L2,5);fur=cv2.morphologyEx(((q.min(2)>205)&(q[...,0]>=q[...,2]-4)&(dp>5*f0)).astype(np.uint8),cv2.MORPH_OPEN,np.ones((ko,ko)))   # 白毛外緣褐點
    _,lb=cv2.distanceTransformWithLabels(1-fur,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);d=cv2.distanceTransform(1-fur,cv2.DIST_L2,5);ys,xs=np.nonzero(fur);lt=np.zeros((lb.max()+1,3),np.float32);lt[lb[ys,xs]]=q[ys,xs]*.965
    rim=(op>0)&(dp<10*f0)&(d<11*f0)&(q.max(2)<225)&(np.arange(q.shape[0])[:,None]>(520 if 'hole' in f else 0));w=cv2.GaussianBlur(rim.astype(np.float32),(0,0),.8)[...,None];q=q*(1-w)+lt[lb]*w
    sc=np.hypot(Mp[0,0],Mp[1,0])*Z;p_=cv2.GaussianBlur(pm(np.dstack([q.clip(0,255),g[...,3]])),(0,0),.42/sc*.9);return un(cv2.warpAffine(p_,(np.diag([Z,Z,1.])@Mp)[:2].astype(np.float32),(int(1440*Z),int(920*Z)),flags=cv2.INTER_CUBIC)),Z
Mg=np.float64([[383/1024,0,275],[0,574/1536,500],[0,0,1]]);Mf=full(cv2.invertAffineTransform(cv2.invertAffineTransform(M[:2])))@Mg if 0 else np.float64([[0.647,-0.002,530.03],[0.002,0.647,58.496],[0,0,1]])@Mg
for nm,f in (('wave','hole_fore_plain_black_a.png'),('waveB','hole_plain_rise0_black_a.png'),('waveD','hole_plain_rise1b_black_a.png'),('waveE','hole_plain_rise1a_black_a.png'),('waveF','hole_plain_ease_black_a.png'),('waveG','hole_plain_down1_black_a.png'),*((f'j{n}',f'hole_pose_{n}_black_a.png') for n in ('one','thumb','okside','talk'))): a,Z=part(f,Mf);save(f'ahL_{nm}_black',a,Z)
a,Z=part('joint/upper13_black_b.png',np.float64([[.415,0,524.5],[0,.415,427],[0,0,1]]));save('ahL_waveU_black',a,Z)
# 肩膀落在帽子上的影子（原圖交界有一條深色）：只在帽子範圍，往下漸淡，不落到背景
yy,xx=np.mgrid[0:a.shape[0],0:a.shape[1]]/Z;sa=cv2.GaussianBlur(a[...,3].astype(np.float32)/255,(0,0),3.2*Z);sa=np.clip(sa*2.6,0,1)*np.clip((573-yy)/12,0,1)*np.clip((912-xx)/8,0,1)
save('ahL_waveS_black',np.dstack([np.full(sa.shape,38),np.full(sa.shape,14),np.full(sa.shape,20),sa*225]).astype(np.uint8),Z)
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
  f: [[0, -118], [3, -104], [4, -94], [5, -80], [6, -61], [7, -42], [8, -26], [9, -14], [10, -4], [11, 4], [12, 11], [13, 17], [14, 21], [15, 22], [16, 21], [18, 15], [20, 7], [22, 1]],
  du: [[0, 24], [3, 21], [6, 14], [8, 9], [11, 4], [13, 0]], df: [[0, 8], [2, 3], [4, -6], [6, -18], [8, -31], [10, -50], [11, -65], [12, -80], [13, -96], [15, -118]] };
const track = (K, x) => { let i = 0; while (i < K.length - 2 && x > K[i + 1][0]) i++; const v = (j) => K[Math.max(0, Math.min(K.length - 1, j))], a = v(i), b = v(i + 1), k = clamp((x - a[0]) / (b[0] - a[0])), s = (p, q) => (q[1] - p[1]) / Math.max(1e-6, q[0] - p[0]), h = b[0] - a[0], m0 = i ? s(v(i - 1), b) * h : 0, m1 = i < K.length - 2 ? s(a, v(i + 2)) * h : 0, k2 = k * k, k3 = k2 * k; return a[1] * (2 * k3 - 3 * k2 + 1) + m0 * (k3 - 2 * k2 + k) + b[1] * (3 * k2 - 2 * k3) + m1 * (k3 - k2); };
const JOINT = new Set(['wave', 'one', 'thumb', 'okside', 'talk']);    // 冬黑畫面左邊這隻手：上臂、袖子共用，只換手形
const HOLD = {                                                     // 舉好以後的動作：f 小手臂角度、u 上臂多抬一點、h 手腕
  wave: (t) => ({ f: 8 + 9 * Math.sin((t - 0.86) * -7.2) }),
  one: (t) => ({ f: 5 + 3 * Math.sin(t * 4.4), u: 1.5 * Math.max(0, Math.sin(t * 4.4)), h: 3 * Math.sin(t * 4.4 - 0.8) }),
  thumb: (t) => { const p = Math.abs(Math.sin(t * 3.6)); return { f: 8 - 6 * p, u: 3 * p, h: 5 * p }; },
  okside: (t) => ({ f: 6 + 3 * Math.sin(t * 3), h: 4 * Math.sin(t * 3 - 0.8) }),
  talk: (t) => ({ f: 1 + 2.5 * Math.sin(t * 2.3) - 9 * RB.beat, u: 2 * RB.beat, h: 5 * RB.beat + 3 * Math.sin(t * 2.3 - 0.8) }) };
const WORD = { wave: '^_^', one: '!!', okside: 'OK', thumb: 'GG', talk: 'bars' };   // 袖口像素排什麼；S.cuff 可以蓋過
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
const armTurn = (x, y, c, a) => { const s = Math.sin(a), k = Math.cos(a), dx = x - c[0], dy = y - c[1]; return [c[0] + dx * k - dy * s, c[1] + dx * s + dy * k]; };
const IN = 7, LONG = 45, ELBOW = [798, 688], AX = [-0.519, 0.855];   // 圖＝抬手的樣子（手肘往外、朝前所以看起來短）；垂手＝同一張往身體收 7 度、毛帶以下伸長
const armMove = (up) => (x, y) => { const G = WAVE, dn = 1 - up, v = (x - G.P[0]) * AX[0] + (y - G.P[1]) * AX[1], p = (y - G.P[1]) * -AX[0] + (x - G.P[0]) * AX[1], e = LONG * dn * smooth((v - 100) / 75), c = -0.14 * dn * (p - 17), q = armTurn(x + AX[0] * e + AX[1] * c, y + AX[1] * e - AX[0] * c, G.P, -IN * dn * Math.PI / 180); return bodyMove(q[0], q[1]); };
function waveBody(q, look) {                                       // 上臂從頭到尾同一張圖、同一組網格
  const up = q ? waveNow(q.m).u / 24 : 0, o = { n: 44, m: 36, ...look }, d = (n, move) => draw(TEX[n], A.at[n], { move, ...o });
  d('ahL_waveT_black', bodyMove); d('ahL_waveS_black', armMove(up)); d('ahL_waveU_black', armMove(up)); clothPix('arm', armMove(up), look, 0, 1 - pixGo(up)); d('ahL_waveH_black', bodyMove); clothPix('chest', bodyMove, look); clothPix('sleeve', bodyMove, look);
}
// 衣服上的像素塊由程式畫（12-28 亞澤）：[x, y, 邊長, 顏色]，a＝斜度；會閃、偶爾整格跳開再歸位，揮手時袖口那組亮一下
const CPIX = {
  chest: { a: 0, c: [[1131.5, 601.5, 9, [1, 0.6, 1]], [1138.8, 610, 7.6, [0.86, 0.68, 0.96]], [1130.3, 619.5, 10, [0.36, 0.84, 1]]] },
  arm: { a: 0.36, c: [[869.4, 583.5, 11, [1, 0.62, 1]], [855.9, 590.4, 11, [1, 0.62, 1]], [873.6, 596.7, 11, [1, 0.62, 1]]] },
  sleeve: { a: -0.27, c: [[1193.3, 600.4, 7.4, [1, 0.5, 0.98]], [1210.4, 635.4, 7.6, [0.57, 0.74, 0.97]], [1207.6, 644, 7.6, [0.74, 0.71, 0.95]], [1211.2, 650.2, 7.6, [0.8, 0.7, 0.96]], [1218.8, 649, 7.6, [0.94, 0.64, 0.98]], [1224.4, 655.4, 7.6, [0.97, 0.63, 0.99]], [1200.4, 653.4, 7.6, [0.35, 0.82, 0.98]], [1208.6, 657.4, 7.6, [0.4, 0.78, 0.95]], [1230.5, 696.5, 8, [0.25, 0.88, 0.95]], [1238.4, 700.6, 8, [0.2, 0.92, 0.98]]] },
  cuff: { a: 0.1, c: [] } };
// 小手臂的像素排成字：上手臂熄掉第幾格，字就亮第幾段。S.cuff 可以換字
const GLYPH = { '^': ['..X..', '.XXX.', 'XX.XX', 'X...X', '.....'], _: ['...', '...', '...', '...', 'XXX'], H: ['X.X', 'X.X', 'XXX', 'X.X', 'X.X'], I: ['XXX', '.X.', '.X.', '.X.', 'XXX'], B: ['XX.', 'X.X', 'XX.', 'X.X', 'XX.'], Y: ['X.X', 'X.X', '.X.', '.X.', '.X.'], E: ['XXX', 'X..', 'XX.', 'X..', 'XXX'], G: ['XXX', 'X..', 'X.X', 'X.X', 'XXX'], K: ['X.X', 'X.X', 'XX.', 'X.X', 'X.X'], 4: ['X.X', 'X.X', 'XXX', '..X', '..X'], O: ['.XX.', 'X..X', 'X..X', 'X..X', '.XX.'], '!': ['XX.', 'XX.', 'XX.', '...', 'XX.'] };
function cuffWord(word) {
  if (word === 'bars') {                                           // 說話：五條像素跟著聲音高低跳
    const a = CPIX.cuff.a, s = 5.2, c = []; CPIX.cuff.word = null;
    for (let i = 0; i < 5; i++) { const h = 1 + Math.round(clamp(RB.beat * 1.7 * (0.75 + 0.35 * Math.sin(S.t * (9 + i * 2.3) + i * 2.1))) * 3.4); for (let y = 0; y < h; y++) { const dx = (i - 2) * s * 1.55, dy = (2 - y) * s; c.push([809.5 + dx * Math.cos(a) - dy * Math.sin(a), 584 + dx * Math.sin(a) + dy * Math.cos(a), s * 0.92, [1, 0.6, 1], Math.min(2, Math.floor(i * 0.6))]); } }
    CPIX.cuff.c = c; return;
  }
  if (CPIX.cuff.word === word) return; const wid = [...word].map((ch) => (GLYPH[ch] || ['...'])[0].length), cols = wid.reduce((p, v) => p + v + 1, -1), s = Math.min(4.7, 64 / cols), a = CPIX.cuff.a, c = []; CPIX.cuff.word = word;
  [...word].forEach((ch, k) => (GLYPH[ch] || []).forEach((row, y) => [...row].forEach((v, x) => { if (v !== 'X') return; const q = wid.slice(0, k).reduce((p, v) => p + v + 1, 0) + x, dx = (q - (cols - 1) / 2) * s, dy = (y - 2) * s; c.push([809.5 + dx * Math.cos(a) - dy * Math.sin(a), 584 + dx * Math.sin(a) + dy * Math.cos(a), s * 0.94, [1, 0.6, 1], Math.min(2, Math.floor((q / cols) * 3))]); })));
  CPIX.cuff.c = c;
}
const pixGo = (up) => clamp((up - 0.45) / 0.4);   // 像素從上手臂跑到小手臂的進度
function clothPix(name, move, look, hot = 0, on = 1, first = 0) {   // on：1 全亮，往 0 一格一格熄；first＝1 時第一格先亮，跟另一組剛好一格換一格
  if (!WHITE) { const c = document.createElement('canvas'); c.width = c.height = 2; const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 2, 2); WHITE = texture(c); }
  const G = CPIX[name], C = Math.cos(G.a), Z = Math.sin(G.a), T = look.tint || [1, 1, 1], n = G.c.length, ph = name.length * 1.7, beat = (S.t + ph) / 3.4, who = Math.floor(beat) %% n, k = (beat %% 1) * 3.4, hop = k < 0.5 ? Math.round(Math.sin((k / 0.5) * Math.PI) * 2) / 2 : 0;
  for (const lit of [1, 0]) G.c.forEach(([x0, y0, s, col], i) => {   // 先畫全部光暈，再畫方塊
    const g = G.c[i][4] ?? i, m = G.c[i][4] == null ? n : 3, ord = first ? g : m - 1 - g, lv = on >= 1 ? 1 : on * m > ord + 0.5 ? 1 : 0; if (!lv) return; const h = i === who && G.c[i][4] == null ? hop * s * 0.6 : 0, dir = i %% 2 ? -1 : 1, x = x0 + C * h * dir, y = y0 + Z * h * dir, tw = 0.98 + 0.05 * Math.sin(S.t * 2.6 + i * 1.9 + ph) + hot * 0.12, b = col.map((v, j) => Math.min(1, v * tw) * T[j]);
    const turn = (px, py) => { const dx = px - x, dy = py - y; return move(x + dx * C - dy * Z, y + dx * Z + dy * C); }, r = s * (1.7 + hot * 0.4) * lv, e = (s / 2) * lv;
    if (lit) draw(haloTex(), [x - r, y - r, r * 2, r * 2], { move: turn, n: 1, additive: true, alpha: (name === 'cuff' ? 0.3 : 0.8) + 0.15 * Math.sin(S.t * 2.6 + i * 1.9 + ph) + hot * 0.2, tint: col.map((v, j) => (col[0] > 0.7 ? [1, 0.12, 0.92] : [0, 0.72, 0.9])[j] * T[j]) });
    else draw(WHITE, [x - e, y - e, s, s], { move: turn, n: 1, ...look, tint: b });
  });
}
function foreMove(w) {
  const G = WAVE, J0 = bodyMove(795, 785), up = w.u / 24, J = [J0[0] + (ELBOW[0] - J0[0]) * up, J0[1] + (ELBOW[1] - J0[1]) * up], a = ((w.f - 10) * Math.PI) / 180, h = (w.h * Math.PI) / 180, bx = G.T[0] - G.W[0], by = G.T[1] - G.W[1], B = Math.hypot(bx, by);
  return (x0, y) => { const wide = 1 + 0 * smooth((y - 560) / 110), x = G.E[0] + (x0 - G.E[0]) * wide, k = smooth((((x - G.W[0]) * bx + (y - G.W[1]) * by) / B + 2) / 26), far = ((x - G.W[0]) * bx + (y - G.W[1]) * by) / B, q = armTurn(x, y, [G.W[0] + bx / B * 45, G.W[1] + by / B * 45], (w.tip * Math.PI / 180) * smooth((far - 30) / 80)), p = armTurn(q[0], q[1], G.W, h * k), r = armTurn(p[0], p[1], G.E, a); return [J[0] + (r[0] - G.E[0]) * G.K, J[1] + (r[1] - G.E[1]) * G.K]; };
}
const jointWave = (q) => q && q.k === 'L' && JOINT.has(q.w) && (S.outfit || '') === 'black' && TEX.ahL_waveU_black && TEX.body_black;
function handMove(q) {
  if (jointWave(q)) return foreMove(waveNow(q.m));
"""%(E,W,T))
rep("if (!a.length) draw(TEX['body' + R.s]","if (jointWave(a[0]) || (!a.length && S.outfit === 'black' && TEX.ahL_waveU_black)) waveBody(a[0], look); else if (!a.length) draw(TEX['body' + R.s]")
rep("const hn = 'ah' + q.k + '_' + q.w + R.s, o =","const hn = jointWave(q) ? (waveNow(q.m).hand || q.w === 'wave' ? 'ahL_wave' + waveNow(q.m).hand : 'ahL_j' + q.w) + '_black' : 'ah' + q.k + '_' + q.w + R.s, o =")
rep("sl = smooth((out - 125) / 70) * smooth((y - 575) / 130)","sl = (!i && S.outfit === 'black' && JOINT.has(RB.arm[0]?.T?.use) && raised(0) ? 1 - smooth(RB.arm[0].up / 0.35) : 1) * smooth((out - 125) / 70) * smooth((y - 575) / 130)")
rep("m.up > (m.want ? 0.28 : 0.62) ? 1 : 0","m.up > (i === 0 && JOINT.has(m.T.use) && S.outfit === 'black' ? 0 : m.want ? 0.28 : 0.62) ? 1 : 0")
rep("const up = Math.max(0, Math.sin((S.t * 6.283) / 5.2 + ph)) ** 6","const up = (1 - clamp(Math.max(RB.arm[0]?.up || 0, RB.arm[1]?.up || 0))) * Math.max(0, Math.sin((S.t * 6.283) / 5.2 + ph)) ** 6")
rep("if (TEX[hn]) draw(TEX[hn], A.at[hn], { move: handMove(q), ...o }); }","if (TEX[hn]) draw(TEX[hn], A.at[hn], { move: handMove(q), ...o }); if (jointWave(q)) cuffWord(S.cuff || WORD[q.w], q.m), clothPix('cuff', handMove(q), look, Math.max(0, Math.sin((S.t - q.m.t0) * 7.2)) * 0.8, pixGo(waveNow(q.m).u / 24), 1); }")
rep("window.LAB = { live: liveApi,","window.LAB = { bm: (x, y) => bodyMove(x, y), am: (x, y) => { const q = armsUp()[0]; return q ? handMove(q)(x, y) : [0, 0]; }, live: liveApi,")
rep("m.t0 = m.d0 = S.t; m.T = T;","if (!m.T || m.up < 0.05 || !m.want || !JOINT.has(m.T.use)) m.r0 = S.t; m.t0 = m.d0 = S.t; m.T = T;")
rep("const nm = 'af' + q.k + '_' + q.w + R.s;","const nm = jointWave(q) ? '' : 'af' + q.k + '_' + q.w + R.s;")
open(LJ,'w').write(L)
