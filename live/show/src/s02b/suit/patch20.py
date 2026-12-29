"""把 suit20.js 接進 lab.js（lab.base.js → work/lab/lab.js）。手勢節奏沿用第十九版"""
import os,re;HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE)
L=open('lab.base.js').read();old=open('../joint_rig19.py').read()
def rep(x,y):
    global L
    assert L.count(x)==1,(L.count(x),x[:70]);L=L.replace(x,y)
def grab(a,b): i=old.index(a);j=old.index(b,i);return old[i:j].replace('%%','%')
W=grab('const WAVE = {','const SLIM');W=W.replace("E: %s, W: %s, T: %s, P: [895, 575], L: 283, K: 1.08,","",1)
i=W.index('const CX2');j=W.index('const JOINT');W=W[:i]+W[j:];W=re.sub(r"const SHAPE = .*\n","",W)
g=grab('const GLYPH','function cuffWord');t="const armTurn = "+grab('const armTurn = ','const IN = 13')[len('const armTurn = '):]
HO=[("wave: (t) => ({ f: 8 + 9 *","wave: (t) => ({ f: 10 + 8 *"),("f: 5 + 3 * Math.sin(t * 4.4)","f: 8 + 3 * Math.sin(t * 4.4)"),("f: 8 - 6 * p, u: 3 * p, h: 5 * p","f: 8 - 3 * p, u: 3 * p, h: 5 * p"),("f: 6 + 3 * Math.sin(t * 3)","f: 8 + 3 * Math.sin(t * 3)"),("f: 10 - 12 * p, u: 3 * p, h: -4 * p","f: 10 - 6 * p, u: 4 * p, h: -4 * p"),("f: 8 - 13 * p, u: 3 * p, h: -4 * p","f: 8 - 4 * p, u: 4 * p, h: -4 * p"),("f: 7 + 6 * Math.sin(t * 17)","f: 9 + 5 * Math.sin(t * 17)"),("f: 7 + 3 * Math.sin(t * 3.2)","f: 8 + 3 * Math.sin(t * 3.2)"),("f: 1 + 2.5 * Math.sin(t * 2.3) - 9 * RB.beat, u: 2 * RB.beat","f: 8 + 2.5 * Math.sin(t * 2.3) - 4 * RB.beat, u: 3 * RB.beat")]   # 舉好以後的擺動以設定圖的角度為中心，不往外開太多
for x,y in HO: assert W.count(x)==1,x;W=W.replace(x,y)
# 上臂停住時要嘛不動、要嘛平順地來回（12-29）：Math.abs(Math.sin()) 到底部會像球落地一樣急轉，改成平方；說話時只有小手臂和手跟著聲音動，上臂不動
HS=[("thumb: (t) => { const p = Math.abs(Math.sin(t * 3.6));","thumb: (t) => { const p = Math.sin(t * 3.6) ** 2;"),("cheer: (t) => { const p = Math.abs(Math.sin(t * 6));","cheer: (t) => { const p = Math.sin(t * 6) ** 2;"),("ganba: (t) => { const p = Math.max(0, Math.sin(t * 6));","ganba: (t) => { const p = Math.max(0, Math.sin(t * 6)) ** 2;"),("u: 1.5 * Math.max(0, Math.sin(t * 4.4))","u: 1.5 * Math.max(0, Math.sin(t * 4.4)) ** 2"),(" - 4 * RB.beat, u: 3 * RB.beat,"," - 5 * RB.beat,")]
for x,y in HS: assert W.count(x)==1,x;W=W.replace(x,y)
# 節奏：照手腕實際走的路重排時間（warp20.cjs 算的），抬手、放下都是慢→快→慢，不會一開始就全速、中途頓一下
TU='[[0,0],[0.05,0.41],[0.1,0.93],[0.15,1.56],[0.2,2.33],[0.25,3.1],[0.3,4.53],[0.35,5.98],[0.4,7.35],[0.45,8.94],[0.5,10.86],[0.55,12.68],[0.6,13.82],[0.65,15.2],[0.7,16.4],[0.75,17.6]]'
TD='[[0,0],[0.053,1.0],[0.106,2.5],[0.159,4.6],[0.211,7.3],[0.264,9.75],[0.317,11.65],[0.37,13.2],[0.423,14.6],[0.476,15.65],[0.529,16.3],[0.581,16.83],[0.634,17.3],[0.687,17.7],[0.74,18]]'
HO2=[("function wavePure(m) {","const upT = (t) => (t < 0.75 ? track(WAVE.tu, t) / 24 : t - 0.0167), dnT = (d) => (d < 0 ? -1 : d < 0.74 ? track(WAVE.td, d) / 28 : 1), DN = 0.76;   // 實際秒數 → 動作進度\n// 直接往內彎的手勢（拍手、拜託）：小手臂從垂手往身體前面轉上來，不走往外舉的路。INUP、INDN＝抬手、放下各幾秒。UPU、UPD＝其他手勢的上臂抬起、放下各幾秒；ULAG＝suitState 的平滑器會慢幾秒，先提早\nconst INW = { pray: 1, clap: 1 }, INUP = 0.62, INDN = 0.58, UPU = 0.74, UPD = 0.64, ULAG = 0.066, inEase = (v) => { const q = clamp(v); return q * q * q * (q * (q * 6 - 15) + 10); };\nfunction inPure(m, use) {\n  const t = Math.max(0, S.t - (m.r0 ?? m.t0)), d = m.want ? -1 : Math.max(0, S.t - m.d0), H = HOLD[use](t), at = (t, d) => inEase((t - 0.03) / INUP) * (d < 0 ? 1 : 1 - inEase(d / INDN)), k = at(t, d), lag = (k - at(Math.max(0, t - 0.06), d < 0 ? -1 : Math.max(0, d - 0.06))) * 75;\n  return { u: 0, f: -167, k, b: (H.b || 0) * k, on: smooth((k - 0.5) / 0.5), l: (H.l || 0) * k, o: 0, z: 1, tip: 0, h: Math.max(-16, Math.min(16, lag)), hand: '' };\n}\nfunction wavePure(m) {\n  const iu = (m.T || m.lt)?.use; if (INW[iu]) return inPure(m, iu);"),
("const x = t * 24, H = (HOLD[m.T?.use] || HOLD.wave)(t), sw = H.f, on = smooth((t - 0.66) / 0.24); let u = track(G.u, x) + on * (H.u || 0), f = track(G.f, x) * (1 - on) + sw * on;","const V = mvOf(m), nw = V !== MV0, x = t * 24, H = (HOLD[m.T?.use] || HOLD.wave)(t), on = smooth((t - V.a) / V.b); const ou = V.ub ? smooth((t - V.a) / V.ub) : on; let u = nw ? track(G.u, x) * (1 - ou) + H.u * ou : track(G.u, x) + on * (H.u || 0), f = track(G.f, x) * (1 - on) + H.f * on, k = on;"),
("if (d >= 0) { const y = d * 28, w = smooth(y / 5); u = u * (1 - w) + track(G.du, y) * w; f = f * (1 - w) + track(G.df, y) * w; }","if (d >= 0) { const y = dnT(Math.max(0, d - V.x)) * 28, w = smooth(y / 5); u = u * (1 - w) + (nw ? Math.min(Math.max(10, H.u), track(G.du, y)) : track(G.du, y)) * w; f = nw ? track(G.df, y) + (f - 8) * (1 - smooth(d / (V.s || V.x + 0.2))) : f * (1 - w) + track(G.df, y) * w; k *= 1 - smooth(d / (V.x + 0.12)); }"),
("return [u, f]; };","return [u, f, k, H]; };"),
("const use = m.T?.use || 'wave', t = Math.max(0, S.t - (m.r0 ?? m.t0)), d = m.want ? -1 : Math.max(0, S.t - m.d0), [u, f] = at(t, d), g = at(Math.max(0, t - 0.06), d < 0 ? -1 : Math.max(0, d - 0.06))[1];","const use = m.T?.use || 'wave', t0 = Math.max(0, S.t - (m.r0 ?? m.t0)), t = upT(t0), d = m.want ? -1 : Math.max(0, S.t - m.d0), dd = d < 0 ? -1 : Math.max(0, d - mvOf(m).x), [u_, f, on, H] = at(t, d), g = at(upT(Math.max(0, t0 - 0.06)), d < 0 ? -1 : Math.max(0, d - 0.06))[1], go = inEase((t0 + ULAG) / UPU) * (d < 0 ? 1 : 1 - inEase((d + ULAG) / UPD)), u = (mvOf(m) !== MV0 ? H.u : 24 + (H.u || 0) * smooth((t - 0.5) / 0.5)) * go, lu = Math.max(mvOf(m) !== MV0 ? H.u / 24 : 1, 0.92 * clamp((H.f + 167) / 175)) * go;      // 上臂只走一段慢→快→慢，直接滑到這個手勢的位置。以前跟著小手臂的時間表：抬過頭再彈回來、放下一格就全速，比一和想一想還先抬高再縮回去，看起來在抖（12-29 亞澤指出）。lu＝上臂各段的長度從垂手換到這個手勢幾成，走同一條曲線；以前看小手臂當下的角度，小手臂衝過頭彈回來，上臂也跟著頓一下。go＝抬到幾成，上臂的顏色跟著它慢慢換深淺"),
("return { u, tip:","return { u, lu, go, on, l: (H.l || 0) * on, o: (H.o || 0) * on, z: 1 + ((H.z || 1) - 1) * on, tip:"),
("t < 0.33 ? 'B' : t < 0.4 ? 'D' : t < 0.47 ? 'E'","t < 0.31 ? 'B' : t < 0.39 ? 'D' : t < 0.49 ? 'E'"),
("d < 0.05 ? '' : d < 0.11 ? 'E' : d < 0.18 ? 'F' : 'G'","dd < 0.08 ? '' : dd < 0.15 ? 'E' : dd < 0.22 ? 'F' : 'G'"),
("m.off = { t: S.t, u: m.w.u - n.u, f: m.w.f - n.f, h: m.w.h - n.h }","m.off = { t: S.t, u: m.w.u - n.u, f: m.w.f - n.f, h: m.w.h - n.h, lu: (m.w.lu || 0) - (n.lu || 0), go: (m.w.go || 0) - (n.go || 0), l: m.w.l - n.l, o: m.w.o - n.o, z: m.w.z - n.z, k: (m.w.k || 0) - (n.k || 0), b: (m.w.b || 0) - (n.b || 0) }"),
("const c = 1 - smooth((S.t - m.off.t) / 0.3);","const c = 1 - smooth((S.t - m.off.t) / (0.3 + 0.2 * clamp((Math.abs(m.off.f) - 60) / 120)));      // 小手臂要轉的角度越大，給的時間越長（0.3～0.5 秒）\n "),
("n.u += m.off.u * c;","const cu = 1 - inEase((S.t - m.off.t) / 0.5); n.u += m.off.u * cu; n.lu = (n.lu || 0) + m.off.lu * cu; n.go = (n.go || 0) + m.off.go * cu;"),
("n.h += m.off.h * c; }","n.h += m.off.h * c; n.l += m.off.l * c; n.o += m.off.o * c; n.z += m.off.z * c; n.k = (n.k || 0) + m.off.k * c; n.b = (n.b || 0) + m.off.b * c; }")]
for x,y in HO2: assert W.count(x)==1,x;W=W.replace(x,y)
# ---- 後補的 8 個動作（12-28）：角度、伸長 l、手往外滑 o、放大 z；MV：a/b 什麼時候轉過去、x 放下前先轉回來的時間
NEWH='''  point: (t) => { const p = Math.sin(t * 5) ** 2; return { f: 30 + 3 * p, u: 2, l: -0.18 - 0.1 * p, z: 1 + 0.06 * p, h: -4 }; },
  think: (t) => ({ f: 44, u: 2, l: 0.12, h: 3 * Math.sin(t * 2.4) }),
  whisper: (t) => ({ f: 40, u: 2, l: 0.2, h: -6 + 2 * Math.sin(t * 6) }),
  wipe: (t) => ({ f: 30, u: 14, l: 0.1, h: 5 * Math.sin(t * 5) }),
  present: (t) => ({ f: -30 + 2 * Math.sin(t * 2.6), u: 24, l: 0.15, h: 5 * Math.sin(t * 2.6 - 0.5) }),
  wait: (t) => { const p = Math.sin(t * 5) ** 2; return { f: 12, u: 18, l: -0.16 - 0.08 * p, z: 1 + 0.07 * p, h: 2 * Math.sin(t * 5) }; },
  pray: () => ({}),
  clap: () => ({}) };
const MV = { point: { a: 0.4, b: 0.34, x: 0.08 }, think: { a: 0.36, b: 0.4, x: 0.14 }, whisper: { a: 0.36, b: 0.4, x: 0.14 }, wipe: { a: 0.36, b: 0.4, x: 0.12 }, present: { a: 0.2, b: 0.3, x: 0, s: 0.5, ub: 0.45 }, wait: { a: 0.5, b: 0.3, x: 0 }, pray: { x: 0 }, clap: { x: 0 } }, MV0 = { a: 0.66, b: 0.24, x: 0 }, mvOf = (m) => MV[m?.T?.use] || MV0;
'''
k=W.index("  talk: (t) =>");e=W.index("}) };",k)+5;W=W[:e-3]+",\n"+NEWH+W[e:].lstrip('\n')
JT=[("'cheer', 'palms']), new Set(","'cheer', 'palms', 'present', 'wait', 'pray', 'clap']), new Set("),("'peace', 'cheer', 'palms'])];","'peace', 'cheer', 'palms', 'point', 'think', 'whisper', 'wipe', 'pray', 'clap'])];"),
("palms: '?!', peace: '♥♥' };","palms: '?!', peace: '♥♥', point: 'AHA', think: '...', whisper: 'SHH', wipe: 'T_T', present: '<<<', wait: 'STOP', pray: 'PLZ', clap: '♪♪' };")]
for x,y in JT: assert W.count(x)==1,x;W=W.replace(x,y)
g=g.replace("const GLYPH = {","const GLYPH = { '.': ['.', '.', '.', '.', 'X'], S: ['XXX', 'X..', 'XXX', '..X', 'XXX'], T: ['XXX', '.X.', '.X.', '.X.', '.X.'], P: ['XXX', 'X.X', 'XXX', 'X..', 'X..'], L: ['X..', 'X..', 'X..', 'X..', 'XXX'], Z: ['XXX', '..X', '.X.', 'X..', 'XXX'], '<': ['..XX', '.XX.', 'XX..', '.XX.', '..XX'], '♪': ['..XX', '..X.', '..X.', 'XXX.', 'XX..'],",1)
i=W.index('  df: [[') if '  df: [[' in W else W.index('df: [[');j=W.index('] };',i);W=W[:j]+'], tu: '+TU+', td: '+TD+' };'+W[j+4:]
DU='du: [[0, 24], [3, 21], [6, 14], [8, 9], [11, 4], [13, 0]]';assert W.count(DU)==1;W=W.replace(DU,'du: [[0, 24], [2, 22.9], [4, 19.8], [6, 15.6], [8, 10.8], [10, 6.2], [12, 2.5], [14, 0.3], [15, 0]]')
js=W+t+g+open('suit20.js').read()
# 用力的動作結束時，身體彈到一半不能一格就回原位：彈的幅度慢慢收掉
i=L.index(" - ((b) => (b && RB.arm.some((m) => m?.want)");j=L.index("(BOUNCE[S.pose]);",i)+len("(BOUNCE[S.pose]);");L=L[:i]+" - bounceNow(dt);"+L[j:]
rep("function rigStep() {","""function bounceNow(dt) {
  const b = RB.arm.some((m) => m?.want) && BOUNCE[S.pose], k = 1 - Math.exp(-dt * 9); if (b) { RB.bw = b[1]; RB.b0 = Math.max(...RB.arm.map((m) => m?.t0 || 0)); }
  RB.ba = (RB.ba || 0) + ((b ? b[0] : 0) - (RB.ba || 0)) * k; return RB.ba < 0.02 ? 0 : RB.ba * (Math.hypot(Math.sin((S.t - RB.b0) * RB.bw), 0.3) - 0.3) / 0.744 * Math.max(...RB.arm.map((m) => m?.up || 0));
}
function rigStep() {""")
rep("const u = (S.t - (m?.d0 ?? -9)) / 0.12; return u > 0 && u < 9 ? 9 * u * u * Math.exp(2 - 2 * u) : 0;","const n = SUIT(), u = (S.t - (m?.d0 ?? -9)) / (n ? 0.2 : 0.12); return u > 0 && u < 9 ? (n ? 2.5 : 9) * u * u * Math.exp(2 - 2 * u) : 0;")
rep("const BOUNCE = {",js+"const BOUNCE = {")
rep("if (AR) { rigStep(); rigBody(AR, look); }","if (AR) { rigStep(); if (suitOn()) suitBody(look); else rigBody(AR, look); }")
rep("drawBodyFx(BODYFX.g); texture(BODYFX.c, BODYFX.t); draw(BODYFX.t, [0, 0, W, H], { move: AR ? chestMove : body, n: AR ? 24 : 8 });\n    if (AR) rigArms(AR, look);","const suit = AR && suitOn(); if (!suit) { drawBodyFx(BODYFX.g); texture(BODYFX.c, BODYFX.t); draw(BODYFX.t, [0, 0, W, H], { move: AR ? chestMove : body, n: AR ? 24 : 8 }); }\n    if (AR && !suit) rigArms(AR, look); if (suit && SUT.nohead) { suitFront(look); return; }")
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
rep("alpha = 1, add = [0, 0, 0], additive = false } = {}) {","alpha = 1, add = [0, 0, 0], additive = false, fine = false, uv = null, cells = null } = {}) {")
# 只畫有內容的格子（12-29）：背帶、包包那張圖三分之二是空的，卻用很密的網格畫四次。第一次用到時照原圖算好哪些格子有畫，畫面逐點相同
rep("// rect：圖在畫面上的原始位置；move(x,y) 回傳變形後的位置\n","""// 圖上有內容的格子（往外多留 3 個像素給平滑取樣）：回傳要畫的三角形和要算的格點
const CELLS = {};
function cellsOf(name, n, m) {
  const key = name + ' ' + n + 'x' + m; if (key in CELLS) return CELLS[key]; CELLS[key] = null;   // 讀不到圖就照舊整張畫
  const im = IMG[name], w = im.width, h = im.height, c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0);
  let d; try { d = g.getImageData(0, 0, w, h).data; } catch { return null; } const ix = [], on = new Uint8Array((n + 1) * (m + 1));
  for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) {
    const x0 = Math.max(0, Math.floor((i * w) / n) - 3), x1 = Math.min(w, Math.ceil(((i + 1) * w) / n) + 3), y0 = Math.max(0, Math.floor((j * h) / m) - 3), y1 = Math.min(h, Math.ceil(((j + 1) * h) / m) + 3);
    let hit = false; for (let y = y0; y < y1 && !hit; y++) for (let x = x0; x < x1; x++) if (d[(y * w + x) * 4 + 3]) { hit = true; break; }
    if (hit) { const a = j * (n + 1) + i, b = a + n + 1; ix.push(a, a + 1, b, a + 1, b + 1, b); on[a] = on[a + 1] = on[b] = on[b + 1] = 1; }
  }
  return (CELLS[key] = { ix: new Uint16Array(ix), on });
}
// rect：圖在畫面上的原始位置；move(x,y) 回傳變形後的位置
""")
rep("  for (let j = 0; j <= m; j++) for (let i = 0; i <= n; i++) {\n    const px = x + (w * i) / n,","  for (let j = 0, v = 0; j <= m; j++) for (let i = 0; i <= n; i++, v++) {\n    if (cells && !cells.on[v]) { k += 4; continue; }\n    const px = x + (w * i) / n,")
rep("  const ix = grid(n, m); gl.bufferData(","  const ix = cells ? cells.ix : grid(n, m); gl.bufferData(")
rep("data[k++] = i / n; data[k++] = j / m;","data[k++] = uv ? uv[0] + ((uv[2] - uv[0]) * i) / n : i / n; data[k++] = uv ? uv[1] + ((uv[3] - uv[1]) * j) / m : j / m;")
# 手勢結束後要記得是哪個手勢，直到完全放下；不記的話後半段會改用揮手的時間表，手腕一格跳一百多像素
rep("{ m.T = m.old = null; continue; }","{ if (m.T) m.lt = m.T; m.T = m.old = null; continue; }")
L,n_=re.subn(r"(?<![\w.])m\.T\?\.use","(m.T || m.lt)?.use",L);assert n_==3,n_
assert L.count("MV[m?.T?.use]")==1;L=L.replace("MV[m?.T?.use]","MV[(m?.T || m?.lt)?.use]")
# 首頁只載身上那一套：平常那套的素材後綴是 _plain，不在 WEAR 裡，要另外認；沒做新身體的衣服，手也不用載
rep("  if (!window.LAB_LEAN) return true;\n","  if (!window.LAB_LEAN) return true;\n  if (/^suit_/.test(n) && (!A.suit?.[S.outfit || 'plain'] || !(/^suit_h_/.test(n) || n.endsWith('_' + (S.outfit || 'plain'))))) return false;\n")
rep("a = ((S.head.a + G.a + 2.2 * Math.sin(S.t * 0.8)","a = ((S.head.a + G.a + (SU.lean || 0) + 2.2 * Math.sin(S.t * 0.8)")
# ---- 臉轉正（12-28 亞澤：平常要站正，下巴偏了）：臉的圖從第一張起就歪頭 5.8 度，下巴偏右 15 點；頭髮、脖子是正的。臉緣、五官、眉毛、臉頰像素一起轉正，頭髮不動
FACE=r"""const FACE = { on: false, x: 1034.5, y: 402, tx: 1031, a: 5.8, e: 0 }, DEG = Math.PI / 180;
const FACE_TILT = { flat: -4.8, focus: -4.5, huff: -4.2, rage: -3.3, angry: -3.2, grudge: -3.2, worry: -2.3, sulk: -1.4 };                                       // 這幾張的眼睛原本畫得比較不歪，五官少轉幾度
const faceSet = (x, y, w = 1, e = 0) => { const u = x - FACE.x, v = y - FACE.y, a = (FACE.a + e) * DEG, c = Math.cos(a), s = Math.sin(a); return [x + (FACE.tx + u * c - v * s - x) * w, y + (FACE.y + u * s + v * c - y) * w]; };
const faceR = (x, y) => Math.hypot((x - 1030) / 116, (y - 384) / 130);                                  // 1＝臉緣
// 臉型就是原來的圓臉、微微抬頭（12-29 亞澤）。照設定圖把下顎收尖、五官往下移過一版，頭髮蓋住的上半臉沒有跟著改，搖頭時像上下兩張臉接在一起。要改臉型就整張重畫，不要用程式只推看得到的那一段；改完跑 check/faceout20.cjs
const faceIn = (x, y, e = 0) => faceSet(x, y, 1, e);
const faceMove = (x, y) => (FACE.on ? headFast(...faceIn(x, y, FACE.e && FACE.e * (1 - smooth((faceR(x, y) - 0.78) / 0.2)))) : headMove(x, y));             // 臉上的圖層
const faceMix = (x, y, w) => { const [X, Y] = faceIn(x, y); return [x + (X - x) * w, y + (Y - y) * w]; };
const faceBack = (x, y) => headFast(...faceMix(x, y, 1 - smooth((faceR(x, y) - 1.04) / 0.36)));           // 臉緣跟著轉，外圈的頭髮慢慢不動
const faceShade = (x, y) => hairMove(...faceMix(x, y, smooth((faceR(x, y) - 0.76) / 0.2) * smooth((y - 380) / 40)));   // 頭髮落在臉上的影子：裡面跟著頭髮，外緣跟著臉緣
const cheekMove = (x, y) => (FACE.on ? (CHEEK.pat === 'base' ? headFast(x, y) : headFast(x - 6, y + 2)) : headMove(x, y));    // 臉頰的像素圖案留在原來的位置（跟左邊那束頭髮的相對位置不變）；愛心這類大圖案離嘴遠一點
const FACE_PART = /^(face_|lash_|mouth_)/;
"""
rep("const lockMove = (h) =>",FACE+"const lockMove = (h) =>")
rep("{ move: rig ? headFast : headMove, n: rig ?","{ move: rig ? (name === 'head_bare' ? faceBack : FACE_PART.test(name) ? faceMove : headFast) : headMove, n: rig && (name === 'head_bare' || name.startsWith('face_')) ? 44 : rig ?")
rep("    if (rig) headTable();","    FACE.on = !!rig; FACE.e = FACE_TILT[st] || 0; if (rig) headTable();")
rep("draw(TEX.hair_shade, A.at.hair_shade, { move: hairMove,","draw(TEX.hair_shade, A.at.hair_shade, { move: faceShade,")
rep("{ move: (px, py) => headFast(x + (px - x) * c2","{ move: (px, py) => cheekMove(x + (px - x) * c2")
rep("draw(BROW.tex, BROW.at, { move: headMove,","draw(BROW.tex, BROW.at, { move: faceMove,")
rep("stretch(expr, headMove);","stretch(expr, faceMove);")
rep("c = t.to ? headMove(...t.to)","c = t.to ? headMove(...(FACE.on ? faceIn(...t.to) : t.to))")
# 眉毛離眼睛近一點（12-29）：設定圖的眉毛離上眼緣約 17 點，原本平常那對離 32 點；本來就壓低的眉形（生氣、嘟嘴）不動
import json,cv2,numpy as np
def browlow(A=json.load(open('work/lab/assets/assets.json'))):
    D=np.pi/180;o={}
    def rot(p): p=np.asarray(p,float);u,v=p[...,0]-1034.5,p[...,1]-402;c,s=np.cos(5.8*D),np.sin(5.8*D);return np.stack([1031+u*c-v*s,402+u*s+v*c],-1)
    for n,b in A['brows'].items():
        l='lash_'+{'normal':'open'}.get(n,n);yy,xx=np.nonzero(cv2.imread(f'work/lab/assets/{l}.webp',-1)[...,3]>128);p=rot(np.stack([xx+A['at'][l][0],yy+A['at'][l][1]],-1));o[n]=[]
        for d,(x0,x1) in (('l',(945,1010)),('r',(1055,1120))): q=rot(b[d]['dn']);g=np.percentile(p[(p[:,0]>x0)&(p[:,0]<x1),1],1)-q[len(q)//2][1];t=np.clip((g-14)/16,0,1);o[n].append(round(float(10*t*t*(3-2*t)),1))
    return o
rep("const BROW = { l: 0,","const BROW_LOW = "+json.dumps(browlow()).replace('"','')+";      // 每種眉形往下移多少（左、右）\nconst BROW = { l: 0,")
rep("to = [of(nl, 'l'), of(nr, 'r')].flatMap((b) => [b.up, b.dn]).flat(2);","low = (n, i) => (FACE.on ? (BROW_LOW[n] || BROW_LOW.normal)[i] : 0), to = [[of(nl, 'l'), low(nl, 0)], [of(nr, 'r'), low(nr, 1)]].flatMap(([b, d]) => [b.up, b.dn].map((e) => e.map(([x, y]) => [x, y + d]))).flat(2);")
# ---- 全身畫面（畫布比 1300 高）：腰以下不跟著上半身縮放，蹲、跳時整個人一起上下，腿那幾層才接得住
rep("const PIV_HEAD = [1026, 515];","const PIV_HEAD = [1026, 515];\nconst FULL = PET_ONLY && CHT > 1300, waistK = (y) => (FULL ? smooth((y - 722) / 230) : 0);\nconst seatMap = (X, Y) => camMap(SEAT.x + (X - 1025) * SEAT.z, SEAT.y + (Y - 722) * SEAT.z);\nconst body = (x, y) => seatMap(...bodyLocal(x, y));")
rep("function body(x, y) {   ","function bodyLocal(x, y) {")
rep("x = 1025 + (x - 1025) * (1 - 0.09 * k); y = 722 + (y - 722) * (1 + 0.13 * k) - Math.max(0, k) * 26; }","const wk = 1 - waistK(y); x = 1025 + (x - 1025) * (1 - 0.09 * k * wk); y = 722 + (y - 722) * (1 + 0.13 * k * wk) - Math.max(0, k) * 26 + (FULL ? Math.max(0, -k) * 16 : 0); }")
rep("  S.eyes = eyes;\n","  S.eyes = eyes; { const h = S.t - (S.hop ?? -9), k = h < 0.14 || h > 1 ? 0 : -Math.cos((h - 0.14) * 17) * Math.exp(-(h - 0.14) * 6); S.leap = FULL ? Math.max(0, k) * 12 : 0; }   // 跳起來時腳離地多少（全身畫面）\n")
rep("const G = GEST.now, le = 1 + G.lean;","const G = GEST.now, le = 1 + G.lean * (1 - waistK(y));")
rep("  return camMap(SEAT.x + (X - 1025) * SEAT.z, SEAT.y + (Y - 722) * SEAT.z);   // 最後套鏡頭（特寫、推近）\n}","  return [X, Y];                                                 // 坐位、鏡頭（特寫、推近）在 seatMap 套\n}")
rep("  if (!window.LAB_LEAN) return true;\n","  if (/^suit_(legs|legsh|skirt|skirtsh|tail)_/.test(n) && !FULL) return false;   // 下半身：全身畫面才載\n  if (!window.LAB_LEAN) return true;\n")
# ---- 帽繩：新身體的繩子照立繪的長度垂著，只輕輕晃（每五秒整條飄起來只留給繩子末端會發光的造型）；out＝繩尾往外斜多少點，沒給的是舊衣服
rep("list.forEach(([s, ax, ay, len0, side, ph]) => {","list.forEach(([s, ax, ay, len0, side, ph, out, bare]) => {")
rep("    g.fillStyle = look.hole; g.strokeStyle = look.line; g.lineWidth = 2; g.beginPath(); g.arc(ax, ay, 8, 0, 7); g.fill(); g.stroke(); g.fillStyle = '#28124a'; g.beginPath(); g.arc(ax, ay, 4.5, 0, 7); g.fill();","    if (!bare) { g.fillStyle = look.hole; g.strokeStyle = look.line; g.lineWidth = 2; g.beginPath(); g.arc(ax, ay, 8, 0, 7); g.fill(); g.stroke(); g.fillStyle = '#28124a'; g.beginPath(); g.arc(ax, ay, 4.5, 0, 7); g.fill(); }   // bare：繩孔已經畫在衣服圖上")
rep("const len = len0, sw = Math.sin(LURE.th[s]);","const hang = out != null && !S.lure, len = out != null && S.lure ? 96 : len0, cap = Math.min(0.3, 26 / len), sn = Math.sin(LURE.th[s]), sw = hang ? cap * Math.tanh(sn / cap) : sn, bow = (q) => (hang ? out * q ** 0.6 : 15 * q ** 2);")
rep("** 6 * Math.min(1, len / 100) ** 2, pts = [];","** 6 * Math.min(1, len / 100) ** 2 * (hang ? 0.05 : 1), pts = [];")
rep("ax + side * (15 * q ** 2 + 28 * up * q ** 2.2)","ax + side * (bow(q) + 28 * up * q ** 2.2)")
rep("for (const [wd, col] of [[10, look.line], [7, look.cord]]) { g.strokeStyle = col; g.lineWidth = wd; g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke(); }","for (const [wd, col, o] of hang ? [[11.6, look.line, 0], [8.2, look.cord, 0], [2, 'rgba(190,180,240,.32)', -1.9]] : [[10, look.line, 0], [7, look.cord, 0]]) { g.strokeStyle = col; g.lineWidth = wd; g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x + o, y) : g.moveTo(x + o, y))); g.stroke(); }")
rep("else for (const t of tips) (look.fur ? plainBall : aglet)(g, ...t, look.fur);","else for (const t of tips) (look.fur ? plainBall : suitOn() ? cordTip : aglet)(g, ...t, look.fur);")
rep("function aglet(g, s, x, y, ang) {","""function cordTip(g, s, x, y, ang) {                              // 立繪的繩頭：一圈凸起＋一小截收口，跟繩子同色
  g.save(); g.translate(x, y); g.rotate(ang); g.lineWidth = 2; g.strokeStyle = '#2c2858';
  for (const [w, h, top, r, col] of [[9.6, 12, -5, 2, '#5d5690'], [13.4, 8.6, -12.5, 3.4, '#7770ad']]) { g.fillStyle = col; g.beginPath(); g.roundRect(-w / 2, top, w, h, r); g.fill(); g.stroke(); }
  g.fillStyle = 'rgba(225,220,255,.75)'; g.beginPath(); g.ellipse(-2.4, -9.3, 1.9, 1.3, -0.4, 0, 7); g.fill(); g.restore();
}
function aglet(g, s, x, y, ang) {""")
import gesture20;L=gesture20.apply(L)      # 說話手勢的節奏
import mood20;L=mood20.apply(L)            # 難過時的臉與說話的嘴
open('work/lab/lab.js','w').write(L);print('lab.js',len(L))
