"""把 suit20.js 接進 lab.js（work/base/lab.js → work/lab/lab.js）。手勢節奏沿用第十九版"""
import os,re;HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE)
L=open('work/base/lab.js').read();old=open('../joint_rig19.py').read()
def rep(x,y):
    global L
    assert L.count(x)==1,(L.count(x),x[:70]);L=L.replace(x,y)
def grab(a,b): i=old.index(a);j=old.index(b,i);return old[i:j].replace('%%','%')
W=grab('const WAVE = {','const SLIM');W=W.replace("E: %s, W: %s, T: %s, P: [895, 575], L: 283, K: 1.08,","",1)
i=W.index('const CX2');j=W.index('const JOINT');W=W[:i]+W[j:];W=re.sub(r"const SHAPE = .*\n","",W)
g=grab('const GLYPH','function cuffWord');t="const armTurn = "+grab('const armTurn = ','const IN = 13')[len('const armTurn = '):]
HO=[("wave: (t) => ({ f: 8 + 9 *","wave: (t) => ({ f: 10 + 8 *"),("f: 5 + 3 * Math.sin(t * 4.4)","f: 8 + 3 * Math.sin(t * 4.4)"),("f: 8 - 6 * p, u: 3 * p, h: 5 * p","f: 8 - 3 * p, u: 3 * p, h: 5 * p"),("f: 6 + 3 * Math.sin(t * 3)","f: 8 + 3 * Math.sin(t * 3)"),("f: 10 - 12 * p, u: 3 * p, h: -4 * p","f: 10 - 6 * p, u: 4 * p, h: -4 * p"),("f: 8 - 13 * p, u: 3 * p, h: -4 * p","f: 8 - 4 * p, u: 4 * p, h: -4 * p"),("f: 7 + 6 * Math.sin(t * 17)","f: 9 + 5 * Math.sin(t * 17)"),("f: 7 + 3 * Math.sin(t * 3.2)","f: 8 + 3 * Math.sin(t * 3.2)"),("f: 1 + 2.5 * Math.sin(t * 2.3) - 9 * RB.beat, u: 2 * RB.beat","f: 8 + 2.5 * Math.sin(t * 2.3) - 4 * RB.beat, u: 3 * RB.beat")]   # 舉好以後的擺動以設定圖的角度為中心，不往外開太多
for x,y in HO: assert W.count(x)==1,x;W=W.replace(x,y)
# 節奏：照手腕實際走的路重排時間（warp20.cjs 算的），抬手、放下都是慢→快→慢，不會一開始就全速、中途頓一下
TU='[[0,0],[0.05,0.41],[0.1,0.93],[0.15,1.56],[0.2,2.33],[0.25,3.1],[0.3,4.53],[0.35,5.98],[0.4,7.35],[0.45,8.94],[0.5,10.86],[0.55,12.68],[0.6,13.82],[0.65,15.2],[0.7,16.4],[0.75,17.6]]'
TD='[[0,0],[0.053,1.0],[0.106,2.5],[0.159,4.6],[0.211,7.3],[0.264,9.75],[0.317,11.65],[0.37,13.2],[0.423,14.6],[0.476,15.65],[0.529,16.3],[0.581,16.83],[0.634,17.3],[0.687,17.7],[0.74,18]]'
HO2=[("function wavePure(m) {","const upT = (t) => (t < 0.75 ? track(WAVE.tu, t) / 24 : t - 0.0167), dnT = (d) => (d < 0 ? -1 : d < 0.74 ? track(WAVE.td, d) / 28 : 1), DN = 0.76;   // 實際秒數 → 動作進度\n// 直接往內彎的手勢（拍手、拜託）：小手臂從垂手往身體前面轉上來，不走往外舉的路。INUP、INDN＝抬手、放下各幾秒\nconst INW = { pray: 1, clap: 1 }, INUP = 0.62, INDN = 0.58, inEase = (v) => { const q = clamp(v); return q * q * q * (q * (q * 6 - 15) + 10); };\nfunction inPure(m, use) {\n  const t = Math.max(0, S.t - (m.r0 ?? m.t0)), d = m.want ? -1 : Math.max(0, S.t - m.d0), H = HOLD[use](t), at = (t, d) => inEase((t - 0.03) / INUP) * (d < 0 ? 1 : 1 - inEase(d / INDN)), k = at(t, d), lag = (k - at(Math.max(0, t - 0.06), d < 0 ? -1 : Math.max(0, d - 0.06))) * 75;\n  return { u: 0, f: -167, k, b: (H.b || 0) * k, on: smooth((k - 0.5) / 0.5), l: (H.l || 0) * k, o: 0, z: 1, tip: 0, h: Math.max(-16, Math.min(16, lag)), hand: '' };\n}\nfunction wavePure(m) {\n  const iu = (m.T || m.lt)?.use; if (INW[iu]) return inPure(m, iu);"),
("const x = t * 24, H = (HOLD[m.T?.use] || HOLD.wave)(t), sw = H.f, on = smooth((t - 0.66) / 0.24); let u = track(G.u, x) + on * (H.u || 0), f = track(G.f, x) * (1 - on) + sw * on;","const V = mvOf(m), nw = V !== MV0, x = t * 24, H = (HOLD[m.T?.use] || HOLD.wave)(t), on = smooth((t - V.a) / V.b); let u = nw ? track(G.u, x) * (1 - on) + H.u * on : track(G.u, x) + on * (H.u || 0), f = track(G.f, x) * (1 - on) + H.f * on, k = on;"),
("if (d >= 0) { const y = d * 28, w = smooth(y / 5); u = u * (1 - w) + track(G.du, y) * w; f = f * (1 - w) + track(G.df, y) * w; }","if (d >= 0) { const y = dnT(Math.max(0, d - V.x)) * 28, w = smooth(y / 5); u = u * (1 - w) + (nw ? Math.min(Math.max(10, H.u), track(G.du, y)) : track(G.du, y)) * w; f = nw ? track(G.df, y) + (f - 8) * (1 - smooth(d / (V.s || V.x + 0.2))) : f * (1 - w) + track(G.df, y) * w; k *= 1 - smooth(d / (V.x + 0.12)); }"),
("return [u, f]; };","return [u, f, k, H]; };"),
("const use = m.T?.use || 'wave', t = Math.max(0, S.t - (m.r0 ?? m.t0)), d = m.want ? -1 : Math.max(0, S.t - m.d0), [u, f] = at(t, d), g = at(Math.max(0, t - 0.06), d < 0 ? -1 : Math.max(0, d - 0.06))[1];","const use = m.T?.use || 'wave', t0 = Math.max(0, S.t - (m.r0 ?? m.t0)), t = upT(t0), d = m.want ? -1 : Math.max(0, S.t - m.d0), dd = d < 0 ? -1 : Math.max(0, d - mvOf(m).x), [u, f, on, H] = at(t, d), g = at(upT(Math.max(0, t0 - 0.06)), d < 0 ? -1 : Math.max(0, d - 0.06))[1];"),
("return { u, tip:","return { u, on, l: (H.l || 0) * on, o: (H.o || 0) * on, z: 1 + ((H.z || 1) - 1) * on, tip:"),
("t < 0.33 ? 'B' : t < 0.4 ? 'D' : t < 0.47 ? 'E'","t < 0.31 ? 'B' : t < 0.39 ? 'D' : t < 0.49 ? 'E'"),
("d < 0.05 ? '' : d < 0.11 ? 'E' : d < 0.18 ? 'F' : 'G'","dd < 0.08 ? '' : dd < 0.15 ? 'E' : dd < 0.22 ? 'F' : 'G'"),
("m.off = { t: S.t, u: m.w.u - n.u, f: m.w.f - n.f, h: m.w.h - n.h }","m.off = { t: S.t, u: m.w.u - n.u, f: m.w.f - n.f, h: m.w.h - n.h, l: m.w.l - n.l, o: m.w.o - n.o, z: m.w.z - n.z, k: (m.w.k || 0) - (n.k || 0), b: (m.w.b || 0) - (n.b || 0) }"),
("n.h += m.off.h * c; }","n.h += m.off.h * c; n.l += m.off.l * c; n.o += m.off.o * c; n.z += m.off.z * c; n.k = (n.k || 0) + m.off.k * c; n.b = (n.b || 0) + m.off.b * c; }")]
for x,y in HO2: assert W.count(x)==1,x;W=W.replace(x,y)
# ---- 後補的 8 個動作（12-28）：角度、伸長 l、手往外滑 o、放大 z；MV：a/b 什麼時候轉過去、x 放下前先轉回來的時間
NEWH='''  point: (t) => { const p = Math.abs(Math.sin(t * 5)); return { f: 30 + 3 * p, u: 2, l: -0.18 - 0.1 * p, z: 1 + 0.06 * p, h: -4 }; },
  think: (t) => ({ f: 44, u: 2, l: 0.12, h: 3 * Math.sin(t * 2.4) }),
  whisper: (t) => ({ f: 40, u: 2, l: 0.2, h: -6 + 2 * Math.sin(t * 6) }),
  wipe: (t) => ({ f: 30, u: 14, l: 0.1, h: 5 * Math.sin(t * 5) }),
  present: (t) => ({ f: -30 + 2 * Math.sin(t * 2.6), u: 24, l: 0.15, h: 5 * Math.sin(t * 2.6 - 0.5) }),
  wait: (t) => { const p = Math.abs(Math.sin(t * 5)); return { f: 12, u: 18, l: -0.16 - 0.08 * p, z: 1 + 0.07 * p, h: 2 * Math.sin(t * 5) }; },
  pray: () => ({}),
  clap: () => ({}) };
const MV = { point: { a: 0.4, b: 0.34, x: 0.08 }, think: { a: 0.36, b: 0.4, x: 0.14 }, whisper: { a: 0.36, b: 0.4, x: 0.14 }, wipe: { a: 0.36, b: 0.4, x: 0.12 }, present: { a: 0.2, b: 0.3, x: 0, s: 0.5 }, wait: { a: 0.5, b: 0.3, x: 0 }, pray: { x: 0 }, clap: { x: 0 } }, MV0 = { a: 0.66, b: 0.24, x: 0 }, mvOf = (m) => MV[m?.T?.use] || MV0;
'''
k=W.index("  talk: (t) =>");e=W.index("}) };",k)+5;W=W[:e-3]+",\n"+NEWH+W[e:].lstrip('\n')
JT=[("'cheer', 'palms']), new Set(","'cheer', 'palms', 'present', 'wait', 'pray', 'clap']), new Set("),("'peace', 'cheer', 'palms'])];","'peace', 'cheer', 'palms', 'point', 'think', 'whisper', 'wipe', 'pray', 'clap'])];"),
("palms: '?!', peace: '♥♥' };","palms: '?!', peace: '♥♥', point: 'AHA', think: '...', whisper: 'SHH', wipe: 'T_T', present: '<<<', wait: 'STOP', pray: 'PLZ', clap: '♪♪' };")]
for x,y in JT: assert W.count(x)==1,x;W=W.replace(x,y)
g=g.replace("const GLYPH = {","const GLYPH = { '.': ['.', '.', '.', '.', 'X'], S: ['XXX', 'X..', 'XXX', '..X', 'XXX'], T: ['XXX', '.X.', '.X.', '.X.', '.X.'], P: ['XXX', 'X.X', 'XXX', 'X..', 'X..'], L: ['X..', 'X..', 'X..', 'X..', 'XXX'], Z: ['XXX', '..X', '.X.', 'X..', 'XXX'], '<': ['..XX', '.XX.', 'XX..', '.XX.', '..XX'], '♪': ['..XX', '..X.', '..X.', 'XXX.', 'XX..'],",1)
i=W.index('  df: [[') if '  df: [[' in W else W.index('df: [[');j=W.index('] };',i);W=W[:j]+'], tu: '+TU+', td: '+TD+' };'+W[j+4:]
js=W+t+g+open('suit20.js').read()
rep("const BOUNCE = {",js+"const BOUNCE = {")
rep("if (AR) { rigStep(); rigBody(AR, look); }","if (AR) { rigStep(); if (suitOn()) suitBody(look); else rigBody(AR, look); }")
rep("drawBodyFx(BODYFX.g); texture(BODYFX.c, BODYFX.t); draw(BODYFX.t, [0, 0, W, H], { move: AR ? chestMove : body, n: AR ? 24 : 8 });\n    if (AR) rigArms(AR, look);","const suit = AR && suitOn(); if (suit) { LURE.on = false; if (SUIT().cords) suitCords(look); } else { drawBodyFx(BODYFX.g); texture(BODYFX.c, BODYFX.t); draw(BODYFX.t, [0, 0, W, H], { move: AR ? chestMove : body, n: AR ? 24 : 8 }); }\n    if (AR && !suit) rigArms(AR, look); if (suit && SUT.nohead) { suitFront(look); return; }")
rep("    if (AR) rigArms(AR, look);\n  }\n  if (PET_ONLY) return;","    if (suit) suitFront(look); else if (AR) rigArms(AR, look);\n  }\n  if (PET_ONLY) return;")
rep("m.up > (m.want ? 0.28 : 0.62) ? 1 : 0","m.up > (JOINT[i].has(m.T.use) && SUIT() ? 0 : m.want ? 0.28 : 0.62) ? 1 : 0")
rep("  let a = [0, 1].map((i) => (raised(i) ? armNow(i) : null));","  if (SUIT()) { const v = [0, 1].map((i) => (raised(i) ? armNow(i) : null)).filter(Boolean); if (v.every(jointWave)) return v; }\n  let a = [0, 1].map((i) => (raised(i) ? armNow(i) : null));")
rep("m.t0 = m.d0 = S.t; m.T = T;","if (!m.T || m.up < 0.05 || !m.want || !JOINT[i].has(m.T.use) || !INW[m.T.use] !== !INW[T.use]) m.r0 = S.t; m.t0 = m.d0 = S.t; m.T = T;")
rep("  // 說話手勢：開口 0.5 秒後才抬手","  { const by = lift * -0.9 + RB.dip * 0.5 + G.y * 0.5; RB.bagy = spring('bagy', by, 9, 0.16, dt) - by; RB.hem = spring('hem', RB.tw, 6, 0.2, dt) - RB.tw; }\n  // 說話手勢：開口 0.5 秒後才抬手")
rep("Y + 6 * smooth((y - 702) / 18)]","Y + 6 * smooth((y - CHT + 18) / 18)]")
rep("const PET_ONLY = !!window.LAB_PET;","const CHT = window.LAB_PET ? Math.max(H, $(window.LAB_CANVAS || 'c').height) : H; const PET_ONLY = !!window.LAB_PET;")
rep("1.-p.y/360.,0,1);}'","1.-p.y/' + (CHT / 2).toFixed(1) + ',0,1);}'")
rep("gl.viewport(0, 0, CW, H); gl.clearColor(0, 0, 0, PET_ONLY","gl.viewport(0, 0, CW, CHT); gl.clearColor(0, 0, 0, PET_ONLY")
rep("|| (S.outfit && poseImg === 'pose_' + S.pose);","|| (S.outfit && poseImg === 'pose_' + S.pose) || (S.pose && !A.at[poseImg]);   // 這套衣服沒有這張姿勢圖：身體照舊，只換臉")
rep("window.LAB = { live: liveApi,","window.LAB = { suit: { state: suitState, at: tubeAt, on: suitOn, hand: handAt }, live: liveApi,")
rep("!/^(wh_|a[fh][LR]_|body|head|","!/^(suit_|wh_|a[fh][LR]_|body|head|")
rep("  if (!PET_ONLY) return true;\n","  if (/^suit_h_/.test(n) && !A.suit?.[S.outfit || 'plain']) return false;   // 手：有做新身體的衣服共用\n  if (!PET_ONLY) return true;\n")
# ---- 直播的坐位：新身體的手張開比舊圖寬，她往左坐、縮一點，兩隻手才放得進 1280 寬的畫面；坐高（SEAT.up）時露出包包。GNN、桌寵不走這裡，用 mountLabPet 的 width、height
rep("function herRaw(x, y) {",'''const SEAT = { k: 0, up: 0, until: 0, next: 0, x: 1025, y: 722, z: 1 };
function seatStep(dt) {
  const on = !PET_ONLY && SUIT() ? 1 : 0, chat = S.layout === 'chat' && !closeOn() && !S.hat;
  if (on && chat && LIVE_MODE) { if (!SEAT.next) SEAT.next = S.t + 60; else if (S.t > SEAT.next && !S.pose && !S.talk) { SEAT.until = S.t + 10; SEAT.next = S.t + rnd(180, 260); } }   // 直播聊天時，隔幾分鐘坐高一下，讓大家看到包包
  SEAT.k = S.t < 0.5 ? on : SEAT.k + (on - SEAT.k) * Math.min(1, dt * 5); SEAT.up = clamp(SEAT.up + (on && chat && S.t < SEAT.until ? 1 : -1) * dt * 1.3);
  const w = SEAT.k, q = w * smooth(SEAT.up), k = smooth(S.lk), x = 1025 - 70 * w + 49 * q, y = 722 - 151 * q, z = 1 - 0.08 * w - 0.14 * q, ax = 1272 - 215 * big.her;
  SEAT.x = x + (ax - x) * k; SEAT.y = y + (724 - y) * k; SEAT.z = z + (big.her - z) * k;   // 大螢幕版面：靠右下角
}
function herRaw(x, y) {''')
rep("  const k = smooth(S.lk), z = 1 + (big.her - 1) * k, ax = 1272 - 215 * big.her;\n  return [1025 + (ax - 1025) * k + (x - 1025) * z, 722 + 2 * k + (y - 722) * z];\n","  return [SEAT.x + (x - 1025) * SEAT.z, SEAT.y + (y - 722) * SEAT.z];\n")
rep("const HZ = () => (1 + (big.her - 1) * smooth(S.lk)) * CAM.z;","const HZ = () => SEAT.z * CAM.z;")
rep("  const k = smooth(S.lk), z = 1 + (big.her - 1) * k, ax = 1272 - 215 * big.her;   // 大螢幕版面：靠右下角\n  return camMap(1025 + (ax - 1025) * k + (X - 1025) * z, 722 + 2 * k + (Y - 722) * z);","  return camMap(SEAT.x + (X - 1025) * SEAT.z, SEAT.y + (Y - 722) * SEAT.z);")
rep("  const lk = smooth(S.lk), hz = 1 + (big.her - 1) * lk, hx = 1025 + (1272 - 215 * big.her - 1025) * lk;   // 跟 body() 同一組縮放\n","")
rep("if (lk > 0) { g.translate(hx, 722 + 2 * lk); g.scale(hz, hz); g.translate(-1025, -722); }","g.translate(SEAT.x, SEAT.y); g.scale(SEAT.z, SEAT.z); g.translate(-1025, -722);")
rep("S.lk = clamp(S.lk + (want - S.lk) * Math.min(1, dt * 9));","S.lk = clamp(S.lk + (want - S.lk) * Math.min(1, dt * 9)); seatStep(dt);")
rep("window.LAB = { suit: {","window.LAB = { sit: (sec = 10) => { SEAT.until = S.t + sec; }, seat: SEAT, suit: {")
# ---- 看劇情這類大螢幕版面，她貼著右緣：伸在外側的單手動作改用左手，兩手的只舉左手
rep("P = armPose() || {}, ex =","P = edgePose(armPose()) || {}, ex =")
rep("const Q = m.T, J = A.arm[wholeOf(k, Q.use) || Q.use][k],","const Q = m.T, J = A.arm[wholeOf(k, Q.use) || Q.use]?.[k] || A.arm.wave.L,")
rep("'cheer', 'palms', 'present', 'wait', 'pray', 'clap']), new Set(","'cheer', 'palms', 'present', 'wait', 'pray', 'clap', 'peace', 'ganba']), new Set(")
rep("w = wholeOf(k, Q.use); return w ? { i, k, w, J: A.arm[w][k], m } : null; };","w = wholeOf(k, Q.use) || (SUIT() ? 'wave' : null); return w ? { i, k, w, J: A.arm[w][k] || A.arm.wave.L, m } : null; };")
rep("const edge = !PET_ONLY && (S.lk > 0.5 || S.layout === 'news');","const edge = atEdge();")   # 節目自己排版時（好好玩、短片），她貼著畫面右緣就設 LAB.S.edge = true
# 衣服、手的貼圖比顯示大：每個像素取四點平均，細線和毛邊才不會斷斷續續（臉和頭髮照舊，不動）
rep("gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, 'precision mediump float;varying vec2 v;uniform sampler2D t;uniform vec4 tint;uniform vec3 add;void main(){vec4 c=texture2D(t,v);gl_FragColor","const SS4 = gl.getExtension('OES_standard_derivatives');\ngl.attachShader(prog, shader(gl.FRAGMENT_SHADER, (SS4 ? '#extension GL_OES_standard_derivatives : enable\\n' : '') + '#ifdef GL_FRAGMENT_PRECISION_HIGH\\nprecision highp float;\\n#else\\nprecision mediump float;\\n#endif\\nvarying vec2 v;uniform sampler2D t;uniform vec4 tint;uniform vec3 add;uniform float ss;void main(){vec4 c;' + (SS4 ? 'if(ss>0.){vec2 a=dFdx(v)*ss,b=dFdy(v)*ss;c=(texture2D(t,v+.125*a+.375*b)+texture2D(t,v-.125*a-.375*b)+texture2D(t,v+.375*a-.125*b)+texture2D(t,v-.375*a+.125*b))*.25;}else ' : '') + 'c=texture2D(t,v);gl_FragColor")
rep("uA = gl.getUniformLocation(prog, 'add');","uA = gl.getUniformLocation(prog, 'add'), uS = gl.getUniformLocation(prog, 'ss');")
rep("  gl.uniform4f(uT, tint[0], tint[1], tint[2], alpha); gl.uniform3f(uA, add[0], add[1], add[2]);\n","  gl.uniform4f(uT, tint[0], tint[1], tint[2], alpha); gl.uniform3f(uA, add[0], add[1], add[2]); gl.uniform1f(uS, fine ? 1 : 0);\n")
rep("alpha = 1, add = [0, 0, 0], additive = false } = {}) {","alpha = 1, add = [0, 0, 0], additive = false, fine = false, uv = null } = {}) {")
rep("data[k++] = i / n; data[k++] = j / m;","data[k++] = uv ? uv[0] + ((uv[2] - uv[0]) * i) / n : i / n; data[k++] = uv ? uv[1] + ((uv[3] - uv[1]) * j) / m : j / m;")
# 手勢結束後要記得是哪個手勢，直到完全放下；不記的話後半段會改用揮手的時間表，手腕一格跳一百多像素
rep("{ m.T = m.old = null; continue; }","{ if (m.T) m.lt = m.T; m.T = m.old = null; continue; }")
L,n_=re.subn(r"(?<![\w.])m\.T\?\.use","(m.T || m.lt)?.use",L);assert n_==3,n_
assert L.count("MV[m?.T?.use]")==1;L=L.replace("MV[m?.T?.use]","MV[(m?.T || m?.lt)?.use]")
# 首頁只載身上那一套：平常那套的素材後綴是 _plain，不在 WEAR 裡，要另外認；沒做新身體的衣服，手也不用載
rep("  if (!window.LAB_LEAN) return true;\n","  if (!window.LAB_LEAN) return true;\n  if (/^suit_/.test(n) && (!A.suit?.[S.outfit || 'plain'] || !(/^suit_h_/.test(n) || n.endsWith('_' + (S.outfit || 'plain'))))) return false;\n")
rep("a = ((S.head.a + G.a + 2.2 * Math.sin(S.t * 0.8)","a = ((S.head.a + G.a + (SU.lean || 0) + 2.2 * Math.sin(S.t * 0.8)")
open('work/lab/lab.js','w').write(L);print('lab.js',len(L))
