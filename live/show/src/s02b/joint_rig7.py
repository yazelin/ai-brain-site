"""第十一版（亞澤的做法，全程一張圖一張網格）：身體＋抬起的上臂畫成一張（腋下本來就空著），平常照對應點扭下來合攏、跟原本的身體重合，揮手時展開。小手臂繞手肘轉。冬黑揮手。"""
import re,json,sys,os
HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE);old=open('joint_rig.py').read();LJ=HERE+'/lab.js'
src=open('body_rig.py').read();cut=re.search(r"\n(if __name__|with .*Pool|jobs? *=|TODO *=)",src).start();sys.argv=['x','black'];exec(src[:cut])
R='/home/ct/ai-brain-site-xmas/live/show/src/s02b/';A6=json.load(open(OUT+'/assets.json'))
exec(old[old.index('def keyblue'):old.index('gen=keyblue')])
full=lambda M:np.vstack([M,[0,0,1.]])
raw=key(cv2.imread(R+'../s02w/body_D.png'));body=canvas('body_black');M,n=fit(raw,body)
tz=key(cv2.imread(R+'joint/fit_black_e.png'));Mt_,nt=fit(tz,raw);print('抬手底圖對位',nt,Mt_.round(4).tolist())
pm=lambda z:np.dstack([z[...,:3]*(z[...,3:]/255.),z[...,3]]).astype(np.float32)
def un(c): a=c[...,3:];return np.dstack([np.clip(c[...,:3]*255/np.maximum(a,1),0,255),a.clip(0,255)]).astype(np.uint8)
save_=[]
def save(nm,z,Z=1):
    ys,xs=np.nonzero(z[...,3]>4);x0,y0=max(0,xs.min()-2),max(0,ys.min()-2);q=bleed(z[y0:ys.max()+3,x0:xs.max()+3]);cv2.imwrite(f'{OUT}/{nm}.webp',q,[cv2.IMWRITE_WEBP_QUALITY,101]);A6['img'][nm]=nm+'.webp';A6['at'][nm]=[round(v/Z,3) for v in (int(x0),int(y0),q.shape[1],q.shape[0])]
save('wh_wave_black',body);ZB=1.25;tw=cv2.warpAffine(cv2.GaussianBlur(pm(tz),(0,0),.45),(np.diag([ZB,ZB,1.])@full(M)@full(Mt_))[:2].astype(np.float32),(int(body.shape[1]*ZB),int(body.shape[0]*ZB)),flags=cv2.INTER_CUBIC).clip(0,255)
bz=cv2.resize(pm(body),(tw.shape[1],tw.shape[0]),interpolation=cv2.INTER_CUBIC).clip(0,255)
def mask(p,sg):
    m=np.zeros(tw.shape[:2],np.uint8);cv2.fillPoly(m,[(np.float32(p)*ZB*8).astype(np.int32)],255,cv2.LINE_AA,3);return cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),sg*ZB)[...,None]
# 手臂層：左邊整塊，右界走在肩膀布料中間（兩層的扭曲在那裡一致）；身體層：去掉手臂
# 手臂層＝抬手底圖裡帽子以外的手臂和肩膀；身體層＝原本的帽子、背帶、胸口（不動）＋底圖畫的腋下側邊
mA=mask([[500,440],[838,440],[841,532],[850,529],[857,526.3],[866,526.3],[874,528],[883,534],[893,541.5],[902,553],[911,572],[915,600],[908,625],[884.5,643.5],[880,656],[880,760],[500,760]],.55);mA2=1
save('ahL_waveU_black',un(tw*np.minimum(mA,mA2)),ZB)
kO=mask([[830,440],[1400,440],[1400,760],[930,760],[927,640],[921,592],[904,553.5],[893,549.5],[880,553.5],[868,565],[854,589],[838,600],[830,560]],.6)
# 身體層的側身：沒有手臂的完整身體（另外畫好的），墊在手臂後面；不拉伸布料，淺色或有花紋的衣服也能照做
to=key(cv2.imread(R+'joint/torso_black_a.png'));Mo,no=fit(to,raw);print('側身對位',no,Mo.round(4).tolist())
tt=cv2.warpAffine(cv2.GaussianBlur(pm(to),(0,0),.45),(np.diag([ZB,ZB,1.])@full(M)@full(Mo))[:2].astype(np.float32),(tw.shape[1],tw.shape[0]),flags=cv2.INTER_CUBIC).clip(0,255)
mT=mask([[868,560],[1000,560],[1000,760],[868,760]],1);save('ahL_waveT_black',un(tt*mT*(1-kO)+bz*kO),ZB)
cloth=np.median(body[640:700,930:960,:3].reshape(-1,3),0);ref=cv2.imread(R+'joint/ref_arm_wave_black.png')[700:1300].reshape(-1,3).astype(np.float32);dark=np.median(ref[ref.max(1)<75],0)
def part(f,Mp,Z=1.25):
    g=keyblue(cv2.imread(R+f));q=g[...,:3].astype(np.float32);l=q.max(2);dk=np.clip((95-l)/35,0,1)[...,None];p=q[(g[...,3]>250)&(l<75)];s=dark-np.median(p,0);print(f,'黑布調',s.round(1));q=q+s*dk*np.clip(l/50,0,1)[...,None]
    op=(g[...,3]>20).astype(np.uint8);dp=cv2.distanceTransform(op,cv2.DIST_L2,5);fur=cv2.morphologyEx(((q.min(2)>205)&(q[...,0]>=q[...,2]-4)&(dp>5)).astype(np.uint8),cv2.MORPH_OPEN,np.ones((9,9)))   # 白毛外緣褐點
    _,lb=cv2.distanceTransformWithLabels(1-fur,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);d=cv2.distanceTransform(1-fur,cv2.DIST_L2,5);ys,xs=np.nonzero(fur);lt=np.zeros((lb.max()+1,3),np.float32);lt[lb[ys,xs]]=q[ys,xs]*.965
    rim=(op>0)&(dp<10)&(d<11)&(q.max(2)<225)&(np.arange(q.shape[0])[:,None]>(520 if 'fore' in f else 0));w=cv2.GaussianBlur(rim.astype(np.float32),(0,0),.8)[...,None];q=q*(1-w)+lt[lb]*w
    sc=np.hypot(Mp[0,0],Mp[1,0])*Z;p_=cv2.GaussianBlur(pm(np.dstack([q.clip(0,255),g[...,3]])),(0,0),.42/sc*.9);return un(cv2.warpAffine(p_,(np.diag([Z,Z,1.])@Mp)[:2].astype(np.float32),(int(1440*Z),int(920*Z)),flags=cv2.INTER_CUBIC)),Z
Mg=np.float64([[383/1024,0,275],[0,574/1536,500],[0,0,1]]);Mf=full(cv2.invertAffineTransform(cv2.invertAffineTransform(M[:2])))@Mg if 0 else np.float64([[0.647,-0.002,530.03],[0.002,0.647,58.496],[0,0,1]])@Mg
for nm,f in (('wave','hole_fore_soft_black_c.png'),('waveB','hole_fore_rise0_black_b.png'),('waveD','hole_fore_rise1_black_b.png'),('waveE','hole_fore_rise1_black_a.png'),('waveF','hole_fore_ease_black_b.png'),('waveG','hole_fore_down1_black_c.png')): a,Z=part(f,Mf);save(f'ahL_{nm}_black',a,Z)
t=np.zeros((720,1440,4),np.uint8);t[500:504,900:904,3]=5;save('afL_wave_black',t)
pt=lambda x,y:(Mf@[x,y,1])[:2].round(1).tolist();E,W,T=pt(384,1170),pt(500,600),pt(450,330);print('小手臂手肘',E,'手腕',W)
# 對應點：原本垂手的身體（O）↔ 抬手底圖（Rz），畫面座標
AR=[[854,588,842,534],[868,565,855,526],[880,554,867,524],[893,550,878,528],[903,554,891,539],
 [873,580.4,847,544.5],[882,582.4,855,550],[878.6,591,847,556.5],[870,588.4,840,551.5],[863.6,589.6,834,549],[869,600.4,833,560.5],[860,598.6,826,556],[886,594,853.5,563],[882.6,603.4,846,569.5],[874,600.4,838.5,564],
 [844,608,806,557.5],[830,631,781,574],[870,604,831,565],[900,613,855,586],[912,623,862.5,600],[921,640,869.5,618],[922,668,872,647],[850,624,801,576],[880,630,827,594.5],[905,647,845,617],[921.5,684,854,660],
 [855,631,796,583.5],[879,642,815,601],[869,662,796,618.5],[843,651,775.5,600],
 [808,667,734,606],[790,698,709,625],[838,664,761,611],[865,670,782,625.5],[885,680,797,641],[905,695,809,660.5],[913,706,814.5,672],[919,724,819,689],[820,690,734.5,632],[845,697,753,645],[870,707,770,661],[893,720,784,679],[918,745,795,708],
 [778,720,685,643],[762,752,665,667],[750,790,656,695],[752,820,658,715],[830,795,735,715],[905,775,783,718]]
CM=[[907,563,903,547],[915,585,912,572]]+[[x,y,x,y] for x,y in ((940,549),(919,592),(925,615),(960,560),(935,640),(1000,500),(960,480),(900,470),(1040,600),(960,700),(1050,700),(1200,480),(1280,720),(1200,600))]
SA=AR+CM+[[920,620,897,612],[922.5,648,884,643]];ST=[[x,y,x,y] for x,y in ((900,500),(1000,500),(900,720),(1200,720))]
A6['wave_black']={'arm':SA,'torso':ST}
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
function waveNow(m) {
  const G = WAVE, at = (t, d) => {
    const x = t * 24, sw = 8 + 9 * Math.sin((t - 0.86) * -7.2), on = smooth((t - 0.66) / 0.24); let u = track(G.u, x), f = track(G.f, x) * (1 - on) + sw * on;
    if (d >= 0) { const y = d * 28, w = smooth(y / 5); u = u * (1 - w) + track(G.du, y) * w; f = f * (1 - w) + track(G.df, y) * w; }
    return [u, f]; };
  const t = Math.max(0, S.t - m.t0), d = m.want ? -1 : Math.max(0, S.t - m.d0), [u, f] = at(t, d), g = at(Math.max(0, t - 0.06), d < 0 ? -1 : Math.max(0, d - 0.06))[1];
  const soft = S.armDeg != null ? 0 : smooth((t - 0.6) / 0.3) * (d < 0 ? 1 : 1 - smooth(d / 0.2)), ph = (t - 0.86) * -7.2; return { u, tip: soft * 6 * Math.sin(ph + 1.7), f: S.armDeg ?? f, h: S.armDeg != null ? 0 : Math.max(-20, Math.min(18, (g - f) * 0.55)) + soft * 8 * Math.sin(ph + 0.9), hand: d < 0 ? (t < 0.33 ? 'B' : t < 0.4 ? 'D' : t < 0.47 ? 'E' : '') : d < 0.05 ? '' : d < 0.11 ? 'E' : d < 0.18 ? 'F' : 'G' };
}
const armTurn = (x, y, c, a) => { const s = Math.sin(a), k = Math.cos(a), dx = x - c[0], dy = y - c[1]; return [c[0] + dx * k - dy * s, c[1] + dx * s + dy * k]; };
// 薄板樣條：一張圖上的點 → 另一張圖上的點。只在載入後算一次，之後每格只做內插
function tps(from, to) {
  const n = from.length, N = n + 3, U = (r2) => (r2 ? r2 * Math.log(r2) : 0), k = 0.01, a = Array.from({ length: N }, () => new Float64Array(N + 2)), f = from.map(([x, y]) => [(x - 900) * k, (y - 620) * k]);
  for (let i = 0; i < n; i++) { for (let j = 0; j < n; j++) a[i][j] = U((f[i][0] - f[j][0]) ** 2 + (f[i][1] - f[j][1]) ** 2) + (i === j ? 0.0004 : 0); a[i][n] = a[n][i] = 1; a[i][n + 1] = a[n + 1][i] = f[i][0]; a[i][n + 2] = a[n + 2][i] = f[i][1]; a[i][N] = to[i][0] - from[i][0]; a[i][N + 1] = to[i][1] - from[i][1]; }
  for (let c = 0; c < N; c++) { let p = c; for (let r = c + 1; r < N; r++) if (Math.abs(a[r][c]) > Math.abs(a[p][c])) p = r; [a[c], a[p]] = [a[p], a[c]]; for (let r = 0; r < N; r++) if (r !== c) { const q = a[r][c] / a[c][c]; if (q) for (let j = c; j < N + 2; j++) a[r][j] -= q * a[c][j]; } }
  const w = a.map((r, i) => [r[N] / r[i], r[N + 1] / r[i]]), memo = new Map();
  return (x, y) => { const id = x * 8192 + y; let q = memo.get(id); if (q) return q; const X = (x - 900) * k, Y = (y - 620) * k; q = [x, y]; for (const d of [0, 1]) { q[d] += w[n][d] + w[n + 1][d] * X + w[n + 2][d] * Y; for (let i = 0; i < n; i++) q[d] += w[i][d] * U((X - f[i][0]) ** 2 + (Y - f[i][1]) ** 2); } if (memo.size < 30000) memo.set(id, q); return q; };
}
let WARP = null;
const warps = () => WARP || (WARP = (({ arm, torso }) => { const o = (L) => L.map((p) => [p[0], p[1]]), r = (L) => L.map((p) => [p[2], p[3]]); return { arm: tps(r(arm), o(arm)), torso: tps(r(torso), o(torso)), old: tps(o(arm), r(arm)) }; })(A.wave_black));
// 垂手的位置 a 到抬手的位置 b：手臂繞肩膀走圓弧，靠近肩膀和身體的地方走直線
const swing = (a, b, s) => {
  const P = WAVE.P, ax = a[0] - P[0], ay = a[1] - P[1], bx = b[0] - P[0], by = b[1] - P[1], ra = Math.hypot(ax, ay), rb = Math.hypot(bx, by), k = smooth((Math.min(ra, rb) - 15) / 45), lx = a[0] + (b[0] - a[0]) * s, ly = a[1] + (b[1] - a[1]) * s; if (!k) return [lx, ly];
  let d = Math.atan2(by, bx) - Math.atan2(ay, ax); if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; const g = Math.atan2(ay, ax) + d * s, r = ra + (rb - ra) * s; return [lx + (P[0] + r * Math.cos(g) - lx) * k, ly + (P[1] + r * Math.sin(g) - ly) * k];
};
const RAISE = 0.2, ELBOW = [786, 684], lift = (w) => (w.u / 24) * RAISE;   // 照原本抬手圖：上臂只微微往外、肩膀留在帽子下，手肘彎向前
const put = (q) => bodyMove(q[0], q[1]);
const armMove = (s) => (x, y) => put(swing(warps().arm(x, y), [x, y], s));
const torsoMove = (s) => (x, y) => { const a = warps().torso(x, y); return put([a[0] + (x - a[0]) * s, a[1] + (y - a[1]) * s]); };
const oldMove = (s) => (x, y) => put(swing([x, y], warps().old(x, y), s));
function waveBody(q, look) {                                       // 放下和抬起全程同一張圖、同一組網格，只有 s 在變（0 合攏、1 展開）
  const s = q ? lift(waveNow(q.m)) : 0, o = { n: 80, m: 56, ...look };
  draw(TEX.ahL_waveT_black, A.at.ahL_waveT_black, { move: ((tm) => tm)(torsoMove(s)), ...o }); draw(TEX.ahL_waveU_black, A.at.ahL_waveU_black, { move: armMove(s), ...o });
}
function foreMove(w) {
  const G = WAVE, J0 = armMove(lift(w))(702, 692), up = w.u / 24, J = [J0[0] + (ELBOW[0] - J0[0]) * up, J0[1] + (ELBOW[1] - J0[1]) * up], a = ((w.f - 10) * Math.PI) / 180, h = (w.h * Math.PI) / 180, bx = G.T[0] - G.W[0], by = G.T[1] - G.W[1], B = Math.hypot(bx, by);
  return (x0, y) => { const wide = 1 + 0 * smooth((y - 560) / 110), x = G.E[0] + (x0 - G.E[0]) * wide, k = smooth((((x - G.W[0]) * bx + (y - G.W[1]) * by) / B + 2) / 26), far = ((x - G.W[0]) * bx + (y - G.W[1]) * by) / B, q = armTurn(x, y, [G.W[0] + bx / B * 45, G.W[1] + by / B * 45], (w.tip * Math.PI / 180) * smooth((far - 30) / 80)), p = armTurn(q[0], q[1], G.W, h * k), r = armTurn(p[0], p[1], G.E, a); return [J[0] + (r[0] - G.E[0]) * G.K, J[1] + (r[1] - G.E[1]) * G.K]; };
}
const jointWave = (q) => q && q.w === 'wave' && (S.outfit || '') === 'black' && TEX.ahL_waveU_black && TEX.body_black;
function handMove(q) {
  if (jointWave(q)) return foreMove(waveNow(q.m));
"""%(E,W,T))
rep("if (!a.length) draw(TEX['body' + R.s]","if (jointWave(a[0]) || (!a.length && S.outfit === 'black' && TEX.ahL_waveU_black)) waveBody(a[0], look); else if (!a.length) draw(TEX['body' + R.s]")
rep("const hn = 'ah' + q.k + '_' + q.w + R.s, o =","const hn = jointWave(q) ? 'ahL_wave' + waveNow(q.m).hand + '_black' : 'ah' + q.k + '_' + q.w + R.s, o =")
rep("sl = smooth((out - 125) / 70) * smooth((y - 575) / 130)","sl = (!i && S.outfit === 'black' && RB.arm[0]?.T?.use === 'wave' && raised(0) ? 1 - smooth(RB.arm[0].up / 0.35) : 1) * smooth((out - 125) / 70) * smooth((y - 575) / 130)")
rep("m.up > (m.want ? 0.28 : 0.62) ? 1 : 0","m.up > (m.T.use === 'wave' && S.outfit === 'black' ? 0 : m.want ? 0.28 : 0.62) ? 1 : 0")
rep("const up = Math.max(0, Math.sin((S.t * 6.283) / 5.2 + ph)) ** 6","const up = (1 - clamp(Math.max(RB.arm[0]?.up || 0, RB.arm[1]?.up || 0))) * Math.max(0, Math.sin((S.t * 6.283) / 5.2 + ph)) ** 6")
rep("window.LAB = { live: liveApi,","window.LAB = { bm: (x, y) => bodyMove(x, y), am: (x, y) => { const q = armsUp()[0]; return q ? handMove(q)(x, y) : [0, 0]; }, live: liveApi,")
open(LJ,'w').write(L)
