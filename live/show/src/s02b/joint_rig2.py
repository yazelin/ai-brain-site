"""第六版：照 Muse 動作參考（12-28）做真正的關節分件。身體（無左臂）→ 上臂繞肩轉 → 帽子與胸口蓋住肩頭 → 小手臂繞手肘轉（半握／張開兩隻手）。冬黑揮手。
角度表是從參考影片逐格量的（24 格／秒）。每次重建前先還原 lab.js、wh_wave_black.webp、assets.json。"""
import re,json,sys,os
HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE);old=open('joint_rig.py').read();LJ=HERE+'/lab.js'
src=open('body_rig.py').read();cut=re.search(r"\n(if __name__|with .*Pool|jobs? *=|TODO *=)",src).start();sys.argv=['x','black'];exec(src[:cut])
R='/home/ct/ai-brain-site-xmas/live/show/src/s02b/';A6=json.load(open(OUT+'/assets.json'))
exec(old[old.index('def keyblue'):old.index('gen=keyblue')])
full=lambda M:np.vstack([M,[0,0,1.]])
raw=key(cv2.imread(R+'../s02w/body_D.png'));body=canvas('body_black');M,n=fit(raw,body)
tz=key(cv2.imread(R+'joint/torso_black_a.png'));Mt_,nt=fit(tz,raw);print('無臂身體對位',nt,Mt_.round(3).tolist())
# 身體上屬於左臂的範圍（畫面座標）
poly=np.float32([[700,760],[700,640],[790,575],[846,592],[862,568],[893,551],[910,567],[920,600],[923.5,640],[923.5,760]])
m=np.zeros(body.shape[:2],np.uint8);cv2.fillPoly(m,[(poly*8).astype(np.int32)],255,cv2.LINE_AA,3);m=cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),.7)[...,None]
pm=lambda z:np.dstack([z[...,:3]*(z[...,3:]/255.),z[...,3]]).astype(np.float32)
def un(c): a=c[...,3:];return np.dstack([np.clip(c[...,:3]*255/np.maximum(a,1),0,255),a.clip(0,255)]).astype(np.uint8)
tw=cv2.warpAffine(pm(tz),(full(M)@full(Mt_))[:2].astype(np.float32),(body.shape[1],body.shape[0]),flags=cv2.INTER_AREA)
save_=[]
def save(nm,z,Z=1):
    ys,xs=np.nonzero(z[...,3]>4);x0,y0=max(0,xs.min()-2),max(0,ys.min()-2);q=bleed(z[y0:ys.max()+3,x0:xs.max()+3]);cv2.imwrite(f'{OUT}/{nm}.webp',q,[cv2.IMWRITE_WEBP_QUALITY,101]);A6['img'][nm]=nm+'.webp';A6['at'][nm]=[round(v/Z,3) for v in (int(x0),int(y0),q.shape[1],q.shape[0])]
save('wh_wave_black',un(pm(body)*(1-m)+tw*m));tip=np.zeros(body.shape[:2],np.uint8);cv2.fillPoly(tip,[(np.float32([[800,540],[846,543],[866,548],[891,549],[891,620],[800,620]])*8).astype(np.int32)],255,cv2.LINE_AA,3);tip=cv2.GaussianBlur(tip.astype(np.float32)/255,(0,0),.7)[...,None]   # 帽角：抬起的手臂蓋在它前面
save('ahL_waveC_black',un(pm(body)*(1-m)*(1-tip)));save('ahL_waveS_black',un(pm(body)*m))
cloth=np.median(body[640:700,930:960,:3].reshape(-1,3),0);ref=cv2.imread(R+'joint/ref_arm_wave_black.png')[700:1300].reshape(-1,3).astype(np.float32);dark=np.median(ref[ref.max(1)<75],0)
def part(f,Mp,Z=1.25):
    g=keyblue(cv2.imread(R+f));q=g[...,:3].astype(np.float32);l=q.max(2);dk=np.clip((95-l)/35,0,1)[...,None];p=q[(g[...,3]>250)&(l<75)];s=dark-np.median(p,0);print(f,'黑布調',s.round(1));q=q+s*dk*np.clip(l/50,0,1)[...,None]
    op=(g[...,3]>20).astype(np.uint8);dp=cv2.distanceTransform(op,cv2.DIST_L2,5);fur=cv2.morphologyEx(((q.min(2)>205)&(q[...,0]>=q[...,2]-4)&(dp>5)).astype(np.uint8),cv2.MORPH_OPEN,np.ones((9,9)))   # 白毛外緣褐點
    _,lb=cv2.distanceTransformWithLabels(1-fur,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);d=cv2.distanceTransform(1-fur,cv2.DIST_L2,5);ys,xs=np.nonzero(fur);lt=np.zeros((lb.max()+1,3),np.float32);lt[lb[ys,xs]]=q[ys,xs]*.965
    rim=(op>0)&(dp<10)&(d<11)&(q.max(2)<225)&(np.arange(q.shape[0])[:,None]>(520 if 'fore' in f else 0));w=cv2.GaussianBlur(rim.astype(np.float32),(0,0),.8)[...,None];q=q*(1-w)+lt[lb]*w
    sc=np.hypot(Mp[0,0],Mp[1,0])*Z;p_=cv2.GaussianBlur(pm(np.dstack([q.clip(0,255),g[...,3]])),(0,0),.42/sc*.9);return un(cv2.warpAffine(p_,(np.diag([Z,Z,1.])@Mp)[:2].astype(np.float32),(int(1440*Z),int(920*Z)),flags=cv2.INTER_CUBIC)),Z
k=240/1024;Mu=np.float64([[k,0,740],[0,k,540],[0,0,1]]);up,Z=part('hole_upper_black_b.png',Mu)
save('ahL_waveU_black',up,Z)
Mg=np.float64([[383/1024,0,275],[0,574/1536,500],[0,0,1]]);Mf=full(cv2.invertAffineTransform(cv2.invertAffineTransform(M[:2])))@Mg if 0 else np.float64([[0.647,-0.002,530.03],[0.002,0.647,58.496],[0,0,1]])@Mg
for nm,f in (('wave','hole_fore_open_black_a.png'),('waveB','hole_fore_h0_black_b.png'),('waveD','hole_fore_h1_black_b.png'),('waveE','hole_fore_h1_black_a.png')): a,Z=part(f,Mf);save(f'ahL_{nm}_black',a,Z)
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
function waveNow(m) {
  const G = WAVE, at = (t, d) => {
    const x = t * 24, sw = 8 + 9 * Math.sin((t - 0.86) * -7.2), on = smooth((t - 0.66) / 0.24); let u = track(G.u, x), f = track(G.f, x) * (1 - on) + sw * on;
    if (d >= 0) { const y = d * 28, w = smooth(y / 5); u = u * (1 - w) + track(G.du, y) * w; f = f * (1 - w) + track(G.df, y) * w; }
    return [u, f]; };
  const t = Math.max(0, S.t - m.t0), d = m.want ? -1 : Math.max(0, S.t - m.d0), [u, f] = at(t, d), g = at(Math.max(0, t - 0.06), d < 0 ? -1 : Math.max(0, d - 0.06))[1];
  return { u, f: S.armDeg ?? f, h: S.armDeg != null ? 0 : Math.max(-20, Math.min(18, (g - f) * 0.55)), hand: d < 0 ? (t < 0.33 ? 'B' : t < 0.4 ? 'D' : t < 0.47 ? 'E' : '') : d < 0.07 ? '' : d < 0.135 ? 'E' : d < 0.2 ? 'D' : 'B' };
}
const armTurn = (x, y, c, a) => { const s = Math.sin(a), k = Math.cos(a), dx = x - c[0], dy = y - c[1]; return [c[0] + dx * k - dy * s, c[1] + dx * s + dy * k]; };
function upperMove(w) {                                            // 上臂：繞肩轉、朝鏡頭收短一點；垂著時跟身體完全重合
  const G = WAVE, q = clamp(w.u / 26), a = (w.u * Math.PI) / 180, el = [794, 840], ux = (el[0] - G.P[0]) / G.L, uy = (el[1] - G.P[1]) / G.L, P = [G.P[0] + 4 * q, G.P[1] - 11 * q], len = (s) => s - q * (0.2 * clamp(s, -60, 150) + 0.54 * Math.max(0, s - 150)), o = bodyMove(G.P[0], G.P[1]);
  return (x, y) => { const dx = x - G.P[0], dy = y - G.P[1], s = dx * ux + dy * uy, e = len(s) - s, r = armTurn(P[0] + dx + ux * e, P[1] + dy + uy * e, P, a), b = bodyMove(x, y); return [r[0] + (b[0] - x) * (1 - q) + (o[0] - G.P[0]) * q, r[1] + (b[1] - y) * (1 - q) + (o[1] - G.P[1]) * q]; };
}
function foreMove(w) {
  const G = WAVE, J = upperMove(w)(794, 840), a = ((w.f - 10) * Math.PI) / 180, h = (w.h * Math.PI) / 180, bx = G.T[0] - G.W[0], by = G.T[1] - G.W[1], B = Math.hypot(bx, by);
  return (x, y) => { const k = smooth((((x - G.W[0]) * bx + (y - G.W[1]) * by) / B + 2) / 26), p = armTurn(x, y, G.W, h * k), r = armTurn(p[0], p[1], G.E, a); return [J[0] + (r[0] - G.E[0]) * G.K, J[1] + (r[1] - G.E[1]) * G.K]; };
}
const jointWave = (q) => q && q.w === 'wave' && (S.outfit || '') === 'black' && TEX.ahL_waveU_black;
function handMove(q) {
  if (jointWave(q)) return foreMove(waveNow(q.m));
"""%(E,W,T))
rep("{ move: bodyMove, n: 44, m: 36, ...look });\n}\nfunction rigArms","{ move: bodyMove, n: 44, m: 36, ...look });\n  if (jointWave(a[0])) { const o = { n: 44, m: 36, ...look }; draw(TEX.ahL_waveU_black, A.at.ahL_waveU_black, { move: upperMove(waveNow(a[0].m)), ...o }); const su = 1 - smooth(waveNow(a[0].m).u / 2); if (su > 0) draw(TEX.ahL_waveS_black, A.at.ahL_waveS_black, { move: upperMove(waveNow(a[0].m)), ...o, alpha: su * (look.alpha ?? 1) }); draw(TEX.ahL_waveC_black, A.at.ahL_waveC_black, { move: bodyMove, ...o }); }\n}\nfunction rigArms")
rep("const hn = 'ah' + q.k + '_' + q.w + R.s, o =","const hn = jointWave(q) ? 'ahL_wave' + waveNow(q.m).hand + '_black' : 'ah' + q.k + '_' + q.w + R.s, o =")
rep("sl = smooth((out - 125) / 70) * smooth((y - 575) / 130)","sl = (!i && S.outfit === 'black' && RB.arm[0]?.T?.use === 'wave' && raised(0) ? 1 - smooth(RB.arm[0].up / 0.35) : 1) * smooth((out - 125) / 70) * smooth((y - 575) / 130)")
rep("m.up > (m.want ? 0.28 : 0.62) ? 1 : 0","m.up > (m.T.use === 'wave' && S.outfit === 'black' ? 0 : m.want ? 0.28 : 0.62) ? 1 : 0")
rep("const up = Math.max(0, Math.sin((S.t * 6.283) / 5.2 + ph)) ** 6","const up = (1 - clamp(Math.max(RB.arm[0]?.up || 0, RB.arm[1]?.up || 0))) * Math.max(0, Math.sin((S.t * 6.283) / 5.2 + ph)) ** 6")
rep("window.LAB = { live: liveApi,","window.LAB = { bm: (x, y) => bodyMove(x, y), am: (x, y) => { const q = armsUp()[0]; return q ? handMove(q)(x, y) : [0, 0]; }, live: liveApi,")
open(LJ,'w').write(L)
