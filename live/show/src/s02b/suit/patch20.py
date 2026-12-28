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
HO2=[("function wavePure(m) {","const upT = (t) => (t < 0.75 ? track(WAVE.tu, t) / 24 : t - 0.0167), dnT = (d) => (d < 0 ? -1 : d < 0.74 ? track(WAVE.td, d) / 28 : 1), DN = 0.76;   // 實際秒數 → 動作進度\nfunction wavePure(m) {"),
("const use = m.T?.use || 'wave', t = Math.max(0, S.t - (m.r0 ?? m.t0)), d = m.want ? -1 : Math.max(0, S.t - m.d0), [u, f] = at(t, d), g = at(Math.max(0, t - 0.06), d < 0 ? -1 : Math.max(0, d - 0.06))[1];","const use = m.T?.use || 'wave', t0 = Math.max(0, S.t - (m.r0 ?? m.t0)), t = upT(t0), d = m.want ? -1 : Math.max(0, S.t - m.d0), [u, f] = at(t, dnT(d)), g = at(upT(Math.max(0, t0 - 0.06)), d < 0 ? -1 : dnT(Math.max(0, d - 0.06)))[1];"),
("t < 0.33 ? 'B' : t < 0.4 ? 'D' : t < 0.47 ? 'E'","t < 0.31 ? 'B' : t < 0.39 ? 'D' : t < 0.49 ? 'E'"),
("d < 0.05 ? '' : d < 0.11 ? 'E' : d < 0.18 ? 'F' : 'G'","d < 0.08 ? '' : d < 0.15 ? 'E' : d < 0.22 ? 'F' : 'G'")]
for x,y in HO2: assert W.count(x)==1,x;W=W.replace(x,y)
i=W.index('  df: [[') if '  df: [[' in W else W.index('df: [[');j=W.index('] };',i);W=W[:j]+'], tu: '+TU+', td: '+TD+' };'+W[j+4:]
js=W+t+g+open('suit20.js').read()
rep("const BOUNCE = {",js+"const BOUNCE = {")
rep("if (AR) { rigStep(); rigBody(AR, look); }","if (AR) { rigStep(); if (suitOn()) suitBody(look); else rigBody(AR, look); }")
rep("drawBodyFx(BODYFX.g); texture(BODYFX.c, BODYFX.t); draw(BODYFX.t, [0, 0, W, H], { move: AR ? chestMove : body, n: AR ? 24 : 8 });\n    if (AR) rigArms(AR, look);","const suit = AR && suitOn(); if (suit) LURE.on = false; else { drawBodyFx(BODYFX.g); texture(BODYFX.c, BODYFX.t); draw(BODYFX.t, [0, 0, W, H], { move: AR ? chestMove : body, n: AR ? 24 : 8 }); }\n    if (AR && !suit) rigArms(AR, look); if (suit && SUT.nohead) { suitFront(look); return; }")
rep("    if (AR) rigArms(AR, look);\n  }\n  if (PET_ONLY) return;","    if (suit) suitFront(look); else if (AR) rigArms(AR, look);\n  }\n  if (PET_ONLY) return;")
rep("m.up > (m.want ? 0.28 : 0.62) ? 1 : 0","m.up > (JOINT[i].has(m.T.use) && SUIT() ? 0 : m.want ? 0.28 : 0.62) ? 1 : 0")
rep("  let a = [0, 1].map((i) => (raised(i) ? armNow(i) : null));","  if (SUIT()) { const v = [0, 1].map((i) => (raised(i) ? armNow(i) : null)).filter(Boolean); if (v.every(jointWave)) return v; }\n  let a = [0, 1].map((i) => (raised(i) ? armNow(i) : null));")
rep("m.t0 = m.d0 = S.t; m.T = T;","if (!m.T || m.up < 0.05 || !m.want || !JOINT[i].has(m.T.use)) m.r0 = S.t; m.t0 = m.d0 = S.t; m.T = T;")
rep("  // 說話手勢：開口 0.5 秒後才抬手","  { const by = lift * -0.9 + RB.dip * 0.5 + G.y * 0.5; RB.bagy = spring('bagy', by, 9, 0.16, dt) - by; RB.hem = spring('hem', RB.tw, 6, 0.2, dt) - RB.tw; }\n  // 說話手勢：開口 0.5 秒後才抬手")
rep("Y + 6 * smooth((y - 702) / 18)]","Y + 6 * smooth((y - CHT + 18) / 18)]")
rep("const PET_ONLY = !!window.LAB_PET;","const CHT = window.LAB_PET ? Math.max(H, $(window.LAB_CANVAS || 'c').height) : H; const PET_ONLY = !!window.LAB_PET;")
rep("1.-p.y/360.,0,1);}'","1.-p.y/' + (CHT / 2).toFixed(1) + ',0,1);}'")
rep("gl.viewport(0, 0, CW, H); gl.clearColor(0, 0, 0, PET_ONLY","gl.viewport(0, 0, CW, CHT); gl.clearColor(0, 0, 0, PET_ONLY")
rep("window.LAB = { live: liveApi,","window.LAB = { suit: { state: suitState, at: tubeAt, on: suitOn }, live: liveApi,")
rep("!/^(wh_|a[fh][LR]_|body|head|","!/^(suit_|wh_|a[fh][LR]_|body|head|")
# 衣服、手的貼圖比顯示大：每個像素取四點平均，細線和毛邊才不會斷斷續續（臉和頭髮照舊，不動）
rep("gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, 'precision mediump float;varying vec2 v;uniform sampler2D t;uniform vec4 tint;uniform vec3 add;void main(){vec4 c=texture2D(t,v);gl_FragColor","const SS4 = gl.getExtension('OES_standard_derivatives');\ngl.attachShader(prog, shader(gl.FRAGMENT_SHADER, (SS4 ? '#extension GL_OES_standard_derivatives : enable\\n' : '') + '#ifdef GL_FRAGMENT_PRECISION_HIGH\\nprecision highp float;\\n#else\\nprecision mediump float;\\n#endif\\nvarying vec2 v;uniform sampler2D t;uniform vec4 tint;uniform vec3 add;uniform float ss;void main(){vec4 c;' + (SS4 ? 'if(ss>0.){vec2 a=dFdx(v)*ss,b=dFdy(v)*ss;c=(texture2D(t,v+.125*a+.375*b)+texture2D(t,v-.125*a-.375*b)+texture2D(t,v+.375*a-.125*b)+texture2D(t,v-.375*a+.125*b))*.25;}else ' : '') + 'c=texture2D(t,v);gl_FragColor")
rep("uA = gl.getUniformLocation(prog, 'add');","uA = gl.getUniformLocation(prog, 'add'), uS = gl.getUniformLocation(prog, 'ss');")
rep("  gl.uniform4f(uT, tint[0], tint[1], tint[2], alpha); gl.uniform3f(uA, add[0], add[1], add[2]);\n","  gl.uniform4f(uT, tint[0], tint[1], tint[2], alpha); gl.uniform3f(uA, add[0], add[1], add[2]); gl.uniform1f(uS, fine ? 1 : 0);\n")
rep("alpha = 1, add = [0, 0, 0], additive = false } = {}) {","alpha = 1, add = [0, 0, 0], additive = false, fine = false, uv = null } = {}) {")
rep("data[k++] = i / n; data[k++] = j / m;","data[k++] = uv ? uv[0] + ((uv[2] - uv[0]) * i) / n : i / n; data[k++] = uv ? uv[1] + ((uv[3] - uv[1]) * j) / m : j / m;")
open('work/lab/lab.js','w').write(L);print('lab.js',len(L))
