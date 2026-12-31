/* 格莉奇試玩台：WebGL 疊圖層（可變形網格）＋兩張 2D 畫布當前景與身上的小物件 */
const W = 1280, H = 720, $ = (id) => document.getElementById(id);
/* 直播模式（live/lab.html 設 window.LAB_LIVE）：不建操控面板、不讀瀏覽器存的螢幕位置，由 lab-pet.js 接大腦的事件。 */
const LIVE_MODE = !!window.LAB_LIVE || !!window.LAB_PET;
const LIVE = { screen: null, tex: null, idle: null, level: 0, upAt: 0, lastMove: -99, cueAt: -99 };
const CW = window.LAB_PET ? Math.max(W, $(window.LAB_CANVAS || 'c').width) : W;   // 只畫角色時畫布可以比 1280 寬（1450＝她在正中間、兩手伸開都放得下，右手的袖子才不會被切掉）
const CHT = window.LAB_PET ? Math.max(H, $(window.LAB_CANVAS || 'c').height) : H; const PET_ONLY = !!window.LAB_PET;   // 首頁桌寵：只畫角色、背景透明（live/lab-pet.js 設定 window.LAB_PET）
const gl = $(window.LAB_CANVAS || 'c').getContext('webgl', { premultipliedAlpha: true, preserveDrawingBuffer: true });
if (!gl) { window.dispatchEvent(new Event('lab-broken')); throw Error('試玩台：瀏覽器不給 WebGL 畫布'); }
const A = ASSETS, IMG = {}, TEX = {};
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const smooth = (v) => { v = clamp(v); return v * v * (3 - 2 * v); };
const back = (v) => { v = clamp(v); return 1 + 2.7 * (v - 1) ** 3 + 1.7 * (v - 1) ** 2; };   // 彈出感
const rnd = (a, b) => a + Math.random() * (b - a);

/* ---------- WebGL ---------- */
function shader(type, src) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw gl.getShaderInfoLog(s); return s; }
let aP, aU, uT, uA, uS, uD, buf, ibuf;
function glSetup() {                                            // 開頁做一次；顯示卡程序中途重開、畫布還回來時再做一次（glRestore）
  const prog = gl.createProgram();
  gl.attachShader(prog, shader(gl.VERTEX_SHADER, 'attribute vec2 p,uv;varying vec2 v;void main(){v=uv;gl_Position=vec4(p.x/' + (CW / 2).toFixed(1) + '-1.,1.-p.y/' + (CHT / 2).toFixed(1) + ',0,1);}'));
  const SS4 = gl.getExtension('OES_standard_derivatives');
gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, (SS4 ? '#extension GL_OES_standard_derivatives : enable\n' : '') + '#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\nvarying vec2 v;uniform sampler2D t;uniform vec4 tint;uniform vec3 add;uniform float ss;uniform float deep;void main(){vec4 c;' + (SS4 ? 'if(ss>1.5){vec2 a=dFdx(v),b=dFdy(v);c=vec4(0.);for(int i=0;i<4;i++)for(int j=0;j<4;j++)c+=texture2D(t,v+(float(i)*.25-.375)*a+(float(j)*.25-.375)*b);c*=.0625;}else if(ss>0.){vec2 a=dFdx(v)*ss,b=dFdy(v)*ss;c=(texture2D(t,v+.125*a+.375*b)+texture2D(t,v-.125*a-.375*b)+texture2D(t,v+.375*a-.125*b)+texture2D(t,v-.375*a+.125*b))*.25;}else ' : '') + 'c=texture2D(t,v);if(deep>0.)c.rgb=pow(c.rgb/max(c.a,.004),vec3(1.+deep))*c.a;gl_FragColor=vec4(c.rgb*tint.rgb+add*c.a,c.a)*tint.a;}'));
  gl.linkProgram(prog); gl.useProgram(prog);
  aP = gl.getAttribLocation(prog, 'p'); aU = gl.getAttribLocation(prog, 'uv'); uT = gl.getUniformLocation(prog, 'tint'); uA = gl.getUniformLocation(prog, 'add'), uS = gl.getUniformLocation(prog, 'ss'), uD = gl.getUniformLocation(prog, 'deep');
  gl.enableVertexAttribArray(aP); gl.enableVertexAttribArray(aU);
  buf = gl.createBuffer(); ibuf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ibuf);
  gl.enable(gl.BLEND);
}
glSetup();
function texture(src, t = gl.createTexture()) {
  gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
  for (const [k, v] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  return t;
}
const GRIDS = {};
function grid(nx, ny) {
  const key = nx + 'x' + ny; if (GRIDS[key]) return GRIDS[key];
  const idx = [];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + nx + 1; idx.push(a, a + 1, b, a + 1, b + 1, b); }
  return (GRIDS[key] = new Uint16Array(idx));
}
// 圖上有內容的格子（往外多留 3 個像素給平滑取樣）：回傳要畫的三角形和要算的格點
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
function draw(tex, rect, { move, n = 1, m = n, tint = [1, 1, 1], alpha = 1, add = [0, 0, 0], additive = false, fine = false, uv = null, cells = null, deep = 0 } = {}) {
  const [x, y, w, h] = rect, data = new Float32Array((n + 1) * (m + 1) * 4); let k = 0;
  for (let j = 0, v = 0; j <= m; j++) for (let i = 0; i <= n; i++, v++) {
    if (cells && !cells.on[v]) { k += 4; continue; }
    const px = x + (w * i) / n, py = y + (h * j) / m, q0 = move ? move(px, py) : [px, py], q = camWorld ? camMap(q0[0], q0[1]) : q0;
    data[k++] = q[0]; data[k++] = q[1]; data[k++] = uv ? uv[0] + ((uv[2] - uv[0]) * i) / n : i / n; data[k++] = uv ? uv[1] + ((uv[3] - uv[1]) * j) / m : j / m;
  }
  gl.blendFunc(gl.ONE, additive ? gl.ONE : gl.ONE_MINUS_SRC_ALPHA);
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.bufferData(gl.ARRAY_BUFFER, data, gl.STREAM_DRAW);
  gl.vertexAttribPointer(aP, 2, gl.FLOAT, false, 16, 0); gl.vertexAttribPointer(aU, 2, gl.FLOAT, false, 16, 8);
  const ix = cells ? cells.ix : grid(n, m); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.STREAM_DRAW);
  gl.uniform4f(uT, tint[0], tint[1], tint[2], alpha); gl.uniform3f(uA, add[0], add[1], add[2]); gl.uniform1f(uS, fine ? (showOn() && SCENE.z < 2 ? 2 : 1) : 0); gl.uniform1f(uD, deep);
  gl.drawElements(gl.TRIANGLES, ix.length, gl.UNSIGNED_SHORT, 0);
}
const LAYERS = [], layer = (L = {}) => { const c = document.createElement('canvas'); c.width = W; c.height = H; if (!LAYERS.includes(L)) LAYERS.push(L); return Object.assign(L, { c, g: c.getContext('2d'), t: gl.createTexture() }); };   // 每一層都登記，畫布重建時整批換新
const BACK = layer(), BODYFX = layer(), FRONT = layer();
const flush = (L) => { texture(L.c, L.t); draw(L.t, [0, 0, W, H]); };

/* ---------- 狀態 ---------- */
const S = {
  t: 0, sx: 0, sy: 0, layout: 'chat', lk: 0, room: 'new', time: 'dusk', focus: false, autoDark: false, expr: null, pose: null, mouth: 'closed', open: 0, talkedAt: -9, badge: ['ERROR', '#ff4a4a'], badgeAt: 0,
  outfit: new URLSearchParams(location.search).get('outfit') ?? window.LAB_OUTFIT ?? '', cat: new URLSearchParams(location.search).get('cat') ?? window.LAB_CAT ?? '', cos: new URLSearchParams(location.search).get('cos') ?? window.LAB_COS ?? '', talk: null, solo: 0, shake: 0, glitch: 0, ant: { k: 0, v: 0 }, head: { a: 0, v: 0 },
  tint: [1, 1, 1], add: [0, 0, 0], dark: 0, spot: 0, lampBoost: 0, blink: 0, nextBlink: 2, gaze: null, nextGaze: 3,
};
// 表情圖自帶漫畫嘴（12-22 亞澤：漫畫嘴要留，說話時不能露出原嘴，嘴一定要會動）。素材由 mouths.py 產生：
// 張嘴的格子改畫補好皮膚的 expr_<表情>_nm，star、angry、shock 用自己的嘴照嘴型拉開，smug、shy 疊去底的一般嘴型；閉嘴時照原表情。
const OWN_MOUTH = new Set(['smug', 'star', 'angry', 'shock', 'shy', 'cry', 'surprise', 'huff', 'sulk', 'rage',
  'laugh', 'happycry', 'holdlaugh', 'wry', 'mischief', 'worry', 'confused', 'focus', 'guilty', 'grudge', 'relief', 'blank', 'sad', 'flat']);   // 第二排是 12-27 第二批，sad、flat 是 12-29
const STRETCH_MOUTH = new Set(['star', 'angry', 'rage', 'shock', 'surprise', 'laugh', 'relief', 'worry', 'blank']);
const ART_OF = { sad: 'worry' }, artOf = (e) => ART_OF[e] || e;   // 借別張的眼睛和眉毛，只換嘴
const REST_MOUTH = { sad: ['mouth_happycry', 1025, 455, 32, 9] };   // 不說話時的嘴：微笑那條線上下翻過來，嘴角微微往下（左、上、寬、高）
const DOWN_TALK = new Set(['cry', 'sad']);                       // 難過時說話：張開的嘴角往下，不用平常那組往上的
const SMALL_MOUTH = new Set(['flat', 'huff', 'sulk', 'holdlaugh', 'grudge', 'guilty', 'focus', 'confused']);   // 嘴抿著的表情，說話時嘴張小一點
// 姿勢圖也照同一套：張嘴的拉開壓扁，一條線的疊一般嘴型。值是 mouths.py 切出來的嘴
// 衣服總表（12-28）：新增一套只在這裡加一行。name＝按鈕名稱；cord＝帽繩顏色與毛球大小（fur）；shiftX＝記者連線時往右移多少（圖靠右切齊的寬衣服才要）。
// 素材用檔名對應：body_<代號> 必備，pose_<姿勢>_<代號> 可以慢慢補。規格與檢查見 衣服標準.md、wear_check.py
const WEAR = {
  '': { name: '平常', cord: { hole: '#c4cdf4', line: '#2c2858', cord: '#625ba0' } },
  black: { name: '黑底白刷毛', cord: { hole: '#e9ecfa', line: '#5a6088', cord: '#ffffff', fur: 54 } },
  snow: { name: '白色羊羔絨', cord: { hole: '#f4f6ff', line: '#a9b4e0', cord: '#ffffff', fur: 54 } },
  cloud: { name: '白色厚毛邊', cord: { hole: '#f4f6ff', line: '#a9b4e0', cord: '#eaf3ff', fur: 58 } },
  fox: { name: '白色長毛', cord: { hole: '#f6f0ff', line: '#a99bdc', cord: '#d9caff', fur: 56 }, shiftX: 98 },
  xmas: { name: '聖誕裝', cord: { hole: '#e9dfe6', line: '#7a5a66', cord: '#fff6f4', fur: 46 } },
};
const WEAR_SUFFIX = Object.keys(WEAR).map((o) => (o ? '_' + o : ''));
const POSE_STRETCH = new Set(WEAR_SUFFIX.flatMap((o) => ['cheer', 'head', 'peace', 'wait', 'wave', 'clap'].map((q) => q + o)));
const SMILE_REST = new Set(['star', 'laugh', 'relief', ...WEAR_SUFFIX.flatMap((o) => ['cheer' + o, 'peace' + o, 'wave' + o, 'clap' + o])]);   // 合嘴時換成微笑線
const OPEN = { a: 1.05, o: 0.85, e: 0.65, i: 0.4, u: 0.5, closed: 0 };   // 張開幾成；從合嘴到全開都要有，不然看起來一直張著講（12-23）
let FX = [];                     // 進行中的效果
let timeline = [];               // 排好時間的動作
let recording = null;
function trackMove(end) {
  if (recording) recording.until = Math.max(recording.until, end);
}
function during(job, fn) {
  const prev = recording;
  recording = job;
  try { fn(); } finally { recording = prev; }
}
const at = (sec, fn) => {
  const job = recording;
  trackMove(S.t + sec);
  timeline.push({ t: S.t + sec, fn: job ? () => during(job, fn) : fn });
};
function reset() {
  LED.manual = null; GEST.name = null;
  FX = []; timeline = []; Object.assign(S, { hat: null, prop: null, expr: null, pose: null, talk: null, solo: 0, shake: 0, glitch: 0, tint: [1, 1, 1], add: [0, 0, 0], dark: 0, spot: 0, gaze: null });
  badge('ERROR', '#ff4a4a'); $('bubble').hidden = true;
}
function badge(text, color = '#8cffbe', sec = 5) { S.badge = [text, color]; S.badgeAt = S.t; S.badgeFor = sec; }      // sec 秒後自己收回 ERROR；招式裡兩次換字最多隔 4.4 秒
// 這幾張臉把嘴畫死在圖上（吐舌、小圓嘴），說話時只換眼睛，講完才露出整張表情 1.4 秒（亞澤 12-23：說話時漫畫嘴不能露出來）
const SPEAK_EYES = { wink: 'happy', sleepy: 'half' };
const justSpoke = (sec) => S.t - S.talkedAt < sec;
function face(e, dur) {
  const cheer = S.t < CD.cheer && S.pose;
  if (e !== S.expr && GEST_OF[e]) gesture(GEST_OF[e]);
  S.expr = e; if (!vowOn()) S.pose = null; if (cheer) S.pose = cheer; S.brow = null; S.glitch = 0.14;
  const clear = () => { if (S.expr !== e) return; if (SPEAK_EYES[e] && justSpoke(1.7)) { at(0.2, clear); return; } S.expr = null; };
  if (dur) at(dur, clear);
}
function brow(name, dur) { S.brow = name || null; if (dur) at(dur, () => { if (S.brow === name) S.brow = null; }); }   // 換眉毛：brow('worry')、brow('angry|worry', 2)；換表情會自動還原
function pose(p, dur) { if (p !== 'oath' && vowOn()) return; const g = ARMS[p] && suitRig() ? 0 : 0.18; S.pose = p; S.expr = null; S.glitch = g; if (dur) at(dur, () => { if (S.pose === p) { S.pose = null; S.glitch = g; } }); }   // 會動的手自己舉起來，不用雜訊遮換圖
function say(text, sec) {
  if (LIVE_MODE && !say.real) return;             // 直播時字幕與聲音由大腦的 say 事件負責，招式裡的台詞不另外出聲
  const dur = sec || clamp(text.length * 0.17, 1.2, 5);
  S.talk = { until: S.t + dur, next: 0 };
  const b = $('bubble'); b.textContent = text; b.hidden = false; const id = (say.id = (say.id || 0) + 1);
  at(dur + 1.4, () => { if (say.id === id) b.hidden = true; });
}
const kick = (v = 1) => { S.ant.v += 60 * v; S.head.v += rnd(-8, 8) * v; };

/* ---------- 前景效果：每個是 {start,dur,draw(g,u,left)} ---------- */
function fx(dur, drawFn, delay = 0, where = 'front') { trackMove(S.t + delay + dur); FX.push({ start: S.t + delay, dur, draw: drawFn, where }); }
const FONT = '900 40px "Noto Sans TC",system-ui,sans-serif';
function txt(g, s, x, y, size, fill, stroke = '#2a1648', sw = 8) {
  g.font = `900 ${size}px "Noto Sans TC",system-ui,sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.lineJoin = 'round'; g.lineWidth = sw; g.strokeStyle = stroke; g.strokeText(s, x, y); g.fillStyle = fill; g.fillText(s, x, y);
}
const fade = (u, left, i = 0.2, o = 0.3) => Math.min(1, u / i, left / o);
function popText(s, x, y, size, color, dur = 1.2, delay = 0, rot = 0, where = 'front') {
  fx(dur, (g, u, left) => { g.save(); g.translate(x, y); g.rotate(rot); g.scale(back(u / 0.28), back(u / 0.28)); g.globalAlpha = clamp(left / 0.25); txt(g, s, 0, 0, size, color); g.restore(); }, delay, where);
}
// 像素問號
const QMARK = ['01110', '10001', '00001', '00110', '00100', '00000', '00100'];
function pixelQ(g, x, y, s, a) {
  g.globalAlpha = a; const p = s / 5;
  for (const [dx, col] of [[p * 0.5, '#3a1d66'], [0, '#fff']]) { g.fillStyle = col; QMARK.forEach((r, j) => [...r].forEach((c, i) => c === '1' && g.fillRect(x + i * p + dx - s / 2, y + j * p + dx - s * 0.7, p + 0.6, p + 0.6))); }
  g.globalAlpha = 1;
}
const rgba = (hex, a) => `rgba(${[1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).join(',')},${a})`;
function chamfer(g, x, y, w, h, c) { g.beginPath(); g.moveTo(x + c, y); g.lineTo(x + w, y); g.lineTo(x + w, y + h - c); g.lineTo(x + w - c, y + h); g.lineTo(x, y + h); g.lineTo(x, y + c); g.closePath(); }
// u：出現了幾秒，left：還剩幾秒。展開、浮動的變形會留在 g 上，之後畫的內容跟著走
function panel(g, x, y, w, h, title, color, u = 9, left = 9, beam = true) {
  const cx = x + w / 2, cy = y + h / 2, sx = smooth(u / 0.16) * smooth(left / 0.12), sy = Math.max(0.03, back(clamp((u - 0.12) / 0.24)) * smooth((left - 0.08) / 0.14));
  g.translate(cx, cy + 5 * Math.sin(S.t * 2 + x)); g.transform(1, -0.018, 0, 1, 0, 0); g.scale(sx, Math.min(sy, 1.08)); g.translate(-cx, -cy);
  if (u < 0.4 && Math.floor(u * 40) % 3 === 0) g.globalAlpha *= 0.45;                  // 投影剛打開時閃一下
  if (beam) {                                                                          // 下方的投射光束
    const lg = g.createLinearGradient(0, y + h, 0, y + h + 70); lg.addColorStop(0, rgba(color, 0.3)); lg.addColorStop(1, rgba(color, 0));
    g.fillStyle = lg; g.beginPath(); g.moveTo(x + 12, y + h + 6); g.lineTo(x + w - 12, y + h + 6); g.lineTo(cx + 26, y + h + 70); g.lineTo(cx - 26, y + h + 70); g.closePath(); g.fill();
  }
  g.fillStyle = rgba(color, 0.13); chamfer(g, x + 7, y - 7, w, h, 16); g.fill();       // 後面錯開的一層玻璃
  const bg = g.createLinearGradient(x, y, x + w, y + h); bg.addColorStop(0, 'rgba(16,30,70,.74)'); bg.addColorStop(1, 'rgba(34,16,66,.6)');
  g.fillStyle = bg; chamfer(g, x, y, w, h, 16); g.fill();
  g.save(); g.clip();
  g.fillStyle = rgba(color, 0.09); for (let i = y; i < y + h; i += 4) g.fillRect(x, i, w, 1);
  const sc = y + ((S.t * 70) % (h + 40)) - 20, band = g.createLinearGradient(0, sc - 18, 0, sc + 4); band.addColorStop(0, rgba(color, 0)); band.addColorStop(1, rgba(color, 0.28)); g.fillStyle = band; g.fillRect(x, sc - 18, w, 22);
  g.fillStyle = rgba(color, 0.22); g.fillRect(x, y, w, 24); g.restore();
  g.shadowColor = color; g.shadowBlur = 14; g.strokeStyle = color; g.lineWidth = 1.5; chamfer(g, x, y, w, h, 16); g.stroke();
  g.lineWidth = 4; g.beginPath();
  for (const [px, py, dx, dy] of [[x - 6, y - 6, 1, 1], [x + w + 6, y - 6, -1, 1], [x - 6, y + h + 6, 1, -1], [x + w + 6, y + h + 6, -1, -1]]) { g.moveTo(px + dx * 20, py); g.lineTo(px, py); g.lineTo(px, py + dy * 20); }
  g.stroke(); g.shadowBlur = 0;
  g.fillStyle = color; for (let i = 0; i < 3; i++) { g.globalAlpha *= i ? 0.6 : 1; g.fillRect(x + w - 16 - i * 12, y + 9, 7, 7); } g.globalAlpha = Math.min(1, g.globalAlpha / 0.36);
  g.font = '700 14px ui-monospace,"Noto Sans TC",monospace'; g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillText(title, x + 18, y + 13);
  if (w > 200) { g.font = '10px ui-monospace,monospace'; g.fillStyle = rgba(color, 0.75); g.textAlign = 'right'; g.fillText(`SYS ${(Math.floor(S.t * 7 + x) * 2654435761 >>> 0).toString(16).slice(0, 6).toUpperCase()}`, x + w - 18, y + h - 9); }
}
function holoBar(g, x, y, w, h, p, color) {
  g.strokeStyle = rgba(color, 0.7); g.lineWidth = 1.5; g.strokeRect(x, y, w, h);
  const n = Math.round(w / 14), cw = (w - 4) / n; g.shadowColor = color; g.shadowBlur = 9; g.fillStyle = color;
  for (let i = 0; i < Math.round(n * clamp(p)); i++) g.fillRect(x + 3 + i * cw, y + 3, cw - 3, h - 6);
  g.shadowBlur = 0;
}
function warnTri(g, x, y, s, a) {
  g.globalAlpha = a; g.beginPath(); g.moveTo(x, y - s); g.lineTo(x + s, y + s * 0.75); g.lineTo(x - s, y + s * 0.75); g.closePath(); g.fillStyle = '#ff5468'; g.fill(); g.lineWidth = 4; g.strokeStyle = '#3a1030'; g.stroke();
  g.fillStyle = '#fff'; g.fillRect(x - 3, y - s * 0.4, 6, s * 0.6); g.fillRect(x - 3, y + s * 0.35, 6, 6); g.globalAlpha = 1;
}
function heart(g, x, y, s, a, col = '#ff7ab8') {
  g.save(); g.translate(x, y); g.scale(s / 20, s / 20); g.globalAlpha = a; g.beginPath(); g.moveTo(0, 7); g.bezierCurveTo(-18, -6, -9, -20, 0, -9); g.bezierCurveTo(9, -20, 18, -6, 0, 7); g.fillStyle = col; g.fill(); g.lineWidth = 2.5; g.strokeStyle = '#4a1840'; g.stroke(); g.restore();
}
function chibi(n, x, y, text, dur, delay = 0, flip = false) {
  fx(dur, (g, u, left) => {
    const k = back(u / 0.3), img = IMG['chibi' + n], s = 190 * k, a = clamp(left / 0.25);
    g.globalAlpha = a; g.save(); g.translate(x, y); if (flip) g.scale(-1, 1); g.rotate(Math.sin(u * 9) * 0.04);
    g.shadowColor = '#fff'; g.shadowBlur = 12; g.drawImage(img, -s / 2, -s, s, s); g.shadowBlur = 0; g.restore();
    if (text && u > 0.15) txt(g, text, x, y + 16, 24, '#fff'); g.globalAlpha = 1;
  }, delay);
}
function steam(x, y, dur, delay = 0) {
  fx(dur, (g, u, left) => { for (let i = 0; i < 9; i++) { const p = (u * 0.9 + i / 9) % 1, r = 10 + p * 34; g.globalAlpha = (1 - p) * 0.75 * fade(u, left); g.fillStyle = '#fff'; g.beginPath(); g.arc(x + Math.sin(i * 2.4 + u * 3) * 40 * p + (i % 2 ? 46 : -46), y - p * 130, r, 0, 7); g.fill(); } g.globalAlpha = 1; }, delay, 'her');
}
function zaps(dur, delay = 0) {
  fx(dur, (g, u, left) => {
    g.lineJoin = 'bevel';
    for (let i = 0; i < 7; i++) {
      const a = i * 0.9 + Math.floor(u * 16), cx = 1035 + Math.cos(a) * rnd(150, 250), cy = 430 + Math.sin(a) * rnd(120, 230);
      g.beginPath(); g.moveTo(cx, cy); for (let k = 1; k < 6; k++) g.lineTo(cx + (1035 - cx) * k * 0.07 + rnd(-24, 24), cy + (430 - cy) * k * 0.07 + rnd(-24, 24));
      g.strokeStyle = 'rgba(80,170,255,.9)'; g.lineWidth = 9; g.stroke(); g.strokeStyle = '#fffbd0'; g.lineWidth = 3.5; g.stroke();
    }
  }, delay, 'her');
}
function rain(chars, dur, { up = false, colors = ['#ff8ad0', '#8ef0ff', '#ffe27a', '#b79bff'], candy = false, x0 = 0, x1 = W, delay = 0, n = 70, where = 'front' } = {}) {
  const P = Array.from({ length: n }, (_, i) => ({ x: rnd(x0, x1), d: rnd(0, dur * 0.7), v: rnd(220, 420), r: rnd(-3, 3), s: rnd(18, 34), c: colors[i % colors.length], ch: chars[i % chars.length] }));
  fx(dur + 1.2, (g, u) => {
    for (const p of P) {
      const a = u - p.d; if (a < 0) continue;
      const y = up ? 250 - a * p.v * 0.8 : -40 + a * p.v, x = p.x + (up ? Math.sin(a * 3 + p.r) * 60 + (p.x - (x0 + x1) / 2) * a * 0.6 : Math.sin(a * 2 + p.r) * 18);
      if (y > H + 40 || y < -40) continue;
      g.save(); g.translate(x, y); g.rotate(a * p.r);
      if (candy) {
        g.fillStyle = p.c; g.strokeStyle = '#4a1840'; g.lineWidth = 2.5;
        for (const s of [-1, 1]) { g.beginPath(); g.moveTo(s * p.s * 0.4, 0); g.lineTo(s * p.s * 0.9, -p.s * 0.35); g.lineTo(s * p.s * 0.9, p.s * 0.35); g.closePath(); g.fill(); g.stroke(); }
        g.beginPath(); g.arc(0, 0, p.s * 0.45, 0, 7); g.fill(); g.stroke(); g.fillStyle = 'rgba(255,255,255,.7)'; g.beginPath(); g.arc(-p.s * 0.14, -p.s * 0.14, p.s * 0.13, 0, 7); g.fill();
      } else txt(g, p.ch, 0, 0, p.s, p.c, '#1b0f36', 5);
      g.restore();
    }
  }, delay, where);
}
function focusLines(dur, delay = 0) {
  fx(dur, (g, u, left) => {
    g.globalAlpha = 0.5 * fade(u, left, 0.08, 0.2); g.fillStyle = '#fff';
    for (let i = 0; i < 60; i++) { const a = (i / 60) * 6.283 + rnd(-0.03, 0.03), r0 = rnd(300, 420), r1 = 1100, w = rnd(0.006, 0.02); g.beginPath(); g.moveTo(1035 + Math.cos(a) * r0, 420 + Math.sin(a) * r0 * 0.8); g.lineTo(1035 + Math.cos(a - w) * r1, 420 + Math.sin(a - w) * r1); g.lineTo(1035 + Math.cos(a + w) * r1, 420 + Math.sin(a + w) * r1); g.fill(); }
    g.globalAlpha = 1;
  }, delay, 'her');
}
function stamp(line1, line2, delay = 0, dur = 2.2) {
  fx(dur, (g, u, left) => {
    const k = u < 0.16 ? 2.6 - 1.6 * (u / 0.16) : 1; g.save(); g.translate(520, 270); g.rotate(-0.13); g.scale(k, k); g.globalAlpha = Math.min(u / 0.08, left / 0.3, 1);
    g.fillStyle = 'rgba(255,255,255,.93)'; g.fillRect(-270, -88, 540, 176); g.strokeStyle = '#e8356d'; g.lineWidth = 12; g.strokeRect(-270, -88, 540, 176); g.lineWidth = 3; g.strokeRect(-254, -72, 508, 144);
    txt(g, line1, 0, -32, 40, '#e8356d', '#fff', 4); txt(g, line2, 0, 32, 54, '#e8356d', '#fff', 4); g.restore();
  }, delay);
  at(delay + 0.14, () => { S.shake = 0.35; kick(0.6); });
}

/* ---------- 招式 ---------- */
const MOVES = {
  '逼——嗶！'() {
    badge('!!!', '#ff4a4a'); face('surprise', 1.6); S.shake = 0.7; kick(2); S.glitch = 0.3; focusLines(1.1);
    fx(1.5, (g, u) => { g.fillStyle = `rgba(255,60,90,${0.28 * (Math.sin(u * 22) > 0 ? 1 : 0) * clamp(1.5 - u)})`; g.fillRect(0, 0, W, H); });
    popText('逼——嗶！', 610, 190, 110, '#ff5f7e', 1.6, 0, -0.08); say('逼——嗶！', 1);
  },
  '運算過載'() {
    face('flat'); badge('運算中…', '#ffd257'); S.gaze = 'down'; say('……', 0.6);
    const Q = [[800, 230, 46], [1240, 260, 40], [890, 130, 70], [1180, 120, 84], [1010, 90, 56], [760, 380, 36], [700, 150, 58], [1225, 420, 52], [840, 300, 30]];
    Q.forEach(([x, y, s], i) => fx(5.6 - i * 0.22, (g, u, left) => pixelQ(g, x, y + Math.sin(u * 4 + i) * 7, s * back(u / 0.3), clamp(left / 0.2)), 0.5 + i * 0.22, 'her'));
    fx(3.8, (g, u, left) => {
      const k = smooth(u / 0.5); g.globalAlpha = fade(u, left); g.save(); panel(g, 42, 70, 370, 440, 'thinking.exe', '#66e8ff', u, left, false); g.font = '700 22px ui-monospace,monospace'; g.textAlign = 'left'; g.textBaseline = 'alphabetic'; g.fillStyle = '#9ff7ff';
      ['4KB ÷ 內褲 = ?', 'f(棉) = a(n+3)−2', 'IF 土 THEN 樹？', 'x = 4 − cm(−1)', '糖果 × 0 = 嗚'].forEach((s, i) => u > i * 0.25 && g.fillText(s, 60 - (1 - k) * 300, 120 + i * 38));
      g.strokeStyle = '#9ff7ff'; g.lineWidth = 3; const ox = 70 - (1 - k) * 300;
      [['開始', 340], ['想一下', 400], ['還是不懂', 460]].forEach(([s, y], i) => { if (u < 0.8 + i * 0.3) return; g.strokeRect(ox, y, 150, 36); g.fillText(s, ox + 22, y + 25); if (i) { g.beginPath(); g.moveTo(ox + 75, y - 24); g.lineTo(ox + 75, y); g.stroke(); } });
      if (u > 1.8) { g.beginPath(); g.moveTo(ox + 150, 478); g.lineTo(ox + 210, 478); g.lineTo(ox + 210, 358); g.lineTo(ox + 150, 358); g.stroke(); g.fillText('← 無限迴圈', ox + 218, 424); }
      g.restore(); g.globalAlpha = 1;
    }, 1.3);
    [[660, 90], [320, 90], [740, 520], [1220, 180]].forEach(([x, y], i) => fx(3.4 - i * 0.2, (g, u, left) => warnTri(g, x, y, 30 * back(u / 0.25), (Math.sin(u * 12) > -0.4 ? 1 : 0.25) * clamp(left / 0.2)), 2 + i * 0.2));
    at(2.6, () => { face('dizzy'); badge('過載', '#ff4a4a'); S.shake = 0.5; kick(1.5); });
    fx(2.6, (g, u, left) => { g.save(); g.translate(540, 300); panel(g, -170, -76, 340, 152, 'GLITCH-OS // ALERT', '#ff5468', u, left); txt(g, '運算過載', 0, -2, 46, '#ffb0bc', '#3a0a24', 5); holoBar(g, -135, 36, 270, 18, u * 0.9, '#ff5468'); g.restore(); }, 2.7);
    chibi('07', 560, 660, '這樣也可以！？', 2.2, 3.5); chibi('01', 790, 690, '欸？搞錯了嗎？', 1.7, 4.0);
    at(5.7, () => { face('smug', 2.6); S.gaze = null; badge('FEATURE', '#8cffbe'); say('這不是 Bug，是 Feature！'); });
    stamp('這不是 Bug', '是 Feature！', 6.1);
  },
  '偵探模式'() {
    S.solo = S.t + 11; badge('偵探模式', '#ffd257'); say('這案子……怪怪的。', 1.8);
    fx(9.2, (g, u, left) => {                                   // 全場暗下來，只剩聚光燈
      const k = smooth(u / 0.5) * clamp(left / 0.4); const x = camMap(...herRaw(1035, 372))[0] + (u < 3 ? Math.sin(u * 2.2) * 30 : 0);
      g.save(); g.fillStyle = `rgba(6,2,20,${0.8 * k})`; g.beginPath(); g.rect(0, 0, W, H); g.moveTo(x - 110, 0); g.lineTo(x - 330, H); g.lineTo(x + 330, H); g.lineTo(x + 110, 0); g.closePath(); g.fill('evenodd');
      const lg = g.createLinearGradient(0, 0, 0, H); lg.addColorStop(0, `rgba(255,240,190,${0.28 * k})`); lg.addColorStop(1, 'rgba(255,240,190,0)'); g.fillStyle = lg; g.beginPath(); g.moveTo(x - 110, 0); g.lineTo(x - 330, H); g.lineTo(x + 330, H); g.lineTo(x + 110, 0); g.fill(); g.restore();
    });
    at(0.45, () => pose('detective'));
    fx(3.2, (g, u, left) => {                                   // 紅線推理板
      const pts = [[150, 150, '糖果罐'], [430, 100, '昨晚 3 點'], [600, 300, '4KB'], [300, 400, '黑洞先生'], [110, 330, '腳印？'], [470, 500, '我的稿子']];
      g.globalAlpha = fade(u, left); g.strokeStyle = '#ff4466'; g.lineWidth = 2.5; g.shadowColor = '#ff4466'; g.shadowBlur = 10;
      for (let i = 1; i < pts.length; i++) { const p = clamp((u - i * 0.3) / 0.25); if (!p) continue; const [a, b] = [pts[i - 1], pts[i]]; g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p); g.stroke(); }
      pts.forEach(([x, y, s], i) => { if (u < i * 0.3) return; g.save(); panel(g, x - 78, y - 40, 156, 80, `CLUE_0${i + 1}`, i % 2 ? '#ff6f91' : '#66e8ff', u - i * 0.3, left, false); g.fillStyle = '#fff'; g.font = '700 23px "Noto Sans TC",sans-serif'; g.textAlign = 'center'; g.fillText(s, x, y + 14); g.restore(); });
      g.globalAlpha = 1;
    }, 0.9);
    at(2.2, () => say('動機是糖果。時間是半夜三點。', 2.2));
    at(4.4, () => { say('真相只有一個！', 1.4); badge('真相只有一個', '#ff4a4a'); S.shake = 0.5; kick(1.5); });
    focusLines(1.2, 4.4); popText('真相只有一個！', 500, 250, 84, '#ffe27a', 1.5, 4.4, -0.06);
    at(5.9, () => { pose('point'); say('兇手就是——', 1.1); });
    fx(1.2, (g, u) => { txt(g, '咚、咚、咚……'.slice(0, 2 + Math.floor(u * 6)), 420, 260, 48, '#fff'); }, 6.0);
    at(7.3, () => { pose('head'); say('……我自己。', 1.8); badge('兇手：格莉奇', '#ff4a4a'); S.shake = 0.6; });
    popText('兇手居然是我', 500, 300, 76, '#ff5f7e', 1.9, 7.3, 0.05); chibi('05', 640, 640, '', 1.9, 7.5);
    at(9.3, () => { pose(null); face('shy', 1.6); badge('結案', '#8cffbe'); });
  },
  '被電到'() {
    say('啊啊啊啊啊——', 1.4); face('shock'); badge('⚡⚡⚡', '#ffe27a'); S.shake = 1.4; S.zap = S.t + 1.3; kick(3); zaps(1.3);
    fx(1.3, (g, u) => { if (Math.floor(u * 18) % 2) { g.fillStyle = 'rgba(180,225,255,.28)'; g.fillRect(0, 0, W, H); } });
    popText('滋滋滋', 800, 170, 64, '#ffe27a', 1.3, 0, -0.2, 'her'); popText('滋滋', 1230, 330, 48, '#9ff7ff', 1.1, 0.2, 0.2, 'her');
    at(1.4, () => { face('dizzy', 1.6); badge('……', '#8cffbe'); say('……剛剛是誰漏電？'); }); steam(1035, 230, 1.8, 1.3);
  },
  '記憶體溢位'() {
    face('dizzy', 3.6); badge('OVERFLOW', '#ff4a4a'); say('裝、裝不下了啦——', 2); S.shake = 0.6; kick(2);
    rain(['0', '1', '4KB', '糖', '?', '@', '0x', 'null', '誰', '啥'], 3, { where: 'her', up: true, x0: 920, x1: 1150, n: 110 });
    fx(3.4, (g, u, left) => { g.globalAlpha = fade(u, left); const p = clamp(u / 2); panel(g, 90, 120, 360, 118, 'MEMORY // 記憶體', p < 0.9 ? '#ffd257' : '#ff5468', u, left); holoBar(g, 112, 166, 316, 30, p, p < 0.9 ? '#ffd257' : '#ff5468'); txt(g, `${(p * 9.6).toFixed(1)} / 4 KB`, 270, 185, 22, '#fff', '#1b0f36', 4); g.globalAlpha = 1; });
    at(3.6, () => { face('surprise', 1.6); badge('已清空', '#8cffbe'); say('……你是哪位？'); });
  },
  '過熱'() {
    face('cry'); badge('98°C', '#ff8a3a'); say('好熱、好熱、處理器要熟了……', 2.6); steam(1035, 270, 3.6);
    fx(4, (g, u, left) => { g.fillStyle = `rgba(255,90,20,${(0.2 + 0.08 * Math.sin(u * 7)) * fade(u, left, 1, 0.8)})`; g.fillRect(0, 0, W, H); });
    fx(3.8, (g, u, left) => { g.globalAlpha = fade(u, left); panel(g, 150, 130, 150, 320, 'CPU TEMP', '#ff8a3a', u, left); const p = clamp(u / 2.4); g.strokeStyle = 'rgba(255,190,140,.9)'; g.lineWidth = 2; g.strokeRect(205, 185, 40, 210); for (let i = 1; i < 8; i++) g.fillRect(250, 185 + i * 26, i % 2 ? 8 : 15, 2); g.shadowColor = '#ff4a3a'; g.shadowBlur = 16; g.fillStyle = '#ff4a3a'; g.fillRect(209, 391 - 202 * p, 32, 202 * p); g.beginPath(); g.arc(225, 405, 34, 0, 7); g.fill(); txt(g, `${Math.round(40 + 60 * p)}°`, 225, 430, 26, '#fff', '#1b0f36', 4); g.globalAlpha = 1; });
    at(2.8, () => { face('dizzy', 1.4); popText('冒煙了', 800, 180, 60, '#fff', 1.2, 0, 0, 'her'); }); at(4.3, () => { face('sleepy', 1.6); badge('散熱中', '#9ff7ff'); say('呼……'); });
  },
  '系統讀取中'() {
    face('flat'); S.gaze = 'up'; badge('讀取中…', '#9ff7ff'); say('系統讀取中……', 1.5);
    fx(5, (g, u, left) => { g.globalAlpha = fade(u, left); const p = u < 1 ? u * 0.3 : u < 3.6 ? 0.3 + (u - 1) * 0.015 : u < 4.2 ? 0.34 + (u - 3.6) * 1.1 : 1; panel(g, 640, 62, 420, 98, 'LOADING（過久）', '#66e8ff', u, left); holoBar(g, 660, 106, 380, 30, p, '#8a7bff'); txt(g, Math.floor(p * 100) + '%', 850, 121, 22, '#fff', '#1b0f36', 4); g.globalAlpha = 1; });
    chibi('22', 560, 650, '還在轉……', 2, 1.8);
    at(4.2, () => { face('star', 1.6); S.gaze = null; badge('好了！', '#8cffbe'); say('讀完了！……剛剛在讀什麼？'); kick(1); });
  },
  '當機'() {
    face('dizzy'); say('等、等一下——', 0.9); S.glitch = 1; S.shake = 0.8; badge('ERR', '#ff4a4a');
    fx(3, (g, u) => {
      g.fillStyle = '#1540c8'; g.fillRect(0, 0, W, H); g.textAlign = 'left'; g.fillStyle = '#fff'; g.font = '700 120px ui-monospace,monospace'; g.fillText(':(', 130, 210);
      g.font = '700 34px "Noto Sans TC",sans-serif'; g.fillText('格莉奇 遇到問題，需要重新啟動。', 130, 300); g.fillText(`正在收集糖果……${Math.min(100, Math.floor(u * 40))}%`, 130, 356);
      g.font = '24px ui-monospace,monospace'; g.fillText('STOP CODE: CANDY_NOT_FOUND', 130, 430);
    }, 1);
    at(4.0, () => { S.expr = 'sleepy'; badge('開機中', '#9ff7ff'); S.glitch = 0.6; });
    fx(1.1, (g, u) => { g.fillStyle = `rgba(0,0,0,${1 - smooth(u / 1)})`; g.fillRect(0, 0, W, H); }, 4);
    at(5.1, () => { face('surprise', 2.4); badge('你是誰？', '#ffd257'); say('……你好，請問你是誰？'); kick(1.5); });
  },
  '404'() {
    face('surprise'); badge('404', '#ff4a4a'); say('我的名字……找不到了！', 2.2); S.glitch = 0.5;
    fx(3, (g, u, left) => { g.globalAlpha = fade(u, left, 0.1, 0.3); panel(g, 892, 352, 286, 144, 'face.png', '#66e8ff', u, left, false); txt(g, '404', 1035 + (Math.floor(u * 20) % 5 ? 0 : 8), 424, 70, '#fff', '#ff5468', 6); txt(g, 'FACE NOT FOUND', 1035, 474, 19, '#8ef0ff', '#1b0f36', 4); }, 0, 'her');
    at(3, () => { face('cry', 1.8); say('臉回來了嗎……？'); });
  },
  '糖果雨'() {
    pose('cheer', 3.4); badge('糖果！', '#ff9ad8'); say('是糖果！全部都是我的！', 2.4); kick(1.5); rain([''], 3.2, { candy: true, n: 90 });
    at(3.5, () => { face('wink', 1.6); badge('回血 +4KB', '#8cffbe'); });
  },
  '黑洞先生'() {
    face('pout'); badge('喂！', '#ff8a3a'); say('室友！不要吸我的東西！', 2.2);
    fx(4.2, (g, u, left) => {
      const k = back(u / 0.5) * clamp(left / 0.5), x = 420, y = 300;
      for (let i = 9; i >= 0; i--) { g.save(); g.translate(x, y); g.rotate(u * (3 + i * 0.3) + i); g.scale(k, k * 0.86); g.strokeStyle = `hsla(${262 + i * 9},90%,${30 + i * 4}%,.85)`; g.lineWidth = 12; g.beginPath(); g.arc(i * 2, 0, 18 + i * 15, 0, 4.3); g.stroke(); g.restore(); }
      g.fillStyle = '#05020f'; g.beginPath(); g.arc(x, y, 46 * k, 0, 7); g.fill();
      for (let i = 0; i < 28; i++) { const p = (u * 0.55 + i / 28) % 1, a = i * 2.4 + p * 5, r = (1 - p) * 600; g.fillStyle = ['#8ef0ff', '#ff8ad0', '#b79bff', '#ffe27a'][i % 4]; g.globalAlpha = p * clamp(left / 0.4); g.fillRect(x + Math.cos(a) * r, y + Math.sin(a) * r * 0.6, 30 * (1 - p) + 6, 8); } g.globalAlpha = 1;
    });
    at(1.6, () => { pose('arms', 2.4); S.shake = 0.3; });
    at(4.2, () => { face('flat', 1.8); badge('…', '#9ff7ff'); say('……我的記憶體又少一塊。'); });
  },
  '摸頭'() {
    S.expr = null; S.pose = null; S.gaze = 'happy'; at(2.2, () => (S.gaze = null)); badge('♡', '#ff9ad8'); say('嘿嘿……再摸一下。', 1.6); kick(0.8); S.pat = S.t;
    fx(2.2, (g, u, left) => {                                   // 觀眾的大手從上面伸下來摸頭
      g.save(); g.globalAlpha = fade(u, left); g.translate(1040 + Math.sin(u * 7) * 55, 190 + Math.abs(Math.cos(u * 7)) * 12 - (1 - smooth(u / 0.3)) * 160); g.rotate(Math.sin(u * 7) * 0.18);
      const part = (path) => { g.lineWidth = 9; g.strokeStyle = '#5a2440'; path(); g.stroke(); };
      const paths = [() => { g.beginPath(); g.roundRect(-20, -210, 62, 170, 26); }, () => { g.beginPath(); g.ellipse(8, -34, 66, 46, 0, 0, 7); },
        ...[0, 1, 2, 3].map((i) => () => { g.beginPath(); g.roundRect(-58 + i * 31, -24, 31, 62 - Math.abs(i - 1.5) * 10, 15); }), () => { g.beginPath(); g.ellipse(72, -16, 17, 32, -0.7, 0, 7); }];
      paths.forEach(part); g.fillStyle = '#ffdccb'; paths.forEach((p) => { p(); g.fill(); });
      g.restore();
    }, 0, 'her');
    for (let i = 0; i < 9; i++) { const x = rnd(880, 1200), y = rnd(230, 380); fx(1.3, (g, u, left) => heart(g, x + Math.sin(u * 4 + i) * 10, y - u * 90, 26 * back(u / 0.25), clamp(left / 0.4)), i * 0.17, 'her'); }
    at(2.3, () => face('shy', 1.4));
  },
  '被誇可愛'() {
    pose('cheeks', 3); badge('///', '#ff9ad8'); say('可、可愛什麼啦……', 2); steam(1035, 240, 2.2, 0.3);
    for (let i = 0; i < 12; i++) { const x = rnd(800, 1260), y = rnd(200, 520); fx(1.4, (g, u, left) => heart(g, x, y - u * 60, 20 * back(u / 0.25), clamp(left / 0.4)), i * 0.12, 'her'); }
  },
  '撞鬼'() {
    badge('？', '#b79bff'); face('flat', 1.3); S.gaze = 'left'; say('……剛剛是不是有聲音？', 1.3); S.flicker = S.t + 1;
    fx(0.75, (g, u) => { g.fillStyle = `rgba(0,0,0,${u < 0.6 ? 0.97 : 0.97 * (0.75 - u) / 0.15})`; g.fillRect(0, 0, W, H); }, 1.1);
    at(1.75, () => { S.gaze = null; face('shock', 1.5); badge('！！！', '#ff4a4a'); S.shake = 1.3; S.zap = S.t + 1.2; kick(3); say('呀啊啊啊啊——！', 1.2); });
    fx(1.3, (g, u, left) => {                                    // 螢幕裡的眼睛貼到臉前
      const [cx, cy] = onQuad(0.5, 0.45), k = back(u / 0.18);
      g.fillStyle = `rgba(2,0,8,${0.8 * clamp(left / 0.3)})`; g.beginPath(); [[0, 0], [1, 0], [1, 1], [0, 1]].forEach(([a, b], i) => { const [x, y] = onQuad(a, b); i ? g.lineTo(x, y) : g.moveTo(x, y); }); g.fill();
      g.shadowColor = '#ff2440'; g.shadowBlur = 30; g.globalAlpha = clamp(left / 0.3);
      for (const d of [-1, 1]) { g.fillStyle = '#fff'; g.beginPath(); g.ellipse(cx + d * 95 * k, cy + rnd(-3, 3), 52 * k, 34 * k, d * 0.18, 0, 7); g.fill(); g.fillStyle = '#c4001c'; g.beginPath(); g.arc(cx + d * 95 * k + rnd(-4, 4), cy, 14 * k, 0, 7); g.fill(); }
    }, 1.75);
    focusLines(0.9, 1.75); popText('呀啊啊啊！！', 700, 200, 92, '#ff5f7e', 1.3, 1.8, -0.1);
    at(3.3, () => { pose('head', 2); badge('不看了', '#ff8a3a'); say('不、不看了啦！！', 1.6); });
    at(5.6, () => { face('cry', 1.4); say('……你們還在嗎？', 1.3); });
    at(7.3, () => { face('smug', 2); badge('FEATURE', '#8cffbe'); say('剛剛那是演給你們看的。', 1.8); });
  },
  '打招呼'() {
    if (hush()) { gesture('nod'); return; }                         // 劇情正難過：點個頭就好
    badge('嗨！', '#8cffbe'); say('嗨嗨！你來啦！', 1.6); S.hop = S.t;
    at(0.14, () => { if (S.cat && suitRig()) { pose('wave', 2.6); S.expr = 'wink'; at(2.6, () => { if (S.expr === 'wink') S.expr = null; }); } else pose('peace', 2.3); kick(2); });      // 貓掌比不出 V，改成揮
    if (S.layout === 'chat') focusLines(0.6, 0.14); if (S.layout === 'chat') popText('嗨～！', 588, 540, 72, '#ffe27a', 1.7, 0.16, -0.14, 'her'); popText('✦', 850, 150, 66, '#8ef0ff', 1.2, 0.28, 0.2, 'her'); popText('✦', 1215, 210, 50, '#ff8ad0', 1.1, 0.4, -0.2, 'her'); popText('★', 610, 390, 46, '#ff8ad0', 1.1, 0.5, 0.2, 'her');
    for (let i = 0; i < 10; i++) { const a = -Math.PI * (0.05 + i * 0.1), x = 1035 + Math.cos(a) * 190, y = 390 + Math.sin(a) * 210; fx(1, (g, u, left) => heart(g, x + Math.cos(a) * u * 90, y + Math.sin(a) * u * 90, 20 * back(u / 0.22), clamp(left / 0.4)), 0.18 + i * 0.02, 'her'); }
  },
  '很帥吧'() {                                                                        // MV：ERROR 連帽衫也很帥吧
    pose('cool', 3); badge('帥！', '#8cffbe'); say('ERROR 連帽衫也很帥吧？', 2.2); S.hop = S.t; kick(1.5);
    popText('很帥吧！', 700, 260, 100, '#ffe27a', 1.8, 0.15, -0.12, 'her');
    for (const [x, y, sz, d] of [[860, 150, 70, 0.3], [1220, 230, 56, 0.45], [830, 480, 44, 0.6], [1200, 560, 62, 0.75], [930, 100, 38, 0.9]]) popText('✦', x, y, sz, '#8ef0ff', 1.1, d, 0.2, 'her');
  },
  '小慌張'() {                                                                        // MV：其實裡面全是小小的慌張
    pose('panic', 4.2); badge('……', '#ff8a3a'); say('其、其實裡面全是小小的慌張……', 2.8);
    [['mini0', 800, 250], ['mini1', 1230, 270], ['mini2', 775, 450], ['mini3', 1225, 500], ['mini4', 900, 110], ['mini5', 1160, 100]].forEach(([n, x, y], i) => fx(3.6 - i * 0.12, (g, u, left) => {
      const k = back(u / 0.25) * 140, jx = 7 * Math.sin(S.t * 23 + i * 2), jy = 9 * Math.abs(Math.sin(S.t * 11 + i));
      if (k <= 0) return; g.save(); g.globalAlpha = clamp(left / 0.3); g.drawImage(IMG[n], x - k / 2 + jx, y - k / 2 - jy, k, k); g.restore();
    }, 0.2 + i * 0.16, 'her'));
    popText('💦', 1180, 300, 54, '#8ef0ff', 1.4, 0.5, 0.2, 'her');
  },
  '等一下'() {                                                                        // MV：欸，先等我一下下
    pose('wait', 2.6); badge('WAIT', '#ffd257'); say('欸，先等我一下下！', 2); kick(3);
    popText('等一下！', 690, 230, 96, '#ff5f7e', 1.6, 0.1, -0.1, 'her');
  },
  '存起來'() {                                                                        // MV：都儲存在最重要的核心硬碟裡
    pose('hold', 4); badge('SAVE', '#8cffbe'); say('你們給我的支持，我都存好了。', 2.8);
    for (let i = 0; i < 14; i++) { const a = i * 2.4, x = 1025 + Math.cos(a) * 300, y = 430 + Math.sin(a) * 250; fx(1.3, (g, u, left) => { const q = clamp(u / 1.3) ** 2; heart(g, x + (1025 - x) * q, y + (520 - y) * q, 22 * (1 - q * 0.6), clamp(u / 0.2) * clamp(left / 0.3)); }, 0.2 + i * 0.12, 'her'); }
  },
};

/* ========== 12-22 加：鏡頭、新版面（新聞台、大頭特寫、和黑洞先生同框）、小招、觀眾特效、新大招、Larch 邀請卡 ========== */
/* ---------- 鏡頭：世界座標 → 畫面座標，只有縮放和平移 ---------- */
const CAM = { z: 1, fx: 640, fy: 360, tx: 640, ty: 360 };
let camWorld = false;                                            // true 時 draw() 會把頂點套上鏡頭（房間、投影螢幕、聊天室、黑洞先生）
let camPunch = null;                                             // 招式用的短暫推近：{ z, until }
const camMap = (x, y) => [CAM.tx + (x - CAM.fx) * CAM.z, CAM.ty + (y - CAM.fy) * CAM.z];
const camCanvas = (g) => { g.translate(CAM.tx, CAM.ty); g.scale(CAM.z, CAM.z); g.translate(-CAM.fx, -CAM.fy); };
const punch = (z = 1.3, dur = 0.9) => { if (S.layout !== 'story') camPunch = { z, until: S.t + dur }; };      // 玩作品時不推近，遊戲畫面要穩
const BIG_LAYOUTS = new Set(['story', 'game', 'web', 'ghost', 'news']);   // 螢幕放大、她縮到右下角的版面
const NO_SCREEN = new Set(['closeup', 'duo']);                  // 不畫投影螢幕的版面
/* ---------- 貓咪裝（12-30 亞澤）：貓耳套在天線上、軟鬍鬚、頸圈鈴鐺、蓬尾巴 ----------
   平常不開也不載素材。網址加 &cat=ice，或直播途中 LAB.cat('ice') 變身、LAB.cat('') 收掉；哪一套衣服都能配。
   由後到前：尾巴（身體後面）→ 鈴鐺（衣服前、頭後）→ 貓耳（天線那一層）→ 鬍鬚（臉和頭髮前、手後面）。
   素材 cat_<款>_earL／earR／tail、cat_bell 由 cat/cat_build.py 做，尾巴的骨架在 assets.json 的 cat */
const NYA = { t: -9, wt: null, w: [], twitch: [-9, -9], twNext: 2, ear: [0, 1].map(() => ({ a: null, av: 0, c: 0, cv: 0, f: -9 })), earNext: 3, bell: { a: 0, av: 0, u: null, w: 0, hit: -9 }, fat: 0, rings: [], tail: { d: [], v: [], ph: 0, amp: 5, hz: 0.28, low: 0, puff: 1, puffv: 0, x: null, u: 0, flick: -9, next: 4 }, droop: 0, S: null, sadAt: -99, lean: 0, right: 0 };
const catSad = () => S.t >= NYA.sadAt && S.t - NYA.sadAt < 25;      // 難過、落淚的臉出現之後 25 秒內都算：不喵、不舉貓掌、鈴鐺不響，耳朵尾巴也不自己抖（感傷的劇情要安靜）
const hush = () => S.layout === 'story' && catSad();               // 玩作品演到難過的地方：有人打招呼、叫招式都只點個頭，穿哪套都一樣；道別回到聊天版面，觀眾說掰掰照樣揮手
const catOn = () => (S.cat && TEX[`cat_${S.cat}_tail`] ? A.cat[S.cat] : null);
const catBadge = () => (S.cat && S.badge[0] === 'ERROR' ? ['MEOW', S.badge[1]] : S.badge);      // 平常亮的 ERROR 換成 MEOW，其他字照舊
const catHas = (n, cat) => n === 'cat_bell' || n.startsWith(`cat_${cat}_`);
function setCat(name = '') {                                       // 直播途中變身：缺的圖先載好再換，畫面閃一下當機特效
  const go = () => { S.cat = name; S.glitch = 0.5; S.shake = Math.max(S.shake, 0.3); kick(1.2); NYA.ear.forEach((e) => { e.a = null; }); }, lack = name && A.cat?.[name] ? Object.keys(A.img).filter((n) => /^cat_/.test(n) && catHas(n, name) && !TEX[n]) : [];
  if (name && !A.cat?.[name]) return false; let left = lack.length; if (!left) { go(); return true; }
  for (const n of lack) { IMG[n] = new Image(); IMG[n].crossOrigin = 'anonymous'; IMG[n].onload = () => { TEX[n] = texture(IMG[n]); if (!--left) go(); }; IMG[n].onerror = () => console.warn('試玩台：貓咪裝的圖載入失敗', n); IMG[n].src = A.img[n]; }
  return true;
}
// 心情：[鬍鬚垂幾度, 尾巴擺幅, 每秒幾趟, 尾巴垂幾度, 毛蓬多少]
const NYA_MOODS = { calm: [0, 7, 0.28, 0, 1], happy: [-6, 10, 0.5, -5, 1.03], sad: [15, 2.4, 0.15, 15, 0.94], angry: [-9, 9, 0.95, 5, 1.12], scared: [-16, 2, 0.3, -9, 1.3] };
const NYA_MOOD = {}; for (const [m, l] of Object.entries({ happy: 'smile star laugh happy wink smug mischief holdlaugh relief happycry', sad: 'sad cry worry guilty sulk sleepy blank', angry: 'angry rage grudge huff pout', scared: 'shock surprise dizzy' })) for (const e of l.split(' ')) NYA_MOOD[e] = m;
const turnDeg = (a) => ((a + 540) % 360) - 180, DEG1 = Math.PI / 180;
function catSpr(o, k, to, f, z, dt) { const v = k + 'v', n = Math.ceil(dt / 0.008); for (let i = 0; i < n; i++) { o[v] += (((to - o[k]) * f * f - 2 * z * f * o[v]) * dt) / n; o[k] += (o[v] * dt) / n; } }
function catStep() {                                               // 每格一次：算好這一格的時間差、心情、頭和身體的位置
  const gap = S.t - NYA.t; NYA.t = S.t; const dt = gap < 0 || gap > 0.5 ? 0 : gap, cut = gap < 0 || gap > 0.5, M = NYA_MOODS[NYA_MOOD[S.expr] || 'calm'], k = 1 - Math.exp(-dt * 5), T = NYA.tail;
  NYA.droop += (M[0] - NYA.droop) * k; T.amp += (M[1] - T.amp) * k; T.hz += (M[2] - T.hz) * k * 0.5; T.low += (M[3] - T.low) * k * 0.6; catSpr(T, 'puff', M[4], 13, 0.42, dt); T.ph += T.hz * dt * 6.283;
  const a = headMove(981, 330), b = headMove(1081, 330); NYA.S = { dt, cut, z: Math.hypot(b[0] - a[0], b[1] - a[1]) / 100 };
}
/* ---- 尾巴：骨架 24 節。根部慢慢擺，每一節都比前一節慢一點，越往尾尖擺得越大，所以整條軟軟地甩；身體一動，尾尖會落後 ---- */
const TAILN = 8;
function catTail(look) {
  const C = catOn(), T = NYA.tail, { dt, cut } = NYA.S, n = `cat_${S.cat}_tail`, at = A.at[n], L = C.line, N = L.length - 1, root = L[0], z = HZ();
  const b0 = body(root[0], root[1]), b1 = body(root[0], root[1] - 100), s = Math.hypot(b1[0] - b0[0], b1[1] - b0[1]) / 100, tilt = Math.atan2(b1[0] - b0[0], b0[1] - b1[1]);
  if (cut || T.x === null || !T.d.length) { T.x = b1[0]; T.u = 0; if (T.d.length !== TAILN + 1) { T.d = Array(TAILN + 1).fill(0); T.v = Array(TAILN + 1).fill(0); } }
  if (dt > 0) { const u = clamp((b1[0] - T.x) / dt / z, -500, 500); T.x = b1[0]; T.u += (u - T.u) * (1 - Math.exp(-dt * 16)); }
  if (S.t > T.next) { if (!catSad()) T.flick = S.t; T.next = S.t + rnd(3.5, 9); }
  const f = 7 + 14 * T.hz, m = Math.ceil(dt / 0.008); T.d[0] = T.amp * Math.sin(T.ph) + 0.25 * T.amp * Math.sin(T.ph * 1.7 + 1) - clamp(T.u * 0.09, -16, 16);
  for (let q = 0; q < m; q++) for (let i = 1; i <= TAILN; i++) { T.v[i] += (((T.d[i - 1] - T.d[i]) * f * f - 1.35 * f * T.v[i]) * dt) / m; T.d[i] += (T.v[i] * dt) / m; }
  const fu = S.t - T.flick, fl = fu < 2 ? 26 * Math.exp(-2.7 * fu) * Math.sin(8 * fu) * smooth(fu / 0.32) * (1 - smooth((fu - 1.5) / 0.5)) : 0;
  const dev = (q) => { const i = Math.min(TAILN - 1, Math.floor(q * TAILN)), w = q * TAILN - i; return ((T.d[i] + (T.d[i + 1] - T.d[i]) * w) * (0.55 + 2 * q) + C.turn + T.low * (0.5 + q) - fl * smooth((q - 0.5) / 0.5)) * DEG1; };
  const P = [[0, 0]], D = []; for (let i = 0; i <= N; i++) D.push(dev(i / N));
  for (let i = 0; i < N; i++) { const a = (D[i] + D[i + 1]) / 2, c = Math.cos(a), e = Math.sin(a), x = L[i + 1][0] - L[i][0], y = L[i + 1][1] - L[i][1]; P.push([P[i][0] + x * c - y * e, P[i][1] + x * e + y * c]); }
  T.tipX = P[N][0]; T.tipY = P[N][1];
  const big = smooth(S.lk), ox = C.story[0] * big, oy = C.story[1] * big, ct = Math.cos(tilt) * s, st = Math.sin(tilt) * s, W0 = C.n + 1;
  draw(TEX[n], at, { n: C.n, m: C.m, ...look, move: (x, y) => {
    const q = clamp(C.s[Math.round(((y - at[1]) / at[3]) * C.m) * W0 + Math.round(((x - at[0]) / at[2]) * C.n)]) * N, i = Math.min(N - 1, Math.floor(q)), w = q - i, a = D[i] + (D[i + 1] - D[i]) * w, c = Math.cos(a) * T.puff, e = Math.sin(a) * T.puff;
    const dx = x - (L[i][0] + (L[i + 1][0] - L[i][0]) * w), dy = y - (L[i][1] + (L[i + 1][1] - L[i][1]) * w), X = P[i][0] + (P[i + 1][0] - P[i][0]) * w + dx * c - dy * e + ox, Y = P[i][1] + (P[i + 1][1] - P[i][1]) * w + dx * e + dy * c + oy;
    return [b0[0] + X * ct - Y * st, b0[1] + X * st + Y * ct];
  } });
}
/* ---- 玩作品的版面她貼著畫面右邊，歪頭時右耳尖會被切掉：平常先往左挪 12 點，歪得多再讓一點。讓得快、回得慢，搖頭時才不會跟著左右晃 ---- */
function catLean(dt) {
  const to = catOn() && S.lk > 0.5 && CAM.z < 1.02 ? clamp(NYA.right + NYA.lean - 1272, 0, 24) : 0;
  NYA.lean += (to - NYA.lean) * (1 - Math.exp(-dt * (to > NYA.lean ? 12 : 0.8))); return NYA.lean + (catOn() ? 12 * smooth(S.lk) : 0);
}
/* ---- 貓耳：套在天線上，跟著天線豎起、垂下；耳尖比耳根慢半拍，偶爾抖一下。天線頭在套子裡，只畫底下兩根支架 ---- */
function catStems(look) { const [x, y, w, h] = A.at.head_ant, c = 254 - y; draw(TEX.head_ant, [x, y + c, w, h - c], { move: headFast, n: 14, uv: [0, c / h, 1, 1], ...look }); }
function catEars(look) {
  const { dt, z } = NYA.S;
  if (S.t > NYA.earNext) { if (!catSad()) NYA.ear[Math.random() < 0.5 ? 0 : 1].f = S.t; if (!catSad() && Math.random() < 0.25) NYA.ear.forEach((e) => { e.f = S.t; }); NYA.earNext = S.t + rnd(2.6, 7.5); }
  ANT.forEach(({ j, c, s: side }, i) => {
    const E = NYA.ear[i], n = `cat_${S.cat}_ear${i ? 'R' : 'L'}`, q0 = headFast(...j), q1 = headFast(...c), now = (Math.atan2(q1[1] - q0[1], q1[0] - q0[0]) - Math.atan2(c[1] - j[1], c[0] - j[0])) / DEG1, to = turnDeg(now);
    if (E.a === null || NYA.S.cut) { E.a = E.c = to; E.av = E.cv = 0; } else { catSpr(E, 'a', to, 24, 0.55, dt); catSpr(E, 'c', E.a, 13, 0.32, dt); }
    const u = S.t - E.f, fl = u < 0.9 ? side * 19 * Math.exp(-6 * u) * Math.sin(24 * u) * smooth(u / 0.07) * (1 - smooth((u - 0.7) / 0.2)) : 0, a0 = clamp(E.a, -40, 40), a1 = clamp(E.c - E.a, -16, 16) + fl, L = 118, [ux, uy] = [(c[0] - j[0]) / Math.hypot(c[0] - j[0], c[1] - j[1]), (c[1] - j[1]) / Math.hypot(c[0] - j[0], c[1] - j[1])];
    const move = (x, y, less = 0) => { const dx = x - j[0], dy = y - j[1], k = clamp((dx * ux + dy * uy) / L), a = (a0 + (a1 - less) * k ** 1.4) * DEG1, p = Math.cos(a) * z, r = Math.sin(a) * z; return [q0[0] + dx * p - dy * r, q0[1] + dx * r + dy * p]; };
    if (i) NYA.right = Math.max(...[[1220, 140], [1226, 152], [1228, 179]].map(([x, y]) => move(x, y, fl)[0]));      // 右耳外緣現在到哪裡，給 catLean 用（不算抖耳朵）
    draw(TEX[n], A.at[n], { move, n: 10, ...look });
    const lv = LED.lv[i], mid = [0, 1, 2].map((v) => LED.col[i].reduce((t, q) => t + q[v], 0) / 4), sum = lv.reduce((t, q) => t + q, 0) / 4, [gx, gy] = move(j[0] + ux * 58, j[1] + uy * 58), r = 118 * z;      // 天線的燈在套子裡，心情的顏色從耳朵裡透出來
    draw(dotTex, [gx - r / 2, gy - r / 2, r, r], { tint: mid, alpha: 0.05 + 0.16 * smooth((sum - 0.15) / 0.8), additive: true });
  });
}
/* ---- 鈴鐺：掛在頸圈下面的鐘擺（擺法跟 GNN 專訪小丑帽那兩顆一樣）。擺得夠大力、晃過中間的時候才響 ---- */
function catBell(look) {
  const B = NYA.bell, { dt, cut, z } = NYA.S, nk = SUIT()?.neck || [1030.5, 531], P = [nk[0], nk[1] + 7], q = suitRig() ? suitMove(...P) : body(...P), h = headMove(1031, 400), x = q[0] * 0.55 + h[0] * 0.45, y = q[1] * 0.6 + h[1] * 0.4;
  if (cut || B.u === null) { B.x = x; B.y = y; B.u = B.w = 0; }
  else if (dt > 0) {                                               // push：小動作也看得到在晃，大動作不會甩過頭
    const u = (x - B.x) / dt / z, w = (y - B.y) / dt / z, raw = clamp((u - B.u) / dt, -6000, 6000) + 0.5 * clamp((w - B.w) / dt, -6000, 6000), push = Math.sign(raw) * Math.abs(raw) ** 0.75 * 0.2, rest = 0.045 * Math.sin(S.t * 1.13) + 0.02 * Math.sin(S.t * 2.7), jolt = Math.abs(w - B.w); B.x = x; B.y = y; B.u = u; B.w = w;
    for (let i = 0; i < 4; i++) { const was = B.a; B.av += ((-150 * Math.sin(B.a - rest) - 3.2 * B.av + push) * dt) / 4; B.a = clamp(B.a + (B.av * dt) / 4, -0.95, 0.95); if (was * B.a <= 0 && Math.abs(B.av) > 3.6) catRing((Math.abs(B.av) - 2.6) / 5); }
    if (jolt > 150) { catRing((jolt - 100) / 260); B.av += (B.av < 0 ? -1 : 1) * Math.min(3, jolt / 110); }
  }
  NYA.fat = Math.max(0, NYA.fat - dt / 9);
  const c = Math.cos(B.a) * z, s = Math.sin(B.a) * z; draw(TEX.cat_bell, A.at.cat_bell, { move: (X, Y) => [q[0] + X * c - Y * s, q[1] + X * s + Y * c], n: 4, ...look });
}
function catRing(v) {                                              // 連續晃會越來越小聲，直播兩三小時才不會吵；看故事、玩遊戲時再小一點
  if (S.t - NYA.bell.hit < 0.09 || catSad()) return; NYA.bell.hit = S.t; const vol = clamp(v, 0.12, 1) * (1 - Math.min(0.72, NYA.fat)) * (S.layout === 'chat' ? 1 : 0.65); NYA.fat = Math.min(1, NYA.fat + 0.09);
  NYA.rings.push([+S.t.toFixed(3), +vol.toFixed(3)]); if (NYA.rings.length > 400) NYA.rings.shift();
  if (window.LAB_TEST || window.LAB_PET || !LIVE_MODE) return;
  try { sfxCtx ||= new AudioContext(); if (sfxCtx.state === 'suspended') sfxCtx.resume(); bellInto(sfxCtx, sfxCtx.currentTime + 0.01, vol); } catch { }
}
function bellInto(ac, t0, vol) {                                   // 聲音跟 GNN 專訪小丑帽的鈴鐺同一種：三個高音疊起來，珠子在裡面多彈一兩下
  const out = ac.createGain(); out.gain.value = 0.2 * vol; out.connect(ac.destination);
  for (const [late, k] of [[0, 1], [0.05 + Math.random() * 0.03, 0.5], [0.12 + Math.random() * 0.05, 0.24]]) {
    const tune = 1 + (Math.random() - 0.5) * 0.03, t = t0 + late;
    for (const [f, a, d] of [[3150, 0.5, 11], [4720, 0.3, 15], [6890, 0.2, 22]]) { const o = ac.createOscillator(), g = ac.createGain(); o.frequency.value = f * tune; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(a * k, t + 0.0015); g.gain.setTargetAtTime(0, t + 0.0015, 1 / d); o.connect(g).connect(out); o.start(t); o.stop(t + 0.6); }
  }
}
/* ---- 貓掌手套：手圖換成貓掌，手腕、手肘、袖口、手指慢半拍都沿用原本的手。貓掌沒有拇指、左右對稱，兩手共用
   [哪張貓掌, 轉幾度, 大小, 左右挪, 上下挪, 手腕內側收到幾倍寬]，原點是手腕，單位跟手圖一樣。合掌時袖口是斜的，手腕靠身體中間那一側要收一點，毛才不會從袖口角漏出來。只有做了新身體的衣服（平常、冬黑、冬白）會換 ---- */
const PAWS = { rest: ['rest', 0, 2.223, -2, -190], wave: ['open', -10, 1], wait: ['open', 0, 1], talk: ['talk', 0, 1], present: ['present', 0, 1.1], okside: ['thumb', -8, 1], thumb: ['thumb', 4, 1], one: ['thumb', -8, 1], peace: ['open', 4, 1], point: ['open', -4, 1.08], fist: ['curl', -8, 1], think: ['curl', -12, 1], wipe: ['curl', 10, 1], whisper: ['back', -2, 1], pray: ['side', -34, 0.96, 0, 0, 0.76] };
const PAW_DIR = { talk: -48, present: -26 };      // 這幾張本身就畫成往旁邊攤開，單位是度
const pawOf = (s) => { const n = (h) => PAWS[HPIC[h] || h]; return n(s.hand) || n(HSHAPE[s.use] || s.use) || PAWS.wave; };      // 人手抬起、放下中間有幾張過場的手形，貓掌不用：直接用那個動作的貓掌，少換一次圖
function catHand(s, look) {
  const rest = s.hand === 'rest', fold = rest && s.k > 0.16 && INW[s.ku], P = fold ? PAWS.pray : pawOf(s), [pic, rot, k, mx = 0, my = 0, wn = 1] = P, nm = `cat_${S.cat}_paw_${pic}`; if (!TEX[nm]) return false;      // fold：手往胸前折，還垂著就先轉成側面，兩隻才不會在肚子前面疊成一大團
  const at = handAt(s), hang = rest && !fold, W = rest ? TB.restW : SUIT().hand.W, own = PAW_DIR[pic] || 0, want = rot + own, c0 = (s.paw ||= { d: want, dv: 0, t: S.t });
  if (c0.t !== S.t) { const dt = S.t - c0.t; if (NYA.S.cut || dt < 0 || dt > 0.5) { c0.d = want; c0.dv = 0; } else catSpr(c0, 'd', want, 15, 0.95, dt); c0.t = S.t; }      // 換一張貓掌時方向接著轉過去，不會一格就跳開
  const r = (c0.d - own) * DEG1, near = fold ? 1 - 0.24 * smooth((s.k - 0.24) / (INHAND - 0.24)) : 1;
  draw(TEX[nm], A.at[nm], { move: (x, y) => { const a = r * smooth(((hang ? y : -y) + 30) / 150), c = Math.cos(a), n = Math.sin(a); if (wn < 1 && x > 0) x *= wn + (1 - wn) * smooth((-y - 40) / 190); const X = (x * c - y * n) * k, Y = (x * n + y * c) * k; return fold ? at(W[0] - X * 2.223, W[1] - Y * 2.223 * near - 60) : at(W[0] + mx + X, W[1] + my + Y); }, n: 14, m: 20, fine: !SUT.rough, ...look }); return true;      // 從手腕往指尖慢慢轉過去，手腕那一段留在袖口裡
}
/* ---- 鬍鬚：每邊三根，每根一條彈簧。根部黏在臉頰上，中段、尖端各慢一點，所以會軟軟地彎；說話時臉頰帶著動，偶爾抽一下 ---- */
const WHISK = [[57, 431, 160, 419], [62, 441, 168, 445], [56, 451, 151, 472]];      // 根部、尖端離臉中線多遠
function catWhiskTex() {
  const c = document.createElement('canvas'); c.width = 192; c.height = 24; const g = c.getContext('2d'), side = (e) => { for (let i = 0; i <= 40; i++) { const u = i / 40, x = 4 + 182 * u, h = (0.9 + 3.5 * (1 - u) ** 0.75) * Math.sqrt(Math.min(1, u * 14)) + e * Math.min(1, u * 14); g.lineTo(x, 12 - h); } for (let i = 40; i >= 0; i--) { const u = i / 40, x = 4 + 182 * u, h = (0.9 + 3.5 * (1 - u) ** 0.75) * Math.sqrt(Math.min(1, u * 14)) + e * Math.min(1, u * 14); g.lineTo(x, 12 + h); } };
  g.fillStyle = 'rgba(128,120,200,.5)'; g.beginPath(); side(2.1); g.closePath(); g.fill(); g.fillStyle = '#fffdff'; g.beginPath(); side(0); g.closePath(); g.fill(); return texture(c);
}
function catNoseTex() {                                            // 小貓鼻子：圓圓的倒三角，左上一點反光
  const c = document.createElement('canvas'); c.width = 96; c.height = 72; const g = c.getContext('2d'), p = () => { g.beginPath(); g.moveTo(48, 62); g.bezierCurveTo(34, 60, 14, 38, 14, 24); g.bezierCurveTo(14, 12, 28, 10, 48, 13); g.bezierCurveTo(68, 10, 82, 12, 82, 24); g.bezierCurveTo(82, 38, 62, 60, 48, 62); g.closePath(); };
  const f = g.createLinearGradient(0, 10, 0, 62); f.addColorStop(0, '#ffb3cf'); f.addColorStop(1, '#f27fae'); p(); g.fillStyle = f; g.fill(); g.lineWidth = 5; g.strokeStyle = '#b4587f'; g.stroke(); g.fillStyle = 'rgba(255,255,255,.9)'; g.beginPath(); g.ellipse(35, 25, 9, 5.5, -0.35, 0, 7); g.fill(); return texture(c);
}
function catWhiskers(look) {
  NYA.wt ||= catWhiskTex(); const { dt, cut, z } = NYA.S, talk = Math.min(1, S.open || 0);
  if (S.t > NYA.twNext) { NYA.twitch[Math.random() < 0.5 ? 0 : 1] = S.t; if (Math.random() < 0.4) NYA.twitch = [S.t, S.t]; NYA.twNext = S.t + rnd(2.2, 6.5); }
  NYA.nt ||= catNoseTex(); const nu = S.t - Math.max(...NYA.twitch), ns = nu < 0.8 ? 0.16 * Math.exp(-5 * nu) * Math.sin(30 * nu) * (1 - smooth((nu - 0.6) / 0.2)) : 0; draw(NYA.nt, [-0.5, -0.5, 1, 1], { ...look, n: 2, m: 2, move: (u, v) => headFast(1031.6 + u * 13.5 * (1 + ns), 421.5 + v * 10.1 * (1 - ns) - talk * 0.6) });
  [-1, 1].forEach((side, e) => WHISK.forEach(([x0, y0, x1, y1], i) => {
    const o = (NYA.w[e * 3 + i] ||= { x: null }), tu = S.t - NYA.twitch[e], tw = tu < 0.8 ? 9 * Math.exp(-6 * tu) * Math.sin(30 * tu + i) * smooth(tu / 0.12) * (1 - smooth((tu - 0.6) / 0.2)) : 0, idle = 1.3 * Math.sin(S.t * 1.7 + i * 1.3 + e) + 0.8 * Math.sin(S.t * 2.9 + i * 2.1);
    const a = side * (NYA.droop * (0.8 + 0.2 * i) + tw + idle - talk * (3.5 - i * 1.2)) * DEG1, dx = side * (x1 - x0), dy = y1 - y0, c = Math.cos(a), s = Math.sin(a), rx = 1031 + side * x0, ry = y0 - talk * 1.6, vx = dx * c - dy * s, vy = dx * s + dy * c;
    const p0 = headFast(rx, ry), p1 = headFast(rx + vx * 0.5 + vy * 0.07 * side, ry + vy * 0.5 - Math.abs(vx) * 0.075), p2 = headFast(rx + vx, ry + vy);
    if (cut || o.x === null) { o.x = p2[0]; o.y = p2[1]; o.m = p1[0]; o.n = p1[1]; o.xv = o.yv = o.mv = o.nv = 0; }
    else { const f = 15 - i; catSpr(o, 'm', p1[0], 27, 0.4, dt); catSpr(o, 'n', p1[1], 27, 0.4, dt); catSpr(o, 'x', p2[0] + (o.m - p1[0]) * 1.2, f, 0.24, dt); catSpr(o, 'y', p2[1] + (o.n - p1[1]) * 1.2, f, 0.24, dt); }
    const lim = 34 * z, ex = clamp(o.x - p2[0], -lim, lim), ey = clamp(o.y - p2[1], -lim, lim), T = [p2[0] + ex, p2[1] + ey], C = [o.m * 2 - (p0[0] + T[0]) / 2, o.n * 2 - (p0[1] + T[1]) / 2], hw = 5.2 * z;
    draw(NYA.wt, [0, -1, 1, 2], { ...look, n: 12, m: 1, move: (u, v) => { const w = 1 - u, X = w * w * p0[0] + 2 * w * u * C[0] + u * u * T[0], Y = w * w * p0[1] + 2 * w * u * C[1] + u * u * T[1], tx = w * (C[0] - p0[0]) + u * (T[0] - C[0]), ty = w * (C[1] - p0[1]) + u * (T[1] - C[1]), l = Math.hypot(tx, ty) || 1; return [X - (ty / l) * v * hw, Y + (tx / l) * v * hw]; } });
  }));
}
/* ---------- 扮裝：玩哪部作品，就穿那部作品的衣服（12-30 亞澤）----------
   平常不開也不載素材。網址加 &outfit=black&cos=knight，或直播途中 LAB.cos('knight') 換上、LAB.cos('') 換回來。
   手臂怎麼抬、手勢、坐位、表情都照冬黑的骨架算，這裡只負責換成扮裝自己的圖，所以每個手勢對臉的位置都不會變。
   由後到前：披風 → 腿 → 裙甲（含兩側長布）→ 十字長吊飾 → 身體、脖子 → 兩隻手臂 → 白布條、肩甲、領口捲邊、長流蘇、胸針 →（頭）→ 抬到身體前面的小手臂。
   素材 cos_<名字>_* 和量好的關節位置（assets.json 的 cos）由 knight/knight_build.py 做；圖都只畫畫面左邊那一份，右邊左右對翻 */
const COS = { t: -9, dt: 0, cut: true, cape: { a: 0, av: 0, b: 0, bv: 0, x: 0 }, hang: {}, pad: [{}, {}], vow: 0, q: 0, in: -9, out: -9 };
const cosOn = () => (S.cos && TEX[`cos_${S.cos}_plate`] ? A.cos?.[S.cos] : null);
const cosDraw = (n, move, look, o = {}) => { const k = `cos_${S.cos}_${n}`, a = (o.alpha ?? 1) * (look.alpha ?? 1); if (TEX[k] && a > 0.004 && !SUT.skip?.includes(n)) draw(TEX[k], A.at[k], { n: 6, m: 6, fine: !SUT.rough, ...look, ...o, alpha: a, move }); };
const cosZ = () => (SUT.still ? 1 : HZ());                         // 吊飾、流蘇的大小跟著坐位縮放
const figPose = (P) => { if (!P || !cosOn()?.fig) return P; const m = (COS.do ||= new WeakMap()); let v = m.get(P); if (v === undefined) m.set(P, (v = S.pose === 'oath' || (P.L && P.R && TOUCH[P.L.use]) || !(P.L || P.R) ? null : { ...P, L: P.L || P.R, R: null })); return v; };      // 一手一直握劍，手勢只用畫面左邊那隻；合掌、拍手改成只動頭和表情
const cosFlip = (i, f) => (i ? (x, y) => f(2062 - x, y) : f);
function setCos(name = '') {                                       // 直播途中換裝：缺的圖先載好再換，畫面閃一下當機特效
  if (name && (!A.cos?.[name] || S.outfit !== A.cos[name].base)) return false;
  const go = () => { S.cos = name; S.glitch = 0.5; S.shake = Math.max(S.shake, 0.3); kick(1.2); COS.t = -9; }, lack = name ? Object.keys(A.img).filter((n) => n.startsWith(`cos_${name}_`) && !TEX[n]) : [];
  let left = lack.length; if (!left) { go(); return true; }
  for (const n of lack) { IMG[n] = new Image(); IMG[n].crossOrigin = 'anonymous'; IMG[n].onload = () => { TEX[n] = texture(IMG[n]); if (!--left) go(); }; IMG[n].onerror = () => console.warn('試玩台：扮裝的圖載入失敗', n); IMG[n].src = A.img[n]; }
  return true;
}
// 身體：跟冬黑一樣的呼吸、扭動，不套帽子那段的慢半拍（領口和脖子是同一塊）
const cosLocal = (x, y) => { if (SUT.still) return [x, y]; const p = torso(x, y), w = smooth((y - 740) / 229); return bodyLocal(p[0] + w * (cap6(RB.hem || 0, 7) * 0.5 - RB.tw * 0.45), p[1]); };
const cosMove = (x, y) => (SUT.still ? [x, y] : seatMap(...cosLocal(x, y)));
function cosStep() {                                               // 每格一次：披風中段、下襬各一條彈簧，下襬追著中段，所以一路慢半拍
  const gap = S.t - COS.t; if (!gap) return; COS.t = S.t; COS.cut = gap < 0 || gap > 0.5 || !!SUT.still; const dt = (COS.dt = COS.cut ? 0 : gap), K = COS.cape, x = (K.x = cosLocal(1031, 660)[0] - 1031); lowStep();
  const up = Math.min(...SU.arm.map((s) => s.k)), oath = S.pose === 'oath', sure = COS.cut || !!SUT.uf;      // 宣誓：vow＝手臂走握劍的位置幾成，q＝劍浮現幾成。收手的路上 vow 留著，手放下去才歸零
  COS.vow = oath ? (sure || up < 0.05 ? 1 : Math.min(1, COS.vow + dt / 0.3)) : up < 0.02 ? 0 : S.pose ? Math.max(0, COS.vow - dt / 0.3) : COS.vow;
  COS.q = clamp(COS.q + (oath && up > 0.9 && S.t < COS.out ? dt / 0.5 : -dt / 0.38)); if (oath && SUT.uf) COS.q = 1;
  if (COS.cut) { K.a = K.b = x; K.av = K.bv = 0; COS.hang = {}; } else { catSpr(K, 'a', x, 5.4, 0.3, dt); catSpr(K, 'b', K.a, 3.9, 0.28, dt); }
}
function cosCape(x, y) {                                           // 披風：上緣黏著肩膀，往下越來越鬆；布紋由上往下慢慢滾過去，兩側的荷葉邊動得比中間多；拖在地上的那段幾乎不動
  if (SUT.still) return [x, y]; const K = COS.cape, v = clamp((y - 600) / 1100), u = (x - 1031) / 520, e = Math.abs(u), floor = 1 - 0.8 * smooth((y - 1560) / 170), hold = 1 - smooth((y - 800) / 880), top = cosLocal(x, Math.min(y, 760)), ty = Math.min(y, 760);
  const lag = v < 0.45 ? (K.a - K.x) * smooth(v / 0.45) : K.a - K.x + (K.b - K.a) * smooth((v - 0.45) / 0.55), out = smooth((y - 640) / 420) * floor * (0.35 + 0.75 * e), ph = y * 0.0088 - S.t * 1.35 + e * 1.9 + (u > 0 ? 0.8 : 0), wx = 7.5 * Math.sin(ph) + 2.6 * Math.sin(y * 0.019 - S.t * 2.1 + x * 0.006), wy = 2.6 * Math.sin(ph * 1.1 + 1.1 + x * 0.011);
  return seatMap(x + (top[0] - x) * hold + cap6(lag * 1.25, 26) * floor + wx * out, y - S.leap + (top[1] - ty + S.leap) * hold + wy * out);
}
const cosSkirt = (x, y) => { if (SUT.still) return [x, y]; const w = 1 - smooth((y - 800) / 150), a = cosLocal(x, 800), b = skirtLocal(x, y); return seatMap(b[0] + (a[0] - x + x - b[0]) * w, b[1] + (a[1] - 800 + y - b[1]) * w); };      // 裙甲：腰帶那一圈跟身體一起動，往下變成骨盆帶著擺
const cosDrape = (x, y) => {                                       // 裙子和兩側垂到膝蓋的長布同一張：上半是裙甲，1000 以下是長布，慢半拍、輕輕飄
  if (SUT.still) return [x, y]; const K = COS.cape, t = Math.min(y, 1040), b = cosSkirt(x, t), v = smooth((y - 1000) / 330), z = cosZ(), ph = y * 0.012 - S.t * 1.5 + (x > 1031 ? 0.9 : 0);
  return [b[0] + z * v * (cap6((K.a - K.x) * 0.9, 14) + 4.2 * Math.sin(ph)), b[1] + z * (y - t + v * 1.6 * Math.sin(ph * 1.1 + 1))];
};
function cosHang(id, P, len, f, z, lim = 0.5) {                    // 掛著的零件：上端在 P，下端慢半拍。回傳現在歪幾弧度
  if (SUT.still) return 0; const o = (COS.hang[id] ||= { x: P[0], xv: 0, t: S.t }); if (o.t !== S.t) { catSpr(o, 'x', P[0], f, z, COS.dt); o.t = S.t; } return cap6((P[0] - o.x) / (len * cosZ()), lim);
}
const cosSwing = (c, P, a, i, z) => { const q = i ? -z : z, k = Math.cos(a), n = Math.sin(a); return (x, y) => { const dx = (x - c[0]) * q, dy = (y - c[1]) * z; return [P[0] + dx * k - dy * n, P[1] + dx * n + dy * k]; }; };
function cosBone(s, G, P, W) {                                     // 一節硬的盔甲：圖上的兩端 a、b 對到畫面的 P、W。長度差只由中間那段管子（z）吸收，兩頭的金環、護肘不會被壓扁
  const ax = G.b[0] - G.a[0], ay = G.b[1] - G.a[1], L = Math.hypot(ax, ay), ux = ax / L, uy = ay / L, D = Math.hypot(W[0] - P[0], W[1] - P[1]) || 1, U = [(W[0] - P[0]) / D, (W[1] - P[1]) / D], g = s.i ? -1 : 1, d = D / s.z - L;
  return (x, y) => { const dx = x - G.a[0], dy = y - G.a[1], v = (dy * ux - dx * uy) * g; let u = dx * ux + dy * uy; u += d * clamp((u / L - G.z[0]) / (G.z[1] - G.z[0])); return [P[0] + (U[0] * u - U[1] * v) * s.z, P[1] + (U[1] * u + U[0] * v) * s.z]; };
}
function cosSleeve(s, C) {                                         // 袖子：花紋不拉長也不壓扁，手肘彎起來時整段往肩膀裡縮，袖口金環才不會從護肘外側露出來；縮進去的那頭收在肩甲底下
  const c = cosArm(s, C), G = C.slv, ax = G.b[0] - G.a[0], ay = G.b[1] - G.a[1], L = Math.hypot(ax, ay), ux = ax / L, uy = ay / L, D = Math.hypot(c.J[0] - c.S[0], c.J[1] - c.S[1]) || 1, U = [(c.J[0] - c.S[0]) / D, (c.J[1] - c.S[1]) / D], g = s.i ? -1 : 1, B = G.back;
  const e = B.E + (B.B - B.E) * s.tau, cut = L - D / s.z + (e + (B.C - e) * smooth(s.k)) * Math.max(smooth(s.w / 0.35), smooth(s.k / 0.4)), top = -52 + clamp(cut, 0, 24);
  return (x, y) => { const dx = x - G.a[0], dy = y - G.a[1], v = (dy * ux - dx * uy) * g, u = Math.max(top, dx * ux + dy * uy - cut); return [c.S[0] + (U[0] * u - U[1] * v) * s.z, c.S[1] + (U[1] * u + U[0] * v) * s.z]; };
}
function cosArm(s, C) {                                            // 這隻手臂現在的手肘、手腕，和用哪一張小手臂
  const c = (s.cos ||= {}); if (c.at === S.t && c.f === s.f && c.k === s.k && c.u === s.u) return c; c.at = S.t; c.f = s.f; c.k = s.k; c.u = s.u;
  const R = TB.row, m = s.i ? -2 : 0, v = smooth(s.w / 0.9), k = smooth(s.k), mix = (a, b, w) => [a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w], o = mix(mix(C.J.A, mix(C.J.E, C.J.B, s.tau), v), C.J.C, k), e = s.fr[R.b2p], r = s.fr[R.w2], h = s.hand;
  if (h === 'rest') s.hand = 'rise0'; const at = handAt(s); s.hand = h; c.hand = at;
  c.S = cosFlip(s.i, cosMove)(...C.sh); c.W = mix(s.out(r[0] + C.rest[0] + m, r[1] + C.rest[1]), at(...C.wrist), Math.max(smooth(s.w / 0.22), smooth(s.k / 0.5))); let J = s.out(e[0] + o[0] + m, e[1] + o[1]);
  if (COS.vow > 0) {                                                 // 宣誓：手肘、手腕慢慢走到握劍的位置，跟著身體動
    const O = C.oath, v = COS.vow * smooth((s.k - 0.2) / 0.65), a = cosMove(...O.J[s.i]), b = cosMove(...O.W[s.i]); J = mix(J, a, v); c.W = mix(c.W, b, v);
  }
  c.wS = smooth((s.k - 0.38) / 0.08); c.wU = (1 - c.wS) * smooth((s.w - 0.27) / 0.07);      // 三張護甲形狀差很多，慢慢淡入會看到兩個手肘疊在一起：手臂轉最快的時候一格內換完
  const G = c.wS > 0.5 ? C.fS : c.wU > 0.5 ? C.fU : C.fF, L = Math.hypot(G.b[0] - G.a[0], G.b[1] - G.a[1]) * s.z, D = Math.hypot(c.W[0] - J[0], c.W[1] - J[1]) || 1; c.len = D / L; const to = clamp(D, L * 0.8, L * 1.12); if (to !== D) J = [c.W[0] + ((J[0] - c.W[0]) * to) / D, c.W[1] + ((J[1] - c.W[1]) * to) / D]; c.J = J;      // 小手臂不會被拉長、壓短太多：差太多就讓手肘讓一點
  return c;
}
function cosFore(s, C, look) {                                     // 小手臂護甲 → 手套 → 腕帶 → 手肘的短流蘇。垂手、舉手、往胸前各有一張護甲，轉的途中換
  const c = cosArm(s, C), { wU, wS } = c, go = (n, a, G = C[n]) => cosDraw(n, cosBone(s, G, c.J, c.W), look, { alpha: a, n: 8, m: 10 });
  if (wU < 1 && wS < 1) go('fF', 1); if (wS < 1) go('fU', wU); go('fS', wS);
  if (s.hand === 'rest') { const f = cosBone(s, C.fF, c.J, c.W), a = (SUT.still ? 0 : 0.022 * Math.sin(S.t * 1.6 + 1 + s.i)) + clamp(RB.slv[s.i] * 0.004, -0.05, 0.05) * (SUT.still ? 0 : 1), k = Math.cos(a), n = Math.sin(a); cosDraw('h_rest', (x, y) => { const p = f(x, y), dx = p[0] - c.W[0], dy = p[1] - c.W[1]; return [c.W[0] + dx * k - dy * n, c.W[1] + dx * n + dy * k]; }, look, { n: 6, m: 12 }); }
  else if (COS.vow > 0.5) {                                        // 握劍的手：圖上已經含手腕，接在小手臂前端，跟著小手臂轉
    const O = C.oath, [px, py] = O.W[s.i], [ex, ey] = O.J[s.i], a = Math.atan2(c.W[1] - c.J[1], c.W[0] - c.J[0]) - Math.atan2(py - ey, px - ex), k = Math.cos(a) * s.z, n = Math.sin(a) * s.z;
    cosDraw(s.i ? 'gripR' : 'gripL', (x, y) => { const dx = x - px, dy = y - py; return [c.W[0] + dx * k - dy * n, c.W[1] + dx * n + dy * k]; }, look, { n: 6, m: 6 });
  } else cosDraw('h_' + (HPIC[s.hand] || s.hand), c.hand, look, { n: 14, m: 20 });
  if (!(COS.vow > 0.5 && s.hand !== 'rest')) { if (wU + wS < 1) go('strapF', 1, C.fF); go('strap', wU + wS, C.fU); }
  const tip = (n) => cosBone(s, C[n], c.J, c.W)(...C.tass[n]), a = tip('fF'), b = tip('fU'), d = tip('fS'), P = [0, 1].map((j) => { const q = a[j] + (b[j] - a[j]) * smooth((s.w - 0.1) / 0.6); return q + (d[j] - q) * smooth((s.k - 0.1) / 0.7); });
  cosDraw('tass', cosSwing(C.tass.c, P, cosHang('tass' + s.i, P, 74, 9, 0.16) + (SUT.still ? 0 : 0.03 * Math.sin(S.t * 1.9 + s.i * 1.7)), s.i, s.z), look, { n: 2, m: 6 });
}
function cosPad(s, C, look) {                                      // 肩甲和底下的藍布繞著胸針轉：手往外打開時整片掀起來。白布條、領口捲邊留在原位，捲邊蓋在肩甲上
  const [cx, cy] = C.pad.c, o = COS.pad[s.i], want = C.pad.open * (1 - s.tau) * smooth(s.up) * (1 - smooth(s.k)) + (SUT.still ? 0 : cap6(RB.slv[s.i] * (s.i ? -0.35 : 0.35), 3)); if (COS.cut || o.a == null) { o.a = want; o.av = 0; } else if (o.t !== S.t) catSpr(o, 'a', want, 13, 0.5, COS.dt); o.t = S.t;
  const a = (o.a * Math.PI) / 180, to = cosFlip(s.i, cosMove); cosDraw('flap', to, look, { n: 3, m: 8 });
  cosDraw('pad', (x, y) => { const q = a * (1 - smooth((x - C.pad.x[0]) / (C.pad.x[1] - C.pad.x[0]))), k = Math.cos(q), n = Math.sin(q), dx = x - cx, dy = y - cy; return to(cx + dx * k - dy * n, cy + dx * n + dy * k); }, look, { n: 24, m: 16 }); cosDraw('col', to, look, { n: 8, m: 8 });
  const P = to(...C.tasl.c), z = cosZ(); cosDraw('tasl', cosSwing(C.tasl.c, P, cosHang('tasl' + s.i, P, 96, 7.5, 0.13) + (SUT.still ? 0 : 0.018 * Math.sin(S.t * 1.6 + 2 + s.i * 1.3)), s.i, z), look, { n: 2, m: 8 });
  cosDraw('star', to, look, { n: 2, m: 2 }); if (!SUT.still) { const g = to(...C.pad.c), w = Math.max(0, Math.sin(S.t * 0.9 + s.i * 0.5)) ** 6; draw(haloTex(), [g[0] - 22 * z, g[1] - 22 * z, 44 * z, 44 * z], { n: 1, additive: true, alpha: (0.1 + 0.4 * w) * (look.alpha ?? 1), tint: [0.35, 0.6, 1] }); }      // 胸針的藍寶石偶爾亮一下
}
/* ---------- 身體就是定裝照本人（12-30 亞澤：「調整成相同一樣動作有氣勢 只是替換頭」）----------
   plate＝定裝照去掉頭和畫面左邊那隻手，看得到的都是定裝照原來的像素；armL＝那隻手，平常蓋回去，雙手握劍；shL＝肩甲、藍布、白布條、胸針，揮手時壓在上臂前面。素材由 knight/fig_build.py 做，圖上的座標都是定裝照的像素。
   頭就是平常會動的那顆，畫布座標不變；身體照脖子接得上的大小放（fig.m＝[倍率, x, y]，knight/headfit.py 量的），所以手勢相對臉的位置也不變。
   動的方式：脖子、肩膀跟平常一樣呼吸、輕晃，往下越來越少，腳和劍尖不動；披風、吊飾用亮相那份權重飄。只有畫面左邊那隻手會離開劍比手勢，另一隻一直握著。
   放開劍、握回去：手腕直接在劍和目標之間走弧線，手肘跟著，不經過垂手，所以不會往外翻 */
const FIG = { n: 48, m: 72, t: -9, P: null, K: null, w: '', p: 0 };
const figXY = (x, y) => { const [z, a, b] = cosOn().fig.m; return [x * z + a, y * z + b]; };      // 定裝照的點 → 她的畫布座標
function figLocal(X, Y) {                                          // 脖子到胸口跟頭用同一套晃動，腰以下線性減到腳底為零：劍從頭到尾是直的
  if (SUT.still) return [X, Y]; const y = Math.min(Y, 722), x = 1025 + clamp(X - 1025, -200, 200), p = torso(x, y), q = bodyLocal(X + p[0] - x, p[1]), f = clamp(1 - (Y - 722) / 1480); return [X + (q[0] - X) * f, Y + (q[1] - y) * f];
}
function figStep() {                                               // 每格一次：算好整張網格每個點現在在畫面哪裡
  if (FIG.t === S.t) return; FIG.t = S.t; const C = cosOn(), D = C.debut, { n, m } = FIG, N = (n + 1) * (m + 1); if (FIG.w !== D.w) { FIG.w = D.w; FIG.K = Uint8Array.from(atob(D.w), (c) => c.charCodeAt(0)); FIG.P = new Float32Array(N * 2); }
  const K = FIG.K, P = FIG.P, t = S.t, c = COS.cape, g = DEBUT.on ? SCENE.gust : 0, amp = DEBUT.on ? 1.45 + 2.4 * g : 1, f1 = DEBUT.on ? 2.35 : 1.5, f2 = DEBUT.on ? 3.9 : 2.4, lag = SUT.still ? 0 : cap6((c.a - c.x) * 1.2, 16), low = SUT.still ? 0 : cap6((c.b - c.x) * 1.2, 20), sw = D.hang.map((_, i) => (SUT.still ? 0 : 0.016 * Math.sin(t * 1.7 + i * 1.3) + 0.01 * Math.sin(t * 2.9 + i * 2.1) - cap6((c.a - c.x) * 0.006, 0.09) + (i % 2 ? 1 : -1) * 0.075 * g * (0.7 + 0.5 * Math.sin(t * 6 + i))));
  for (let j = 0, v = 0; j <= m; j++) { const y = (1536 * j) / m;
    for (let i = 0; i <= n; i++, v++) {
      const x = (1024 * i) / n, k = K[v] / 255; let dx = 0, dy = 0;
      if (k && !SUT.still) { const a = Math.abs(x - 513), side = x < 513 ? -1 : 1, d = smooth((y - 420) / 700), p = y * 0.0092 - t * f1 + side * 0.7, q = y * 0.0195 + a * 0.011 - t * f2; dx = k * (lag * (1 - d) + low * d + side * g * 28 + amp * (4.6 * Math.sin(p) + 1.8 * Math.sin(q))); dy = k * (-g * 17 + amp * (1.5 * Math.sin(p * 1.3 + 1) + 1.1 * Math.sin(q + 2))); }
      for (let o = 0; o < sw.length; o++) { const [ax, ay, by, r] = D.hang[o], e = Math.abs(x - ax); if (e > r + 24 || y < ay || y > by + 40) continue; dx += Math.sin(sw[o]) * (y - ay) * (1 - smooth((e - r) / 24)) * (1 - smooth((y - by) / 40)); }
      const q = figLocal(...figXY(x + dx, y + dy)), s = SUT.still ? q : seatMap(q[0], q[1]); P[v * 2] = s[0]; P[v * 2 + 1] = s[1];
    } }
}
const figMesh = (x, y) => { const v = (Math.round((y / 1536) * FIG.m) * (FIG.n + 1) + Math.round((x / 1024) * FIG.n)) * 2; return [FIG.P[v], FIG.P[v + 1]]; };
function figAt(x, y) {                                             // 定裝照上任何一點現在在畫面哪裡（格點之間內插，跟底板那張網格貼合）
  const { n, m, P } = FIG, u = clamp((x / 1024) * n, 0, n - 0.001), v = clamp((y / 1536) * m, 0, m - 0.001), i = u | 0, j = v | 0, a = u - i, b = v - j, o = (j * (n + 1) + i) * 2, q = o + (n + 1) * 2, A0 = (1 - a) * (1 - b), A1 = a * (1 - b), A2 = (1 - a) * b, A3 = a * b;
  return [P[o] * A0 + P[o + 2] * A1 + P[q] * A2 + P[q + 2] * A3, P[o + 1] * A0 + P[o + 3] * A1 + P[q + 1] * A2 + P[q + 3] * A3];
}
function figSeat(q, k) {                                            // 坐位：定裝照的肩甲比平常的衣服寬一倍，聊天時坐遠一點，臉約平常的八成五，兩手和劍柄才看得到；大螢幕版面靠右下角
  const s = cosOn()?.fig?.seat; if (!s || PET_ONLY) return; const at = (i) => s.chat[i] + (s.sit[i] - s.chat[i]) * q; SEAT.x = at(0) + (s.big[0] - at(0)) * k; SEAT.y = at(1) + (s.big[1] - at(1)) * k; SEAT.z = at(2) + (s.big[2] * big.her - at(2)) * k;
}
const figTone = (look) => { const T = cosOn().fig.tone || [1, 1, 1], t = look.tint || [1, 1, 1]; return { ...look, deep: 0, tint: look.body || t.map((v, i) => v * T[i]) }; };      // 定裝照是暖光，會動的頭偏冷：身體乘上這個就跟臉同一種光
/* 抬手的時間表。平常的衣服是「垂手 → 往外打開 → 舉起來」；她兩手握著劍，照那條路走會先往外倒、再轉回來握劍，看起來像手斷掉（12-30 亞澤指出）。
   所以平常的骨架一開始就擺在這個手勢最後的位置，只拿來當終點；途中由 figArm 繞著手肘，把小手臂從劍上直接轉過去，放下時原路轉回來 */
const FIGUP = 0.62, FIGDN = 0.56, FIGMID = { think: ['wipe', 'wipe', 'think'], whisper: ['wipe', 'wipe', 'whisper'], wipe: ['wipe', 'wipe', 'wipe'], thumb: ['thumb', 'thumb', 'thumb'], one: ['turnb', 'turna', 'fist'], peace: ['turnb', 'turna', 'fist'], point: ['turnb', 'turna', 'fist'], fist: ['turnb', 'turna', 'fist'] };      // FIGMID：鬆開劍以後的三個中間手形，再換到這個手勢。turnb、turna＝從小指那側看的半握手，握劍時手背朝我們、舉起來手心朝我們，中間要經過這一面。思考、悄悄話、擦眼淚舉起來還是手背朝我們，不用翻，直接接食指往旁邊勾的手形
const figWrap = (v) => v - 2 * Math.PI * Math.round(v / (2 * Math.PI)), figAng = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]);
function figGo() {                                                 // 0＝握著劍，1＝到了手勢的位置；半路改變主意就從那裡往回走
  if (FIG.gt !== S.t) { const dt = clamp(S.t - (FIG.gt ?? S.t), 0, 0.1); FIG.gt = S.t; FIG.g = clamp((FIG.g || 0) + (RB.arm[0]?.want ? dt / FIGUP : -dt / FIGDN)); } return FIG.g;
}
function figWave(m) {                                              // 代替 wavePure：骨架直接給這個手勢最後的角度，上臂和頭的靠近照同一條時間表
  const T = m.T || m.lt, use = T?.use || 'wave', t = Math.max(0, S.t - (m.r0 ?? m.t0)), H = (HOLD[use] || HOLD.wave)(t), p = SUT.p ?? inEase(figGo()), e = smooth((p - 0.8) / 0.2), sw = mvOf(m) !== MV0;
  return { u: (sw ? H.u || 0 : 24 + (H.u || 0)) * p, lu: Math.max(sw ? (H.u || 0) / 24 : 1, 0.92 * clamp((H.f + 167) / 175)) * p, go: p, on: smooth((p - 0.3) / 0.7), f: use === 'wave' ? 10 + (H.f - 10) * e : H.f, h: (H.h || 0) * e, l: H.l || 0, o: H.o || 0, z: 1 + ((H.z || 1) - 1) * e, tip: 0, hand: m.old && m.k > 0.2 && m.k < 0.7 ? 'E' : '' };
}
function figArm() {                                                // 畫面左邊那隻手：p＝0 握著劍，p＝1 到了手勢的位置
  const C = cosOn(), F = C.fig, s = suitState().arm[0], a = (FIG.arm ||= {}); if (a.t === S.t) return a; const dt = clamp(S.t - (a.t ?? S.t), 0, 0.1), p = (a.p = SUT.p ?? inEase(figGo())); a.t = S.t; a.s = s; a.on = p > 0.0015; if (!a.on) { a.pin = a.ad = a.th = null; a.up = false; return a; }
  const hold = (k, to) => (a[k] = a[k] && !SUT.still ? a[k].map((v, i) => v + (to[i] - v) * (1 - Math.exp(-9 * dt))) : to), mix = (u, v, k) => [u[0] + (v[0] - u[0]) * k, u[1] + (v[1] - u[1]) * k];      // hold：舉著手換手勢時慢慢滑過去
  // tk：玩作品時人在右下角，手往身體收 74 點，才不會伸到作品的對話框上（對話框最右到畫面 983，字排到 930 左右）
  // 終點：手掌（碰臉的手勢是指尖）留在骨架算好的地方，手套比平常的手大，所以手腕、手肘跟著往外讓。adj：個別手勢再挪手腕、手肘、手掌角度，手腕才不會折太多
  const c = cosArm(s, C), z = (a.z = s.z * F.m[0]), T = TOUCH[s.use], [cx, cy] = F.cuff, P = c.hand(...hold('pin', T && !INW[s.use] ? T.at : F.palm)), aj = F.adj?.[s.use] || [0, 0, 0, 0, 0], tk = S.layout === 'story' && !(T && !INW[s.use]) ? 74 : 0, ad = hold('ad', [aj[0] + tk, aj[1], aj[2] + tk * 0.6, aj[3], aj[4]]), B = c.hand(cx, cy), W1 = [P[0] + (B[0] - P[0]) * F.hand + ad[0], P[1] + (B[1] - P[1]) * F.hand + ad[1]];
  let J1 = [c.J[0] + (W1[0] - ad[0] - B[0]) * 0.6 + ad[2], c.J[1] + (W1[1] - ad[1] - B[1]) * 0.6 + ad[3]]; const L = Math.hypot(F.wrist[0] - F.elbow[0], F.wrist[1] - F.elbow[1]) * z, D = Math.hypot(W1[0] - J1[0], W1[1] - J1[1]) || 1, q = clamp(D, L * 0.94, L * 1.08); J1 = [W1[0] + ((J1[0] - W1[0]) * q) / D, W1[1] + ((J1[1] - W1[1]) * q) / D];
  // 途中：手肘慢慢移過去，小手臂繞著手肘轉，一律從上面轉，不往外倒
  const W0 = figAt(...F.wrist), J0 = figAt(...F.elbow), L0 = Math.hypot(W0[0] - J0[0], W0[1] - J0[1]), t0 = figAng(J0, W0), t1 = figAng(J1, W1); let d = figWrap(t1 - t0); if (d > 1.2) d -= 2 * Math.PI;
  const J = (a.J = mix(J0, J1, p)), th = t0 + d * p, l = L0 + (q - L0) * p; a.W = [J[0] + Math.cos(th) * l, J[1] + Math.sin(th) * l]; const om = a.th == null || !(dt > 0) ? 0 : (th - a.th) / dt; a.om = (a.om || 0) + (om - (a.om || 0)) * (1 - Math.exp(-20 * dt)); if (a.th == null) a.om = 0; a.th = th;
  // 手腕：從握劍的彎度慢慢彎到手勢的彎度，手掌慢半拍
  const b1 = figWrap(figAng(B, c.hand(cx, cy - 190)) + (ad[4] * Math.PI) / 180 - t1), r = (a.r = clamp((p - F.swap) / (1 - F.swap))); a.b1 = b1; a.bend = F.grip + (b1 - F.grip) * smooth(r) + (SUT.still ? 0 : clamp(a.om * -0.03, -0.2, 0.2) * smooth(r / 0.25));
  const up = p > F.swap, now = s.hand === 'rest' ? 'fist' : s.hand, M = FIGMID[now] || ['turnb', 'turna', 'down1']; if (!a.up !== !up) a.pop = S.t; a.up = up; a.hand = r < 0.17 ? M[0] : r < 0.35 ? M[1] : r < 0.5 ? M[2] : now;      // 一個手形只留一格，全部在手移動最快的時候換完
  a.S = figAt(...F.sh); return a;
}
function figGlove(a, F) {                                          // 手圖 → 畫面。手腕接在護腕口正中間、慢慢彎；手套口撐到跟護腕口一樣寬，底邊沿著護腕口前緣收進去，才不會露出黑黑一圈（12-30）
  const z = a.s.z, k = 0.26369 * F.hand * a.s.big * z, [hx, hw] = F.cuffs[a.hand] || [F.cuff[0], 75], cy = F.cuff[1], ux = Math.cos(a.th), uy = Math.sin(a.th), rx = F.ring[0] * z, ry = F.ring[1] * z, fl = rx / (hw * k) - 1;
  return (x, y) => {
    const gx = (x - hx) * k, gy = (cy - y) * k, b = a.bend * smooth((cy - y + 6) / 90), c = Math.cos(b), n = Math.sin(b); let u = gy * c - gx * n, v = gy * n + gx * c; v *= 1 + fl * (1 - smooth((u / z + 4) / 34));      // u＝往手掌、v＝往右
    const far = Math.max(0, gy - 3 * z) * 3, lim = rx * 0.98 + far; v = clamp(v, -lim, lim); u = Math.max(u, -ry * Math.sqrt(Math.max(0, 1 - (v / (rx + 1.5 * z)) ** 2)) - 1.2 * z - far);      // far：只收手套口那一圈，手掌、拇指不受限
    return [a.W[0] + ux * u - uy * v, a.W[1] + uy * u + ux * v];
  };
}
function figSleeve(a, C, look) {                                   // 上臂的袖子：花紋不拉長，手肘離肩膀近的時候，多出來的那段收進肩甲底下。剛離開劍的時候疊著照片原本那塊，換過去看不出來
  const { sh, elbow } = C.fig, L = Math.hypot(elbow[0] - sh[0], elbow[1] - sh[1]), ux = (elbow[0] - sh[0]) / L, uy = (elbow[1] - sh[1]) / L, D = Math.hypot(a.J[0] - a.S[0], a.J[1] - a.S[1]) || 1, U = [(a.J[0] - a.S[0]) / D, (a.J[1] - a.S[1]) / D], cut = L - D / a.z;
  const mv = (x, y) => { const dx = x - sh[0], dy = y - sh[1], v = dy * ux - dx * uy, u = Math.max(-6, dx * ux + dy * uy - cut); return [a.S[0] + (U[0] * u - U[1] * v) * a.z, a.S[1] + (U[1] * u + U[0] * v) * a.z]; }, k = 1 - smooth(a.p / 0.2);
  cosDraw('slN', mv, look, { n: 8, m: 18 }); if (k > 0.004) cosDraw('slV', mv, look, { n: 6, m: 8, alpha: k });
}
function figBody(look0) {
  const C = cosOn(), look = figTone(look0); suitState(); cosStep(); figStep(); LURE.on = false; const a = figArm(), n = `cos_${S.cos}_plate`; if (DEBUT.on) showUnder();
  draw(TEX[n], [0, 0, 1024, 1536], { move: figMesh, n: FIG.n, m: FIG.m, fine: !SUT.rough, ...look, cells: SUT.nocells ? null : cellsOf(n, FIG.n, FIG.m) });
  if (!a.on) { cosDraw('armL', figAt, look, { n: 12, m: 12 }); cosDraw('tasL', figAt, look, { n: 2, m: 6 }); } else { figSleeve(a, C, look); cosDraw('shL', figAt, look, { n: 12, m: 12 }); }
  if (!SUT.still) { const g = figAt(...C.fig.led), z = cosZ(); draw(haloTex(), [g[0] - 18 * z, g[1] - 11.5 * z, 36 * z, 23 * z], { n: 1, additive: true, alpha: 0.35 + 0.3 * Math.sin(S.t * 2.4), tint: [0.4, 0.95, 1] }); }      // 頸圈的小燈
  if (DEBUT.on) showGold(look);
}
function figFront(look0) {                                         // 抬起來的小手臂、手套：在頭髮前面。小手臂從頭到尾都是定裝照那一截，只有拳頭換成張開的手
  const a = figArm(); if (!a.on) return; const F = cosOn().fig, look = figTone(look0), b = cosBone({ i: 0, z: a.z }, { a: F.elbow, b: F.wrist, z: [0.35, 0.72] }, a.J, a.W), tip = b(...F.tas);
  cosDraw(a.up ? 'foreP' : 'foreL', b, look, { n: 10, m: 8 }); if (a.up) { cosDraw('h_' + (HPIC[a.hand] || a.hand), figGlove(a, F), look, { n: 18, m: 30 }); cosDraw('foreN', b, look, { n: 4, m: 8 }); }
  cosDraw('tasL', cosSwing(F.tas, tip, cosHang('tasL', tip, 110, 8, 0.16) + (SUT.still ? 0 : 0.03 * Math.sin(S.t * 1.9)), 0, a.z), look, { n: 2, m: 6 }); figPop(a, look);
}
function figPop(a, look) {                                         // 鬆開劍、握回劍的那一下：手腕亮一小圈光，彈出幾個像素。手形就在這時候換
  const w0 = cosOn().fig.swap, g = smooth(1 - Math.abs(a.p - w0) / 0.2), f = clamp((S.t - (a.pop ?? -9)) / 0.32), k = Math.max(g, a.pop == null ? 0 : (1 - f) ** 1.6); if (k < 0.01 || SUT.still) return; const z = a.z, ux = Math.cos(a.th), uy = Math.sin(a.th), at = (u, v) => [a.W[0] + (ux * u - uy * v) * z, a.W[1] + (uy * u + ux * v) * z], c = at(34, 0), T = look.tint || [1, 1, 1];
  draw(haloTex(), [c[0] - 70 * z, c[1] - 70 * z, 140 * z, 140 * z], { n: 1, additive: true, alpha: 0.3 * k, tint: [0.95, 0.9, 1] });
  for (let i = 0; i < 7; i++) { const w = i * 0.9 - 2.7, d = 18 + (14 + (i % 3) * 9) * f, q = at(14 + Math.cos(w) * d, Math.sin(w) * d), e = (2.4 + (i % 3) * 0.9) * z * (1 - 0.5 * f); draw(softSq(), [q[0] - e, q[1] - e, e * 2, e * 2], { n: 1, ...look, alpha: k * (look.alpha ?? 1), tint: (i % 3 ? [1, 0.86, 0.5] : [0.6, 0.93, 1]).map((v, j) => v * T[j]) }); }
}
function cosBody(look) {
  if (cosOn().fig) { figBody(look); return; }
  const C = cosOn(), arms = suitState().arm; cosStep(); LURE.on = false;
  cosDraw('cape', cosCape, look, { n: 30, m: 44 });
  cosDraw('legs', legMove, look, { n: 20, m: 50 }); cosDraw('skirt', cosDrape, look, { n: 34, m: 46 });
  for (const i of [0, 1]) { const P = cosCape(i ? 2062 - C.pend.c[0] : C.pend.c[0], C.pend.c[1]); cosDraw('pend', cosSwing(C.pend.c, P, cosHang('pend' + i, P, 330, 3.6, 0.1, 0.22) + (SUT.still ? 0 : 0.012 * Math.sin(S.t * 1.05 + i * 0.9)), i, cosZ()), look, { n: 2, m: 16 }); }
  cosDraw('torso', cosMove, look, { n: 24, m: 24 }); cosDraw('neck', cosMove, look, { n: 6, m: 6 });
  if (!SUT.still) draw(haloTex(), [(SUIT().neck?.[0] ?? 1033) - 18, (SUIT().neck?.[1] ?? 521.5) - 11.5, 36, 23], { move: cosMove, n: 2, additive: true, alpha: 0.35 + 0.3 * Math.sin(S.t * 2.4), tint: [0.4, 0.95, 1] });
  for (const s of arms) { cosDraw('slv', cosSleeve(s, C), look, { n: 8, m: 26 }); if (!inFront(s)) cosFore(s, C, look); }
  for (const s of arms) cosPad(s, C, look);
}
/* 宣誓：劍從握劍的地方往兩頭一格一格浮現，散掉時倒過來。格子大約 9 點見方；剛冒出來的那幾格先是青色光塊，再變成劍 */
const SWORD = { n: 26, m: 112, th: null, all: null };
function cosSword(look) {
  const C = cosOn(), k = `cos_${S.cos}_sword`; if (!TEX[k] || COS.q <= 0) return; const R = A.at[k], { n, m } = SWORD, O = C.oath, q = COS.q, z = cosZ(), o = cosMove(...O.c), e = cosMove(O.c[0], O.c[1] + 100), a = Math.atan2(o[0] - e[0], e[1] - o[1]), cs = Math.cos(a) * z, sn = Math.sin(a) * z;
  const move = (x, y) => { const dx = x - O.c[0], dy = y - O.c[1]; return [o[0] + dx * cs - dy * sn, o[1] + dx * sn + dy * cs]; };
  if (!SWORD.th) { let h = 11; SWORD.on = new Uint8Array((n + 1) * (m + 1)).fill(1); SWORD.th = Array.from({ length: n * m }, (_, i) => { h = (h * 16807) % 2147483647; const y = R[1] + ((Math.floor(i / n) + 0.5) * R[3]) / m; return (Math.abs(y - O.c[1]) / 900) * 0.72 + (h / 2147483647) * 0.2; }); }
  const pick = (lo, hi) => { const ix = []; SWORD.th.forEach((t, i) => { if (t > lo && t <= hi) { const v = Math.floor(i / n) * (n + 1) + (i % n); ix.push(v, v + 1, v + n + 1, v + 1, v + n + 2, v + n + 1); } }); return { on: SWORD.on, ix: new Uint16Array(ix) }; };
  if (q >= 1) cosDraw('sword', move, look, { n: 2, m: 14 }); else { cosDraw('sword', move, look, { n, m, cells: pick(-1, q - 0.05) }); const c = pick(q - 0.09, q); if (c.ix.length) draw(TEX[k], R, { move, n, m, cells: c, tint: [0, 0, 0], add: [0.35, 0.95, 1], alpha: 0.95 }); }
  const g = move(...O.gem), w = q < 1 ? Math.sin(q * Math.PI) : 0.18 + 0.12 * Math.sin(S.t * 2.1), r = (q < 1 ? 150 : 34) * z; draw(haloTex(), [g[0] - r, g[1] - r, r * 2, r * 2], { n: 1, additive: true, alpha: w * 0.8, tint: [0.35, 0.75, 1] });      // 浮現那一下整把亮起來，之後只有寶石微微亮
  if (q < 1) for (let i = 0; i < 26; i++) { const u = (i * 0.618) % 1, life = clamp((q - u * 0.6) / 0.4), y = O.c[1] - 110 + u * 760, x = 1031 + ((i * 97) % 61 - 30) * (0.5 + life * 1.6), s = (3 + (i % 3) * 2) * z, p = move(x, y - 46 * life); if (WHITE && life > 0 && life < 1) draw(WHITE, [p[0] - s / 2, p[1] - s / 2, s, s], { n: 1, additive: true, alpha: Math.sin(life * Math.PI) * 0.9, tint: i % 4 ? [0.35, 0.95, 1] : [1, 0.75, 0.35] }); }
}
/* ---------- 亮相：聊天畫面只看得到她胸口以上，劍、裙子和披風都在畫面外。宣誓時整個畫面換成定裝照本人站在聖堂裡的一段鏡頭，幾秒後切回來 ----------
   12-30 亞澤：「下半身怎麼和定裝照不同」「整個氣勢都不對了」「調整成相同一樣動作有氣勢 只是替換頭」。身體是定裝照本人，頭是平常會動的那顆，講話時嘴會動；背景是同一座聖堂。
   做法：這幾秒把她的坐位（SEAT）換成聖堂鏡頭算出來的位置和大小，身體、頭都照平常那套程式畫，前後再疊聖堂、燭光、倒影、字卡。頭髮彈簧平常用畫面座標算，鏡頭一推拉會亂甩，所以這時換算回坐著的大小再算（showHead、showK）
   鏡頭：劍尖 → 沿著劍往上 → 停在閉著眼的臉 → 睜眼 → 一陣風，拉遠到全身、左邊出字。素材和位置由 knight/show_build.py 產生（assets.json 的 cos.<名字>.debut）
   go＝什麼時候開始；IN、OUT＝開始後幾秒切進場景、切回來，切的那一下用白光蓋住。換版面、換下扮裝就立刻收掉 */
const DEBUT = { on: false, go: -99, at: -99, last: -999, IN: 0.22, OUT: 8.1, OPEN: 2.62, WIND: 3.42 };
const showOn = () => DEBUT.on, showShut = () => DEBUT.on && S.t - DEBUT.at < DEBUT.OPEN, vowOn = () => !!cosOn() && (DEBUT.on || S.pose === 'oath');   // 宣誓中：說話配的手勢、表情都不能把劍收走
{ const st = document.createElement('style'); st.textContent = 'html[data-debut] #subtitle{left:64px!important;right:auto!important;bottom:44px!important;max-width:330px!important}'; document.head?.append(st); }   // 亮相時字幕框移到左下角，不壓到她的腿和披風
const cosTex = (n) => TEX[`cos_${S.cos}_${n}`];
const debutOk = () => !!cosOn()?.debut && !!cosOn().fig && ['wall', 'plate', 'figglow', 'figref', 'figgold', 'blade'].every(cosTex);      // 少一張就不切場景，改成原地拿劍
function showForget() { BEAMT = VIGT = START = null; for (const k of Object.keys(SHINE)) delete SHINE[k]; }      // 畫布重建時（glForget）叫：這裡留著用的貼圖下一格重做
function showStep() {                                              // 每格一次：時間到了就切進場景、切回來
  const u = S.t - DEBUT.go, want = u >= DEBUT.IN && u < DEBUT.OUT && S.layout === 'chat' && !!cosOn();
  if (want !== DEBUT.on) { DEBUT.on = want; document.documentElement.toggleAttribute('data-debut', want); COS.t = -9; COS.hang = {}; HAIR.t = LOCKS.t = -9; if (want) { DEBUT.at = S.t; DEBUT.cue = 0; DEBUT.blow = false; } }
  if (!want) return; sceneStep(); const [X, Y, x0, y0, q] = cosOn().debut.fig, [m, a, b] = cosOn().fig.m, p = sceneAt(X + ((1025 - a) / m - x0) * q, Y + ((722 - b) / m - y0) * q, 1);
  SEAT.x = p[0]; SEAT.y = p[1]; SEAT.z = (q * SCENE.z) / m; camPunch = null; CAM.z = 1; CAM.fx = CAM.tx = 640; CAM.fy = CAM.ty = 360;      // 她站在聖堂鏡頭裡的位置和大小
  S.idleGaze = S.glance = null; if (showShut()) { S.blink = S.t - 0.06; S.nextBlink = S.t + 3.4; }                                                  // 一路閉著眼，鏡頭停在臉上才睜開；全身時眨一次
  if (!DEBUT.blow && SCENE.s > DEBUT.WIND) { DEBUT.blow = true; kick(0.8); }                                                                         // 那陣風：呆毛、天線、頭跟著彈一下
}
const showHead = (x, y) => { const q = headMove(x, y); return DEBUT.on ? [(q[0] - SEAT.x) * (0.81 / SEAT.z), (q[1] - SEAT.y) * (0.81 / SEAT.z)] : q; };      // 頭髮彈簧的根：亮相時扣掉鏡頭的推拉
const showK = () => (DEBUT.on ? SEAT.z / 0.81 : 1), showWind = (h) => (DEBUT.on ? (h.r[0] < 1026 ? -1 : 1) * SCENE.gust * (0.16 + 0.05 * Math.sin(S.t * 9 + h.i)) * h.hang : 0);      // 風把每一束頭髮往外吹
const keyed = (K, s) => {                                          // 照時間點走的數值，中間用平滑曲線接，轉折的地方停住不會衝過頭
  const n = K.length - 1; if (s <= K[0][0]) return K[0][1]; if (s >= K[n][0]) return K[n][1]; let i = 0; while (s > K[i + 1][0]) i++;
  const d = (j) => (K[j + 1][1] - K[j][1]) / (K[j + 1][0] - K[j][0]), m = (j) => { if (j <= 0 || j >= n) return 0; const a = d(j - 1), b = d(j); return a * b <= 0 ? 0 : (2 * a * b) / (a + b); };
  const h = K[i + 1][0] - K[i][0], u = (s - K[i][0]) / h, u2 = u * u, u3 = u2 * u; return K[i][1] * (2 * u3 - 3 * u2 + 1) + h * m(i) * (u3 - 2 * u2 + u) + K[i + 1][1] * (3 * u2 - 2 * u3) + h * m(i + 1) * (u3 - u2);
};
const CAMK = {                                                     // 鏡頭中心（拉遠時的畫面座標）和放大倍數（取對數，推近拉遠才均勻）
  x: [[0, 634], [1.5, 645], [2.5, 641], [4.2, 640]], y: [[0, 667], [0.4, 657], [1.5, 372], [2.5, 136], [3.3, 133], [4.2, 368], [8, 372]],
  z: [[0, 1.12], [0.4, 1.1], [1.5, 0.82], [2.5, 1.17], [3.3, 1.22], [3.62, 0.58], [4.2, 0], [8, 0.035]],
};
const CANDLE = [1, 0.8, 0.52];                                      // 燭光的顏色
let BEAMT, VIGT, START; const canvasTex = (w, h, f) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); return texture(c); };
const beamTex = () => (BEAMT ||= canvasTex(64, 256, (g, w, h) => { const I = g.createImageData(w, h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const u = Math.abs(x / (w - 1) * 2 - 1), v = y / (h - 1), i = (y * w + x) * 4; I.data[i] = I.data[i + 1] = I.data[i + 2] = 255; I.data[i + 3] = 255 * (1 - u * u) ** 2 * smooth(v / 0.12) * (1 - smooth((v - 0.35) / 0.65)); } g.putImageData(I, 0, 0); }));   // 斜射的光束
const vigTex = () => (VIGT ||= canvasTex(160, 90, (g, w, h) => { const I = g.createImageData(w, h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const d = Math.hypot((x / w - 0.5) * 1.72, (y / h - 0.54) * 1.46), i = (y * w + x) * 4; I.data[i] = 10; I.data[i + 1] = 6; I.data[i + 2] = 26; I.data[i + 3] = 235 * smooth((d - 0.38) / 0.72); } g.putImageData(I, 0, 0); }));   // 四周壓暗
const starTex = () => (START ||= canvasTex(128, 128, (g, w) => { const I = g.createImageData(w, w); for (let y = 0; y < w; y++) for (let x = 0; x < w; x++) { const a = Math.abs(x - 63.5) / 63.5, b = Math.abs(y - 63.5) / 63.5, r = Math.hypot(a, b), i = (y * w + x) * 4, ray = Math.exp(-a * 5) * Math.exp(-((b * 26) ** 2)) + Math.exp(-b * 5) * Math.exp(-((a * 26) ** 2)); I.data[i] = I.data[i + 1] = I.data[i + 2] = 255; I.data[i + 3] = 255 * clamp((ray + 0.75 * Math.exp(-((r * 7) ** 2)) + 0.16 * Math.exp(-((r * 3) ** 2))) * smooth((1 - Math.max(a, b)) / 0.3)); } g.putImageData(I, 0, 0); }));   // 四角的閃光
const SHOWCUE = [[0.26, 'ring', 0.5], [DEBUT.WIND - 0.04, 'wind', 1], [DEBUT.WIND + 0.7, 'ring', 0.85]];      // 什麼時候出聲：劍尖閃光、起風、劍上寶石閃光。都很輕，不蓋過她說話
function showSound(s) {
  while (DEBUT.cue < SHOWCUE.length && s >= SHOWCUE[DEBUT.cue][0]) {
    const [, kind, vol] = SHOWCUE[DEBUT.cue++]; if (window.LAB_TEST || window.LAB_PET || !LIVE_MODE) continue;
    try { sfxCtx ||= new AudioContext(); if (sfxCtx.state === 'suspended') sfxCtx.resume(); (kind === 'ring' ? steelInto : windInto)(sfxCtx, sfxCtx.currentTime + 0.01, vol); } catch { }
  }
}
function noiseOf(ac, sec) { const b = ac.createBuffer(1, Math.ceil(ac.sampleRate * sec), ac.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; const n = ac.createBufferSource(); n.buffer = b; return n; }
function steelInto(ac, t0, vol) {                                  // 劍的聲音：很短的一下擦過去，後面拖著細細的金屬餘音
  const out = ac.createGain(); out.gain.value = 0.085 * vol; out.connect(ac.destination);
  for (const [f, a, d] of [[1978, 0.42, 1.5], [2967, 0.34, 1.15], [4186, 0.26, 0.8], [5588, 0.18, 0.55], [7459, 0.1, 0.32]]) { const o = ac.createOscillator(), g = ac.createGain(); o.frequency.setValueAtTime(f * 0.996, t0); o.frequency.linearRampToValueAtTime(f, t0 + 0.08); g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(a, t0 + 0.02); g.gain.setTargetAtTime(0, t0 + 0.05, d / 3); o.connect(g).connect(out); o.start(t0); o.stop(t0 + d * 2 + 0.2); }
  const n = noiseOf(ac, 0.3), q = ac.createBiquadFilter(), g = ac.createGain(); q.type = 'bandpass'; q.Q.value = 2.2; q.frequency.setValueAtTime(3200, t0); q.frequency.exponentialRampToValueAtTime(9000, t0 + 0.2); g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(0.5, t0 + 0.05); g.gain.linearRampToValueAtTime(0, t0 + 0.24); n.connect(q).connect(g).connect(out); n.start(t0);
}
function windInto(ac, t0, vol) {                                   // 披風被風揚起來
  const n = noiseOf(ac, 1.5), q = ac.createBiquadFilter(), l = ac.createBiquadFilter(), g = ac.createGain(); q.type = 'bandpass'; q.Q.value = 0.8; q.frequency.setValueAtTime(260, t0); q.frequency.exponentialRampToValueAtTime(900, t0 + 0.3); q.frequency.exponentialRampToValueAtTime(240, t0 + 1.4); l.type = 'lowpass'; l.frequency.value = 2400;
  g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(0.16 * vol, t0 + 0.24); g.gain.setTargetAtTime(0, t0 + 0.3, 0.3); n.connect(q).connect(l).connect(g).connect(ac.destination); n.start(t0);
}
const SCENE = { gust: 0, z: 1, s: 0 };                               // 這一格的鏡頭、風
function sceneStep() {
  const s = (SCENE.s = S.t - DEBUT.at), w = s - DEBUT.WIND, hit = w > 0 ? Math.exp(-w * 7) : 0; SCENE.x = keyed(CAMK.x, s) + hit * 2.2 * Math.sin(S.t * 61); SCENE.y = keyed(CAMK.y, s) + hit * 2.6 * Math.sin(S.t * 47); SCENE.z = Math.exp(keyed(CAMK.z, s));
  SCENE.gust = w < 0 ? 0 : smooth(w / 0.34) * Math.exp(-Math.max(0, w - 0.34) * 0.85); SCENE.wake = smooth((s - DEBUT.OPEN) / 0.5); SCENE.flash = w > 0 ? Math.exp(-w * 2.6) : 0; SCENE.L = 0.7 + 0.1 * smooth(s / 2) + 0.2 * SCENE.wake + 0.14 * SCENE.flash; SCENE.flick = 1 + 0.02 * Math.sin(S.t * 7.3) + 0.014 * Math.sin(S.t * 12.1 + 1);
}
function sceneAt(X, Y, q) { const s = SCENE.z * q; return [640 + (X - SCENE.x) * s, 360 + (Y - SCENE.y) * s]; }      // q＝這個深度跟著鏡頭放大多少：1＝她站的地方；遠的牆跟得少，拉近時背景看起來往後退
function sceneWall(X, Y) { const D = cosOn().debut, far = SCENE.z ** -0.36, k = (Y - D.horizon) / (D.fig[1] - D.horizon); return sceneAt(X, Y, k <= 0 ? far : far + (1 - far) * Math.min(k, 1.6)); }
function sceneFig(x, y) { const [X, Y, x0, y0, z] = cosOn().debut.fig; return sceneAt(X + (x - x0) * z, Y + (y - y0) * z, 1); }
const showKey = (nm) => `cos_${S.cos}_${nm}`, showGlow = (tex, x, y, w, h, alpha, tint, additive = true) => draw(tex, [x - w / 2, y - h / 2, w, h], { n: 1, m: 1, additive, alpha, tint });
function showSoft(px, py) {                                        // 倒影、身後的光：跟著最近那個網格點動，圖外面也照樣算
  const { n, m, P } = FIG, i = clamp(Math.round((px / 1024) * n), 0, n), j = clamp(Math.round((py / 1536) * m), 0, m), v = (j * (n + 1) + i) * 2, a = sceneFig((1024 * i) / n, (1536 * j) / m), b = sceneFig(px, py); return [b[0] + P[v] - a[0], b[1] + P[v + 1] - a[1]];
}
function showBack() {                                              // 她後面：聖堂 → 燭光、光束、暖霧
  camWorld = false; showSound(SCENE.s); const D = cosOn().debut, { s, z, L, wake, flash, flick } = SCENE, t = S.t, k = showKey;
  const [wx, wy, ww, wh] = A.at[k('wall')], fy = D.horizon - wy, fv = fy / wh, lit = L * flick; draw(TEX[k('wall')], [wx, wy, ww, fy], { move: sceneWall, n: 2, m: 2, uv: [0, 0, 1, fv], tint: [0.79 * lit, 0.735 * lit, 0.715 * L] });
  draw(TEX[k('wall')], [wx, D.horizon, ww, wh - fy], { move: sceneWall, n: 28, m: 24, uv: [0, fv, 1, 1], tint: [1.04 * lit, lit, 0.98 * L] });      // 地板的燭光倒影要亮，跟定裝照一樣
  D.flames.forEach(([x, y], i) => { const p = sceneWall(x, y), r = (44 + 8 * Math.sin(t * (5 + (i % 5)) + i * 2.4) + 5 * Math.sin(t * (11 + (i % 7)) + i)) * z ** 0.64; if (p[0] > -r && p[0] < W + r && p[1] > -r && p[1] < H + r) showGlow(haloTex(), p[0], p[1], r * 2, r * 2, (0.2 + 0.09 * Math.sin(t * (6 + (i % 4)) + i * 1.7)) * (0.75 + 0.5 * wake), CANDLE); });
  [[1010, -120, 150, 0.17, 0], [1140, -150, 110, 0.13, 2], [890, -110, 90, 0.1, 4]].forEach(([x, y, w, a, p]) => draw(beamTex(), [0, 0, 1, 1], { n: 1, m: 4, additive: true, alpha: a * (0.75 + 0.25 * Math.sin(t * 0.9 + p)) * (0.6 + 0.9 * wake), tint: [1, 0.84, 0.66], move: (u, v) => sceneAt(x + (u - 0.5) * w * (1 + v) - v * 560, y + v * 820, z ** -0.2) }));
  const hx = sceneFig(513, 330), rise = 0.35 + 0.4 * wake + 0.55 * flash; showGlow(haloTex(), hx[0], hx[1], 1150 * z ** 0.7, 900 * z ** 0.7, 0.2 * rise, [1, 0.74, 0.46]);        // 身後的暖霧
}
function showLook() {                                              // 打在她身上的光。身體平常乘了 fig.tone 去配偏冷的頭；在聖堂裡身體用定裝照原來的顏色（body），頭也吃同一道光——量過，中性光下頭的皮膚、髮色就跟定裝照本人的頭一樣，再調暖頭髮會偏灰綠
  const { L, wake } = SCENE, c = [L * (0.99 - 0.015 * wake), L * (0.97 - 0.015 * wake), L * (1.03 - 0.075 * wake)]; return { deep: cosOn().fig.deep || 0, fine: true, add: S.add, body: c, tint: [c[0], c[1], c[2] * 1.02] };
}
function showUnder() {                                             // 她腳下、身後：倒影 → 影子 → 燭光勾出來的邊
  const D = cosOn().debut, { z, L, wake, flash, flick } = SCENE; draw(TEX[showKey('figref')], A.at[showKey('figref')], { move: showSoft, n: 24, m: 6, alpha: 0.62 * L, tint: [0.86, 0.8, 0.92] });
  for (const [x, y, w, h, a] of [[513, 1398, 1010, 86, 0.5], [366, 1438, 150, 26, 0.62], [662, 1438, 150, 26, 0.62], [515, 1416, 60, 14, 0.5]]) { const p = sceneFig(x, y), q = D.fig[4] * z; showGlow(haloTex(), p[0], p[1], w * q, h * q, a, [0.03, 0.015, 0.09], false); }
  draw(TEX[showKey('figglow')], A.at[showKey('figglow')], { move: showSoft, n: 24, m: 34, additive: true, alpha: (0.3 + 0.22 * wake + 0.4 * flash) * flick, tint: CANDLE });
}
function showGold() {                                              // 身體畫好、頭還沒畫：金邊的燭光、掃過去的反光、劍上那道光
  const { s, flash } = SCENE, t = S.t, k = showKey, { n, m } = FIG; draw(TEX[k('figgold')], A.at[k('figgold')], { move: figMesh, n, m, additive: true, alpha: 0.13 + 0.05 * Math.sin(t * 5.7) + 0.035 * Math.sin(t * 9.1) + 0.3 * flash, tint: [1, 0.86, 0.6] });
  for (const at of [DEBUT.WIND + 0.62, 6.2]) { const u = (s - at) / 1.05; if (u > 0 && u < 1) draw(shineOf(k('figgold'), -0.12 + 1.24 * u, 0.1, 0.35), A.at[k('figgold')], { move: figMesh, n, m, additive: true, alpha: 0.85, tint: [1, 0.9, 0.68] }); }
  bladeShine(k, figAt, s);
}
function showFore() {                                              // 她前面：寶石、眼睛的閃光 → 四周壓暗 → 飄塵、字卡 → 切進切出的白光
  const { s, z, wake, flash } = SCENE, g = FRONT.g, star = (p, r, a) => { if (a > 0.004) showGlow(starTex(), p[0], p[1], r * z ** 0.5, r * z ** 0.5, a, [1, 0.95, 0.86]); }, pop = (at, len) => { const u = (s - at) / len; return u > 0 && u < 1 ? Math.sin(u * Math.PI) ** 1.5 : 0; };
  const gem = figAt(516, 624); star(gem, 190, pop(1.42, 0.5)); star(gem, 210, 0.6 * pop(DEBUT.WIND + 0.75, 0.7)); star(gem, 180, 0.7 * pop(6.5, 0.7)); star(figAt(413, 372), 110, 0.85 * pop(DEBUT.WIND + 0.95, 0.6)); star(figAt(613, 372), 110, 0.85 * pop(DEBUT.WIND + 1.08, 0.6)); star(figAt(515, 1300), 170, 0.8 * pop(0.3, 0.6));
  for (const x of [990, 1080]) star(headMove(x, 372), 60, 0.5 * pop(DEBUT.OPEN + 0.1, 0.45));
  const fl = sceneFig(513, 1470); showGlow(haloTex(), fl[0], fl[1], 1500 * z ** 0.8, 210 * z ** 0.8, 0.13 + 0.2 * flash, [1, 0.72, 0.48]); showGlow(vigTex(), 640, 360, W + 2, H + 2, 0.9 - 0.25 * wake, [1, 1, 1], false);
  g.clearRect(0, 0, W, H); showFront(g); showFlash(g); flush(FRONT);
}
const SHINE = {}; function shineOf(name, u, band, slant) {         // 把貼圖上斜斜的一條留下來當反光：u＝那條光走到哪裡（0 頂端、1 底端）
  const im = IMG[name]; if (!im) return null; const c = (SHINE[name] ||= Object.assign(document.createElement('canvas'), { width: im.width, height: im.height })), g = c.getContext('2d'), h = c.height, w = c.width, d = band * h, e = slant * w; g.globalCompositeOperation = 'copy'; g.drawImage(im, 0, 0);
  const nx = -e / Math.hypot(e, w), ny = w / Math.hypot(e, w), cx = w / 2, cy = u * h, G = g.createLinearGradient(cx - nx * d, cy - ny * d, cx + nx * d, cy + ny * d); for (let i = 0; i <= 12; i++) G.addColorStop(i / 12, `rgba(255,255,255,${(Math.sin((i / 12) * Math.PI) ** 2).toFixed(3)})`); g.globalCompositeOperation = 'destination-in'; g.fillStyle = G; g.fillRect(0, 0, w, h); g.globalCompositeOperation = 'source-over';
  return (SHINE[name + '.t'] = texture(c, SHINE[name + '.t']));
}
function bladeShine(k, move, s) {                                  // 一道光沿著劍身往上跑，鏡頭往上走時跟著它；拉遠後再跑一次，同時掃過全身的金邊
  for (const [at, len, a] of [[0.25, 1.35, 0.8], [DEBUT.WIND + 0.5, 0.75, 0.9], [6.3, 0.9, 0.7]]) { const u = (s - at) / len; if (u > 0 && u < 1) draw(shineOf(k('blade'), 1.12 - 1.24 * u, 0.13, 1.1), A.at[k('blade')], { move, n: 2, m: 16, additive: true, alpha: a, tint: [1, 0.97, 0.9] }); }
}
const MOTE = {}; const moteOf = (c) => (MOTE[c] ||= (() => { const e = document.createElement('canvas'); e.width = e.height = 48; const g = e.getContext('2d'), d = g.createRadialGradient(24, 24, 0, 24, 24, 24); d.addColorStop(0, `rgba(${c},1)`); d.addColorStop(0.28, `rgba(${c},.62)`); d.addColorStop(1, `rgba(${c},0)`); g.fillStyle = d; g.fillRect(0, 0, 48, 48); return e; })());
function showFront(g) {                                            // 飄塵、那陣風帶起來的光點、左邊的字卡
  const s = SCENE.s, z = SCENE.z, left = DEBUT.go + DEBUT.OUT - S.t, T = cosOn()?.title, w = s - DEBUT.WIND, dot = (x, y, r, a, c = '255,214,140') => { if (a > 0.01 && x > -r && x < W + r && y > -r && y < H + r) { g.globalAlpha = a; g.drawImage(moteOf(c), x - r, y - r, r * 2, r * 2); } };
  g.save(); g.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 54; i++) { const d = 0.35 + ((i * 0.618) % 1) * 1.25, p = (S.t * (0.028 + (i % 7) * 0.006) + i * 0.381) % 1, X = ((i * 211) % 1380) - 50 + 16 * Math.sin(S.t * 0.7 + i), Y = 760 - p * 800, [x, y] = sceneAt(X, Y, z ** (d - 1)), near = d > 1.35; dot(x, y, (near ? 13 : 2.2 + d * 2.2) * z ** (d * 0.55), Math.sin(p * Math.PI) * (near ? 0.16 : 0.62)); }
  if (w > 0) for (let i = 0; i < 84; i++) { const a0 = i * 2.399, sp = 210 + ((i * 53) % 330), life = 1.1 + ((i * 29) % 90) / 70, u = w / life; if (u >= 1) continue; const r = sp * (1 - Math.exp(-w * 2.1)) / 1.3, X = 640 + Math.cos(a0) * (70 + r * 1.25), Y = 640 - Math.abs(Math.sin(a0)) * r * 1.35 - w * 46 + 12 * Math.sin(w * 5 + i), [x, y] = sceneAt(X, Y, 1), q = (1 - u) ** 1.4; if (i % 5) dot(x, y, (3 + (i % 4) * 1.6) * z ** 0.6, q, i % 3 ? '255,206,120' : '255,240,205'); else { g.globalAlpha = q; g.fillStyle = '#8fe6ff'; const b = (3 + (i % 3) * 2) * z ** 0.6; g.fillRect(x - b / 2, y - b / 2, b, b); } }
  g.restore(); g.globalAlpha = 1; const u = s - (DEBUT.WIND + 0.55), a = smooth(u / 0.4) * smooth((left - 0.2) / 0.3); if (!T || a <= 0) return;
  g.save(); g.globalAlpha = a; g.translate(76 - 26 * (1 - smooth(u / 0.55)), 0); g.textAlign = 'left'; g.textBaseline = 'alphabetic'; g.lineJoin = 'round';
  const line = (t, y, size, fill, sw, f = '"Noto Sans TC","Noto Sans CJK TC",system-ui,sans-serif', gap = 0) => { g.font = `900 ${size}px ${f}`; if ('letterSpacing' in g) g.letterSpacing = gap + 'px'; g.shadowColor = 'rgba(10,4,24,.85)'; g.shadowBlur = 14; g.lineWidth = sw; g.strokeStyle = 'rgba(24,12,40,.9)'; g.strokeText(t, 0, y); g.shadowBlur = 0; g.fillStyle = fill; g.fillText(t, 0, y); if ('letterSpacing' in g) g.letterSpacing = '0px'; };
  const gold = g.createLinearGradient(0, 262, 0, 356); gold.addColorStop(0, '#fffdf4'); gold.addColorStop(0.42, '#ffe9b4'); gold.addColorStop(0.56, '#f0b955'); gold.addColorStop(1, '#ffe2a0');
  line(T[0], 246, 25, '#f6e7c4', 6, undefined, 5); line(T[1], 346, 94, gold, 9, '"Noto Serif TC","Noto Serif CJK TC","Noto Sans TC",serif', 4);
  const r = smooth((u - 0.2) / 0.5), lw = 300 * r, bar = g.createLinearGradient(0, 0, 300, 0); bar.addColorStop(0, 'rgba(255,214,130,0)'); bar.addColorStop(0.5, 'rgba(255,226,160,1)'); bar.addColorStop(1, 'rgba(255,214,130,0)'); g.fillStyle = bar; g.fillRect(150 - lw / 2, 371, lw, 2.5);
  g.fillStyle = '#ffe9b8'; g.beginPath(); for (let i = 0; i < 8; i++) { const q = (i * Math.PI) / 4, e = (i % 2 ? 2.6 : i % 4 ? 13 : 9) * r; g[i ? 'lineTo' : 'moveTo'](150 + Math.sin(q) * e, 372 - Math.cos(q) * e); } g.closePath(); g.fill();
  line(T[2], 416, 25, '#ffffff', 6); line(T[3], 450, 21, '#e4d8f4', 5, undefined, 1); g.restore();
}
function showFlash(g) {                                            // 切進、切出那一下的白光
  const u = S.t - DEBUT.go; let a = 0; for (const t of [DEBUT.IN, DEBUT.OUT]) { const d = u - t; a = Math.max(a, 0.96 * (d < 0 ? smooth(1 + d / 0.2) : 1 - smooth(d / 0.45))); } if (a > 0.004 && u < DEBUT.OUT + 1) { g.save(); g.globalAlpha = a; g.fillStyle = '#fff8ea'; g.fillRect(0, 0, W, H); g.restore(); }
}
function cosOath(sec = 5.4) {                                      // 90 秒內第二次、或不在聊天版面：坐高一點，在原地拿出劍就好
  if (S.pose || S.hat || S.prop || DEBUT.on || !cosOn()?.oath || !suitRig()) return false; LIVE.lastMove = S.t;
  if (S.layout === 'chat' && debutOk() && !closeOn() && S.t - DEBUT.last > (S.oathGap ?? 90)) { DEBUT.go = DEBUT.last = S.t; return true; }
  if (S.layout === 'chat' && !PET_ONLY) SEAT.until = Math.max(SEAT.until, S.t + sec + 0.4); pose('oath', sec); COS.out = S.t + sec - 0.45; return true;
}
function cosFront(look) { if (cosOn().fig) { figFront(look); return; } const C = cosOn(), front = suitState().arm.filter(inFront); if (front.length) cosSword(look); for (const s of front) cosFore(s, C, look); }
const SEAT = { k: 0, up: 0, until: 0, next: 0, x: 1025, y: 722, z: 1 };
function seatStep(dt) {
  const on = !PET_ONLY && SUIT() ? 1 : 0, chat = S.layout === 'chat' && !closeOn() && !S.hat;
  if (on && chat && LIVE_MODE) { if (!SEAT.next) SEAT.next = S.t + 60; else if (S.t > SEAT.next && !S.pose && !S.talk) { SEAT.until = S.t + 10; SEAT.next = S.t + rnd(180, 260); } }   // 直播聊天時，隔幾分鐘坐高一下，讓大家看到包包
  SEAT.k = S.t < 0.5 ? on : SEAT.k + (on - SEAT.k) * Math.min(1, dt * 5); SEAT.up = clamp(SEAT.up + (on && chat && S.t < SEAT.until ? 1 : -1) * dt * 1.3);
  const w = SEAT.k, q = w * smooth(SEAT.up), k = smooth(S.lk), x = 1025 - 70 * w + 49 * q, ct = catOn() ? 1 : 0, y = 722 - (151 - 10 * ct) * q, z = 1 - 0.08 * w - (0.14 + 0.02 * ct) * q, ax = 1272 - 215 * big.her;
  SEAT.x = x + (ax - x) * k - catLean(dt); SEAT.y = y + (724 - y) * k; SEAT.z = z + (big.her - z) * k;   // 大螢幕版面：靠右下角
  figSeat(q, k); showStep();
}
function herRaw(x, y) {                                          // 她身上一點在畫面上的位置（不含呼吸、鏡頭）
  return [SEAT.x + (x - 1025) * SEAT.z, SEAT.y + (y - 722) * SEAT.z];
}
const HP = (x, y) => headMove(x, y);                             // 頭上一點現在在畫面哪裡（含晃動與鏡頭）
const HZ = () => SEAT.z * CAM.z;      // 她現在的縮放倍率
const closeOn = () => !showOn() && (S.layout === 'closeup' || S.t < (S.closeUntil || 0));   // 大頭特寫：整個版面，或橋段裡推近幾秒
function updateCam(dt) {
  let z = 1, fx = 640, fy = 360, tx = 640, ty = 360;
  if (!PET_ONLY) {
    const close = closeOn();
    if (close) { [fx, fy] = herRaw(1040, 372); z = 1.5; tx = 700; ty = 330; if (reporting()) { [fx, fy] = herRaw(1040, 722); z = 1.16; tx = 930 + WEAR_SHIFT(); ty = 692; } }   // 記者連線用半身中景，麥克風和記者證要看得到
    if (camPunch && S.t < camPunch.until) {
      if (!close) { [fx, fy] = herRaw(1040, 400); tx = fx; ty = fy; }
      z *= camPunch.z;
    }
    if (!close && z > 1) { tx = clamp(tx, W - (W - fx) * z, fx * z); ty = clamp(ty, H - (H - fy) * z, fy * z); }   // 房間圖的邊不能露出來
  }
  const k = 1 - Math.exp(-dt * 11);
  CAM.z += (z - CAM.z) * k; CAM.fx += (fx - CAM.fx) * k; CAM.fy += (fy - CAM.fy) * k; CAM.tx += (tx - CAM.tx) * k; CAM.ty += (ty - CAM.ty) * k;
}

/* ---------- 共用小畫法 ---------- */
// 漫畫擬聲大字：白邊＋深色外框，彈出後會抖
function bigWord(s, x, y, size, color, dur = 1.2, delay = 0, rot = -0.12, { shake = 4, where = 'front' } = {}) {
  fx(dur, (g, u, left) => {
    const k = back(u / 0.22), j = u < 0.5 ? shake : shake * 0.3;
    g.save(); g.translate(x + rnd(-j, j), y + rnd(-j, j)); g.rotate(rot); g.scale(k, k); g.globalAlpha = clamp(left / 0.25);
    txt(g, s, 0, 0, size, '#fff', '#1b0f36', Math.max(10, size * 0.2)); txt(g, s, 0, 0, size, color, '#fff', Math.max(4, size * 0.07));
    g.restore();
  }, delay, where);
}
function star5(g, x, y, r, col, rot = 0) {
  g.save(); g.translate(x, y); g.rotate(rot); g.beginPath();
  for (let i = 0; i < 10; i++) { const a = (i * Math.PI) / 5 - Math.PI / 2, rr = i % 2 ? r * 0.45 : r; g.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); }
  g.closePath(); g.fillStyle = col; g.fill(); g.lineWidth = 3; g.strokeStyle = '#4a2a10'; g.stroke(); g.restore();
}
function puff(g, x, y, r, a, col = '#e8e4f0') { g.globalAlpha = a; g.fillStyle = col; g.beginPath(); g.arc(x, y, r, 0, 7); g.arc(x + r * 0.7, y + r * 0.2, r * 0.7, 0, 7); g.arc(x - r * 0.7, y + r * 0.25, r * 0.65, 0, 7); g.fill(); g.globalAlpha = 1; }
// 頭上的煙：從頭上某點冒出來（跟著頭動）
function smokeAt(hx, hy, dur, delay = 0, col = '#ddd8e8', n = 7) {
  fx(dur, (g, u, left) => {
    const [x, y] = HP(hx, hy), z = HZ();
    for (let i = 0; i < n; i++) { const p = (u * 1.1 + i / n) % 1; puff(g, x + Math.sin(i * 2.1 + u * 4) * 22 * p * z, y - p * 120 * z, (8 + p * 22) * z, (1 - p) * 0.8 * fade(u, left), col); }
  }, delay);
}
// 腫包＋繞頭轉的星星
function bonkFx(delay = 0, dur = 2.4) {
  fx(dur, (g, u, left) => {
    const [bx, by] = HP(1062, 168), z = HZ(), r = 30 * back((u - 0.02) / 0.25) * z, a = clamp(left / 0.3);
    if (r > 0) {
      g.globalAlpha = a; g.fillStyle = '#ffb3c0'; g.strokeStyle = '#7a2440'; g.lineWidth = 4;
      g.beginPath(); g.ellipse(bx, by - r * 0.55, r, r * 0.85, 0, 0, 7); g.fill(); g.stroke();
      g.beginPath(); g.ellipse(bx, by - r * 0.85 - 2, r * 0.6, r * 0.4, 0, 0, 7); g.fillStyle = '#ffd6de'; g.fill();
      g.fillStyle = '#fff'; g.beginPath(); g.ellipse(bx - r * 0.35, by - r * 0.95, r * 0.18, r * 0.12, -0.5, 0, 7); g.fill();
    }
    const [cx, cy] = HP(1035, 190);
    for (let i = 0; i < 4; i++) { const t = u * 5 + (i * Math.PI) / 2, sx = cx + Math.cos(t) * 150 * z, sy = cy + Math.sin(t) * 34 * z, behind = Math.sin(t) < 0; g.globalAlpha = a * (behind ? 0.55 : 1); star5(g, sx, sy, (behind ? 13 : 19) * z, i % 2 ? '#ffe27a' : '#fff6a8', u * 6 + i); }
    g.globalAlpha = 1;
  }, delay);
}
// 怒氣符號（四段弧）
function vein(g, x, y, s, a) {
  if (s <= 0) return;
  g.save(); g.translate(x, y); g.scale(s, s); g.globalAlpha = a; g.lineCap = 'round';
  for (const [w, c] of [[17, '#fff'], [10, '#ff2d55']]) { g.strokeStyle = c; g.lineWidth = w; for (let k = 0; k < 4; k++) { g.save(); g.rotate((k * Math.PI) / 2); g.beginPath(); g.moveTo(9, -32); g.quadraticCurveTo(11, -11, 32, -9); g.stroke(); g.restore(); } }
  g.restore();
}
function vignette(g, col, a) {
  const rg = g.createRadialGradient(W / 2, H / 2, 260, W / 2, H / 2, 820); rg.addColorStop(0, rgba(col, 0)); rg.addColorStop(1, rgba(col, a)); g.fillStyle = rg; g.fillRect(0, 0, W, H);
}

/* ---------- 黑洞先生（canvas 畫，不用圖）：金色軟呢帽、藍紫星雲、半闔眼的紳士室友 ---------- */
const HOLE = { vis: 0, x: 400, y: 288, s: 1.2, line: '', lineUntil: 0, talkUntil: 0, eatUntil: 0, showUntil: 0, blink: 0, nextBlink: 3, nextIdle: 8 };
const DASH = [18, 26], NODASH = [];
function holeSay(text, sec = 2.4) { HOLE.line = text; HOLE.lineUntil = S.t + sec; HOLE.talkUntil = S.t + Math.min(sec, 0.25 + text.length * 0.12); }
const HOLE_HEADX = { hole_idle: 0.476, hole_hungry: 0.421 };   // 立繪頭部中心在圖寬的位置（room_assets.py 匯出時量的）
// 黑洞先生用正式立繪，不自己畫臉。12-22 亞澤：臉、表情、手可以換，腳一律 6 隻（pet-blackhole-full 是 10 隻，不用）。(x, y) 是他的臉；講話用上下跳和輕微放大代替嘴型。
function drawHole(g, x, y, s, a, bust = false) {
  if (a <= 0.01) return;
  const talking = S.t < HOLE.talkUntil, n = S.t < HOLE.eatUntil ? 'hole_hungry' : 'hole_idle', im = (S.outfit && IMG[`${n}_${S.outfit}`]) || IMG[n];
  if (!im || !im.naturalWidth) return;
  const h = 430 * s, w = h * im.naturalWidth / im.naturalHeight, beat = talking ? Math.abs(Math.sin(S.t * 9)) : 0;
  g.save(); g.globalAlpha = a; g.translate(x, y + Math.sin(S.t * 1.6) * 6 - beat * 6); g.scale(1 + beat * 0.03, 1 + beat * 0.03);
  const ox = -w * HOLE_HEADX[n], oy = -h * 0.16;
  if (bust) g.drawImage(im, 0, 0, im.naturalWidth, im.naturalHeight * 0.4, ox, oy, w, h * 0.4);   // 新聞台小圖：只取上半身
  else g.drawImage(im, ox, oy, w, h);
  g.restore();
}
function holeBubble(g, x, y) {
  if (S.t > HOLE.lineUntil || !HOLE.line) return;
  const a = clamp((HOLE.lineUntil - S.t) / 0.3) * clamp(HOLE.vis);
  g.save(); g.globalAlpha = a; g.font = '700 24px "Noto Sans TC",sans-serif';
  const lines = wrap(g, HOLE.line, 330); let mw = 0; for (const l of lines) mw = Math.max(mw, g.measureText(l).width);
  const w = mw + 40, h = lines.length * 32 + 24, bx = clamp(x - w / 2, 10, W - w - 10), by = Math.max(8, y - h);
  g.fillStyle = 'rgba(30,18,70,.94)'; g.strokeStyle = '#ffd35a'; g.lineWidth = 2.5; g.beginPath(); g.roundRect(bx, by, w, h, 14); g.fill(); g.stroke();
  g.beginPath(); g.moveTo(x - 14, by + h - 1); g.lineTo(x - 4, by + h + 18); g.lineTo(x + 14, by + h - 1); g.fill();
  g.fillStyle = '#fff4d6'; g.textAlign = 'left'; g.textBaseline = 'top'; lines.forEach((l, i) => g.fillText(l, bx + 20, by + 13 + i * 32));
  g.restore();
}
function holeLayer(g) {                                          // 畫在 BACK（她後面）
  const want = S.layout === 'duo' || S.t < HOLE.showUntil ? 1 : 0;
  HOLE.vis += (want - HOLE.vis) * 0.12; if (HOLE.vis < 0.01) return;
  if (S.t > HOLE.nextBlink) { HOLE.blink = S.t; HOLE.nextBlink = S.t + rnd(2.5, 5); }
  if (!LIVE_MODE && S.layout === 'duo' && S.t > HOLE.nextIdle) {   // 同框時偶爾自己講一句（直播時由大腦決定）
    if (S.t > HOLE.lineUntil + 2 && !timeline.length) holeSay(['今天也有忘掉的東西嗎？我不急。', '我在消化，請小聲一點。', '帽子歪了嗎？……沒有就好。', '你剛剛那句很好笑，我會記得。'][Math.floor(S.t / 13) % 4], 3);
    HOLE.nextIdle = S.t + rnd(11, 16);
  }
  const duo = S.layout === 'duo', x = duo ? HOLE.x : 300 - (1 - HOLE.vis) * 420, y = duo ? HOLE.y : 330, s = duo ? HOLE.s : 1.05;
  drawHole(g, x, y, s, clamp(HOLE.vis * 1.4));
  if (duo) { g.save(); g.globalAlpha = HOLE.vis; g.fillStyle = 'rgba(30,18,70,.85)'; g.strokeStyle = '#ffd35a'; g.lineWidth = 2; g.beginPath(); g.roundRect(x - 62, y - 128, 124, 34, 17); g.fill(); g.stroke(); txt(g, '黑洞先生', x, y - 111, 19, '#ffe58a', '#1b0f36', 4); g.restore(); }
  holeBubble(g, x + 30, y - 160 * s);
}

/* ---------- 新聞播報台 ---------- */
const NEWS = {
  list: [
    { k: '快訊', h: '格莉奇記憶體又滿了', s: '專家：可能是早餐吃了太多位元組', icon: 'chip' },
    { k: '獨家', h: '黑洞先生昨晚只吃點心', s: '本人表示：只吃已經被忘掉的，很有禮貌', icon: 'hole' },
    { k: '氣象', h: '今晚八成會下糖果雨', s: '氣象局：請攜帶大一點的袋子', icon: 'candy' },
    { k: '社會', h: 'AI 主播破案，兇手是自己', s: '警方：已結案，嫌犯表示自己很可愛', icon: 'chip' },
  ],
  i: 0, at: -9, custom: null, canvas: null, tex: null, drawn: null, tickerText: '', tickerW: 0, tickerKey: '', clock: '', clockAt: -9,
};
function newsNow() { return NEWS.custom || NEWS.list[NEWS.i % NEWS.list.length]; }
function setNews(h, s = '', k = '快訊', icon = 'chip') { NEWS.custom = h ? { k, h, s, icon } : null; NEWS.at = S.t; }
// GNN 台標（亞澤 12-23）：貓是她帽 T 上那隻，逐格取色、格子寬 8 高 7 跟原圖一樣；GNN 三個字用同一種格子拼
const CAT = ['PV.......VP', 'PPV.....VPP', 'PPCV...VCPP', 'PCCWWWWWCCP', 'CCWWWWWWWCC', 'cWVVWWWVVWW', 'cWWKWVWKWWc', 'CcWWVKVWWcM', '..CWWWWWC..', '...CcWWC...'];
const CAT_C = { P: '#fdd5fa', V: '#7438b5', C: '#74e5fc', c: '#b7ebfa', W: '#f8f1fa', K: '#f6adf5', M: '#e97bed' };
const GNN_G = ['.11111.', '1111111', '11.....', '11.1111', '11...11', '1111111', '.11111.'], GNN_N = ['11...11', '111..11', '1111.11', '11.1111', '11..111', '11...11', '11...11'];
const GNN = GNN_G.map((r, i) => [r, GNN_N[i], GNN_N[i]].join('..'));   // 25×7 格
const pix = (g, rows, x, y, u, col, pad = 0) => { const v = (u * 7) / 8; rows.forEach((row, r) => { for (let i = 0; i < row.length; i++) { const c = row[i] !== '.' && col(row[i]); if (c) { g.fillStyle = c; g.fillRect(x + i * u - pad, y + r * v - pad, u + pad * 2, v + pad * 2); } } }); };
const plate = (g, x, y, w, h, r, c) => { g.fillStyle = c; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
function gnnCat(g, x, y, w) { const u = w / 11, X = x - w / 2, Y = y - u * 4.375; pix(g, CAT, X, Y, u, () => '#1a1140', u * 0.45); pix(g, CAT, X, Y, u, (k) => CAT_C[k], 0.3); }   // 只有貓臉，x,y 是中心
let GNN_ART = null;                                              // 先畫在大張畫布再縮，格子之間才不會有細縫
function gnnArt() {
  if (GNN_ART) return GNN_ART;
  const c = document.createElement('canvas'); c.width = 912; c.height = 848; const g = c.getContext('2d'); g.scale(2, 2); g.translate(228, 217);
  for (const [p, col] of [[20, '#1a1140'], [10, '#fff']]) { pix(g, CAT, -110, -190, 20, () => col, p); plate(g, -200 - p, -32 - p, 400 + 2 * p, 206 + 2 * p, 14 + p, col); }
  pix(g, CAT, -110, -190, 20, (k) => CAT_C[k], 0.25);            // 貓趴在紅色台標上，像坐在主播台後面
  plate(g, -200, -32, 400, 206, 14, '#e8294f'); g.save(); g.beginPath(); g.roundRect(-200, -32, 400, 206, 14); g.clip(); g.fillStyle = '#1a1140'; g.fillRect(-200, 98, 400, 80); g.restore();
  pix(g, GNN, -175, -12, 14, () => '#8f0f33', 0.25); pix(g, GNN, -175, -18, 14, () => '#fff', 0.25);
  g.font = '900 48px "Noto Sans TC",sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.letterSpacing = '6px'; g.fillStyle = '#fff'; g.fillText('格莉奇新聞台', 3, 137);
  return (GNN_ART = c);
}
function gnnMark(g, x, y, w) { const h = (w * 848) / 912; g.save(); g.imageSmoothingQuality = 'high'; g.drawImage(gnnArt(), x - w / 2, y - h / 2, w, h); g.restore(); }
let GNN_TEX = null;
function gnnTex() { if (!GNN_TEX) { const c = document.createElement('canvas'); c.width = 184; c.height = 171; const g = c.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(gnnArt(), 0, 0, 184, 171); GNN_TEX = texture(c); } return GNN_TEX; }   // 貼在麥克風牌、記者證上的小台標
function newsIdent(g) {                                          // 片頭：整面大台標
  const rg = g.createRadialGradient(W / 2, 330, 40, W / 2, 330, 700); rg.addColorStop(0, '#5a3ad0'); rg.addColorStop(1, '#0c1240'); g.fillStyle = rg; g.fillRect(0, 0, W, H);
  g.save(); g.translate(W / 2, 330); for (let i = 0; i < 24; i++) { g.rotate(Math.PI / 12); g.fillStyle = i % 2 ? 'rgba(142,240,255,.10)' : 'rgba(255,138,208,.10)'; g.beginPath(); g.moveTo(0, 0); g.lineTo(900, -70); g.lineTo(900, 70); g.closePath(); g.fill(); } g.restore();
  gnnMark(g, W / 2, 300, 560);
  g.textAlign = 'center'; g.font = '700 40px "Noto Sans TC",sans-serif'; g.fillStyle = '#ffe27a'; g.fillText(NEWS.custom?.s || '', W / 2, 640);
}
function newsTex() {                                             // 投影螢幕上的新聞圖卡，標題換了才重畫
  const n = newsNow(); if (NEWS.drawn === n && NEWS.tex) return NEWS.tex;
  if (!NEWS.canvas) { NEWS.canvas = document.createElement('canvas'); NEWS.canvas.width = W; NEWS.canvas.height = H; }
  if (/^格莉奇新聞台/.test(n.h)) { newsIdent(NEWS.canvas.getContext('2d')); NEWS.tex = texture(NEWS.canvas, NEWS.tex || undefined); NEWS.drawn = n; return NEWS.tex; }
  const g = NEWS.canvas.getContext('2d'), bg = g.createLinearGradient(0, 0, W, H); bg.addColorStop(0, '#0e1f52'); bg.addColorStop(1, '#30105a');
  g.fillStyle = bg; g.fillRect(0, 0, W, H);
  g.strokeStyle = 'rgba(120,200,255,.12)'; g.lineWidth = 2; for (let x = 0; x < W; x += 64) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, H); g.stroke(); } for (let y = 0; y < H; y += 64) { g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
  g.fillStyle = '#e8294f'; g.fillRect(0, 40, W, 120); txt(g, 'BREAKING NEWS ・ ' + n.k, W / 2, 100, 64, '#fff', '#7a0020', 8);
  if (n.icon === 'hole') drawHole(g, 290, 360, 1.5, 1, true);
  else if (n.icon === 'candy') { for (let i = 0; i < 7; i++) { g.save(); g.translate(150 + (i % 3) * 140, 330 + Math.floor(i / 3) * 120); g.rotate(i); g.fillStyle = ['#ff8ad0', '#8ef0ff', '#ffe27a', '#b79bff'][i % 4]; g.strokeStyle = '#4a1840'; g.lineWidth = 5; for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(sd * 22, 0); g.lineTo(sd * 52, -22); g.lineTo(sd * 52, 22); g.closePath(); g.fill(); g.stroke(); } g.beginPath(); g.arc(0, 0, 30, 0, 7); g.fill(); g.stroke(); g.restore(); } }
  else gnnMark(g, 290, 440, 420);
  g.font = '900 86px "Noto Sans TC",sans-serif'; const lines = n.h.split(/(?<=，)/).flatMap((part) => wrapWords(g, part, 640)).slice(0, 3);   // 有逗號就在逗號後換行
  g.textAlign = 'left'; g.textBaseline = 'middle'; g.lineJoin = 'round';
  lines.forEach((l, i) => { g.lineWidth = 10; g.strokeStyle = '#1b0f36'; g.strokeText(l, 570, 300 + i * 110); g.fillStyle = '#fff'; g.fillText(l, 570, 300 + i * 110); });
  g.font = '700 40px "Noto Sans TC",sans-serif'; g.fillStyle = '#ffe27a'; (g.measureText(n.s).width <= 640 ? [n.s] : n.s.split(/(?<=，)/).flatMap((part) => wrapWords(g, part, 640))).slice(0, 2).forEach((l, i) => g.fillText(l, 570, 300 + lines.length * 110 + i * 52));
  NEWS.tex = texture(NEWS.canvas, NEWS.tex || undefined); NEWS.drawn = n; return NEWS.tex;
}
function newsDesk(g) {                                           // 她前面的主播桌（跟著鏡頭）
  g.save(); camCanvas(g);
  const top = g.createLinearGradient(0, 626, 0, 656); top.addColorStop(0, '#eaf4ff'); top.addColorStop(1, '#9fb8e8');
  g.fillStyle = top; g.beginPath(); g.moveTo(720, 628); g.lineTo(1290, 628); g.lineTo(1310, 656); g.lineTo(700, 656); g.closePath(); g.fill();
  const fr = g.createLinearGradient(0, 656, 0, 730); fr.addColorStop(0, '#1b2f78'); fr.addColorStop(1, '#0c143a');
  g.fillStyle = fr; g.fillRect(700, 656, 610, 80);
  g.shadowColor = '#5fe8ff'; g.shadowBlur = 14; g.fillStyle = '#5fe8ff'; g.fillRect(700, 656, 610, 4); g.shadowBlur = 0;
  g.fillStyle = '#e8294f'; g.beginPath(); g.roundRect(880, 664, 94, 14, 4); g.fill();
  txt(g, 'GNN', 927, 671, 13, '#fff', '#7a0020', 2); gnnCat(g, 858, 669, 24); g.textAlign = 'left'; g.font = '700 14px "Noto Sans TC",sans-serif'; g.fillStyle = '#cfe6ff'; g.fillText('格莉奇新聞台', 984, 671);
  g.restore();
}
// 穿自己的衣服連線時，另畫一隻同款袖子的手，從下面舉起台標麥克風（圖跟 GNN 每日新聞同一組）。沒有配對圖的衣服就不畫
const MIC = {};
function micHand(g) {
  const o = S.outfit || 'plain';
  if (!['plain', 'black', 'fox', 'xmas'].includes(o) || !/^(https?|file):/.test(new URL(A.img.body, location.href).href)) return;
  if (!MIC[o]) { MIC[o] = new Image(); MIC[o].src = new URL(`mic_${o}.webp`, new URL(A.img.body, location.href)).href; }
  if (!MIC[o].complete || !MIC[o].naturalWidth) return;
  if (!MIC.on || S.t - MIC.seen > 0.5) MIC.on = S.t;
  MIC.seen = S.t;
  const w = 300, k = w / 1024, rise = back(clamp((S.t - MIC.on) / 0.35));
  g.save(); g.translate(818 + WEAR_SHIFT(), 376 + 420 * (1 - rise) + 3 * Math.sin(S.t * 2)); g.rotate(0.05 + 0.012 * Math.sin(S.t * 1.6));
  g.shadowColor = 'rgba(0,0,0,.45)'; g.shadowBlur = 16; g.drawImage(MIC[o], -w / 2, 0, w, w * 1.5); g.shadowBlur = 0;
  gnnMark(g, 546 * k - w / 2, (o === 'xmas' ? 447 : 430) * k, 67); g.restore();
}
function newsHud(g) {                                            // 下標題、跑馬燈、台標（不跟鏡頭）
  const n = newsNow(), since = S.t - NEWS.at;
  if (!NEWS.custom && since > 9) { NEWS.i++; NEWS.at = S.t; }
  const sl = 1 - smooth(since / 0.45);
  g.save(); g.translate(-800 * sl, 0);
  g.fillStyle = '#e8294f'; g.beginPath(); g.moveTo(34, 548); g.lineTo(178, 548); g.lineTo(162, 610); g.lineTo(34, 610); g.closePath(); g.fill();
  txt(g, n.k, 100, 579, 34, '#fff', '#7a0020', 5);
  g.fillStyle = 'rgba(255,255,255,.96)'; g.beginPath(); g.moveTo(172, 548); g.lineTo(800, 548); g.lineTo(784, 610); g.lineTo(156, 610); g.closePath(); g.fill();
  g.font = '900 36px "Noto Sans TC",sans-serif'; const hs = Math.min(36, Math.floor((590 / Math.max(1, g.measureText(n.h).width)) * 36));
  g.textAlign = 'left'; g.textBaseline = 'middle'; g.font = `900 ${hs}px "Noto Sans TC",sans-serif`; g.fillStyle = '#16123a'; g.fillText(n.h, 188, 580);
  g.fillStyle = 'rgba(12,20,58,.94)'; g.fillRect(34, 610, 740, 40); g.font = '700 22px "Noto Sans TC",sans-serif'; g.fillStyle = '#ffe27a'; g.fillText(n.s, 50, 631);
  g.restore();
  // 跑馬燈：觀眾留言＋假新聞
  const key = CHAT.length + ':' + (CHAT.length ? CHAT[CHAT.length - 1].at : 0);
  g.font = '700 22px "Noto Sans TC",sans-serif';
  if (key !== NEWS.tickerKey) {
    NEWS.tickerKey = key;
    const msgs = CHAT.slice(-6).map((c) => `${c.name}：${c.msg}`);
    NEWS.tickerText = [...msgs, '本台記者格莉奇為您報導', '明日預報：晴時多雲偶陣糖', '黑洞先生提醒：忘掉的東西不要亂丟'].join('　◆　');
    NEWS.tickerW = g.measureText(NEWS.tickerText).width;
  }
  g.fillStyle = 'rgba(8,12,40,.95)'; g.fillRect(0, 682, W, 38); g.fillStyle = '#ffd257'; g.fillRect(0, 682, 150, 38);
  g.save(); g.beginPath(); g.rect(150, 682, W - 150, 38); g.clip(); g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillStyle = '#eaf6ff';
  const off = (S.t * 110) % (NEWS.tickerW + W - 150); g.fillText(NEWS.tickerText, W - off, 701); g.restore();
  txt(g, '最新留言', 75, 701, 22, '#1b0f36', '#ffd257', 1);
  // 台標＋時鐘
  if (S.t - NEWS.clockAt > 1) { const d = new Date(); NEWS.clock = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`; NEWS.clockAt = S.t; }
  g.fillStyle = '#e8294f'; g.beginPath(); g.roundRect(24, 18, 96, 36, 6); g.fill();
  g.fillStyle = Math.sin(S.t * 5) > 0 ? '#fff' : '#ffb0bc'; g.beginPath(); g.arc(44, 36, 7, 0, 7); g.fill(); txt(g, 'LIVE', 82, 37, 20, '#fff', '#7a0020', 3);
  g.fillStyle = 'rgba(12,20,58,.88)'; g.beginPath(); g.roundRect(124, 18, 306, 36, 6); g.fill(); gnnCat(g, 147, 36, 30);
  g.textAlign = 'left'; g.textBaseline = 'middle'; g.font = '700 20px "Noto Sans TC",sans-serif'; g.fillStyle = '#cfe6ff'; g.fillText(`GNN 格莉奇新聞台　${NEWS.clock}`, 172, 37);
}

/* ---------- 大頭特寫：漫畫反應背景，顏色跟著表情 ---------- */
// 感動到掉淚：兩顆眼淚輪流從眼角滑下臉頰，說話時也看得清楚
function tears(sec) {
  fx(sec, (g, u, left) => {
    if (S.expr !== 'cry') return;   // 換了表情就不再流
    for (const [x, dx, delay] of [[968, -6, 0.2], [1108, 5, 1.1]]) {
      const k = ((u - delay) % 2.2) / 2.2; if (u < delay || k < 0) continue;
      const [px, py] = HP(x + dx * k, 420 + 62 * k * k), z = HZ(), r = 6.5 * z * Math.min(1, k * 5);
      g.save(); g.globalAlpha = Math.min(1, left / 0.5) * (1 - smooth(clamp((k - 0.75) / 0.25))); g.translate(px, py);
      g.beginPath(); g.moveTo(0, -r * 1.9); g.quadraticCurveTo(r * 1.15, -r * 0.1, r * 0.8, r * 0.5); g.arc(0, r * 0.4, r * 0.82, 0.1, Math.PI - 0.1); g.quadraticCurveTo(-r * 1.15, -r * 0.1, 0, -r * 1.9);
      g.fillStyle = 'rgba(190,236,255,.92)'; g.fill(); g.strokeStyle = 'rgba(70,130,200,.75)'; g.lineWidth = 1.6 * z; g.stroke();
      g.fillStyle = '#fff'; g.beginPath(); g.arc(-r * 0.25, r * 0.2, r * 0.24, 0, 7); g.fill(); g.restore();
    }
  });
}
// 笑到哭：看劇情時她自己用。笑眼＋身體抖＋眼角噴淚珠，不放「哈」字、不搶她正在說的話
function laugh(sec = 4) {
  const on = () => S.expr === 'smile';
  led('hop', sec); gesture('giggle'); at(2.2, () => { if (on()) gesture('giggle'); });
  badge('XDDD', '#ffe27a'); at(sec, () => { if (S.badge[0] === 'XDDD') badge('ERROR', '#ff4a4a'); });
  for (let t = 0; t < sec - 0.4; t += 0.45) at(t, () => { if (on()) { S.hop = S.t; kick(1); } });
  for (let i = 0; i * 0.32 < sec - 0.8; i++) { const d = i % 2 ? 1 : -1; fx(0.85, (g, u, left) => { if (!on()) return; const [x, y] = HP(1040 + d * 72, 412), z = HZ(), r = 8 * z;
    g.save(); g.globalAlpha = clamp(left / 0.3); g.translate(x + d * u * 95 * z, y - Math.sin(u * 3) * 46 * z + u * u * 110 * z); g.rotate(d * (0.9 - u)); g.fillStyle = '#c9f2ff'; g.strokeStyle = 'rgba(70,130,200,.8)'; g.lineWidth = 1.8 * z;
    g.beginPath(); g.moveTo(0, -r * 1.6); g.quadraticCurveTo(r * 1.1, 0, r * 0.75, r * 0.5); g.arc(0, r * 0.4, r * 0.78, 0.1, Math.PI - 0.1); g.quadraticCurveTo(-r * 1.1, 0, 0, -r * 1.6); g.fill(); g.stroke(); g.restore(); }, 0.2 + i * 0.32); }
}
const MOOD = { angry: ['#ff6a7a', '#5a0a1e'], huff: ['#ff6a7a', '#5a0a1e'], sulk: ['#ff6a7a', '#5a0a1e'], rage: ['#ff6a7a', '#5a0a1e'], cry: ['#7aa4ff', '#0e1a4a'], sad: ['#7aa4ff', '#0e1a4a'], shy: ['#ffb0e0', '#5a1040'], shock: ['#f4f4ff', '#3a3a5a'], dizzy: ['#c9b0ff', '#2a1458'], star: ['#ffe9a0', '#6a3a00'], smug: ['#a8ffd0', '#0a3a2a'] };
function closeupBack(g, a) {
  const [c0, c1] = MOOD[S.expr] || ['#d4bcff', '#2a1458'], [cx, cy] = camMap(...herRaw(1040, 380));
  g.save(); g.globalAlpha = a;
  const rg = g.createRadialGradient(cx, cy, 40, cx, cy, 900); rg.addColorStop(0, c0); rg.addColorStop(1, c1); g.fillStyle = rg; g.fillRect(0, 0, W, H);
  g.fillStyle = 'rgba(255,255,255,.13)'; const rot = S.t * 0.15;          // 轉動的放射光
  for (let i = 0; i < 18; i++) { const an = rot + (i * Math.PI) / 9; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(an) * 1600, cy + Math.sin(an) * 1600); g.lineTo(cx + Math.cos(an + 0.14) * 1600, cy + Math.sin(an + 0.14) * 1600); g.closePath(); g.fill(); }
  g.fillStyle = 'rgba(20,8,40,.16)';                                        // 網點
  for (let y = 18; y < H; y += 36) for (let x = 18 + ((y / 36) % 2) * 18; x < 520; x += 36) { const r = 7 * (1 - x / 520); if (r > 0.6) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); } }
  g.restore();
}
function closeupHud(g, a) {
  g.save(); g.globalAlpha = a; g.strokeStyle = '#fff'; g.lineWidth = 5; g.lineCap = 'square';
  for (const [x, y, dx, dy] of [[30, 30, 1, 1], [W - 30, 30, -1, 1], [30, H - 30, 1, -1], [W - 30, H - 30, -1, -1]]) { g.beginPath(); g.moveTo(x + dx * 60, y); g.lineTo(x, y); g.lineTo(x, y + dy * 60); g.stroke(); }
  const ry = LIVE_MODE ? 84 : 62;   // 直播時左上角有節目標籤
  g.fillStyle = '#ff3355'; if (Math.sin(S.t * 4) > -0.3) { g.beginPath(); g.arc(62, ry, 10, 0, 7); g.fill(); }
  txt(g, 'REC', 106, ry + 1, 24, '#fff', '#1b0f36', 4); txt(g, '大頭特寫', W - 110, 63, 24, '#fff', '#1b0f36', 5);
  const c = CHAT[CHAT.length - 1];                                          // 她在反應的那則留言（橋段推近時不放，跟台詞無關）
  if (S.layout === 'closeup' && c && S.t - c.at < 20) {
    g.font = '700 26px "Noto Sans TC",sans-serif'; const lines = wrap(g, `${c.name}：${c.msg}`, 330).slice(0, 3), k = back((S.t - c.at) / 0.3);
    g.translate(60, 110); g.rotate(-0.04); g.scale(k, k);
    g.fillStyle = 'rgba(255,255,255,.95)'; g.strokeStyle = '#1b0f36'; g.lineWidth = 4; g.beginPath(); g.roundRect(0, 0, 370, lines.length * 36 + 30, 16); g.fill(); g.stroke();
    g.fillStyle = '#1b0f36'; g.textAlign = 'left'; g.textBaseline = 'top'; lines.forEach((l, i) => g.fillText(l, 18, 16 + i * 36));
  }
  g.restore();
}

/* ---------- Larch 邀請卡（格莉奇是 Larch 合作宣傳大使）：幾秒後自動收起，不常駐 ---------- */
const LARCH_URL = 'https://larch.ink/?invite=hrpi7cvc';
// 上面網址的 QR（版本 3、M 級糾錯，由 segno 產生）：29 列，每列 29 個模組，十六進位、右邊補 0
const LARCH_QR = ['fe7a73f8', '8278c208', 'ba1b5ae8', 'ba2c3ae8', 'ba3802e8', '82d93a08', 'feaaabf8', '006dd800', '96d29500', '78a54e48', '738e9370', '54643c30', 'da52fa58', 'd83e3c00', '3aaecd78', 'ccf8ef50', 'aa9cc510', '2c56cf48', 'a2822198', '38f2db18', '87589fa0', '0092f8b8', 'fe38ea90', '82f298f8', 'ba204f88', 'baecfbf0', 'ba2268e8', '82795b10', 'feef4b50'].map((h) => parseInt(h, 16));
function drawQR(g, x, y, cell) {                                 // 白底含 4 格留白，模組對齊整數像素，掃得到
  const n = 29, q = 4; g.fillStyle = '#fff'; g.fillRect(x, y, (n + 2 * q) * cell, (n + 2 * q) * cell); g.fillStyle = '#000';
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if ((LARCH_QR[r] >>> (31 - c)) & 1) g.fillRect(x + (q + c) * cell, y + (q + r) * cell, cell, cell);
}
function larchCard(sec = 9) {
  const dur = clamp(sec, 3, 20);
  fx(dur, (g, u, left) => {
    const k = u < 0.35 ? back(u / 0.35) : 1, out = smooth(left / 0.35), x = 40, y = 96, w = 800, h = 340;
    g.save(); g.translate(x + w / 2, y + h / 2); g.scale(k * out, k * out); g.translate(-x - w / 2, -y - h / 2);   // 只縮放、不旋轉，QR 才掃得到
    g.shadowColor = 'rgba(0,0,0,.45)'; g.shadowBlur = 24; g.fillStyle = '#fffaf0'; g.beginPath(); g.roundRect(x, y, w, h, 22); g.fill(); g.shadowBlur = 0;
    g.strokeStyle = '#3c8a4a'; g.lineWidth = 6; g.stroke();
    g.fillStyle = '#3c8a4a'; g.beginPath(); g.roundRect(x, y, w, 62, [22, 22, 0, 0]); g.fill();
    g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillStyle = '#fff'; g.font = '900 32px "Noto Sans TC",sans-serif'; g.fillText('Larch 邀請　格莉奇是宣傳大使', x + 26, y + 32);
    g.fillStyle = '#1b2a1e'; g.font = '700 30px "Noto Sans TC",sans-serif'; g.fillText('用格莉奇的邀請連結', x + 28, y + 106); g.fillText('新註冊 Larch，送', x + 28, y + 148);
    g.font = '900 42px "Noto Sans TC",sans-serif'; g.fillStyle = '#d2541c'; g.fillText('50 松果幣＋7 天 Pro', x + 28, y + 200);
    g.font = '700 22px "Noto Sans TC",sans-serif'; g.fillStyle = '#6a6a6a'; g.fillText('已有帳號不適用', x + 30, y + 246);
    g.font = '700 26px ui-monospace,"Noto Sans TC",monospace'; g.fillStyle = '#1b2a1e'; g.fillText('larch.ink/?invite=hrpi7cvc', x + 28, y + 296);
    drawQR(g, x + w - 7 * 37 - 22, y + 74, 7);                     // 37 格 × 7 像素 = 259
    g.restore();
  });
}

/* ---------- 觀眾特效：粒子池固定 160 顆，每幀不配置新物件 ---------- */
const VP = Array.from({ length: 160 }, () => ({ on: false, kind: '', x: 0, y: 0, vx: 0, vy: 0, r: 0, vr: 0, s: 0, t: 0, life: 0, ch: '', c: '', hx: 0, hy: 0, n: 0 }));
function vp(kind, x, y, vx, vy, life, s, ch = '', c = '#fff') {
  for (const p of VP) if (!p.on) { p.on = true; p.kind = kind; p.x = x; p.y = y; p.vx = vx; p.vy = vy; p.life = life; p.t = 0; p.s = s; p.ch = ch; p.c = c; p.r = rnd(-0.4, 0.4); p.vr = rnd(-3, 3); p.n = 0; return p; }
  return null;                                                   // 池滿就不放，不會越積越多
}
const THROWN = [];                                               // 飛行中的投擲物（最多 8 個）
const ITEMS = {
  tomato: { name: '番茄', word: '噗啾！', col: '#ff3b3b', face: 'cry', line: '……我的臉變成番茄醬口味了。' },
  egg: { name: '雞蛋', word: '啪！', col: '#ffe07a', face: 'shock', line: '蛋、蛋黃流進天線了啦！' },
  slipper: { name: '拖鞋', word: '咚！', col: '#5ab0ff', face: 'dizzy', line: '是誰！拖鞋不是這樣用的！' },
  flower: { name: '花', word: '欸嘿', col: '#ff8ad0', face: 'shy', line: '送、送我的嗎……謝謝。' },
  candy: { name: '糖果', word: '好吃！', col: '#ffd257', face: 'star', line: '接住了！這顆是我的！' },
};
function drawItem(g, item, x, y, s, rot) {
  g.save(); g.translate(x, y); g.rotate(rot); g.scale(s, s); g.lineWidth = 4; g.strokeStyle = '#3a1030';
  if (item === 'tomato') { g.fillStyle = '#ff3b3b'; g.beginPath(); g.arc(0, 0, 26, 0, 7); g.fill(); g.stroke(); g.fillStyle = '#3cc860'; for (let i = 0; i < 5; i++) { g.beginPath(); g.ellipse(Math.cos(i * 1.26) * 9, -24 + Math.sin(i * 1.26) * 5, 9, 4, i * 1.26, 0, 7); g.fill(); } g.fillStyle = 'rgba(255,255,255,.6)'; g.beginPath(); g.arc(-9, -8, 6, 0, 7); g.fill(); }
  else if (item === 'egg') { g.fillStyle = '#fffaf0'; g.beginPath(); g.ellipse(0, 0, 20, 26, 0, 0, 7); g.fill(); g.stroke(); }
  else if (item === 'slipper') { g.fillStyle = '#5ab0ff'; g.beginPath(); g.roundRect(-18, -34, 36, 68, 18); g.fill(); g.stroke(); g.strokeStyle = '#ff5f7e'; g.lineWidth = 7; g.beginPath(); g.moveTo(-16, -8); g.lineTo(0, -22); g.lineTo(16, -8); g.stroke(); }
  else if (item === 'flower') { g.strokeStyle = '#3cc860'; g.lineWidth = 5; g.beginPath(); g.moveTo(0, 8); g.lineTo(0, 44); g.stroke(); g.strokeStyle = '#3a1030'; g.lineWidth = 3; for (let i = 0; i < 5; i++) { g.fillStyle = '#ff8ad0'; g.beginPath(); g.ellipse(Math.cos(i * 1.26) * 15, Math.sin(i * 1.26) * 15, 12, 9, i * 1.26, 0, 7); g.fill(); g.stroke(); } g.fillStyle = '#ffe27a'; g.beginPath(); g.arc(0, 0, 9, 0, 7); g.fill(); g.stroke(); }
  else { g.fillStyle = '#ffd257'; for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(sd * 12, 0); g.lineTo(sd * 30, -14); g.lineTo(sd * 30, 14); g.closePath(); g.fill(); g.stroke(); } g.beginPath(); g.arc(0, 0, 17, 0, 7); g.fill(); g.stroke(); }
  g.restore();
}
function hitReact(item) {
  const it = ITEMS[item], [x, y] = HP(1040, 330);
  face(it.face, 1.8); kick(item === 'flower' || item === 'candy' ? 0.8 : 2.2); badge(item === 'flower' ? '♡' : '!?', it.col);
  if (item !== 'flower' && item !== 'candy') { S.shake = 0.35; S.hop = S.t; }
  bigWord(it.word, x - 190, y - 130, 70, it.col, 1.2, 0, -0.15);
  for (let i = 0; i < 14; i++) { const a = rnd(0, 6.283), v = rnd(160, 420); vp(item === 'flower' ? 'heart' : item === 'candy' ? 'spark' : 'drop', x, y, Math.cos(a) * v, Math.sin(a) * v - 120, rnd(0.6, 1.1), rnd(8, 16), '', it.col); }
  if (item === 'tomato' || item === 'egg') { const p = vp('splat', 0, 0, 0, 0, 2.2, 1, '', it.col); if (p) { p.hx = rnd(1000, 1070); p.hy = rnd(340, 390); } }
  if (item === 'slipper') bonkFx(0, 2);
  at(0.9, () => say(it.line, 1.8));
}
function vpStep(dt) {
  for (const p of VP) {
    if (!p.on) continue; p.t += dt; if (p.t >= p.life) { p.on = false; continue; }
    if (p.kind === 'splat') continue;
    if (p.kind === 'heart') { p.vy -= 40 * dt; p.x += (p.vx + Math.sin(p.t * 4 + p.r * 9) * 40) * dt; p.y += p.vy * dt; continue; }
    p.vy += (p.kind === 'emoji' ? 60 : 900) * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.r += p.vr * dt;
    if (p.kind === 'emoji') { p.vy = Math.min(p.vy, 330); p.x += Math.sin(p.t * 2 + p.vr) * 30 * dt; }
    if (p.kind === 'coin' && p.y > 690 - (p.n % 5) * 6) { p.y = 690 - (p.n % 5) * 6; p.vy *= -0.42; p.vx *= 0.6; if (Math.abs(p.vy) < 40) { p.vy = 0; p.vx = 0; } }
  }
  for (let i = THROWN.length - 1; i >= 0; i--) {
    const o = THROWN[i]; o.t += dt;
    if (!o.hit && o.t >= o.dur) { o.hit = true; hitReact(o.item); }
    if (o.t > o.dur + 0.9) THROWN.splice(i, 1);
  }
}
function vpDraw(g) {
  for (const p of VP) {
    if (!p.on) continue; const a = clamp((p.life - p.t) / 0.35);
    if (p.kind === 'emoji') { g.save(); g.globalAlpha = a; g.translate(p.x, p.y); g.rotate(p.r * 0.3); g.font = `${Math.round(p.s)}px "Noto Color Emoji","Apple Color Emoji",sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(p.ch, 0, 0); g.restore(); }
    else if (p.kind === 'coin') {
      const w = Math.abs(Math.cos(p.t * 9 + p.vr)) * p.s; g.globalAlpha = a;
      g.fillStyle = '#b07a12'; g.beginPath(); g.ellipse(p.x, p.y, Math.max(2, w), p.s, 0, 0, 7); g.fill();
      g.fillStyle = '#ffd84a'; g.beginPath(); g.ellipse(p.x - 1, p.y - 1, Math.max(1, w * 0.84), p.s * 0.84, 0, 0, 7); g.fill();
      if (w > p.s * 0.5) { g.fillStyle = '#b07a12'; g.font = `900 ${Math.round(p.s * 1.1)}px sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('G', p.x - 1, p.y); }
      g.globalAlpha = 1;
    }
    else if (p.kind === 'heart') heart(g, p.x, p.y, p.s * 2, a, p.c);
    else if (p.kind === 'spark') { g.globalAlpha = a; star5(g, p.x, p.y, p.s, p.c, p.r); g.globalAlpha = 1; }
    else if (p.kind === 'drop') { g.globalAlpha = a; g.fillStyle = p.c; g.beginPath(); g.arc(p.x, p.y, p.s * 0.8, 0, 7); g.fill(); g.globalAlpha = 1; }
    else if (p.kind === 'splat') {
      const [x, y] = HP(p.hx, p.hy), z = HZ() * Math.max(0.05, back(p.t / 0.15)); g.globalAlpha = a * 0.92; g.fillStyle = p.c;
      g.beginPath(); for (let i = 0; i < 12; i++) { const an = (i / 12) * 6.283, r = (i % 2 ? 24 : 40) * z; g.lineTo(x + Math.cos(an) * r, y + Math.sin(an) * r * 0.85); } g.closePath(); g.fill();
      for (let i = 0; i < 3; i++) { g.beginPath(); g.ellipse(x - 20 * z + i * 20 * z, y + (30 + p.t * 30 * (1 + i)) * z, 6 * z, 10 * z, 0, 0, 7); g.fill(); }
      if (p.c === '#ffe07a') { g.fillStyle = '#ffae00'; g.beginPath(); g.arc(x, y, 14 * z, 0, 7); g.fill(); }
      g.globalAlpha = 1;
    }
  }
  for (const o of THROWN) {
    const [tx, ty] = HP(1040, 330), u = clamp(o.t / o.dur), x = o.sx + (tx - o.sx) * u, y = o.sy + (ty - o.sy) * u - Math.sin(u * Math.PI) * 260;
    if (!o.hit) drawItem(g, o.item, x, y, 1.3, o.t * 12);
    if (o.t < o.dur + 0.6) { g.globalAlpha = clamp((o.dur + 0.6 - o.t) / 0.3); txt(g, `${o.name} 丟了${ITEMS[o.item].name}！`, clamp(o.sx, 180, W - 180), 640, 28, '#fff', '#1b0f36', 6); g.globalAlpha = 1; }
  }
}
// 以後接聊天室：LAB.viewerFx(種類, { name, n, chars, item })，種類：emoji_rain、coins、hearts、throw。回傳 true 表示有演
function viewerFx(kind, o = {}) {
  const name = String(o.name || '觀眾').slice(0, 10);
  if (kind === 'emoji_rain') {
    const chars = o.chars?.length ? o.chars : ['😂', '💖', '👏', '✨', '🍬', '🤣'], n = Math.min(80, o.n || 36);
    for (let i = 0; i < n; i++) if (!vp('emoji', rnd(20, W - 20), rnd(-300, -30), rnd(-20, 20), rnd(60, 160), rnd(3.4, 4.6), rnd(36, 60), chars[i % chars.length])) break;
    popText(`${name} 下了表情雨`, 640, 96, 34, '#ffe27a', 1.8); at(0.9, () => { if (!S.expr && !S.pose) face('star', 1.4); });
    return true;
  }
  if (kind === 'coins') {
    const n = Math.min(60, o.n || 30);
    for (let i = 0; i < n; i++) { const p = vp('coin', rnd(560, 1260), rnd(-320, -20), rnd(-60, 60), rnd(0, 120), rnd(3.2, 4.2), rnd(13, 19)); if (!p) break; p.n = i; }
    popText(`${name} 送了 ${n} 枚金幣`, 640, 96, 34, '#ffd84a', 1.8);
    at(0.6, () => { face('star', 2); kick(1.5); S.hop = S.t; badge('$$$', '#ffd84a'); say('金、金幣！是給我的嗎！', 1.6); const [x, y] = HP(870, 250); bigWord(`+${n}`, x, y, 70, '#ffd84a', 1.4, 0, -0.12); });
    return true;
  }
  if (kind === 'hearts') {
    const n = Math.min(40, o.n || 24);
    for (let i = 0; i < n; i++) { const [x] = HP(rnd(820, 1260), 600); if (!vp('heart', x, rnd(700, 860), rnd(-30, 30), rnd(-260, -160), rnd(2.2, 3.2), rnd(10, 18), '', ['#ff7ab8', '#ff9ad8', '#ff5f7e'][i % 3])) break; }
    popText(`${name} 送了愛心`, 640, 96, 34, '#ff9ad8', 1.6); at(0.5, () => face('shy', 1.6));
    return true;
  }
  if (kind === 'throw') {
    const item = ITEMS[o.item] ? o.item : 'tomato'; if (THROWN.length >= 8) return false;
    const big = BIG_LAYOUTS.has(S.layout);
    THROWN.push({ item, name, t: 0, dur: 0.75, sx: big ? rnd(600, 820) : rnd(160, 520), sy: 760, hit: false });
    return true;
  }
  return false;
}

/* ---------- 新招式：小招（1～3 秒）＋大招 ---------- */
const NEW_SMALL = ['被敲頭', '打噴嚏', '天線冒煙', '臉紅冒煙', '偷笑', '翻白眼', '瀑布淚', '冒青筋', '震驚', '爆笑', '轟！登場'];
const NEW_BIG = ['黑洞先生吃記憶', '情緒雲霄飛車', '超級變身', 'Larch 邀請'];
Object.assign(MOVES, {
  '被敲頭'() {
    badge('咚！', '#ff8a3a');
    fx(0.75, (g, u, left) => {                                   // 玩具槌從左上揮下來
      const [bx, by] = HP(1062, 178), z = HZ(), sw = u < 0.17 ? -1.5 + 1.5 * (u / 0.17) ** 2 : -Math.sin((u - 0.17) * 9) * 0.25 * Math.exp(-(u - 0.17) * 5);
      g.save(); g.globalAlpha = clamp(left / 0.2); g.translate(bx - 210 * z, by - 30 * z); g.rotate(sw); g.scale(z, z);
      g.fillStyle = '#c98a4a'; g.strokeStyle = '#4a2410'; g.lineWidth = 4; g.beginPath(); g.roundRect(0, -8, 190, 16, 8); g.fill(); g.stroke();
      g.fillStyle = '#ff4a5a'; g.beginPath(); g.roundRect(170, -46, 64, 92, 18); g.fill(); g.stroke(); g.fillStyle = '#ffe27a'; g.fillRect(172, -30, 60, 12); g.fillRect(172, 18, 60, 12);
      g.restore();
    });
    at(0.17, () => { face('dizzy', 2.2); S.shake = 0.4; S.hop = S.t; kick(2.6); S.head.v += 30; });
    bigWord('咚！', 800, 170, 100, '#ff8a3a', 1.1, 0.17, -0.2, { where: 'her' }); bonkFx(0.17);
    at(1.2, () => say('……剛剛有人敲我嗎？我好像多了一個 KB。', 2));
  },
  '打噴嚏'() {
    face('surprise', 1); badge('哈…', '#9ff7ff');
    bigWord('哈……', 830, 260, 48, '#9ff7ff', 0.5, 0, -0.1, { shake: 1, where: 'her' }); bigWord('哈……！', 800, 200, 64, '#9ff7ff', 0.5, 0.45, -0.14, { shake: 2, where: 'her' });
    at(0.3, () => { S.head.v -= 25; }); at(0.7, () => { S.head.v -= 35; });
    at(0.95, () => { face('shock', 1.1); S.hop = S.t; S.shake = 0.6; S.glitch = 0.7; kick(3); badge('ACHOO', '#ff4a4a'); punch(1.18, 0.5); });
    if (S.layout === 'story') bigWord('哈啾！', 800, 200, 72, '#ffe27a', 1.4, 0.95, -0.12, { shake: 3, where: 'her' }); else bigWord('哈啾——！！', 560, 200, 110, '#ffe27a', 1.4, 0.95, -0.1, { shake: 8 });
    fx(1.3, (g, u, left) => {                                    // 噴出來的位元碎片
      const [mx, my] = HP(1040, 470), z = HZ();
      g.globalAlpha = clamp(left / 0.4);
      for (let i = 0; i < 26; i++) { const a = Math.PI + (i / 26 - 0.5) * 1.3, d = (u * (500 + (i * 37) % 260)) * (S.layout === 'story' ? 0.4 : 1) * z, px = mx + Math.cos(a) * d, py = my + Math.sin(a) * d + u * u * 160; if (i % 4) { g.fillStyle = ['#8ef0ff', '#ff8ad0', '#fff'][i % 3]; g.fillRect(px, py, 10 * z, 10 * z); } else txt(g, i % 8 ? '0' : '1', px, py, 22 * z, '#8ef0ff', '#1b0f36', 3); }
      g.globalAlpha = 1;
    }, 0.95);
    at(2.1, () => { face('flat', 1.4); say('……剛剛噴出去的是我的快取。', 1.8); });
  },
  '天線冒煙'() {
    face('dizzy', 2.6); badge('訊號 0', '#ff8a3a'); kick(4); S.zap = S.t + 0.4; S.glitch = 0.4;
    smokeAt(858, 205, 2.6, 0.1, '#6e6880'); smokeAt(1166, 195, 2.6, 0.2, '#6e6880');
    fx(0.9, (g, u) => { for (const [hx, hy] of [[858, 215], [1166, 203]]) { const [x, y] = HP(hx, hy); for (let i = 0; i < 6; i++) { const a = i + u * 30; g.strokeStyle = '#ffe27a'; g.lineWidth = 4; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * 40, y + Math.sin(a) * 40); g.stroke(); } } });
    bigWord('噗咻——', 720, 160, 64, '#ddd8e8', 1.6, 0.2, -0.15, { where: 'her' });
    fx(2.2, (g, u, left) => { const [x, y] = HP(1180, 150); g.globalAlpha = fade(u, left); g.fillStyle = 'rgba(20,12,50,.85)'; g.fillRect(x - 6, y - 70, 92, 54); for (let i = 0; i < 4; i++) { g.fillStyle = i ? '#4a4070' : '#ff4a4a'; g.fillRect(x + 6 + i * 18, y - 30 - i * 8, 12, 10 + i * 8); } txt(g, '✕', x + 70, y - 58, 26, '#ff4a4a', '#fff', 4); g.globalAlpha = 1; }, 0.3);
    at(1.4, () => say('收訊……不良……請、請再說一次……', 1.8));
  },
  '臉紅冒煙'() {
    face('shy', 2.8); badge('///', '#ff9ad8'); kick(1); S.add = [0.16, 0.0, 0.03]; at(2.6, () => (S.add = [0, 0, 0]));
    smokeAt(1000, 170, 2.6, 0.2, '#fff'); smokeAt(1080, 165, 2.6, 0.35, '#fff');
    bigWord('噗咻～～', 780, 170, 70, '#ff8ad0', 2, 0.3, -0.12, { where: 'her' });
    fx(2.4, (g, u, left) => { for (const [hx, hy] of [[950, 445], [1130, 445]]) { const [x, y] = HP(hx, hy), z = HZ(); g.globalAlpha = fade(u, left) * (0.75 + 0.25 * Math.sin(u * 12)); g.strokeStyle = '#ff3d7f'; g.lineWidth = 5 * z; for (let i = 0; i < 3; i++) { g.beginPath(); g.moveTo(x - 22 * z + i * 16 * z, y + 12 * z); g.lineTo(x - 12 * z + i * 16 * z, y - 12 * z); g.stroke(); } } g.globalAlpha = 1; });
    at(1.2, () => say('才、才沒有臉紅！是散熱風扇壞了！', 2));
  },
  '偷笑'() {
    face('smug', 2.6); badge('嘻嘻', '#8cffbe');
    [['噗', 880, 400, 44], ['嘻嘻', 830, 310, 54], ['呵呵呵', 770, 220, 62]].forEach(([s, x, y, sz], i) => bigWord(s, x, y, sz, '#8cffbe', 1.8 - i * 0.3, 0.2 + i * 0.4, -0.15 + i * 0.05, { shake: 2, where: 'her' }));
    for (let i = 0; i < 7; i++) at(0.2 + i * 0.28, () => { S.head.v += i % 2 ? 14 : -14; S.ant.v += 30; });
    for (let i = 0; i < 5; i++) popText('✧', rnd(1150, 1240), rnd(200, 380), 40, '#ffe27a', 0.9, 0.3 + i * 0.3, 0.2, 'her');
    at(1.6, () => say('沒事，我只是想到你剛剛打錯字。', 1.8));
  },
  '翻白眼'() {
    S.expr = null; S.pose = null; S.gaze = 'up'; at(2.4, () => { if (S.gaze === 'up') S.gaze = null; }); badge('……', '#9ff7ff'); S.head.v -= 18;
    fx(2.4, (g, u, left) => {                                    // 頭上一圈轉動箭頭＋陰影直線
      const [x, y] = HP(1040, 300), z = HZ(), a = fade(u, left), r = 40 * z, cy = y - 200 * z, a0 = -0.6 + u * 4;
      g.globalAlpha = a; g.strokeStyle = '#fff'; g.lineWidth = 7 * z; g.beginPath(); g.arc(x, cy, r, a0, a0 + 4.2); g.stroke();
      const e = a0 + 4.2, tx = x + Math.cos(e) * r, ty = cy + Math.sin(e) * r; g.fillStyle = '#fff'; g.beginPath(); g.moveTo(tx + Math.cos(e) * 14 * z, ty + Math.sin(e) * 14 * z); g.lineTo(tx - Math.cos(e) * 14 * z, ty - Math.sin(e) * 14 * z); g.lineTo(tx - Math.sin(e) * 18 * z, ty + Math.cos(e) * 18 * z); g.fill();
      g.strokeStyle = 'rgba(40,30,90,.5)'; g.lineWidth = 4 * z; for (let i = 0; i < 9; i++) { const lx = x - 120 * z + i * 30 * z; g.beginPath(); g.moveTo(lx, y - 100 * z); g.lineTo(lx, y - 100 * z + (40 + ((i * 37) % 50)) * z * smooth(u / 0.6)); g.stroke(); }
      g.globalAlpha = 1;
    });
    bigWord('嘖。', 820, 300, 76, '#9ff7ff', 1.4, 0.5, -0.1, { shake: 0, where: 'her' });
    at(1, () => say('……喔。好喔。隨便你。', 1.6));
  },
  '瀑布淚'() {
    face('cry', 3); badge('嗚哇', '#5a8cff'); kick(1);
    fx(3, (g, u, left) => {
      const a = fade(u, left, 0.3, 0.5), z = HZ();
      if (S.layout !== 'story') { g.fillStyle = `rgba(40,70,160,${0.18 * a})`; g.fillRect(0, 0, W, H); }
      for (const [hx, dir] of [[975, -1], [1105, 1]]) {
        const [ex, ey] = HP(hx, 420), L = Math.min(1, u / 0.35) * (H - ey + 30);
        const grd = g.createLinearGradient(ex, ey, ex, ey + L); grd.addColorStop(0, 'rgba(200,245,255,.95)'); grd.addColorStop(1, 'rgba(110,200,255,.4)');
        g.globalAlpha = a; g.strokeStyle = grd; g.lineCap = 'round'; g.lineWidth = 30 * z;
        g.beginPath(); g.moveTo(ex, ey); g.bezierCurveTo(ex + dir * 70 * z, ey + L * 0.2, ex + dir * 130 * z, ey + L * 0.55, ex + dir * 150 * z + Math.sin(u * 20) * 6, ey + L); g.stroke();
        g.fillStyle = '#e0faff'; for (let k = 0; k < 5; k++) { const q = (u * 1.6 + k / 5) % 1; g.beginPath(); g.ellipse(ex + dir * (60 + q * 90) * z, ey + q * L, 8 * z, 12 * z, 0, 0, 7); g.fill(); }
        if (u > 0.35) for (let k = 0; k < 6; k++) { const q = (u * 2.5 + k / 6) % 1, sx = ex + dir * 150 * z; g.globalAlpha = a * (1 - q); g.beginPath(); g.arc(sx + (k - 2.5) * 22 * q * 3, H - 10 - Math.sin(q * Math.PI) * 60, 7, 0, 7); g.fill(); }
      }
      g.globalAlpha = 1;
    });
    if (S.layout === 'story') bigWord('嗚哇——', 800, 215, 60, '#8ec0ff', 2.4, 0.3, -0.1, { shake: 2, where: 'her' }); else bigWord('嗚哇啊啊啊——', 500, 150, 76, '#8ec0ff', 2.6, 0.3, -0.06, { shake: 5 });
    at(1.4, () => say('嗚嗚……我的存檔……被我自己蓋掉了……', 2.2));
  },
  '冒青筋'() {
    face('angry', 2.8); badge('怒', '#ff2d55'); S.shake = 0.5; kick(2.5); S.add = [0.1, 0, 0]; at(2.6, () => (S.add = [0, 0, 0]));
    fx(2.8, (g, u, left) => {
      const a = fade(u, left); if (S.layout !== 'story') vignette(g, '#ff1e3c', 0.5 * a);
      const z = HZ(), p = 1 + 0.2 * Math.sin(u * 14);
      vein(g, ...HP(1150, 230), 1.25 * z * p * back(u / 0.2), a); vein(g, ...HP(900, 260), 0.8 * z * (2.2 - p) * back((u - 0.25) / 0.2), a);
    });
    smokeAt(905, 300, 2.6, 0.3, '#fff'); smokeAt(1170, 290, 2.6, 0.4, '#fff');
    if (S.layout === 'story') bigWord('蛤？！', 800, 205, 76, '#ff2d55', 1.6, 0.1, -0.16, { shake: 3, where: 'her' }); else bigWord('蛤？！', 740, 210, 110, '#ff2d55', 1.6, 0.1, -0.16, { shake: 9, where: 'her' });
    at(1.3, () => say('誰把我的糖果換成苦瓜的！', 1.8));
  },
  '震驚'() {
    face('shock', 2); badge('！？', '#fff'); S.shake = 0.8; kick(3); S.add = [0.22, 0.22, 0.28]; at(1.6, () => (S.add = [0, 0, 0])); punch(1.35, 1.4); focusLines(1.2);
    fx(0.35, (g, u) => { g.fillStyle = `rgba(255,255,255,${0.95 * (1 - u / 0.35)})`; g.fillRect(0, 0, W, H); });
    fx(1.4, (g, u, left) => {                                    // 背後劈下兩道閃電
      g.globalAlpha = fade(u, left, 0.05, 0.4) * (Math.floor(u * 14) % 3 ? 1 : 0.4); g.lineJoin = 'miter';
      for (const [x0, s] of [[700, 1], [1250, -1]]) { g.beginPath(); g.moveTo(x0, 0); g.lineTo(x0 + s * 40, 140); g.lineTo(x0 - s * 10, 150); g.lineTo(x0 + s * 50, 330); g.strokeStyle = '#2a1a5a'; g.lineWidth = 18; g.stroke(); g.strokeStyle = '#fffbd0'; g.lineWidth = 8; g.stroke(); }
      g.globalAlpha = 1;
    });
    bigWord('！？', 560, 260, 170, '#ff5f7e', 1.6, 0.05, -0.1, { shake: 10 });
    at(1.5, () => say('……你、你剛剛說什麼？', 1.4));
  },
  '爆笑'() {
    badge('XDDD', '#ffe27a'); S.expr = null; S.pose = null; S.gaze = 'happy'; at(2.8, () => { if (S.gaze === 'happy') S.gaze = null; });
    if (!S.talk) S.talk = { until: S.t + 2.6, next: 0 };          // 嘴巴一直開合＝哈哈大笑
    for (let i = 0; i < 6; i++) at(i * 0.42, () => { S.hop = S.t; kick(1.2); });
    for (let i = 0; i < 9; i++) bigWord('哈', i % 2 ? 1200 + (i % 3) * 18 : 800 - (i % 3) * 20, 440 - (i >> 1) * 72, 64 + (i % 3) * 14, i % 2 ? '#ffe27a' : '#ff8ad0', 1, i * 0.25, i % 2 ? 0.25 : -0.25, { shake: 2, where: 'her' });
    for (let i = 0; i < 6; i++) { const d = i % 2 ? 1 : -1; fx(0.8, (g, u, left) => { const [x, y] = HP(1040 + d * 70, 410), z = HZ(); g.globalAlpha = clamp(left / 0.3); g.fillStyle = '#bfefff'; g.beginPath(); g.arc(x + d * u * 120 * z, y - Math.sin(u * 3) * 50 * z + u * u * 120 * z, 7 * z, 0, 7); g.fill(); g.globalAlpha = 1; }, 0.3 + i * 0.35); }
    at(2.6, () => say('哈哈哈……等等，我在笑什麼？', 1.6));
  },
  '轟！登場'() {
    pose('cheer', 2.6); badge('登場', '#ffe27a'); S.hop = S.t; kick(2); punch(1.22, 1.2); S.shake = 0.4;
    fx(1.6, (g, u, left) => {                                    // 漫畫速度線
      g.globalAlpha = fade(u, left, 0.1, 0.4) * 0.8; g.fillStyle = '#fff';
      for (let i = 0; i < 40; i++) { const y = (i * 53) % H, l = 200 + (i * 71) % 300, x = ((i * 97 + u * 2400) % (W + l)) - l; g.fillRect(x, y, l, 3 + (i % 3)); }
      g.globalAlpha = 1;
    });
    bigWord('轟', 300, 300, 220, '#ff5f7e', 1.8, 0.05, -0.12, { shake: 10 }); bigWord('！', 480, 300, 220, '#ffe27a', 1.7, 0.15, 0.1, { shake: 10 });
    for (const [x, y, sz, d] of [[860, 160, 60, 0.3], [1220, 230, 50, 0.4], [880, 480, 44, 0.5]]) popText('✦', x, y, sz, '#ffe27a', 1, d, 0.2, 'her');
    at(0.4, () => say('格莉奇，參上！', 1.4));
  },

  /* ----- 大招 ----- */
  '黑洞先生吃記憶'() {
    badge('晚餐時間', '#ffd35a'); HOLE.showUntil = S.t + 8.6; face('flat', 2.2);
    at(0.3, () => holeSay('晚安。今天有什麼已經忘掉的東西嗎？', 2.2));
    const CARDS = ['昨天的晚餐', '密碼第 3 碼', '作業放哪了', '剛剛要講的話'];
    const holeAt = () => (S.layout === 'duo' ? [HOLE.x, HOLE.y + 50] : [300, 380]);
    CARDS.forEach((s, i) => {                                    // 她先忘（卡片變灰），他才吃；還記得的那張搶回來
      const last = i === CARDS.length - 1, tx = 600 + (i % 2) * 150, ty = 150 + i * 80;
      fx(last ? 6.6 : 4.6 - i * 0.2, (g, u, left) => {
        const [hx, hy] = HP(1040, 200), [bx, by] = holeAt(), out = smooth(u / 0.6);
        let x = hx + (tx - hx) * out, y = hy + (ty - hy) * out + Math.sin(u * 3 + i) * 8, sc = 0.4 + 0.6 * out, rot = Math.sin(u * 2 + i) * 0.06;
        const grey = u > 1.3 + i * 0.1 && !last, eat = u - (2.3 + i * 0.05);
        if (!last && eat > 0) { const q = smooth(eat / 0.9); x += (bx - x) * q; y += (by - y) * q; sc *= 1 - q; rot += q * 8; }
        if (last && u > 4.4) { const q = smooth((u - 4.4) / 0.8), [hx2, hy2] = HP(1040, 330); x += (hx2 - x) * q; y += (hy2 - y) * q; sc *= 1 - q * 0.8; }
        if (sc <= 0.02) return;
        g.save(); g.translate(x, y); g.rotate(rot); g.scale(sc, sc); g.globalAlpha = clamp(left / 0.3);
        g.fillStyle = grey ? '#8a8698' : '#fffaf0'; g.strokeStyle = grey ? '#4a4660' : '#66e8ff'; g.lineWidth = 4; g.beginPath(); g.roundRect(-100, -32, 200, 64, 10); g.fill(); g.stroke();
        txt(g, s, 0, 1, 26, grey ? '#e0dcea' : '#1b0f36', grey ? '#4a4660' : '#fff', 3);
        if (grey) { g.rotate(-0.2); g.strokeStyle = '#ff4a4a'; g.lineWidth = 3; g.strokeRect(20, -48, 88, 32); txt(g, '已忘記', 64, -32, 20, '#ff4a4a', '#fff', 3); }
        g.restore();
      }, 0.8 + i * 0.25);
    });
    at(2.3, () => { face('surprise', 1.2); say('欸？我剛剛……要講什麼？', 1.6); });
    at(3.1, () => { HOLE.eatUntil = S.t + 1.7; holeSay('那麼，失禮了。', 1.6); });
    fx(1.8, (g, u, left) => {                                    // 吸入的漩渦
      const [bx, by] = holeAt(); g.globalAlpha = fade(u, left);
      for (let i = 0; i < 24; i++) { const p = (u * 0.8 + i / 24) % 1, a = i * 2.4 + p * 6, r = (1 - p) * 320; g.fillStyle = ['#8ef0ff', '#ff8ad0', '#b79bff', '#ffe27a'][i % 4]; g.fillRect(bx + Math.cos(a) * r, by + Math.sin(a) * r * 0.6, 22 * (1 - p) + 4, 6); }
      g.globalAlpha = 1;
    }, 3.1);
    at(3.6, () => { pose('panic', 1.6); badge('不要啊', '#ff4a4a'); S.shake = 0.3; });
    at(5.2, () => { pose('hold', 1.6); say('這個我還記得！不准吃！', 1.6); kick(1.5); });
    at(5.9, () => { holeSay('嗝。', 1.2); S.shake = 0.25; });
    fx(1.2, (g, u, left) => { const [bx, by] = holeAt(); g.globalAlpha = fade(u, left); g.strokeStyle = '#d8ccff'; g.lineWidth = 6; g.beginPath(); g.ellipse(bx + 60 + u * 80, by - 40 - u * 60, 20 + u * 40, 10 + u * 18, -0.3, 0, 7); g.stroke(); g.globalAlpha = 1; }, 5.9);
    at(6, () => { const [x, y] = S.layout === 'duo' ? [HOLE.x + 170, HOLE.y - 60] : [470, 250]; bigWord('嗝～', x, y, 80, '#ffd35a', 1.3, 0, 0.12); });
    at(7.1, () => { face('pout', 1.6); holeSay('很美味的晚餐。謝謝招待。', 2); say('那是我昨天的晚餐記憶欸！', 1.6); });
  },
  '情緒雲霄飛車'() {
    badge('情緒載入', '#ffe27a'); say('今天的心情……全部播一遍給你們看！', 1.4);
    const BEATS = [['喜', 'star', '#ffe27a'], ['怒', 'angry', '#ff4a5a'], ['哀', 'cry', '#5a8cff'], ['樂', 'wink', '#ff8ad0'], ['驚', 'shock', '#ffffff'], ['羞', 'shy', '#ff9ad8']];
    BEATS.forEach(([w, e, c], i) => {
      const t0 = 0.6 + i * 0.72;
      at(t0, () => { face(e, 0.75); kick(2); S.hop = S.t; punch(i % 2 ? 1.12 : 1.22, 0.6); S.shake = 0.25; badge(w, c); });
      fx(0.72, (g, u) => { g.fillStyle = rgba(c, 0.3 * (1 - u / 0.72)); g.fillRect(0, 0, W, H); if (e === 'angry') vignette(g, '#ff1e3c', 0.5); if (e === 'cry') { g.strokeStyle = 'rgba(180,220,255,.6)'; g.lineWidth = 3; for (let k = 0; k < 30; k++) { const x = (k * 47) % W, y = ((k * 91 + u * 1400) % (H + 60)) - 60; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 6, y + 40); g.stroke(); } } }, t0);
      bigWord(w, i % 2 ? 560 : 360, 300 + (i % 3) * 30, 230, c, 0.72, t0, i % 2 ? 0.14 : -0.14, { shake: 7 });
    });
    for (let i = 0; i < 10; i++) popText('✦', rnd(800, 1250), rnd(150, 500), 44, '#ffe27a', 0.6, 0.6 + rnd(0, 0.5), 0.2, 'her');
    at(5.1, () => { face('flat', 2.6); badge('穩定', '#8cffbe'); say('……以上。我的情緒非常穩定。', 2); });
    stamp('系統自評', '情緒很穩定', 5.4);
  },
  '超級變身'() {
    badge('EVOLVE', '#ffe27a'); say('看好了，這是我的最終型態——', 1.6); pose('cheer', 2.8);
    fx(2.6, (g, u, left) => {                                    // 彩虹光柱＋擴散光環
      const [x] = HP(1035, 400), a = fade(u, left, 0.3, 0.2), z = HZ();
      g.fillStyle = `rgba(6,2,20,${0.55 * a})`; g.fillRect(0, 0, W, H);
      g.globalCompositeOperation = 'lighter';
      for (let i = 0; i < 6; i++) { g.fillStyle = `hsla(${(u * 300 + i * 60) % 360},100%,60%,${0.22 * a})`; const w = (60 + i * 30 + Math.sin(u * 9 + i) * 14) * z; g.fillRect(x - w / 2, 0, w, H); }
      for (let i = 0; i < 4; i++) { const p = (u * 0.9 + i / 4) % 1; g.strokeStyle = `hsla(${(i * 90 + u * 200) % 360},100%,70%,${(1 - p) * a})`; g.lineWidth = 8; g.beginPath(); g.ellipse(x, 640, p * 420 * z, p * 90 * z, 0, 0, 7); g.stroke(); }
      g.globalCompositeOperation = 'source-over';
      g.save(); panel(g, 70, 90, 380, 110, 'EVOLUTION.exe', '#ffe27a', u, left, false); holoBar(g, 92, 132, 336, 26, Math.min(0.99, u / 2.2), '#ffe27a'); txt(g, `究極進化中… ${Math.min(99, Math.floor((u / 2.2) * 100))}%`, 260, 180, 22, '#fff', '#1b0f36', 4); g.restore();
    }, 0.4);
    for (let i = 0; i < 8; i++) at(0.5 + i * 0.28, () => { S.add = [0.05 * i, 0.05 * i, 0.06 * i]; S.glitch = 0.1 + i * 0.05; kick(0.6); });
    at(3, () => { S.add = [0, 0, 0]; pose('peace', 1.8); S.shake = 0.6; punch(1.25, 1.4); S.hop = S.t; badge('完全體', '#ffe27a'); });
    fx(0.4, (g, u) => { g.fillStyle = `rgba(255,255,255,${1 - u / 0.4})`; g.fillRect(0, 0, W, H); }, 3);
    fx(1.8, (g, u, left) => {                                    // 標題卡：之後字一個一個掉下去
      const s = '格莉奇・完全體', fall = u > 1.1 ? u - 1.1 : 0;
      g.globalAlpha = clamp(left / 0.3); [...s].forEach((ch, i) => { const k = back((u - i * 0.04) / 0.25), d = fall > 0 ? fall * fall * 1800 * (0.6 + ((i * 7) % 5) * 0.15) : 0; if (k <= 0) return; g.save(); g.translate(120 + i * 96, 300 + d); g.rotate(fall * (i % 2 ? 3 : -3)); g.scale(k, k); txt(g, ch, 0, 0, 96, '#ffe27a', '#5a2a00', 10); g.restore(); });
      g.globalAlpha = 1;
    }, 3.1);
    for (const [x, y, sz, d] of [[860, 150, 70, 3.2], [1220, 230, 56, 3.3], [830, 480, 44, 3.4], [1200, 560, 62, 3.5]]) popText('✦', x, y, sz, '#ffe27a', 1.1, d, 0.2, 'her');
    at(4.4, () => { face('dizzy', 2.4); S.glitch = 0.5; badge('失敗', '#ff4a4a'); });
    smokeAt(1035, 180, 1.6, 4.4, '#ccc6d8');
    stamp('進化失敗', '記憶體不足', 4.5);
    at(5.4, () => say('……進化需要 8KB，我只有 4。', 2));
  },
  'Larch 邀請'() {
    pose('point', 3); badge('LARCH', '#8cffbe', 9); kick(1.5); S.hop = S.t; larchCard(9);
    say('用我的邀請連結註冊 Larch，送 50 松果幣和 7 天 Pro！', 3.2);
  },
});

/* ---------- 打字觸發 ---------- */
const KEYS = [
  [/鬼|可怕|好怕|背後/, '撞鬼'], [/帥/, '很帥吧'], [/慌|緊張/, '小慌張'], [/等一下|稍等|等等/, '等一下'], [/支持|加油|存起來/, '存起來'],
  [/逼|嗶|嚇/, '逼——嗶！'], [/內褲|為什麼|怎麼可能|\?\?|？？|算一下|數學/, '運算過載'], [/兇手|真相|偵探|是誰/, '偵探模式'], [/電|⚡/, '被電到'], [/記憶|忘|4kb/i, '記憶體溢位'],
  [/熱|燒|火/, '過熱'], [/讀取|loading|等/i, '系統讀取中'], [/當機|重開|重啟|藍屏/, '當機'], [/404|名字|找不到/, '404'], [/糖/, '糖果雨'], [/黑洞|室友/, '黑洞先生'],
  [/摸/, '摸頭'], [/可愛|喜歡|婆/, '被誇可愛'], [/嗨|哈囉|安安|hi|hello|掰/i, '打招呼'],
];
function chat(name, msg) {
  const li = document.createElement('li'); li.innerHTML = '<b></b><span></span>'; li.firstChild.textContent = name; li.lastChild.textContent = msg; $('log').prepend(li);
  const hit = KEYS.find(([re]) => re.test(msg));
  CHAT.push({ name, msg: msg.slice(0, 40), move: hit && hit[1], at: S.t }); if (CHAT.length > 20) CHAT.shift();
  reset();
  if (hit) { li.dataset.move = hit[1]; MOVES[hit[1]](); at(0.05, () => { const b = S.badge[0]; badge(`@${name}`, '#8cffbe'); at(1.1, () => S.badge[0] === `@${name}` && badge(b, '#ffd257')); }); }
  else { badge(`@${name} ${msg}`, '#8cffbe'); say(`${name}說「${msg.slice(0, 18)}」……我記下來了。`); S.gaze = 'left'; at(1.6, () => (S.gaze = null)); }
  return hit ? hit[1] : null;
}

/* ---------- 房間燈光與立體投影螢幕 ---------- */
const DOT = () => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), r = g.createRadialGradient(64, 64, 0, 64, 64, 64); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.35, 'rgba(255,255,255,.42)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 128, 128); return c; };
let dotTex;
const glow = (x, y, w, h, col, a) => draw(dotTex, [x - w / 2, y - h / 2, w, h], { tint: col, alpha: clamp(a * LIGHT.lamps), additive: true });
// 每種光線：房間圖、房間亮度、燈的強度、打在她身上的顏色
const TIMES = {
  day: { img: 'room_day', room: [0.95, 0.95, 0.95], lamps: 0.12, her: [1.03, 1.03, 1.0] },
  dusk: { img: 'room2', room: [0.9, 0.9, 0.93], lamps: 1, her: [1, 1, 1] },
  warm: { img: 'room_warm', room: [0.93, 0.92, 0.92], lamps: 1.05, her: [1.04, 1.0, 0.95] },
  night: { img: 'room_night', room: [1.08, 1.06, 1.08], lamps: 1.9, her: [0.9, 0.9, 1.0] },
  xmas: { img: 'room_xmas', room: [0.97, 0.95, 0.94], lamps: 1.05, her: [1.03, 1.0, 0.97] },   // 聖誕場：開場演到 xmas-room 那句才切過來，之後不分時段都用這間
  dark: { img: 'room_night', room: [0.55, 0.57, 0.68], lamps: 0.1, her: [0.72, 0.76, 0.94] },   // 關燈專注
};
const LIGHT = { lamps: 1, her: [1, 1, 1], now: 'dusk', from: 'dusk', mix: 1 };
function updateLight(dt) {
  const want = S.outfit === 'xmas' && S.xmasRoom && TEX.room_xmas ? 'xmas' : S.focus || S.layout === 'ghost' ? 'dark' : S.layout === 'web' ? 'day' : S.autoDark && S.layout !== 'chat' ? 'dark' : S.time;
  if (want !== LIGHT.now) { LIGHT.from = LIGHT.now; LIGHT.now = want; LIGHT.mix = 0; }
  LIGHT.mix = Math.min(1, LIGHT.mix + dt / 0.7);
  const a = TIMES[LIGHT.from], b = TIMES[LIGHT.now], k = smooth(LIGHT.mix);
  LIGHT.lamps = a.lamps + (b.lamps - a.lamps) * k; LIGHT.her = a.her.map((v, i) => v + (b.her[i] - v) * k);
}
function drawRoom() {
  const a = TIMES[LIGHT.from], b = TIMES[LIGHT.now];
  draw(TEX[a.img], A.at[a.img], { tint: a.room });
  draw(TEX[b.img], A.at[b.img], { tint: b.room, alpha: smooth(LIGHT.mix) });
}
// x, y, 寬, 高, 顏色, 亮度, 速度, 相位
const LAMPS = [
  [112, 340, 130, 120, [1, 0.72, 0.42], 0.34, 0.9, 0], [133, 484, 120, 110, [1, 0.8, 0.45], 0.42, 1.4, 1], [604, 482, 110, 115, [1, 0.78, 0.4], 0.45, 1.8, 2],
  [674, 128, 100, 100, [1, 0.72, 0.3], 0.4, 1.1, 3], [323, 492, 130, 80, [0.3, 0.95, 1], 0.55, 2.6, 0], [1011, 470, 110, 90, [1, 0.8, 0.4], 0.34, 1.3, 4],
  [204, 450, 100, 60, [1, 0.4, 0.75], 0.3, 2.1, 2], [247, 96, 70, 70, [0.35, 0.95, 1], 0.3, 3.1, 1], [158, 100, 70, 70, [0.4, 0.8, 1], 0.26, 2.3, 5], [1184, 368, 100, 90, [0.8, 0.45, 1], 0.35, 1.9, 1],
];
function roomLights(voice) {
  for (const [x, y, w, h, col, a, sp, ph] of LAMPS) glow(x, y, w, h, col, a * (0.55 + 0.45 * Math.sin(S.t * sp + ph)) + voice * 0.3);
  ASSETS.bulbs.forEach(([x, y], i) => glow(x, y, 34, 34, [1, 0.72, 0.35], 0.12 + 0.55 * Math.max(0, Math.sin(S.t * 2.2 - i * 0.55)) ** 2));
  for (let i = 0; i < 16; i++) { const on = Math.sin(S.t * (2 + (i % 5) * 0.7) + i * 2.4); if (on > 0.2) glow([575, 640, 712][i % 3] + ((i * 29) % 34) - 17, 262 + ((i * 53) % 205), 30, 12, i % 4 ? [0.35, 0.9, 1] : [0.85, 0.45, 1], on * 0.7); }
  for (let i = 0; i < 22; i++) { const on = Math.sin(S.t * (0.8 + (i % 4) * 0.5) + i * 1.9); if (on > 0.5) glow(930 + ((i * 137) % 250), 290 + ((i * 71) % 110), 12, 12, [1, 0.8, 0.9], (on - 0.5) * 1.6); }
}
// 螢幕：中心、寬（高固定 16:9）、左右轉角、歪斜、實心度；拉桿改的就是這幾個數字
// 三種版面各存一組螢幕位置：chat＝聊天（她大），story＝看劇情、game＝玩遊戲（螢幕大、她縮到右下角）
const BIG = { x: 505, y: 352, w: 970, yaw: 0, roll: 0, solid: 1 };
const SCREEN0 = { chat: { x: 430, y: 278, w: 660, yaw: 18, roll: 0, solid: 0.97, her: 1 }, story: { ...BIG, her: 0.72 }, web: { ...BIG, her: 0.72 }, ghost: { ...BIG, her: 0.62 }, game: { x: 440, y: 330, w: 830, yaw: 0, roll: 0, solid: 1, her: 0.88 },
  news: { x: 402, y: 262, w: 680, yaw: 0, roll: 0, solid: 1, her: 0.92 }, closeup: { x: 430, y: 278, w: 660, yaw: 18, roll: 0, solid: 0.97, her: 1 }, duo: { x: 430, y: 278, w: 660, yaw: 18, roll: 0, solid: 0.97, her: 1 } };
// 大螢幕版面的聊天室：x, y, 寬, 字級（畫在她後面；高度到她頭頂，呆毛蓋上來沒關係）
const STAGE = { story: { chat: [1006, 44, 262, 17] }, web: { chat: [1006, 44, 262, 17] }, ghost: { chat: [1006, 44, 262, 17] }, game: { chat: [882, 30, 386, 19] }, news: { chat: [1006, 44, 262, 17] } };
if (LIVE_MODE) for (const k in STAGE) STAGE[k].chat[1] = 132;      // 右上角留給推廣牌（QR 碼）
const LAYOUTS = { chat: ['聊天', 'story', 'vn', 'GLITCH-OS ▶ 聊天中'], story: ['看劇情', 'story', 'vn', 'GLITCH-OS ▶ 正在看劇情'], game: ['玩遊戲', 'game', 'game', 'GLITCH-OS ▶ 正在玩遊戲'], web: ['看網頁', 'web', 'web', 'GLITCH-OS ▶ 正在看簡報'], ghost: ['鬼故事', 'ghost', 'ghost', 'GLITCH-OS ▶ 鬼故事時間'],
  news: ['新聞台', 'news', 'news', ''], closeup: ['大頭特寫', 'closeup', 'vn', ''], duo: ['黑洞先生同框', 'duo', 'vn', ''] };   // 12-22 加的三種
const saved = LIVE_MODE ? {} : JSON.parse(localStorage.getItem('glitch-screen2') || '{}');
if (saved.story && saved.story.w === 1040 && saved.story.x === 578) delete saved.story;   // 舊版預設，沒調過就換新的
if (saved.game && saved.game.w === 970 && saved.game.x === 505) delete saved.game;
const SETS = Object.fromEntries(Object.entries(SCREEN0).map(([k, v]) => [k, { ...v, ...saved[k] }]));
let SCR = SETS.chat, big = SETS.story, shown = 'story';          // big／shown：大螢幕版面用哪一組
const EMIT = [323, 490];
let QUAD = [];
function placeScreen() {
  SCR = {}; for (const k in SETS.chat) SCR[k] = SETS.chat[k] + (big[k] - SETS.chat[k]) * smooth(S.lk);
  const f = 1200, a = (SCR.yaw * Math.PI) / 180, r = (SCR.roll * Math.PI) / 180, hw = SCR.w / 2, hh = (SCR.w * 9) / 32;
  QUAD = [[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]].map(([x, y]) => {
    const k = f / (f + x * Math.sin(a)), X = x * Math.cos(a) * k, Y = y * k;
    return [SCR.x + X * Math.cos(r) - Y * Math.sin(r), SCR.y + X * Math.sin(r) + Y * Math.cos(r)];
  });
}
function onQuad(u, v) {                                          // 單位方形 → 螢幕四角（透視正確）
  const [p0, p1, p2, p3] = QUAD, dx1 = p1[0] - p2[0], dx2 = p3[0] - p2[0], sx = p0[0] - p1[0] + p2[0] - p3[0], dy1 = p1[1] - p2[1], dy2 = p3[1] - p2[1], sy = p0[1] - p1[1] + p2[1] - p3[1];
  const den = dx1 * dy2 - dx2 * dy1, gg = (sx * dy2 - dx2 * sy) / den, hh = (dx1 * sy - sx * dy1) / den, w = gg * u + hh * v + 1;
  return [((p1[0] - p0[0] + gg * p1[0]) * u + (p3[0] - p0[0] + hh * p3[0]) * v + p0[0]) / w, ((p1[1] - p0[1] + gg * p1[1]) * u + (p3[1] - p0[1] + hh * p3[1]) * v + p0[1]) / w + 4 * Math.sin(S.t * 1.3)];
}
const HOLO = layer();
function hologram() {
  placeScreen();
  const L = S.layout === 'web';                                 // 淺色系
  const corners = [onQuad(0, 0), onQuad(1, 0), onQuad(1, 1), onQuad(0, 1)], g = HOLO.g;
  const path = () => { g.beginPath(); corners.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); };
  const line = (a, b) => { g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke(); };
  // 投射光束＋螢幕外暈（畫在螢幕後面）
  g.clearRect(0, 0, W, H);
  const beam = g.createLinearGradient(0, EMIT[1], 0, corners[3][1] - 130); beam.addColorStop(0, 'rgba(90,240,255,.5)'); beam.addColorStop(1, 'rgba(90,240,255,0)');
  g.fillStyle = beam; g.beginPath(); g.moveTo(EMIT[0] - 20, EMIT[1]); g.lineTo(...corners[3]); g.lineTo(...corners[2]); g.lineTo(EMIT[0] + 20, EMIT[1]); g.closePath(); g.fill();
  g.shadowColor = L ? '#ffffff' : '#5fe8ff'; g.shadowBlur = 36; g.fillStyle = L ? `rgba(244,247,255,${SCR.solid})` : `rgba(14,22,56,${SCR.solid})`; path(); g.fill(); g.shadowBlur = 0;
  for (let i = 0; i < 18; i++) { const p = (S.t * 0.35 + i / 18) % 1; g.fillStyle = 'rgba(160,250,255,' + (1 - p) * 0.8 + ')'; g.fillRect(EMIT[0] + Math.sin(i * 7.3) * (10 + p * 90), EMIT[1] - p * 95, 2.5, 2.5); }
  flush(HOLO);
  // 內容
  const slip = S.glitch > 0 && S.layout !== 'story' ? rnd(-10, 10) : 0;
  draw(S.layout === 'news' ? newsTex() : LIVE_MODE ? cdSwap(liveContent()) : TEX[S.layout === 'web' ? 'slide' + page : LAYOUTS[S.layout][2]], [0, 0, 1, 1], { n: 20, m: 12, alpha: SCR.solid + 0.01 * Math.sin(S.t * 23), tint: L ? [1, 1, 1] : [1.04, 1.07, 1.12], add: L ? [0, 0, 0] : [0, 0.012, 0.03], move: (u, v) => { const [x, y] = onQuad(u, v); return [x + slip * Math.sin(v * 31), y]; } });
  cdBack();
  // 掃描線、掃描帶、邊框、浮動零件
  g.clearRect(0, 0, W, H); g.save(); path(); g.clip(); cdInk(g);
  g.strokeStyle = L ? 'rgba(90,110,190,.035)' : 'rgba(150,240,255,.05)'; g.lineWidth = 1; for (let i = 1; i < 80; i++) line(onQuad(0, i / 80), onQuad(1, i / 80));
  const v0 = (S.t * 0.22) % 1.3 - 0.15; g.strokeStyle = 'rgba(160,245,255,.07)'; g.lineWidth = 5; for (let i = 0; i < 9; i++) { g.globalAlpha = (i + 1) / 9; line(onQuad(0, v0 + i * 0.012), onQuad(1, v0 + i * 0.012)); } g.globalAlpha = 1;
  g.restore();
  g.shadowColor = L ? '#bfe4ff' : '#5fe8ff'; g.shadowBlur = 14; g.strokeStyle = L ? 'rgba(255,255,255,.98)' : 'rgba(140,240,255,.95)'; g.lineWidth = 2; path(); g.stroke();
  g.lineWidth = 5;
  for (const [u, v] of [[0, 0], [1, 0], [1, 1], [0, 1]]) { const du = u ? -0.07 : 0.07, dv = v ? -0.12 : 0.12, a = onQuad(u - du * 0.18, v - dv * 0.18); g.beginPath(); g.moveTo(...onQuad(u + du, v - dv * 0.18)); g.lineTo(...a); g.lineTo(...onQuad(u - du * 0.18, v + dv)); g.stroke(); }
  g.shadowBlur = 8; g.fillStyle = L ? 'rgba(248,250,255,.95)' : 'rgba(20,34,84,.82)'; g.lineWidth = 1.5;
  const live_ = LIVE_MODE && !window.LAB_PET, th = -0.095 + (live_ ? 0.024 * smooth(S.lk) : 0), tab = [onQuad(0.02, th), onQuad(0.34, th), onQuad(0.37, -0.02), onQuad(0.02, -0.02)];
  g.beginPath(); tab.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); g.fill(); g.stroke();
  const tm = (th - 0.017) / 2, [tx, ty] = onQuad(0.04, tm); g.save(); const [ux, uy] = onQuad(0.34, tm); g.translate(tx, ty); g.rotate(Math.atan2(uy - ty, ux - tx)); g.fillStyle = L ? '#3b3170' : '#bdf6ff'; g.font = '700 15px ui-monospace,"Noto Sans TC",monospace'; g.textBaseline = 'middle'; g.textAlign = 'left'; g.fillText(live_ && S.layout === 'story' ? 'GLITCH-OS ▶ 正在玩作品' : CD.view && S.layout === 'chat' ? (CD.view === 'new' ? 'GLITCH-OS ▶ 新年快樂' : 'GLITCH-OS ▶ 跨年倒數') : LAYOUTS[S.layout][3], 0, 0); g.restore();
  for (let i = 0; i < 14; i++) { const p = (S.t * (0.06 + (i % 4) * 0.02) + i / 14) % 1, side = i % 2, [x, y] = onQuad(side ? 1.025 + (i % 3) * 0.012 : -0.025 - (i % 3) * 0.012, 1 - p); g.fillStyle = ['#8cf0f5', '#c396ff', '#fa91eb'][i % 3]; g.globalAlpha = Math.sin(p * 3.14); g.fillRect(x - 10, y, 8 + (i % 5) * 4, 4); }
  g.globalAlpha = 1;
  g.shadowBlur = 0;
  flush(HOLO);
}

/* ---------- 聊天室視窗 ---------- */
const CHAT = [];                                                 // {name, msg, move, at}
const NAME_COLORS = ['#8cffbe', '#ff9ad8', '#8ef0ff', '#ffe27a', '#c9a8ff'];
// 照詞換行，不把「投稿」「結果」拆開；一個詞就比整行寬才退回逐字
const WORDS = typeof Intl !== 'undefined' && Intl.Segmenter ? new Intl.Segmenter('zh-Hant', { granularity: 'word' }) : null;
function wrapWords(g, text, width) {
  if (!WORDS) return wrap(g, text, width);
  const seg = []; for (const { segment: w } of WORDS.segment(text)) { if (seg.length && (/^[，。！？：、）」]+$/.test(w) || (/[\d/]$/.test(seg.at(-1)) && /^[\d/]/.test(w)))) seg[seg.length - 1] += w; else seg.push(w); }
  if (seg.some((w) => g.measureText(w).width > width)) return wrap(g, text, width);
  const out = ['']; for (const w of seg) { if (out.at(-1) && g.measureText(out.at(-1) + w).width > width) { if (/^\s+$/.test(w)) continue; out.push(''); } out[out.length - 1] += w; }
  return out;
}
function wrap(g, text, width) { const out = ['']; for (const ch of text.match(/[A-Za-z0-9%.+\-]+|[\s\S]/gu) || []) {   // 英數字串（80%、4KB）整段不拆
 if (out[out.length - 1] && /^\s+$/.test(ch) && g.measureText(out[out.length - 1] + ch).width > width) continue; if (g.measureText(out[out.length - 1] + ch).width > width) out.push(''); out[out.length - 1] += ch; } return out; }
const XMAS_HINTS = [['雪'], ['禮物'], ['聖誕快樂'], ['摸摸'], ['可愛'], ['天線'], ['嘻嘻']];
function chatWindow(g) {
  const k = smooth(S.lk), c0 = STAGE[shown].chat, tall = clamp(722 - (548 + (S.cat ? 34 : 0)) * big.her - c0[1], 150, 420);
  const [x, y, w, h, size] = [22, 492, 440, 212, 19].map((a, i) => a + ([c0[0], c0[1], c0[2], tall, c0[3]][i] - a) * k), lh = size * 1.42;
  const L = S.layout === 'web', names = L ? ['#0d8a5a', '#c2367f', '#1477a8', '#a06a00', '#6a45c4'] : NAME_COLORS;
  g.save();
  if (L) {
    g.shadowColor = '#fff'; g.shadowBlur = 16; g.fillStyle = 'rgba(248,250,255,.93)'; chamfer(g, x, y, w, h, 16); g.fill(); g.shadowBlur = 0; g.strokeStyle = '#8cc8f0'; g.lineWidth = 2; g.stroke();
    g.fillStyle = '#3b3170'; g.font = '700 14px "Noto Sans TC",monospace'; g.textAlign = 'left'; g.textBaseline = 'middle'; g.fillText('CHAT // 聊天室', x + 18, y + 15);
  } else panel(g, x, y, w, h, 'CHAT // 聊天室', '#66e8ff', 9, 9, false);
  if (LIVE_MODE && !window.LAB_PET && S.layout !== 'story') {      // 玩作品時不叫大家打字（亞澤 12-23）。招式冷卻寫在標題列，觀眾看得到什麼時候能叫
    const wait = Math.ceil(moveCooldown() - (S.t - LIVE.lastMove));
    g.font = '700 13px "Noto Sans TC",sans-serif'; g.textAlign = 'right'; g.textBaseline = 'middle';
    g.fillStyle = wait > 0 ? (L ? '#8a5a10' : '#ffd257') : (L ? '#0a7a4a' : '#8cffbe');
    const narrow = w < 340;                                        // 看劇情版面的聊天室窄，字要短
    g.fillText(CD.hold ? (CD.left > 0 ? '倒數中' : '放煙火中') : wait > 0 ? `${narrow ? '' : '招式'}充能 ${wait} 秒` : narrow ? '可叫招' : '招式可以叫了', x + w - (narrow ? 50 : 62), y + 15);
    const list = S.outfit === 'xmas' && S.layout === 'chat' ? XMAS_HINTS : S.layout === 'chat'
      ? ((l) => { const more = catSad() ? null : catOn() ? ['喵', '喵一聲'] : cosOn()?.oath ? ['拔劍', '騎士宣誓'] : null; return more ? l.flatMap((x, i) => (i % 3 ? [x] : [more, x])) : l; })([['鬼', '撞鬼'], ['是誰', '偵探模式'], ['黑洞', '黑洞先生出沒'], ['糖', '下糖果雨'], ['摸摸', '摸頭'], ['帥', '耍帥'], ['慌', '小格莉奇亂竄'], ['電', '被電到'], ['當機', '藍畫面']])
      : [['摸摸', '摸頭'], ['可愛', '害羞給你看'], ['嗨', '跟你打招呼']];
    const [word, what = ''] = list[((Math.floor(S.t / 4) % list.length) + list.length) % list.length] ?? list[0];
    g.textAlign = 'left'; g.fillStyle = L ? '#3b3170' : '#9ff7ff'; g.fillText(what ? `▶ 打「${word}」→ ${what}` : `▶ 打「${word}」試試`, x + 14, y + h - 14);
  }
  g.beginPath(); g.rect(x + 4, y + 27, w - 8, h - 32); g.clip(); g.textAlign = 'left'; g.textBaseline = 'alphabetic';
  g.font = `600 ${size}px "Noto Sans TC",sans-serif`;
  if (!CHAT.length) { g.fillStyle = L ? 'rgba(60,50,110,.55)' : 'rgba(190,230,255,.55)'; g.fillText('等第一則留言……', x + 14, y + 52); }
  let bottom = y + h - (LIVE_MODE && !window.LAB_PET && S.layout !== 'story' ? 30 : 18);
  for (let i = CHAT.length - 1; i >= 0 && bottom > y + 30; i--) {
    const c = CHAT[i], lines = wrap(g, `${c.name}：${c.msg}`, w - 30), top = bottom - lines.length * lh; if (top < y + 22 && i < CHAT.length - 1) break; const age = S.t - c.at, slide = (1 - smooth(age / 0.25)) * 40;
    if (c.move) { g.fillStyle = L ? 'rgba(255,190,40,.22)' : 'rgba(255,210,87,.16)'; g.fillRect(x + 8, top + 3 + slide, w - 16, lines.length * lh); g.fillStyle = '#ffd257'; g.fillRect(x + 8, top + 3 + slide, 3, lines.length * lh); }
    lines.forEach((line, j) => {
      const ty = top + (j + 1) * lh - 4 + slide;
      g.fillStyle = L ? '#241d48' : '#fff'; g.fillText(line, x + 16, ty);
      if (!j) { g.fillStyle = names[[...c.name].reduce((a, ch) => a + ch.codePointAt(0), 0) % names.length]; g.fillText(line.slice(0, c.name.length + 1), x + 16, ty); }
    });
    bottom = top - 6;
  }
  g.restore();
}

/* ---------- 鬼故事版面 ---------- */
const TALE = ['住在高樓層的人都知道，半夜三點不要看走廊盡頭。', '那扇門明明鎖著，今天卻開了一條縫。', '燈閃了一下。門縫好像又寬了一點。', '我數了數門牌——這層樓，原本只有六戶。'];
function ghostMood(g) {
  if (S.t > (S.nextFlicker || 0)) { S.flicker = S.t + rnd(0.3, 0.7); S.nextFlicker = S.t + rnd(6, 13); }
  if (S.flicker > S.t && Math.floor(S.t * 17) % 3 !== 0) { g.fillStyle = `rgba(0,0,6,${rnd(0.2, 0.6)})`; g.fillRect(0, 0, W, H); }
  const beat = S.t % 17;                                        // 紅眼睛
  if (beat > 11 && beat < 13.4 && !(beat > 12.1 && beat < 12.25)) {
    const a = Math.min(1, (beat - 11) / 0.6, (13.4 - beat) / 0.3);
    const [ex, ey] = onQuad(0.524, 0.5);                       // 走廊盡頭那扇開著的門裡
    g.save(); g.shadowColor = '#ff2440'; g.shadowBlur = 12; g.fillStyle = `rgba(255,50,70,${a})`; for (const d of [-8, 8]) { g.beginPath(); g.ellipse(ex + d, ey, 4.2, 2.8, 0, 0, 7); g.fill(); } g.restore();
  }
  const line = TALE[Math.floor(S.t / 6) % TALE.length], n = Math.floor((S.t % 6) * 11);   // 一個字一個字打出來
  const [x0, y0] = onQuad(0.04, 0.8), [x1, y1] = onQuad(0.96, 0.96);
  g.save(); g.fillStyle = 'rgba(6,4,18,.82)'; g.fillRect(x0, y0, x1 - x0, y1 - y0); g.strokeStyle = 'rgba(180,150,255,.6)'; g.lineWidth = 1.5; g.strokeRect(x0, y0, x1 - x0, y1 - y0);
  g.fillStyle = '#e8e0ff'; g.textAlign = 'left'; g.textBaseline = 'middle'; g.font = `600 ${Math.round((x1 - x0) / 32)}px "Noto Sans TC",sans-serif`; g.fillText(line.slice(0, n), x0 + 24, (y0 + y1) / 2);
  g.fillStyle = 'rgba(232,224,255,.4)'; g.font = '12px sans-serif'; g.textAlign = 'right'; g.fillText('示意故事', x1 - 10, y1 - 10); g.restore();
}

/* ========== 12-26 加：天線燈與頭部動作（亞澤：天線除了會動，也要以不同方式閃或亮） ==========
   燈片直接從頭部圖、姿勢圖裡分出來：先蓋一層關燈的底，再照模式把光加回去，所以換造型、換姿勢都不用另外準備圖。
   LED_MODES[模式](side, seg, u) 回傳亮度 0～1.3：side 0 左 1 右；seg 0～3 是燈片從根部到尖端四段；u 是這個模式開始後的秒數。
   整片燈一秒最多明滅三次，避免閃爍不適。 */
const ANT = [{ c: [874.4, 233.1], j: [899, 260], s: -1 }, { c: [1161.1, 222.8], j: [1138, 251], s: 1 }].map((o) => {
  const d = [o.c[0] - o.j[0], o.c[1] - o.j[1]], n = Math.hypot(...d); return { ...o, u: [d[0] / n, d[1] / n] };
});
const CYAN = [0.1, 0.95, 1], beat = (u, hz, sharp = 3) => (0.5 + 0.5 * Math.cos(u * hz * 6.283)) ** sharp;
const hash = (n) => { const r = Math.sin(n * 12.9898) * 43758.5453; return r - Math.floor(r); };
const HUE = (h) => [0, 4, 2].map((o) => 0.04 + 0.96 * clamp(Math.abs(((h * 6 + o) % 6) - 3) - 1));
const LED_MODES = {
  breathe: { name: '呼吸', col: CYAN, f: (s, g, u) => 0.8 + 0.2 * Math.sin(u * 1.7) },
  voice: { name: '跟聲音亮', col: CYAN, f: (s, g) => 0.3 + 1.0 * clamp(S.open * 4.4 - g * 0.8) },
  think: { name: '左右輪流', col: [0.35, 0.8, 1], f: (s, g, u) => 0.18 + 1.0 * smooth(0.5 + 1.6 * Math.sin(u * 5.2 + s * Math.PI)) },
  scan: { name: '接收訊號', col: [0.3, 1, 0.75], f: (s, g, u) => 0.2 + 1.1 * Math.max(0, Math.cos((u * 1.5 + g * 0.19) * 6.283)) ** 4 },
  charge: { name: '充電', col: [0.45, 1, 0.55], f: (s, g, u) => { const k = (u % 2.6) / 2; return k > 1 ? 1.25 : 0.12 + 1.0 * smooth(k * 4.6 - g); } },
  flash: { name: '爆閃三下', col: [0.3, 0.92, 1], f: (s, g, u) => (u < 1.05 ? 0.1 + 1.25 * beat(u, 2.85, 2) : 1.05) },
  hop: { name: '左右跳閃', col: [1, 0.72, 0.08], f: (s, g, u) => 0.3 + 1.0 * beat(u + s * 0.225, 2.22, 2) },
  rainbow: { name: '彩虹流動', col: (s, g, u) => HUE((u * 0.42 + g * 0.11 + s * 0.12) % 1), f: () => 1.1 },
  gold: { name: '金光', col: [1, 0.66, 0.05], f: (s, g, u) => 0.8 + 0.5 * Math.max(0, Math.cos((u * 0.7 - g * 0.12) * 6.283)) ** 6 },
  heart: { name: '心跳', col: [1, 0.36, 0.66], f: (s, g, u) => { const p = (u * 1.15) % 1; return 0.35 + 0.95 * Math.max(Math.exp(-((p - 0.12) ** 2) / 0.004), 0.75 * Math.exp(-((p - 0.38) ** 2) / 0.006)); } },
  alarm: { name: '紅色警示', col: [1, 0.16, 0.2], f: (s, g, u) => 0.35 + 0.95 * beat(u, 2, 1.4) },
  dim: { name: '變暗', col: [0.25, 0.45, 1], f: (s, g, u) => 0.24 + 0.1 * Math.sin(u * 1.2) },
  sleep: { name: '快睡著', col: [0.55, 0.45, 1], f: (s, g, u) => 0.06 + 0.42 * Math.max(0, Math.sin(u * 1.05)) ** 2 },
  error: { name: '當機亂閃', col: (s, g, u) => [[1, 0.25, 0.75], CYAN, [1, 0.3, 0.2]][Math.floor(hash(Math.floor(u * 2.4) + s * 7 + g) * 3)], f: (s, g, u) => (hash(Math.floor(u * 5) * 3.1 + s * 17 + g * 5) > 0.45 ? 1.1 : 0.08) },
  off: { name: '關燈', col: CYAN, f: () => 0.02 },
};
// 每張臉配哪種燈、天線往上翹還是垂下來（度），亞澤 12-26 同意的對照
const LED_OF = { smile: ['breathe', 6], wink: ['hop', 10], star: ['rainbow', 16], surprise: ['flash', 20], shock: ['flash', 24], cry: ['dim', -22], smug: ['gold', 8], shy: ['heart', -8], angry: ['alarm', 14], huff: ['alarm', -6], sulk: ['alarm', -20], rage: ['alarm', 24], pout: ['alarm', -6], flat: ['think', -4], dizzy: ['error', -12], sleepy: ['sleep', -24],
  laugh: ['hop', 14], happycry: ['heart', -6], holdlaugh: ['hop', 4], wry: ['dim', -10], mischief: ['gold', 12], worry: ['dim', -14], confused: ['think', 2], focus: ['charge', 12], guilty: ['error', -16], grudge: ['alarm', -12], relief: ['breathe', -10], blank: ['sleep', -8], sad: ['dim', -18] };
const LED = { mode: 'breathe', since: 0, manual: null, until: 0, col: [CYAN, CYAN].map((c) => [0, 1, 2, 3].map(() => [...c])), lv: [[0.7, 0.7, 0.7, 0.7], [0.7, 0.7, 0.7, 0.7]], ang: [0, 0], vel: [0, 0] };
function led(mode, sec = 4) { LED.manual = LED_MODES[mode] ? mode : null; LED.until = S.t + sec; }
function ledStep(dt) {
  const key = S.expr || (S.pose && POSE_FACE[S.pose]), [auto, lift] = LED_OF[key] || [S.talk ? 'voice' : 'breathe', 0];
  if (S.t > LED.until) LED.manual = null;
  const mode = LED.manual || auto;
  if (mode !== LED.mode) { LED.mode = mode; LED.since = S.t; }
  const M = LED_MODES[mode], u = S.t - LED.since, soft = Math.min(1, dt * 9), quick = Math.min(1, dt * 26);
  for (const s of [0, 1]) {
    for (let g = 0; g < 4; g++) {
      const c = typeof M.col === 'function' ? M.col(s, g, u) : M.col;
      for (let i = 0; i < 3; i++) LED.col[s][g][i] += (c[i] - LED.col[s][g][i]) * soft;
      const v = M.f(s, g, u) + (S.talk && mode !== 'voice' ? S.open * 0.22 : 0);     // 帶表情講話時，燈也跟著聲音多亮一點
      LED.lv[s][g] += (v - LED.lv[s][g]) * quick;
    }
    // 天線角度：表情給的位置＋動作給的位置，用彈簧過去才有彈性；思考、跳閃時左右輪流翹
    const alt = mode === 'think' ? 7 * Math.sin(u * 5.2 + s * Math.PI) : mode === 'hop' ? 6 * Math.sin(u * 13.9 + s * Math.PI) : mode === 'error' ? 9 * (hash(Math.floor(u * 6) + s * 3) - 0.5) : 0;
    const want = lift + alt + (GEST.now.ant?.[s] ?? 0);
    LED.vel[s] += (150 * (want - LED.ang[s]) - 13 * LED.vel[s]) * dt; LED.ang[s] = clamp(LED.ang[s] + LED.vel[s] * dt, -34, 34);
  }
}
// 天線繞根部轉：只動天線那一塊，離得越遠越不受影響，不會扯到頭髮
function antMove(x, y) {
  for (const s of [0, 1]) {
    const { j, u, s: side } = ANT[s], rx = x - j[0], ry = y - j[1], along = rx * u[0] + ry * u[1], across = Math.abs(rx * u[1] - ry * u[0]);
    const w = smooth((along + 4) / 22) * (1 - smooth((across - 40) / 28)) * (1 - smooth((along - 105) / 40)); if (w <= 0) continue;
    const a = (-side * LED.ang[s] * w * Math.PI) / 180, c = Math.cos(a), n = Math.sin(a); return [j[0] + rx * c - ry * n, j[1] + rx * n + ry * c];
  }
  return [x, y];
}
// 從一張圖分出燈片：off＝關燈的底，lit[段]＝光（灰階，畫的時候上色），core[段]＝中間白色菱形
const LEDTEX = {};
function ledTex(name) {
  if (LEDTEX[name]) return LEDTEX[name];
  const [ix, iy, iw, ih] = A.at[name];
  return (LEDTEX[name] = ANT.map((ant) => {
    const w = 84, h = 84, x0 = Math.round(ant.c[0] - w / 2), y0 = Math.round(ant.c[1] - h / 2), c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(IMG[name], ix - x0, iy - y0, iw, ih);
    const d = g.getImageData(0, 0, w, h).data, n = w * h, hull = A.leds[name][ant.s > 0 ? 1 : 0].map(([x, y]) => [x - x0, y - y0]);   // 燈片外框由 leds.py 對每張圖量好
    const shape = (grow, blur) => { const k = document.createElement('canvas'); k.width = w; k.height = h; const q = k.getContext('2d'); if (blur) q.filter = `blur(${blur}px)`; q.beginPath(); hull.forEach(([x, y], i) => (i ? q.lineTo(x, y) : q.moveTo(x, y))); q.closePath(); q.fill(); if (grow) { q.lineJoin = 'round'; q.lineWidth = grow * 2; q.stroke(); } const e = q.getImageData(0, 0, w, h).data; return (i) => e[i * 4 + 3] / 255; };
    const inner = shape(0, 0), ring = shape(5, 1);
    // 框線上混到的青色：算出含多少青（cy），底色把它拿掉，亮的時候換成現在的燈色加回去，就不會留一圈舊顏色
    const make = (fn) => { const k = document.createElement('canvas'); k.width = w; k.height = h; const q = k.getContext('2d'), o = q.createImageData(w, h); for (let i = 0; i < n; i++) { const r = d[i * 4], g1 = d[i * 4 + 1], b = d[i * 4 + 2], [c0, c1, c2, al] = fn(i, r, g1, b, Math.max(0, Math.min(g1, b) - r), inner(i)); o.data[i * 4] = c0; o.data[i * 4 + 1] = c1; o.data[i * 4 + 2] = c2; o.data[i * 4 + 3] = al * d[i * 4 + 3] * ring(i); } q.putImageData(o, 0, 0); return texture(k); };
    const seg = (i) => clamp((((i % w) + x0 - ant.j[0]) * ant.u[0] + (Math.floor(i / w) + y0 - ant.j[1]) * ant.u[1] - 14) / 46) * 3, mix = (m, p, q) => m * p + (1 - m) * q;
    const part = (k, core) => make((i, r, g1, b, cy, m) => { const v = core ? 255 * m * (r / 255) ** 3 : mix(m, 0.86 * Math.max(g1, b), cy); return [v, v, v, clamp(1 - Math.abs(seg(i) - k))]; });
    const off = make((i, r, g1, b, cy, m) => { const q = g1 / 255; return [mix(m, 16 + 26 * q, r), mix(m, 10 + 24 * q, g1 - cy), mix(m, 36 + 38 * q, b - cy), 1]; });
    return { at: [x0, y0, w, h], off, lit: [0, 1, 2, 3].map((k) => part(k, false)), core: [0, 1, 2, 3].map((k) => part(k, true)) };
  }));
}
function drawLeds(name, move, look) {
  if (!IMG[name] || !A.leds?.[name]) return;
  ledTex(name).forEach((t, s) => {
    draw(t.off, t.at, { move, n: 12, ...look });
    let sum = 0; const mid = [0, 0, 0];
    for (let g = 0; g < 4; g++) {
      const lv = LED.lv[s][g], c = LED.col[s][g]; sum += lv / 4; for (let i = 0; i < 3; i++) mid[i] += c[i] / 4;
      draw(t.lit[g], t.at, { move, n: 12, tint: c, alpha: Math.min(1, lv), additive: true });
      draw(t.core[g], t.at, { move, n: 12, tint: [1, 1, 1], alpha: Math.min(1, lv * lv), additive: true });
    }
    const [x, y] = move(...ANT[s].c), z = HZ(), r = (96 + 60 * sum) * z;                 // 光暈：亮的時候才散出去
    draw(dotTex, [x - r / 2, y - r / 2, r, r], { tint: mid, alpha: 0.18 * smooth((sum - 0.25) / 0.9), additive: true });
  });
}

/* ---------- 頭部與身體的小動作：每個函式收 u（0～1 的進度）與 t（秒），回傳目標位置，畫的時候再平滑過去 ----------
   a 歪頭（度，正＝往畫面右）、yaw 左右轉、pitch 上下、lean 靠近鏡頭（比例）、x／y 整個人移動、ant 左右天線角度 */
const bell = (u) => Math.sin(Math.PI * clamp(u)) , holdIn = (u, k = 0.18) => smooth(u / k) * (1 - smooth((u - 1 + k) / k));
const GESTURES = {
  nod: { name: '點頭', dur: 1.1, f: (u, t) => ({ pitch: 15 * Math.sin(t * 11.4) * bell(u) + 5 * bell(u), ant: [6, 6].map((v) => v * Math.sin(t * 11.4 - 1)) }) },
  bignod: { name: '用力點頭', dur: 1.5, f: (u, t) => ({ pitch: 26 * Math.sin(t * 8.4) * bell(u), y: 7 * Math.sin(t * 8.4) * bell(u) }) },
  no: { name: '搖頭', dur: 1.3, f: (u, t) => ({ yaw: 22 * Math.sin(t * 9.6) * bell(u), a: 2.5 * Math.sin(t * 9.6) * bell(u) }) },
  tilt: { name: '歪頭', dur: 2.2, f: (u) => ({ a: 11 * holdIn(u), yaw: 5 * holdIn(u), ant: [-10 * holdIn(u), 12 * holdIn(u)] }) },
  tiltL: { name: '往另一邊歪', dur: 2.2, f: (u) => ({ a: -11 * holdIn(u), yaw: -5 * holdIn(u), ant: [12 * holdIn(u), -10 * holdIn(u)] }) },
  peer: { name: '湊近看', dur: 2.6, f: (u, t) => ({ lean: 0.17 * holdIn(u, 0.2), pitch: 8 * holdIn(u), yaw: 7 * Math.sin(t * 2.6) * holdIn(u), ant: [14 * holdIn(u), 14 * holdIn(u)] }) },
  back: { name: '往後縮', dur: 1.8, f: (u) => ({ lean: -0.1 * holdIn(u, 0.1), pitch: -11 * holdIn(u, 0.1), y: 6 * holdIn(u, 0.1), ant: [-14 * holdIn(u, 0.1), -14 * holdIn(u, 0.1)] }) },
  giggle: { name: '笑到抖', dur: 2.4, f: (u, t) => ({ pitch: (7 + 5 * Math.sin(t * 25)) * holdIn(u), y: 3.5 * Math.sin(t * 25) * holdIn(u), a: 3.5 * Math.sin(t * 5) * holdIn(u), ant: [9, -9].map((v) => v * Math.sin(t * 25) * holdIn(u)) }) },
  fume: { name: '氣到抖', dur: 2.2, f: (u, t) => ({ yaw: 4 * Math.sin(t * 34) * holdIn(u, 0.1), y: (-5 + 2 * Math.sin(t * 31)) * holdIn(u, 0.1), pitch: 6 * holdIn(u, 0.1), ant: [12, 12].map((v, i) => v * Math.sin(t * 30 + i * 2) * holdIn(u, 0.1)) }) },
  sigh: { name: '嘆氣垂頭', dur: 2.8, f: (u) => ({ pitch: -7 * bell(u / 0.35) + 22 * holdIn((u - 0.25) / 0.75, 0.25), y: -5 * bell(u / 0.35) + 12 * holdIn((u - 0.25) / 0.75, 0.25), ant: [-22, -22].map((v) => v * holdIn((u - 0.25) / 0.75, 0.25)) }) },
  doze: { name: '打瞌睡', dur: 4.2, f: (u) => ({ pitch: u < 0.78 ? 30 * (u / 0.78) ** 2.2 : -9 * bell((u - 0.78) / 0.22), a: u < 0.78 ? 7 * (u / 0.78) ** 2 : 0, ant: [-1, -1].map((v) => (u < 0.78 ? v * 26 * (u / 0.78) : 24 * bell((u - 0.78) / 0.22))) }) },
  bounce: { name: '開心搖擺', dur: 2.6, f: (u, t) => ({ a: 7 * Math.sin(t * 7.2) * holdIn(u), x: 9 * Math.sin(t * 7.2) * holdIn(u), y: -7 * Math.abs(Math.sin(t * 7.2)) * holdIn(u), ant: [10, -10].map((v) => v * Math.sin(t * 7.2 - 0.9)) }) },
  lookaround: { name: '左右張望', dur: 2.8, f: (u, t) => ({ yaw: 20 * Math.sin(u * 6.283) * holdIn(u, 0.1), a: -3 * Math.sin(u * 6.283), ant: [13 * Math.sin(u * 6.283), -13 * Math.sin(u * 6.283)] }) },
  radar: { name: '天線轉一圈', dur: 2.4, f: (u, t) => ({ ant: [20 * Math.sin(t * 7.8), 20 * Math.sin(t * 7.8 + 1.57)].map((v) => v * holdIn(u)) }) },
  perk: { name: '天線豎起來', dur: 1.6, f: (u) => ({ pitch: -7 * holdIn(u, 0.12), y: -5 * holdIn(u, 0.12), ant: [26 * holdIn(u, 0.12), 26 * holdIn(u, 0.12)] }) },
};
const GEST = { name: null, t0: 0, now: { a: 0, yaw: 0, pitch: 0, lean: 0, x: 0, y: 0, ant: [0, 0] } };
function gesture(name) { if (GESTURES[name]) { GEST.name = name; GEST.t0 = S.t; } }
function gestStep(dt) {
  const G = GESTURES[GEST.name], u = G ? (S.t - GEST.t0) / G.dur : 1; if (u >= 1) GEST.name = null;
  const w = GEST.name ? G.f(u, S.t - GEST.t0) : {}, k = Math.min(1, dt * 24), n = GEST.now;
  for (const key of ['a', 'yaw', 'pitch', 'lean', 'x', 'y']) n[key] += ((w[key] || 0) - n[key]) * k;
  n.ant = [0, 1].map((s) => n.ant[s] + ((w.ant?.[s] || 0) - n.ant[s]) * k);
}
// 換表情時順手帶的小動作；同一張臉接著講不重做
const GEST_OF = { smile: 'nod', star: 'bounce', surprise: 'back', shock: 'back', cry: 'sigh', smug: 'tilt', shy: 'tiltL', angry: 'bignod', huff: 'tiltL', sulk: 'back', rage: 'fume', pout: 'tiltL', flat: 'tilt', sleepy: 'doze',
  laugh: 'giggle', happycry: 'nod', holdlaugh: 'giggle', wry: 'tilt', mischief: 'peer', worry: 'peer', confused: 'tiltL', focus: 'perk', guilty: 'lookaround', grudge: 'fume', relief: 'sigh', blank: 'tilt', sad: 'sigh' };

/* ---------- 每一格 ---------- */
const PIV_HEAD = [1026, 515];
const FULL = PET_ONLY && CHT > 1300, waistK = (y) => (FULL ? smooth((y - 722) / 230) : 0);
const seatMap = (X, Y) => camMap(SEAT.x + (X - 1025) * SEAT.z, SEAT.y + (Y - 722) * SEAT.z);
const body = (x, y) => seatMap(...bodyLocal(x, y));
function bodyLocal(x, y) {                                        // 呼吸、左右晃、彈跳
  const hu = S.t - (S.hop ?? -9);
  if (hu < 1) { const k = hu < 0.14 ? -(hu / 0.14) : -Math.cos((hu - 0.14) * 17) * Math.exp(-(hu - 0.14) * 6); const wk = 1 - waistK(y); x = 1025 + (x - 1025) * (1 - 0.09 * k * wk); y = 722 + (y - 722) * (1 + 0.13 * k * wk) - Math.max(0, k) * 26 + (FULL ? Math.max(0, -k) * 16 : 0); }
  const G = GEST.now, le = 1 + G.lean * (1 - waistK(y)); x = 1025 + (x - 1025) * le + G.x * smooth((722 - y) / 200); y = 722 + (y - 722) * le + (G.y + (suitRig() ? RB.dip || 0 : 0)) * smooth((722 - y) / 120);   // 小動作：靠近、移動（腰部以下不動）
  const s = 1 + 0.004 * Math.sin(S.t * 2.1), a = (0.6 * Math.sin(S.t * 1.1) * Math.PI) / 180, dx = x - 1025, dy = y - 722;
  const X = 1025 + (dx * Math.cos(a) + dy * Math.sin(a)) * s + S.sx, Y = 722 + (-dx * Math.sin(a) + dy * Math.cos(a)) * s + 1.5 * Math.sin(S.t * 2.1) + S.sy;
  return [X, Y];                                                 // 坐位、鏡頭（特寫、推近）在 seatMap 套
}
// 換裝：assets 有「名字_造型」的圖就換，沒有就用平常的。姿勢圖連頭帶衣服畫死，沒有該造型的姿勢就改用表情代替，免得演到一半變裝
const POSE_FACE = { think: 'flat', point: 'smug', cheeks: 'shy', peace: 'wink', head: 'shock', detective: 'smug', arms: 'pout', cheer: 'star', pray: 'shy', cool: 'smug', panic: 'shock', wait: 'surprise', hold: 'star', wave: 'smile', clap: 'laugh', tehe: 'holdlaugh', wipe: 'cry', ganba: 'focus' };
// 新聞台服裝：主播台穿主播裝，連線現場換記者裝（拿麥克風）；離開新聞版面自動換回來
// S.newsOwn＝新聞台也穿自己選的衣服（S.outfit），不換主播裝、記者裝；沒選過就照節目流程自動換
// 直播預設穿自己的衣服播新聞（12-27 亞澤：主播裝蓋掉她的帽T，不像她）；試玩台按「主播裝」「記者裝」仍可換
if (window.LAB_LIVE) S.newsOwn = true;
const reporting = () => S.layout === 'news' && S.wear === 'reporter';   // 連線現場（不管穿哪套）
const WEAR_SHIFT = () => (!newsWear() && WEAR[S.outfit]?.shiftX) || 0;   // 白色長毛的圖只畫到右緣，連線時人往右移，切口才不會露出來
const newsWear = () => (S.layout === 'news' && !S.newsOwn && TEX.body_anchor && TEX.body_reporter ? S.wear || 'anchor' : '');
/* ---------- 身體（12-28 第三版）：整張身體 ---------- */
// 平常站著：整張 body 用網格讓肩膀、帽子、袖子各自晃，帽子壓在衣服上的陰影照原畫。
// 舉手：換成整張 wh_<動作>，帽T、肩膀、手臂、胸口一起畫好，手臂動的時候附近的布跟著走；af<L|R>_<動作> 是同一張裡的手與前臂，畫在頭髮前面。
// 每一隻手都是照姿勢原圖或照她自己那隻手重生的，左右手不互相鏡射。沒有這些圖的衣服（A.rig 沒有）照舊用整張姿勢圖。
const suitRig = () => (SUIT() ? { s: S.outfit ? '_' + S.outfit : '' } : null);   // 有做新身體的衣服才會動手；其他衣服照舊用整張姿勢圖
const SP = {};                                                    // 彈簧：[位置, 速度]，f 越大跟得越緊，z 越小越會晃過頭
function spring(name, to, f, z, dt) { const p = SP[name] || (SP[name] = [to, 0]); if (!dt) return p[0]; for (let n = Math.ceil(dt / 0.012), h = dt / n; n > 0; n--) { p[1] += ((to - p[0]) * f * f - 2 * z * f * p[1]) * h; p[0] += p[1] * h; } return p[0]; }
const RB = { t: 0, tw: 0, sh: [0, 0], br: 0, hx: 0, hy: 0, slv: [0, 0], strap: 0, bag: 0, arm: [null, null], talk: 0, beat: 0, side: 1, on: false };
// 聳肩、沉肩：[畫面左肩, 畫面右肩]，正數往上
const SHRUG = { surprise: [7, 7], shock: [10, 10], confused: [9, 3], wry: [6, 6], shy: [7, 7], worry: [4, 4], cry: [5, 5], sad: [-4, -4], guilty: [5, 5], sulk: [4, 4], angry: [3, 3], rage: [6, 6], star: [4, 4], relief: [-4, -4], sleepy: [-5, -5], blank: [-3, -3], smug: [-2, 3], flat: [-3, -3] };
// 手勢：L、R＝畫面左、右的手；use 用哪一張手臂圖；at 整隻平移、th 前臂多轉幾度；f(時間) 回傳要加上去的變化：x、y 手腕移動（手肘跟一半）、th 前臂、hr 手腕。R 的左右方向自動相反
const both = (o) => ({ L: o, R: { ...o } });
const ARMS = {
  wave: { L: { use: 'wave', f: (t) => ({ th: 5 * Math.sin(t * 8.5), hr: 13 * Math.sin(t * 8.5 - 0.7) }) } },
  peace: { R: { use: 'peace', f: (t) => ({ th: 1.6 * Math.sin(t * 3.2), hr: 4 * Math.sin(t * 3.2 - 0.6) }) } },
  point: { R: { use: 'point', f: (t) => ({ y: -5 * Math.abs(Math.sin(t * 5)) }) } },
  idea: { L: { use: 'one', f: (t) => ({ th: 3 * Math.sin(t * 5.2), hr: 4 * Math.sin(t * 5.2 - 0.6) }) } },
  present: { L: { use: 'present', th: 9, f: (t) => ({ th: 2 * Math.sin(t * 2.6), hr: 5 * Math.sin(t * 2.6 - 0.5) }) } },
  thumb: { L: { use: 'thumb', f: (t) => ({ y: -7 * Math.abs(Math.sin(t * 4)) }) } },
  ok: { L: { use: 'okside', f: (t) => ({ th: 2 * Math.sin(t * 3), hr: 3 * Math.sin(t * 3 - 0.5) }) } },
  whisper: { R: { use: 'whisper', f: (t) => ({ hr: 3 * Math.sin(t * 6) }) } },
  think: { R: { use: 'think', f: (t) => ({ hr: 3 * Math.sin(t * 2.4) }) } },
  ganba: { R: { use: 'ganba', f: (t) => ({ y: -9 * Math.max(0, Math.sin(t * 6)), th: 2 * Math.sin(t * 6) }) } },
  cheer: both({ use: 'cheer', f: (t) => ({ y: -11 * Math.abs(Math.sin(t * 6)), th: 2 * Math.sin(t * 6) }) }),
  fluster: both({ use: 'palms', f: (t) => ({ th: 3.5 * Math.sin(t * 19), hr: 8 * Math.sin(t * 19 - 0.8) }) }),
  wait: { L: { use: 'wait', f: (t) => ({ y: -5 * Math.abs(Math.sin(t * 5)), hr: 2 * Math.sin(t * 5) }) } },
  pray: both({ use: 'pray', f: (t) => ({ y: -5 * Math.abs(Math.sin(t * 4)) }) }),
  clap: { L: { use: 'clap', f: (t) => ({ th: -3 + 3 * Math.sin(t * 15), hr: -3 + 3 * Math.sin(t * 15) }) }, R: { use: 'clap', f: (t) => ({ th: -2 + 2 * Math.sin(t * 15), hr: -2 + 2 * Math.sin(t * 15) }) } },
  wipe: { R: { use: 'wipe', f: (t) => ({ th: 1.5 * Math.sin(t * 5), hr: 5 * Math.sin(t * 5) }) } },
};
const ARM_FACE = { fluster: 'shock', idea: 'smug', present: 'smile', pray: 'worry', wait: 'wry', think: 'focus', ganba: 'focus', thumb: 'smile', ok: 'smile', whisper: 'mischief' };   // 沒有另外指定表情時配的臉；其他照 POSE_FACE
// 說話時自己帶手勢：手抬到胸口高度，跟著語氣點；左右輪流，一句最多比一段
const TALK_HAND = { smug: 'one', focus: 'one', angry: 'one', mischief: 'one', star: 'one', rage: 'one' }, TALK_ARM = {};   // 沒列的用放鬆攤開的手
const talkArm = (k, ex, alt) => { const h = TALK_HAND[ex] || (alt ? 'one' : 'talk'); return TALK_ARM[k + h] || (TALK_ARM[k + h] = { use: h, at: [-4, 12], th: -3, talk: true }); };
const MIC_ARM = { cheer: 'ganba', palms: 'talk', pray: null, clap: null }, MIC_DO = {};   // 拿麥克風時，兩手的動作改用另一隻手做；做不到的就不做
const micUp = () => reporting() || S.mic;         // 畫面左邊那隻手已經拿著麥克風（直播連線、GNN 直式片）：只動另一隻，才不會多出一隻手
const armPose = () => (S.pose && ARMS[S.pose] && suitRig() ? ARMS[S.pose] : null);
function bounceNow(dt) {
  const b = RB.arm.some((m) => m?.want) && BOUNCE[S.pose], k = 1 - Math.exp(-dt * 9); if (b) { RB.bw = b[1]; RB.b0 = Math.max(...RB.arm.map((m) => m?.t0 || 0)); }
  RB.ba = (RB.ba || 0) + ((b ? b[0] : 0) - (RB.ba || 0)) * k; return RB.ba < 0.02 ? 0 : RB.ba * (Math.hypot(Math.sin((S.t - RB.b0) * RB.bw), 0.3) - 0.3) / 0.744 * Math.max(...RB.arm.map((m) => m?.up || 0));
}
// 說話時手多半垂著，靠頭、肩膀、身體帶語氣。連續講了一陣子才抬一次手，抬起來就比完一段（換句、換氣不放下），比完歇一會兒；情緒強的那句可以早一點抬；流淚、難過的時候手一直垂著
const GEST_HOLD = [3.4, 4.8], GEST_REST = [16, 28], GEST_EARLY = 9, GEST_GAP = 1.4, GEST_HOT = new Set(['surprise', 'shock', 'star', 'laugh', 'angry', 'rage', 'smug', 'mischief']);
function talkGesture(edge, ex) {                                   // 回傳現在該抬哪隻手（0 畫面左、1 畫面右、-1 都垂著）
  let g = RB.ges; if (!g || S.t < g.last - 0.5) g = RB.ges = { i: -1, side: 1, n: 0, last: -99, run: S.t, until: 0, rest: S.t + rnd(4, 9), T: null };
  if (S.talk) { if (S.t - g.last > GEST_GAP) g.run = S.t; g.last = S.t; }                 // run：這一段話從什麼時候開始（停頓不到 1.4 秒算同一段）
  const no = S.pose || S.noHands || (CD.hold && CD.left > 0) || cosOn()?.fig || (edge && micUp()) || ex === 'cry' || ex === 'sad'; if (S.pose) g.rest = Math.max(g.rest, S.t + 8);                    // 剛比完指定的動作，先歇一下
  if (g.i >= 0) { if (no || S.t > g.until || S.t - g.last > GEST_GAP || (edge && g.i && !micUp())) { g.i = -1; g.rest = Math.max(g.rest, S.t + rnd(...GEST_REST)); } return g.i; }
  if (no || !S.talk || S.t - g.run < 1 || S.t < g.rest - (GEST_HOT.has(ex) ? GEST_EARLY : 0)) return -1;
  g.side = 1 - g.side; g.i = micUp() ? 1 : edge ? 0 : g.side; g.until = S.t + rnd(...GEST_HOLD); g.T = talkArm(g.i ? 'R' : 'L', ex, ++g.n % 3 === 0); return g.i;
}
function rigStep() {
  const gap = S.t - RB.t, dt = gap > 0 && gap < 0.5 ? gap : 0, G = GEST.now; RB.t = S.t; if (gap < 0 || gap > 0.5) { for (const k in SP) delete SP[k]; RB.arm = [null, null]; }
  const a = S.head.a + G.a, talking = S.talk && S.mouth !== 'closed' ? 1 : 0, P = figPose(edgePose(armPose())) || {}, ex = S.expr || POSE_FACE[S.pose];
  RB.br = Math.sin(S.t * 2.1); RB.dip = Math.max(0, ...RB.arm.map((m) => { const n = SUIT(), u = (S.t - (m?.d0 ?? -9)) / (n ? 0.2 : 0.12); return u > 0 && u < 9 ? (n ? 2.5 : 9) * u * u * Math.exp(2 - 2 * u) : 0; })) - bounceNow(dt);   // 抬手、換手、收手：身體先微微下沉，最低的時候換圖，再彈回來
  RB.tw = spring('tw', -a * 0.5 + G.yaw * 0.32 + 1.6 * Math.sin(S.t * 0.8 + 0.6), 6, 0.75, dt);            // 頭往一邊歪，肩膀往另一邊帶
  const quake = S.expr === 'laugh' || S.expr === 'holdlaugh' ? 3 * Math.sin(S.t * 22) : 0, sh = SHRUG[ex] || [0, 0];
  RB.beat = spring('beat', talking * Math.min(1, S.open || 0.5), 9, 0.7, dt);
  RB.sh = [0, 1].map((i) => spring('sh' + i, sh[i] + (P[i ? 'R' : 'L'] ? 6 : 0) + (i ? 1 : -1) * a * 0.22 + RB.beat * 2.4, 11, 0.5, dt) + quake);
  const lift = (RB.sh[0] + RB.sh[1]) / 2;
  RB.hx = spring('hx', RB.tw + G.x * 0.6, 9, 0.22, dt) - (RB.tw + G.x * 0.6); RB.hy = spring('hy', lift + G.y * -0.6 + RB.br * 1.2, 10, 0.2, dt) - (lift + G.y * -0.6);
  RB.slv = [0, 1].map((i) => spring('slv' + i, (P[i ? 'R' : 'L'] ? (i ? 9 : -9) : 0) + RB.tw * 0.5 + RB.sh[i] * (i ? 0.25 : -0.25), 7, 0.28, dt));
  RB.strap = spring('strap', RB.tw * 0.8 + G.x * 0.5, 11, 0.12, dt) - (RB.tw * 0.8 + G.x * 0.5) + 0.5 * Math.sin(S.t * 1.7);
  RB.bag = spring('bag', RB.tw * 0.8 + G.x * 0.5, 7, 0.14, dt) - (RB.tw * 0.8 + G.x * 0.5);
  { const by = lift * -0.9 + RB.dip * 0.5 + G.y * 0.5; RB.bagy = spring('bagy', by, 9, 0.16, dt) - by; RB.hem = spring('hem', RB.tw, 6, 0.2, dt) - RB.tw; }
  // 說話手勢：不搶指定的姿勢；拿著麥克風時只用另一隻手
  const edge = atEdge();   // 直播時她貼著畫面右緣的版面：右手會被切掉，只用左手；左手拿麥克風就不比
  const auto = talkGesture(edge, ex);
  for (const i of [0, 1]) {
    const k = i ? 'R' : 'L', free = !(micUp() && !i), g = i ? -1 : 1, want = (free && (micUp() && MIC_ARM[P[k]?.use] !== undefined ? MIC_ARM[P[k].use] && (MIC_DO[P[k].use] ||= { ...P[k], use: MIC_ARM[P[k].use] }) : P[k])) || (auto === i ? RB.ges.T : null), T = want && armTex(k, want.use) ? want : null, m = RB.arm[i] || (RB.arm[i] = { up: 0, t0: 0, T: null, old: null, k: 1 });
    if (T && m.T !== T) { if (!m.T || m.up < 0.05) { for (const q of ['ex', 'ey', 'wx', 'wy', 'hr']) delete SP[q + i]; m.old = null; m.k = 1; } else if (m.T.use !== T.use) { m.old = m.T; m.k = 0; } if (!m.T || m.up < 0.05 || !m.want || !JOINT[i].has(m.T.use) || !INW[m.T.use] !== !INW[T.use]) m.r0 = S.t; m.t0 = m.d0 = S.t; m.T = T; m.on = false; }
    if (m.want && !T) m.d0 = S.t; m.want = !!T; m.up = clamp(spring('up' + i, T ? 1 : 0, T ? 11 : 10, 1, dt)); if (!T && m.up < 0.03) { if (m.T) m.lt = m.T; m.T = m.old = null; continue; }
    if (!m.T) continue; m.k = Math.min(1, m.k + dt / 0.2); if (m.k >= 1) m.old = null;
    const Q = m.T, J = A.arm[wholeOf(k, Q.use) || Q.use]?.[k] || A.arm.wave.L, D = Q.f ? Q.f(S.t - m.t0) : {}, talk = Q.talk ? RB.beat : 0, ax = g * ((Q.at?.[0] || 0) + (D.x || 0)), ay = (Q.at?.[1] || 0) + (D.y || 0) - talk * 16;
    const a = g * ((Q.th || 0) + (D.th || 0) + talk * 5) * Math.PI / 180, vx = J.W[0] - J.E[0], vy = J.W[1] - J.E[1], up = !!T;
    const E = up ? [J.E[0] + ax * 0.6, J.E[1] + ay * 0.5] : REST[k].E, Wr = up ? [J.E[0] + ax + vx * Math.cos(a) - vy * Math.sin(a), J.E[1] + ay + vx * Math.sin(a) + vy * Math.cos(a)] : REST[k].W;
    if (!m.on) { m.on = true; if (!SP['ex' + i]) for (const [q, v] of [['ex', REST[k].E[0]], ['ey', REST[k].E[1]], ['wx', REST[k].W[0]], ['wy', REST[k].W[1]], ['hr', -g * 16]]) SP[q + i] = [v, 0]; }   // 從垂著的位置開始抬
    if (m.old && m.k < 0.42) { E[0] += (REST[k].E[0] - E[0]) * 0.2; E[1] += (REST[k].E[1] - E[1]) * 0.2; Wr[0] += (REST[k].W[0] - Wr[0]) * 0.3; Wr[1] += (REST[k].W[1] - Wr[1]) * 0.3; }   // 同一隻手換動作：先收一點，走到一半直接換圖，不疊影
    const f = up ? 15 : 12, z = up ? 0.72 : 0.95;
    m.E = [spring('ex' + i, E[0], f, z, dt), spring('ey' + i, E[1], f, z, dt)]; m.W = [spring('wx' + i, Wr[0], f - 1, z, dt), spring('wy' + i, Wr[1], f - 1, z, dt)]; m.hr = spring('hr' + i, up ? (D.hr || 0) * g + (D.th || 0) * 0.5 * g + (Q.talk ? g * 3 * Math.sin((S.t - m.t0) * 5) * (0.4 + 0.6 * talk) : 0) : -g * 14, 13, 0.55, dt);
  }
}
const REST = { L: { E: [796, 806], W: [812, 812] }, R: { E: [1255, 806], W: [1239, 812] } };   // 手放下時：手肘在畫面底下，前臂朝著觀眾縮短，整隻藏在畫面外
const suit_ = () => (S.outfit ? '_' + S.outfit : '');
const wholeOf = (k, use) => (k === 'R' && A.arm?.[use + 'R'] ? use + 'R' : A.arm?.[use]?.[k] ? use : null);   // 舊姿勢圖的手肘、手腕位置
const armTex = (k, use) => SUIT() && JOINT[k === 'R' ? 1 : 0].has(use);
const sway = () => 0;                                              // 背帶跟身體同一張圖
const cap6 = (v, m) => m * Math.tanh(v / m);
function torso(x, y) {                                            // 整個上半身共用：脖子不動，越往肩膀、胸口扭得越多
  const low = smooth((y - 528) / 90), k = (x - 1025) / 190, side = clamp((k + 0.35) / 0.7), up = RB.sh[0] * (1 - side) + RB.sh[1] * side, sho = smooth((Math.abs(x - 1025) - 40) / 110) * smooth((740 - y) / 150);
  const X = x + RB.tw * low * (1.15 - 0.35 * k * k) + (x - 1025) * 0.006 * RB.br * smooth((y - 520) / 60), Y = y - up * sho - RB.br * 1.3 * smooth((730 - y) / 90) * low + k * RB.tw * 0.35 * low * smooth((735 - y) / 60);
  return [X, Y + 6 * smooth((y - CHT + 18) / 18)];                      // 最底邊往下拉一點，身體傾斜時才不會露出切口
}
const chestMove = (x, y) => body(...torso(x, y));
const bodyMove = (x, y) => {                                      // 整張身體一張網格：帽子外圍、兩隻袖子慢半拍，靠近胸口的地方跟著身體
  const p = torso(x, y), i = x > 1025 ? 1 : 0, out = Math.abs(x - 1025), hood = (1 - smooth((y - 548) / 46)) * smooth((Math.hypot((x - 1026) / 1.5, y - 520) - 28) / 70), sl = smooth((out - 125) / 70) * smooth((y - 575) / 130), fl = 0.8 * Math.sin(S.t * 1.9 + x * 0.018) * hood;
  return body(p[0] + cap6(RB.hx, 5) * hood + fl * 0.6 + (cap6(RB.slv[i], 10) + 0.8 * Math.sin(S.t * 1.6 + y * 0.03 + i)) * sl, p[1] - cap6(RB.hy, 5) * hood + cap6(RB.hx, 5) * hood * ((x - 1026) / 260) + fl * 0.7);
};
const segDist = (x, y, a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], t = clamp(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)); return Math.hypot(x - a[0] - t * dx, y - a[1] - t * dy); };
const SKIN = {};                                                  // 每張手臂的網格權重只算一次
function armSkin(name, J, n, mm, at = A.at[name]) {
  if (SKIN[name]) return SKIN[name]; const [x0, y0, w, h] = at, fx = J.W[0] - J.E[0], fy = J.W[1] - J.E[1], L = Math.hypot(fx, fy), ux = J.E[0] - J.S[0], uy = J.E[1] - J.S[1], out = [];
  for (let j = 0; j <= mm; j++) for (let i = 0; i <= n; i++) {
    const x = x0 + (w * i) / n, y = y0 + (h * j) / mm, px = x - J.E[0], py = y - J.E[1], df = Math.min(segDist(x, y, J.E, J.W), segDist(x, y, J.W, J.T)), du = segDist(x, y, J.S, J.E);
    const u = (px * fx + py * fy) / L, v = (-px * fy + py * fx) / L;
    out.push([x, y, Math.max(smooth(0.5 + (du - df) / 60), smooth((u / L - 0.55) / 0.25) * smooth((64 - Math.abs(v)) / 16)), u / L, v, smooth((u - L + 10) / 26), x - J.W[0], y - J.W[1], clamp(((x - J.S[0]) * ux + (y - J.S[1]) * uy) / (ux * ux + uy * uy)), 18 * smooth((y - 655) / 62)]);
  }
  return (SKIN[name] = out);
}
function drawArm(name, J, m, look, alpha, d, stiff) {   // stiff：手還在低處，前臂跟手當一整塊移動，不彎折
  const n = 22, mm = 28, K = armSkin(name, J, n, mm); let q = 0;
  const fx = m.W[0] - m.E[0], fy = m.W[1] - m.E[1], L1 = Math.hypot(fx, fy) || 1, c = fx / L1, s = fy / L1, a0 = Math.atan2(J.W[1] - J.E[1], J.W[0] - J.E[0]), L0 = Math.hypot(J.W[0] - J.E[0], J.W[1] - J.E[1]), r = L1 / L0;
  const hs = 0.62 + 0.38 * smooth(r * 1.15), hr = Math.atan2(fy, fx) - a0 + (m.hr * Math.PI) / 180, hc = Math.cos(hr) * hs, hn = Math.sin(hr) * hs, dx = m.E[0] - J.E[0], dy = m.E[1] - J.E[1];
  draw(TEX[name], A.at[name], { n, m: mm, alpha, ...look, move: () => {
    const [x, y, wf, u, v, wh, hx, hy, t, sink] = K[q++], ax = m.E[0] + c * u * L1 - s * v, ay = m.E[1] + s * u * L1 + c * v, bx = m.W[0] + hx * hc - hy * hn, by = m.W[1] + hx * hn + hy * hc;
    if (stiff) return body(bx + d[0], by + d[1] + sink);
    const gx = ax + (bx - ax) * wh, gy = ay + (by - ay) * wh, px = x + dx * t, py = y + dy * t; const P = body(px + (gx - px) * wf + d[0], py + (gy - py) * wf + d[1] + sink); return P[0] > EDGE ? [EDGE + 82 * Math.tanh((P[0] - EDGE) / 82), P[1]] : P;
  } });
}
const EDGE = CW - 90;   // 畫布沒加寬的地方，袖子過了這條線就收住，不會被切成直邊
// 沒有「手浮在垂著的袖子前面」這種過場：起手第二格就換成整張舉手的身體，手臂從低一點、彎一點的位置彈上來；收手先往下帶，再換回垂手。每一格都只有兩隻手、袖子都連著肩膀（12-28 亞澤：連接有問題）
const raised = (i) => { const m = RB.arm[i]; return m?.T && m.up > (JOINT[i].has(m.T.use) && SUIT() ? 0 : m.want ? 0.28 : 0.62) ? 1 : 0; };
// 舉手時的身體：帽T、肩膀、手臂、胸口是同一張畫、同一張網格，手臂帶動附近的布，沒有第二張圖可以錯開（12-28 亞澤：連接處有斷層）
const armNow = (i) => { const m = RB.arm[i]; if (!m?.T || !m.E) return null; const Q = m.old && m.k < 0.42 ? m.old : m.T, k = i ? 'R' : 'L', w = wholeOf(k, Q.use) || (SUIT() ? 'wave' : null); return w ? { i, k, w, J: A.arm[w][k] || A.arm.wave.L, m } : null; };
const armsUp = () => {
  if (SUIT()) { const v = [0, 1].map((i) => (raised(i) ? armNow(i) : null)).filter(Boolean); if (v.every(jointWave)) return v; }
  let a = [0, 1].map((i) => (raised(i) ? armNow(i) : null)); const n = [0, 1].map(armNow), two = (q) => q && A.arm[q.w].L && A.arm[q.w].R;
  a = a.map((q, i) => (two(q) && n[1 - i]?.w !== q.w ? null : q)); const [l, r] = a;      // 兩手的圖要兩隻手都在做同一個動作
  if (two(l) || two(r)) { if (!l || !r || l.w === r.w) return n; return two(l) ? [r] : [l]; }
  return l && r ? [l.m.t0 > r.m.t0 ? l : r] : a.filter(Boolean);                       // 左右手接著換：只畫後來的那一隻，不會多出一隻手
};
// 手的動作只動手掌：繞著手腕轉。帽子、背帶、胸口、身體側邊、袖子只跟 bodyMove 走，手的位移對它們是 0（12-28 亞澤：手的動作把身體拉扭曲了）
const HAND_STILL = new Set(['wait', 'point', 'think', 'whisper', 'pray', 'clap']);   // 跟 body_rig.py 的 STILL 一樣
function handMove(q) {
  const { J, m, w } = q; if (HAND_STILL.has(w) || S.handOff) return bodyMove;
  const a = 0.3 * Math.tanh((m.hr * Math.PI) / 180 / 0.3), c = Math.cos(a), s = Math.sin(a), vx = J.T[0] - J.W[0], vy = J.T[1] - J.W[1], L = Math.hypot(vx, vy);
  return (x, y) => { const dx = x - J.W[0], dy = y - J.W[1], k = smooth((dx * vx + dy * vy) / L / 50); return bodyMove(x + (dx * c - dy * s - dx) * k, y + (dx * s + dy * c - dy) * k); };
}
const WAVE = { 
  u: [[0, 0], [4, 4], [7, 9], [9, 14], [11, 20], [13, 25], [15, 28], [18, 26], [22, 24]],
  f: [[0, -167], [2, -139], [3, -114], [4, -97], [5, -80], [6, -61], [7, -42], [8, -26], [9, -14], [10, -4], [11, 4], [12, 11], [13, 17], [14, 21], [15, 22], [16, 21], [18, 15], [20, 7], [22, 1]],
  du: [[0, 24], [2, 22.9], [4, 19.8], [6, 15.6], [8, 10.8], [10, 6.2], [12, 2.5], [14, 0.3], [15, 0]], df: [[0, 8], [2, 3], [4, -6], [6, -18], [8, -31], [10, -50], [11, -65], [12, -80], [13, -97], [15, -126], [18, -167]], tu: [[0,0],[0.05,0.41],[0.1,0.93],[0.15,1.56],[0.2,2.33],[0.25,3.1],[0.3,4.53],[0.35,5.98],[0.4,7.35],[0.45,8.94],[0.5,10.86],[0.55,12.68],[0.6,13.82],[0.65,15.2],[0.7,16.4],[0.75,17.6]], td: [[0,0],[0.053,1.0],[0.106,2.5],[0.159,4.6],[0.211,7.3],[0.264,9.75],[0.317,11.65],[0.37,13.2],[0.423,14.6],[0.476,15.65],[0.529,16.3],[0.581,16.83],[0.634,17.3],[0.687,17.7],[0.74,18]] };
const track = (K, x) => { let i = 0; while (i < K.length - 2 && x > K[i + 1][0]) i++; const v = (j) => K[Math.max(0, Math.min(K.length - 1, j))], a = v(i), b = v(i + 1), k = clamp((x - a[0]) / (b[0] - a[0])), s = (p, q) => (q[1] - p[1]) / Math.max(1e-6, q[0] - p[0]), h = b[0] - a[0], m0 = i ? s(v(i - 1), b) * h : 0, m1 = i < K.length - 2 ? s(a, v(i + 2)) * h : 0, k2 = k * k, k3 = k2 * k; return a[1] * (2 * k3 - 3 * k2 + 1) + m0 * (k3 - 2 * k2 + k) + b[1] * (3 * k2 - 2 * k3) + m1 * (k3 - k2); };
const JOINT = [new Set(['wave', 'one', 'thumb', 'okside', 'talk', 'cheer', 'palms', 'present', 'wait', 'pray', 'clap', 'peace', 'ganba']), new Set(['one', 'talk', 'ganba', 'peace', 'cheer', 'palms', 'point', 'think', 'whisper', 'wipe', 'pray', 'clap'])];    // 冬黑左右手：上臂、袖子共用，只換手形
const HOLD = {                                                     // 舉好以後的動作：f 小手臂角度、u 上臂多抬一點、h 手腕
  wave: (t) => ({ f: 10 + 8 * Math.sin((t - 0.86) * -7.2) }),
  one: (t) => ({ f: 8 + 3 * Math.sin(t * 4.4), u: 1.5 * Math.max(0, Math.sin(t * 4.4)) ** 2, h: 3 * Math.sin(t * 4.4 - 0.8) }),
  thumb: (t) => { const p = Math.sin(t * 3.6) ** 2; return { f: 8 - 3 * p, u: 3 * p, h: 5 * p }; },
  okside: (t) => ({ f: 8 + 3 * Math.sin(t * 3), h: 4 * Math.sin(t * 3 - 0.8) }),
  ganba: (t) => { const p = Math.max(0, Math.sin(t * 6)) ** 2; return { f: 10 - 6 * p, u: 4 * p, h: -4 * p }; },
  cheer: (t) => { const p = Math.sin(t * 6) ** 2; return { f: 8 - 4 * p, u: 4 * p, h: -4 * p }; },
  palms: (t) => ({ f: 9 + 5 * Math.sin(t * 17), h: 7 * Math.sin(t * 17 - 0.9) }),
  peace: (t) => ({ f: 8 + 3 * Math.sin(t * 3.2), h: 5 * Math.sin(t * 3.2 - 0.7) }),
  talk: (t) => ({ f: 8 + 2.5 * Math.sin(t * 2.3) - 5 * RB.beat, h: 5 * RB.beat + 3 * Math.sin(t * 2.3 - 0.8) }),
  point: (t) => { const p = Math.sin(t * 5) ** 2; return { f: 30 + 3 * p, u: 2, l: -0.18 - 0.1 * p, z: 1 + 0.06 * p, h: -4 }; },
  think: (t) => ({ f: 44, u: 2, l: 0.12, h: 3 * Math.sin(t * 2.4) }),
  whisper: (t) => ({ f: 40, u: 2, l: 0.2, h: -6 + 2 * Math.sin(t * 6) }),
  wipe: (t) => ({ f: 30, u: 14, l: 0.1, h: 5 * Math.sin(t * 5) }),
  present: (t) => ({ f: -30 + 2 * Math.sin(t * 2.6), u: 24, l: 0.15, h: 5 * Math.sin(t * 2.6 - 0.5) }),
  wait: (t) => { const p = Math.sin(t * 5) ** 2; return { f: 12, u: 18, l: -0.16 - 0.08 * p, z: 1 + 0.07 * p, h: 2 * Math.sin(t * 5) }; },
  pray: () => ({}),
  clap: () => ({}) };
const MV = { point: { a: 0.4, b: 0.34, x: 0.08 }, think: { a: 0.36, b: 0.4, x: 0.14 }, whisper: { a: 0.36, b: 0.4, x: 0.14 }, wipe: { a: 0.36, b: 0.4, x: 0.12 }, present: { a: 0.2, b: 0.3, x: 0, s: 0.5, ub: 0.45 }, wait: { a: 0.5, b: 0.3, x: 0 }, pray: { x: 0 }, clap: { x: 0 } }, MV0 = { a: 0.66, b: 0.24, x: 0 }, mvOf = (m) => MV[(m?.T || m?.lt)?.use] || MV0;
const WORD = { wave: '^_^', one: '!!', okside: 'OK', thumb: 'GG', talk: 'bars', ganba: 'GO', cheer: 'YAY', palms: '?!', peace: '♥♥', point: 'AHA', think: '...', whisper: 'SHH', wipe: 'T_T', present: '<<<', wait: 'STOP', pray: 'PLZ', clap: '♪♪' };   // 袖口像素排什麼；S.cuff 可以蓋過
function waveNow(m) {                                              // 每格算一次；換手勢、放下途中又抬起時，從現在的角度接過去
  if (m.w && m.wt === S.t) return m.w; const n = wavePure(m), key = (m.r0 || 0) + '|' + m.want + '|' + (m.T || m.lt)?.use;
  if (m.w && S.t - m.wt > 0 && S.t - m.wt < 0.3 && m.key !== key) m.off = { t: S.t, u: m.w.u - n.u, f: m.w.f - n.f, h: m.w.h - n.h, lu: (m.w.lu || 0) - (n.lu || 0), go: (m.w.go || 0) - (n.go || 0), l: m.w.l - n.l, o: m.w.o - n.o, z: m.w.z - n.z, k: (m.w.k || 0) - (n.k || 0), b: (m.w.b || 0) - (n.b || 0) }; else if (!(S.t - m.wt < 0.3)) m.off = null;
  if (m.off) { const c = 1 - smooth((S.t - m.off.t) / (0.3 + 0.2 * clamp((Math.abs(m.off.f) - 60) / 120)));      // 小手臂要轉的角度越大，給的時間越長（0.3～0.5 秒）
  const cu = 1 - inEase((S.t - m.off.t) / 0.5); n.u += m.off.u * cu; n.lu = (n.lu || 0) + m.off.lu * cu; n.go = (n.go || 0) + m.off.go * cu; n.f += m.off.f * c; n.h += m.off.h * c; n.l += m.off.l * c; n.o += m.off.o * c; n.z += m.off.z * c; n.k = (n.k || 0) + m.off.k * c; n.b = (n.b || 0) + m.off.b * c; }
  m.key = key; m.wt = S.t; return (m.w = n);
}
const upT = (t) => (t < 0.75 ? track(WAVE.tu, t) / 24 : t - 0.0167), dnT = (d) => (d < 0 ? -1 : d < 0.74 ? track(WAVE.td, d) / 28 : 1), DN = 0.76;   // 實際秒數 → 動作進度
// 直接往內彎的手勢（拍手、拜託）：小手臂從垂手往身體前面轉上來，不走往外舉的路。INUP、INDN＝抬手、放下各幾秒。UPU、UPD＝其他手勢的上臂抬起、放下各幾秒；ULAG＝suitState 的平滑器會慢幾秒，先提早
const INW = { pray: 1, clap: 1 }, INUP = 0.62, INDN = 0.58, UPU = 0.74, UPD = 0.64, ULAG = 0.066, inEase = (v) => { const q = clamp(v); return q * q * q * (q * (q * 6 - 15) + 10); };
function inPure(m, use) {
  const t = Math.max(0, S.t - (m.r0 ?? m.t0)), d = m.want ? -1 : Math.max(0, S.t - m.d0), H = HOLD[use](t), at = (t, d) => inEase((t - 0.03) / INUP) * (d < 0 ? 1 : 1 - inEase(d / INDN)), k = at(t, d), lag = (k - at(Math.max(0, t - 0.06), d < 0 ? -1 : Math.max(0, d - 0.06))) * 75;
  return { u: 0, f: -167, k, b: (H.b || 0) * k, on: smooth((k - 0.5) / 0.5), l: (H.l || 0) * k, o: 0, z: 1, tip: 0, h: Math.max(-16, Math.min(16, lag)), hand: '' };
}
function wavePure(m) {
  if (cosOn()?.fig) return figWave(m);      // 定裝照身體：握著劍抬手，時間表在 figGo
  const iu = (m.T || m.lt)?.use; if (INW[iu]) return inPure(m, iu);
  const G = WAVE, at = (t, d) => {
    const V = mvOf(m), nw = V !== MV0, x = t * 24, H = (HOLD[(m.T || m.lt)?.use] || HOLD.wave)(t), on = smooth((t - V.a) / V.b); const ou = V.ub ? smooth((t - V.a) / V.ub) : on; let u = nw ? track(G.u, x) * (1 - ou) + H.u * ou : track(G.u, x) + on * (H.u || 0), f = track(G.f, x) * (1 - on) + H.f * on, k = on;
    if (d >= 0) { const y = dnT(Math.max(0, d - V.x)) * 28, w = smooth(y / 5); u = u * (1 - w) + (nw ? Math.min(Math.max(10, H.u), track(G.du, y)) : track(G.du, y)) * w; f = nw ? track(G.df, y) + (f - 8) * (1 - smooth(d / (V.s || V.x + 0.2))) : f * (1 - w) + track(G.df, y) * w; k *= 1 - smooth(d / (V.x + 0.12)); }
    return [u, f, k, H]; };
  const use = (m.T || m.lt)?.use || 'wave', t0 = Math.max(0, S.t - (m.r0 ?? m.t0)), t = upT(t0), d = m.want ? -1 : Math.max(0, S.t - m.d0), dd = d < 0 ? -1 : Math.max(0, d - mvOf(m).x), [u_, f, on, H] = at(t, d), g = at(upT(Math.max(0, t0 - 0.06)), d < 0 ? -1 : Math.max(0, d - 0.06))[1], go = inEase((t0 + ULAG) / UPU) * (d < 0 ? 1 : 1 - inEase((d + ULAG) / UPD)), u = (mvOf(m) !== MV0 ? H.u : 24 + (H.u || 0) * smooth((t - 0.5) / 0.5)) * go, lu = Math.max(mvOf(m) !== MV0 ? H.u / 24 : 1, 0.92 * clamp((H.f + 167) / 175)) * go;      // 上臂只走一段慢→快→慢，直接滑到這個手勢的位置。以前跟著小手臂的時間表：抬過頭再彈回來、放下一格就全速，比一和想一想還先抬高再縮回去，看起來在抖（12-29 亞澤指出）。lu＝上臂各段的長度從垂手換到這個手勢幾成，走同一條曲線；以前看小手臂當下的角度，小手臂衝過頭彈回來，上臂也跟著頓一下。go＝抬到幾成，上臂的顏色跟著它慢慢換深淺
  const soft = S.armDeg != null || use !== 'wave' ? 0 : smooth((t - 0.6) / 0.3) * (d < 0 ? 1 : 1 - smooth(d / 0.2)), ph = (t - 0.86) * -7.2; return { u, lu, go, on, l: (H.l || 0) * on, o: (H.o || 0) * on, z: 1 + ((H.z || 1) - 1) * on, tip: soft * 6 * Math.sin(ph + 1.7), f: S.armDeg ?? f, h: S.armDeg != null ? 0 : Math.max(-20, Math.min(18, (g - f) * 0.55)) + soft * 8 * Math.sin(ph + 0.9) + (use === 'wave' ? 0 : (HOLD[use](t).h || 0) * smooth((t - 0.6) / 0.3) * (d < 0 ? 1 : 1 - smooth(d / 0.2))), hand: m.old && m.k > 0.2 && m.k < 0.7 ? 'E' : d < 0 ? (t < 0.31 ? 'B' : t < 0.39 ? 'D' : t < 0.49 ? 'E' : '') : dd < 0.08 ? '' : dd < 0.15 ? 'E' : dd < 0.22 ? 'F' : 'G' };
}
const armTurn = (x, y, c, a) => { const s = Math.sin(a), k = Math.cos(a), dx = x - c[0], dy = y - c[1]; return [c[0] + dx * k - dy * s, c[1] + dx * s + dy * k]; };
const GLYPH = { '.': ['.', '.', '.', '.', 'X'], S: ['XXX', 'X..', 'XXX', '..X', 'XXX'], T: ['XXX', '.X.', '.X.', '.X.', '.X.'], P: ['XXX', 'X.X', 'XXX', 'X..', 'X..'], L: ['X..', 'X..', 'X..', 'X..', 'XXX'], Z: ['XXX', '..X', '.X.', 'X..', 'XXX'], '<': ['..XX', '.XX.', 'XX..', '.XX.', '..XX'], '♪': ['..XX', '..X.', '..X.', 'XXX.', 'XX..'], '^': ['..X..', '.XXX.', 'XX.XX', 'X...X', '.....'], _: ['...', '...', '...', '...', 'XXX'], H: ['X.X', 'X.X', 'XXX', 'X.X', 'X.X'], I: ['XXX', '.X.', '.X.', '.X.', 'XXX'], B: ['XX.', 'X.X', 'XX.', 'X.X', 'XX.'], Y: ['X.X', 'X.X', '.X.', '.X.', '.X.'], E: ['XXX', 'X..', 'XX.', 'X..', 'XXX'], G: ['XXX', 'X..', 'X.X', 'X.X', 'XXX'], K: ['X.X', 'X.X', 'XX.', 'X.X', 'X.X'], 4: ['X.X', 'X.X', 'XXX', '..X', '..X'], O: ['.XX.', 'X..X', 'X..X', 'X..X', '.XX.'], '?': ['XXX', '..X', '.XX', '...', '.X.'], A: ['.X.', 'X.X', 'XXX', 'X.X', 'X.X'], '♥': ['.X.X.', 'XXXXX', 'XXXXX', '.XXX.', '..X..'], '!': ['XX.', 'XX.', 'XX.', '...', 'XX.'] };
// ===== 冬黑第二十版（12-28）：照設定圖拆層。沒舉手＝設定圖沒舉手的樣子，舉手＝設定圖舉手的樣子 =====
// 一隻手臂是一張網格：19 條橫線（有兩道平行條紋的衣服 21 條）從肩膀排到袖口，兩端的形狀直接取自設定圖，中間每一段各自轉過去。右手＝左手鏡射，左右一定對稱
const SUT = window.LAB_TEST || {};                                  // 量測用：still 停掉搖晃、nohead 不畫頭
const sx = (n) => 'suit_' + n + '_' + (S.outfit || 'plain');            // 素材名：suit_部件_衣服，每套衣服同一套程式
const SUIT_M = { o: '', l: '', n: '', w: '', v: null };             // 每個網格點都會問一次，條件沒變就直接用上次的答案
const SUIT = () => {
  const o = S.outfit || 'plain', M = SUIT_M; if (M.o === o && M.l === S.layout && M.n === S.newsOwn && M.w === S.wear) return M.v;
  const ok = TEX[sx('body')], v = A.suit?.[o] && ok && !newsWear() ? A.suit[o] : null; if (ok || !A.suit?.[o]) { M.o = o; M.l = S.layout; M.n = S.newsOwn; M.w = S.wear; M.v = v; } return v;
};
const SU = { t: -9, side: [0, 0], arm: [0, 1].map((i) => ({ i, u: 0, f: -167, k: 0, b: 0, h: 0, tip: 0, len: 0, out: 0, big: 1, on: 0, up: 0, w: 0, hand: 'rest', q: null })) };
const TB = {};
function suitForget() {                                            // 畫布重建時（lab.js 的 glForget）叫：留著用的貼圖、格子、小畫布都丟掉，下一格重做
  TB.Q = SU.Q = null; SOFTSQ = GLOWSQ = HALOSQ = null; HEARTT.length = 0; CORD.c = CORD.t = undefined; for (const k of ['wc', 'wt', 'wk', 'cc', 'ct', 'ck', 'lc', 'lx', 'lk', 'lt']) SU[k] = undefined;
}
function tubeInit(Q) {                                             // 兩種姿勢換成「中心線角度＋每條橫線的方向＋橫線上的位置」，才能轉而不是平移
  if (TB.Q === Q) return TB; TB.G = null; const { R, C } = Q, near = (a, b) => a + Math.round((b - a) / 6.283185) * 6.283185; TB.Q = Q;
  const frame = (P) => {
    const F = { S: [], psi: [], phi: [], L: [], o: new Float32Array(R * C * 2) }, at = (r, c) => [P[(r * C + c) * 2], P[(r * C + c) * 2 + 1]];
    for (let r = 0; r < R; r++) { const a = at(r, 1), b = at(r, C - 2), q = Math.atan2(b[1] - a[1], b[0] - a[0]); F.S.push([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]); F.psi.push(r ? near(q, F.psi[r - 1]) : q); }
    for (let r = 0; r < R - 1; r++) { const dx = F.S[r + 1][0] - F.S[r][0], dy = F.S[r + 1][1] - F.S[r][1], q = Math.atan2(dy, dx); F.phi.push(r ? near(q, F.phi[r - 1]) : q); F.L.push(Math.hypot(dx, dy)); }
    for (let r = 0; r < R; r++) { const c = Math.cos(F.psi[r]), s = Math.sin(F.psi[r]); for (let k = 0; k < C; k++) { const p = at(r, k), x = p[0] - F.S[r][0], y = p[1] - F.S[r][1]; F.o[(r * C + k) * 2] = x * c + y * s; F.o[(r * C + k) * 2 + 1] = -x * s + y * c; } }
    return F; };
  TB.A = frame(Q.PA); TB.B = frame(Q.PB); TB.C = frame(Q.PC || Q.PB); TB.E = Q.PE ? frame(Q.PE) : TB.B; TB.row = Object.fromEntries(Q.keys.map((k, i) => [k, i])); TB.D = Q.uvO ? openGap(TB, R, C) : null; TB.nr = (R - 1) * 4 + 1; TB.nc = (C - 1) * 2 + 1;
  const cr = (t) => [(-t + 2 * t * t - t * t * t) / 2, (2 - 5 * t * t + 3 * t * t * t) / 2, (t + 4 * t * t - 3 * t * t * t) / 2, (-t * t + t * t * t) / 2];
  const ws = (n, s) => Array.from({ length: (n - 1) * s + 1 }, (_, i) => { const q = Math.min(n - 2, Math.floor(i / s)); return [q, cr(i / s - q)]; }); TB.wr = ws(R, 4); TB.wc = ws(C, 2); TB.tmp = new Float32Array(TB.nr * C * 2);
  const ix = []; for (let j = 0; j < TB.nr - 1; j++) for (let i = 0; i < TB.nc - 1; i++) { const a = j * TB.nc + i, b = a + TB.nc; ix.push(a, a + 1, b, a + 1, b + 1, b); }
  TB.idx = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, TB.idx); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.STATIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ibuf); TB.pos = gl.createBuffer();
  for (const k of ['uvA', 'uvU', 'uvF', 'uvE', 'uvO']) if (Q[k]) { TB[k] = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, TB[k]); gl.bufferData(gl.ARRAY_BUFFER, tubeSub(Float32Array.from(Q[k])), gl.STATIC_DRAW); }
  if (Q.vc) { const u = new Float32Array(TB.nr * TB.nc * 2); Q.vc.forEach((v, i) => Q.uc.forEach((x, j) => { u[(i * TB.nc + j) * 2] = x; u[(i * TB.nc + j) * 2 + 1] = v; })); TB.uvC = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, TB.uvC); gl.bufferData(gl.ARRAY_BUFFER, u, gl.STATIC_DRAW); }   // 拍手那張：攤平的格子（clapart.py）
  gl.bindBuffer(gl.ARRAY_BUFFER, buf); const m = Q.hand.MA, d = m[0][0] * m[1][1] - m[0][1] * m[1][0], o = TB.A.S[TB.row.rim], x = o[0] - m[0][2], y = o[1] - m[1][2]; TB.restW = [(x * m[1][1] - y * m[0][1]) / d, (y * m[0][0] - x * m[1][0]) / d]; return TB;
}
const F_OPEN = -31;                                                // 小手臂往外打開（介紹）停在幾度：這時整隻袖子剛好是打開那張設定圖
function openGap(T, R, C) {                                        // 整隻袖子都照打開那張的衣服（冬裝）：b1d 以下每條橫線，設定圖的方向、間距、寬度，比「垂手到舉手照比例排」多了多少
  const i1 = T.row.b1d, i2 = T.row.b2p, w0 = (F_OPEN + 167) / 175, G = (r) => 1 + (w0 - 1) * clamp((r - i1) / (i2 - i1)), d = (k, i, w) => T.E[k][i] - T.A[k][i] - (T.B[k][i] - T.A[k][i]) * w, near = (v) => v - Math.round(v / 6.283185) * 6.283185, D = { psi: [], phi: [], L: [], o: new Float32Array(R * C * 2) };
  for (let r = 0; r < R; r++) { D.psi.push(near(d('psi', r, G(r)))); if (r < R - 1) { D.phi.push(near(d('phi', r, G(r + 0.5)))); D.L.push(d('L', r, G(r + 0.5))); } for (let k = r * C * 2; k < (r + 1) * C * 2; k++) D.o[k] = d('o', k, G(r)); } return D;
}
function tubeSub(P, out = new Float32Array(TB.nr * TB.nc * 2)) {   // 格點細分成平滑的曲面
  const { R, C } = TB.Q, T = TB.tmp, w2 = C * 2, n2 = TB.nc * 2;
  TB.wr.forEach(([q, w], i) => { for (let c = 0; c < w2; c++) { const p1 = P[q * w2 + c], p2 = P[(q + 1) * w2 + c], p0 = q > 0 ? P[(q - 1) * w2 + c] : 2 * p1 - p2, p3 = q < R - 2 ? P[(q + 2) * w2 + c] : 2 * p2 - p1; T[i * w2 + c] = w[0] * p0 + w[1] * p1 + w[2] * p2 + w[3] * p3; } });
  for (let i = 0; i < TB.nr; i++) TB.wc.forEach(([q, w], j) => { for (let k = 0; k < 2; k++) { const b = i * w2 + k, p1 = T[b + q * 2], p2 = T[b + q * 2 + 2], p0 = q > 0 ? T[b + q * 2 - 2] : 2 * p1 - p2, p3 = q < C - 2 ? T[b + q * 2 + 4] : 2 * p2 - p1; out[i * n2 + j * 2 + k] = w[0] * p0 + w[1] * p1 + w[2] * p2 + w[3] * p3; } });
  return out;
}
function tubeDraw(name, s, uv, r0, r1, look, alpha = 1, cut = 0) {   // 畫第 r0～r1 條橫線之間；cut＝外側那邊少畫幾小格
  if (alpha < 0.004 || !TEX[name] || SUT.skip?.includes(name.split('_')[1])) return; const q = (TB.nc - 1) * 6, t = look.tint || [1, 1, 1], a = look.add || [0, 0, 0];
  gl.blendFunc(look.atop ? gl.DST_ALPHA : gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.bindTexture(gl.TEXTURE_2D, TEX[name]);      // atop：只畫在已經有畫的地方（影子不會落到背景上）
  gl.bindBuffer(gl.ARRAY_BUFFER, TB.pos); gl.bufferData(gl.ARRAY_BUFFER, s.V, gl.STREAM_DRAW); gl.vertexAttribPointer(aP, 2, gl.FLOAT, false, 0, 0); gl.bindBuffer(gl.ARRAY_BUFFER, TB[uv]); gl.vertexAttribPointer(aU, 2, gl.FLOAT, false, 0, 0); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, TB.idx);
  gl.uniform4f(uT, t[0], t[1], t[2], alpha * (look.alpha ?? 1)); gl.uniform3f(uA, a[0], a[1], a[2]); gl.uniform1f(uS, SUT.rough ? 0 : 1); if (cut) for (let j = Math.round(r0 * 4); j < r1 * 4; j++) gl.drawElements(gl.TRIANGLES, q - cut * 6, gl.UNSIGNED_SHORT, (j * q + cut * 6) * 2); else gl.drawElements(gl.TRIANGLES, Math.round((r1 - r0) * 4) * q, gl.UNSIGNED_SHORT, Math.round(r0 * 4) * q * 2);
  gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ibuf);
}
function tubeAt(s, r, c) {                                         // 袖子上某一點現在在畫面哪裡
  const y = clamp(r * 4, 0, TB.nr - 1.001), x = clamp(c * 2, 0, TB.nc - 1.001), j = Math.floor(y), i = Math.floor(x), a = y - j, b = x - i, V = s.V, g = (k) => { const o = (j * TB.nc + i) * 2 + k, d = TB.nc * 2; return (1 - a) * ((1 - b) * V[o] + b * V[o + 2]) + a * ((1 - b) * V[o + d] + b * V[o + d + 2]); }; return [g(0), g(1)];
}
const tubeAx = (s, r, c) => { const p = tubeAt(s, r, c - 0.6), q = tubeAt(s, r, c + 0.6); return Math.atan2(q[1] - p[1], q[0] - p[0]); };
// 整件衣服（帽子、身體、口袋、下襬）一張網格：帽子慢半拍、下襬慢半拍；舉手那一側的腰身照設定圖再出去一點
const suitMove = (x, y) => (SUT.still ? suitLocal(x, y) : seatMap(...suitLocal(x, y)));
function suitLocal(x, y) {
  const D = SUIT().side, i = x > D.cx ? 1 : 0, r = Math.abs(x - D.cx), g = SU.side[i];
  if (g > 0.002 && r > 136 && y > D.y[0]) { let k = 0; while (k < D.y.length - 2 && y > D.y[k + 1]) k++; const d = D.d[k] + (D.d[k + 1] - D.d[k]) * clamp((y - D.y[k]) / (D.y[k + 1] - D.y[k])); x += (i ? 1 : -1) * d * g * smooth((r - 136) / 40); }
  if (SUT.still) return [x, y];
  const p = torso(x, y), dx = Math.abs(x - 1031), edge = 597 - 0.0017 * Math.min(dx, 140) ** 2 + 50 * smooth((dx - 138) / 16), hood = smooth((edge + 2 - y) / 40) * smooth((Math.hypot((x - 1026) / 1.5, y - 520) - 28) / 70), fl = 0.8 * Math.sin(S.t * 1.9 + x * 0.018) * hood, hx = cap6(RB.hx, 5), low = smooth((y - 740) / ((SUIT().hem || 1110) - 740));
  return bodyLocal(p[0] + hx * hood + fl * 0.6 + low * (cap6(RB.hem || 0, 7) - RB.tw * 0.45 + 0.9 * Math.sin(S.t * 1.5 + x * 0.012)), p[1] - cap6(RB.hy, 5) * hood + hx * hood * ((x - 1026) / 260) + fl * 0.7 + low * 0.7 * Math.sin(S.t * 1.5 + 0.8 + x * 0.02));
}
// k＝往胸前彎：拍手、拜託時手肘直接往內彎到設定圖拍手的樣子（第三組格點 PC），布從頭到尾是垂手那張圖。照往外舉的路繞過去，手肘會捲成一團（12-28 亞澤退過）
const ELB = ['b1d', 'b2p'];                                       // b＝為了讓兩掌碰到，手肘再多彎幾度；從第幾條橫線彎到第幾條
// tau＝這個手勢停住時手臂是哪一種擺法：0＝往外打開（介紹），1＝舉起來。上臂從垂手直接滑到那個位置，一路只有一個目標。以前是看小手臂當下轉到幾度來決定，抬手時小手臂掃過「打開」的角度，上臂就跟著跑過去又跑回來，看起來在抖（12-29 亞澤指出）
const tauOf = (f) => smooth((f + 20) / 18), TAU = {}, tauFor = (u) => (TAU[u] ??= ((f) => (f == null ? -1 : tauOf(f)))(HOLD[u]?.(0).f));
function armRows(s, T, Q, bare) {                                       // 照上臂角度 u、小手臂角度 f、往胸前 k 排出每一條橫線
  const { R, C } = Q, i1 = T.row.b1d, i2 = T.row.b2p, mix = (x, y, w) => x + (y - x) * w, A_ = T.A, B_ = T.B, C_ = T.C, P = s.P || (s.P = new Float32Array(R * C * 2)), slv = SUT.still || s.calm ? 0 : cap6(RB.slv[s.i], 8) + 1.2 * Math.sin(S.t * 1.6 + s.i * 1.3); s.w = clamp((s.f + 167) / 175); const kk = (s.k = clamp(s.k || 0)), E_ = T.E, ev = 1 - smooth((s.f + 31) / 37), eu = 1 - s.tau, eb = (b, e, on) => (on && eu ? b + (e - b) * eu : b), D_ = T.D, ek = D_ ? ev * smooth((s.f + 150) / 100) * (1 - kk) : 0, len = D_ ? s.len * (1 - ek) : s.len, m3 = (a, b, c, w) => { const v = a + (b - a) * w; return kk ? v + (c - v) * kk : v; };
  const be = ((s.b || 0) * Math.PI) / 180, gi = (r) => clamp((r - T.row[ELB[0]]) / (T.row[ELB[1]] - T.row[ELB[0]])), mid = 0.24 * Math.sin(Math.PI * clamp(s.w / 0.78)) ** 1.5 + 0.52 * Math.sin(Math.PI * kk) ** 1.3;   // 半路上小手臂朝著鏡頭，看起來比較短；往胸前轉的時候兩手才不會在肚子前面交叉
  const over = Math.max(0, s.f - 8) * 0.0159, lift = (Math.max(0, s.u / 24 - 1) + Math.min(0, s.u / 24)) * 0.42, sw = (s.i ? 1 : -1) * slv * 0.0021 * (1 - 0.7 * Math.max(s.up, kk)), th = (r, g) => (lift + sw) * smooth(r / 4) + over * g - be * gi(r); let x = m3(A_.S[0][0], eb(B_.S[0][0], E_.S[0][0], 1), C_.S[0][0], s.up), y = m3(A_.S[0][1], eb(B_.S[0][1], E_.S[0][1], 1), C_.S[0][1], s.up); s.fr = [];
  const cb = s.cb || 0, i3 = T.row.b2m, i4 = T.row.cp, cw = (r) => cb * smooth((r - i3) / (i4 - i3));   // 袖口往回彎：合掌時小手臂斜著、手直立，布在手腕前彎過去
  for (let r = 0; r < R; r++) {
    const g = clamp((r - i1) / (i2 - i1)), w = mix(s.up, s.w, g), up = r <= i1, dk = ek && !up ? ek * mix(s.up * eu, 1, g) : 0, psi = m3(A_.psi[r], eb(B_.psi[r], E_.psi[r], up), C_.psi[r], w) + (dk ? dk * D_.psi[r] : 0) + th(r, g) - cw(r), c = Math.cos(psi), n = Math.sin(psi); s.fr.push([x, y, psi]);
    for (let k = r * C * 2; k < (r + 1) * C * 2; k += 2) { let ox = m3(A_.o[k], eb(B_.o[k], E_.o[k], up), C_.o[k], w), oy = m3(A_.o[k + 1], eb(B_.o[k + 1], E_.o[k + 1], up), C_.o[k + 1], w); if (dk) { ox += dk * D_.o[k]; oy += dk * D_.o[k + 1]; } P[k] = x + ox * c - oy * n; P[k + 1] = y + ox * n + oy * c; }
    if (r < R - 1) { const g2 = clamp((r + 0.5 - i1) / (i2 - i1)), v = mix(s.up, s.w, g2), d2 = ek && r >= i1 ? ek * mix(s.up * eu, 1, g2) : 0, Lb = eb(B_.L[r], E_.L[r], r < i1), phi = m3(A_.phi[r], eb(B_.phi[r], E_.phi[r], r < i1), C_.phi[r], v) + (d2 ? d2 * D_.phi[r] : 0) + th(r + 0.5, g2) - cw(r + 0.5), L = mix(Q.stand ? (mix(A_.L[r], Lb, mix(s.lu ?? Math.max(s.up, s.w * 0.92), s.w, g2)) + (d2 ? d2 * D_.L[r] : 0)) * (1 + 0.42 * len * g2 * (r < i4 ? 1 : 0)) : mix(A_.L[r], B_.L[r], v * (1 - s.len * g2)), C_.L[r] * (1 + 0.4 * s.len * g2), kk) * (1 - g2 * mid); x += L * Math.cos(phi); y += L * Math.sin(phi); }
  }
  const G = !bare && kk > 0.15 && Q.fold && s.G; if (!G) return;             // 拍手、合掌：上臂靠身體那緣貼著小手臂，折縫不裂開。只看 k，所以上臂是平順地滑過去
  const S_ = smooth((kk - 0.15) / 0.8); FOLDROW.forEach(([r], j) => { const o = (T.row[r] * C + C - 2) * 2, gap = G[j] * S_; if (gap > 0) [1, 1, 0.8, 0.58, 0.36, 0.17].forEach((k, c) => { P[o + 2 - c * 2] += gap * 0.7 * k; P[o + 3 - c * 2] += gap * 0.714 * k; }); });
}
// 指尖要碰到的地方：at 手圖上的點、to 臉上的點（跟著頭走）；mid＝兩手的手掌在正中間相碰；lean＝頭往那隻手歪幾度（手伸不到的高處，用頭去靠，不拉長手臂）
const TOUCH = { think: { at: [435, 90], to: [1074, 480] }, whisper: { at: [491, 92], to: [1067, 462], lean: 6 }, wipe: { at: [704, 156], to: [1105, 445], lean: 8 }, pray: { at: [245, 158], mid: 528 }, clap: { at: [252, 166], mid: 531, gap: 1 } };
const CUFF = { pray: -6, clap: -6 }, PALM = { pray: 52, clap: 50 };   // 袖口往回彎幾度；袖口轉到幾度時兩掌剛好貼齊
const clapGap = (s) => (s.q ? 24 * Math.abs(Math.sin((S.t - s.q.m.t0) * 9)) ** 0.8 : 0);
function armReach(s, T, Q, t, k) {                                 // 量差多少：轉小手臂補一部分、伸長補一部分。合掌的手掌角度固定，力臂只到手腕
  const q0 = handAt(s)(...t.at), to = t.to && (s.i ? t.to : [2062 - t.to[0], t.to[1]]), c = to ? headMove(...(FACE.on ? faceIn(...to) : to)) : ((m) => [m[0] + (s.i ? 1 : -1) * (t.gap ? clapGap(s) : 0), m[1]])(suitMove(Q.mx, t.mid)), goal = [q0[0] + (c[0] - q0[0]) * k, q0[1] + (c[1] - q0[1]) * k];
  for (let n = 0; n < 4; n++) {
    const p = n ? handAt(s)(...t.at) : q0, e0 = s.out(s.fr[T.row.e2][0], s.fr[T.row.e2][1]), v = PALM[s.hand] ? s.out(s.fr[T.row.rim][0], s.fr[T.row.rim][1]) : p, dx = goal[0] - p[0], dy = goal[1] - p[1], rx = v[0] - e0[0], ry = v[1] - e0[1], r2 = rx * rx + ry * ry; if (dx * dx + dy * dy < 0.04) break;
    const tq = ((rx * dy - ry * dx) / r2) * (s.i ? -1 : 1); if (s.k) s.b = clamp(s.b - tq * 57.3, -25, 25); else s.f += clamp(tq / 0.0159, -12, 12); s.len = clamp(s.len + (rx * dx + ry * dy) / Math.sqrt(r2) / 100, -0.3, 1); armRows(s, T, Q);
  }
}
// 拍手、合掌：先算好「兩掌貼住」時手肘要多彎幾度（b）、小手臂伸長多少（len），跟著 k 平順補上去，手到位以後才花 0.2 秒接上即時對準。以前從半路就開始對，手會先慢再突然快
// 平常那種折得平平的袖子還要補折縫：小手臂伸過去時，上臂靠身體那緣每一列要補幾點才貼得住。小手臂畫在上臂上面，兩手拍開時多補的那幾點看不到。
// 以前每格重量，上臂就跟著每一下拍手抖（12-29 亞澤指出）
const FOLDROW = [['sh2', 'w3', 'cp', 0.7], ['b1p', 'w2', 'w2', 0], ['g1', 'w1', 'w2', 0.45], ['g2', 'w1', 'w1', 0], ['b1d', 'b3d', 'b3d', 0], ['e1', 'b3p', 'b3d', 0.6], ['e2', 'b2m', 'b3p', 0.35], ['e3', 'b2d', 'b2m', 0.25]];
function palmFit(T, Q, use) {
  const K = TB.G || (TB.G = {}), t = TOUCH[use]; if (K[use]) return K[use];
  const C = Q.C, z = { i: 0, calm: 1, u: 0, lu: 0, up: 0, f: -167, k: 1, b: 0, h: 0, tip: 0, len: 0, slide: 0, on: 1, big: 1, tau: 1, hand: use, cb: ((CUFF[use] || 0) * Math.PI) / 180, out: (x, y) => [x, y] };
  armRows(z, T, Q, true); const D_ = z.P.slice();
  for (let n = 0; n < 8; n++) { const p = handAt(z)(...t.at), e = z.fr[T.row.e2], v = z.fr[T.row.rim], dx = Q.mx - p[0], dy = t.mid - p[1], rx = v[0] - e[0], ry = v[1] - e[1], r2 = rx * rx + ry * ry; z.b = clamp(z.b - ((rx * dy - ry * dx) / r2) * 57.3, -25, 25); z.len = clamp(z.len + (rx * dx + ry * dy) / Math.sqrt(r2) / 100, -0.3, 1); armRows(z, T, Q, true); }
  const G = FOLDROW.map(([r, q, q2, h]) => {
    if (!Q.fold || !Q.PC) return 0; const at = (n) => (T.row[n] * C + C - 2) * 2, o = at(r), m = at(q), m2 = at(q2), g_ = (X, Y) => [0, 1].reduce((v, j) => v + ((X[m + j] - Y[m + j]) * (1 - h) + (X[m2 + j] - Y[m2 + j]) * h - X[o + j] + Y[o + j]) * (j ? 0.714 : 0.7), 0);
    return Math.max(0, g_(z.P, D_)) + clamp(g_(D_, Q.PC), 0, 6) + 0.6; });   // 只補垂直折縫的距離：小手臂伸長是順著折縫滑，不用跟
  return (K[use] = [...G, z.b, z.len]);
}
function suitState() {                                             // 每格算一次：兩隻手臂的姿勢與格點
  const Q = SUIT(); if (SU.t === S.t && SU.Q === Q) return SU; const dt = clamp(S.t - SU.t, 0, 0.1), T = tubeInit(Q), { R, C } = Q, a = armsUp(); SU.t = S.t; SU.Q = Q;
  for (const s of SU.arm) {
    const q = a.find((v) => v.i === s.i), low = s.up < 0.04;
    if (q && jointWave(q)) { const w = waveNow(q.m); s.u = w.u; s.lu = w.lu || 0; s.go = w.go || 0; s.f = w.f; s.k = w.k || 0; s.b = w.b || 0; s.h = w.h; s.tip = w.tip; s.len = w.l; s.slide = w.o; s.big = w.z; s.on = w.on; s.q = q; s.m = q.m; } else if (s.m && !s.m.want && S.t - s.m.d0 < DN + mvOf(s.m).x) { const w = wavePure(s.m); s.m.w = w; s.m.wt = S.t; s.u = w.u; s.lu = w.lu || 0; s.go = w.go || 0; s.f = w.f; s.k = w.k || 0; s.b = w.b || 0; s.h = w.h; s.tip = w.tip; s.len = w.l; s.slide = w.o; s.big = w.z; s.on = w.on; s.q = null; s.end = w.hand || '*'; } else { s.end = ''; const k = 1 - Math.exp(-dt * 10), g = (v, to) => v + (to - v) * k; s.u = g(s.u, 0); s.lu = g(s.lu || 0, 0); s.go = g(s.go || 0, 0); s.f = g(s.f, -167); s.k = g(s.k, 0); s.b = g(s.b, 0); s.h = g(s.h, 0); s.tip = g(s.tip, 0); s.len = g(s.len, 0); s.slide = g(s.slide || 0, 0); s.big = g(s.big, 1); s.on = g(s.on, 0); s.q = null; }
    if (SUT.uf || SUT.pose) s.lu = null; if (SUT.uf) { s.u = SUT.uf[0]; s.f = SUT.uf[1]; s.h = s.tip = s.b = 0; s.k = SUT.uf[5] || 0; s.len = SUT.uf[2] || 0; s.slide = SUT.uf[3] || 0; s.big = 1; s.on = SUT.uf[4] || 0; }
    if (SUT.pose) { const p = SUT.pose[s.i]; s.u = 24 * clamp(p); s.f = -167 + 175 * p; s.k = s.b = s.h = s.tip = s.len = s.slide = s.on = 0; s.big = 1; }
    for (const [n, m] of [['u', 'us'], ['lu', 'ls'], ['go', 'gs']]) { const to = s[n], M = s[m] || (s[m] = [to, 0]); if (SUT.uf || SUT.pose || !(dt > 0) || s.k > 0) { M[0] = to; M[1] = 0; } else { const x = M[0] - to, e = Math.exp(-30 * dt), c = M[1] + 30 * x; M[0] = s[n] = to + (x + c * dt) * e; M[1] = (M[1] - 30 * c * dt) * e; } }      // 上臂再過一層平滑器：手舉到一半換手勢、放下途中又抬起，速度也不會突然變
    s.up = clamp(s.u / 24); s.w = clamp((s.f + 167) / 175); if (SUT.uf || SUT.pose) s.go = Math.max(s.up, s.w); SU.side[s.i] = smooth(s.up);
    { const to = SUT.tau ?? (SUT.uf ? tauOf(s.f) : SUT.pose ? 1 : tauFor((s.m?.T || s.m?.lt)?.use || 'wave')), v = s.tq ?? 1; s.tq = to < 0 ? v : low || SUT.uf || SUT.pose ? to : v + clamp(to - v, -dt / 0.35, dt / 0.35); s.tau = smooth(s.tq); }      // 手在下面時直接設好；手還舉著就換手勢，用 0.35 秒滑過去
  }
  { const to = SU.arm.reduce((v, s) => v + (TOUCH[(s.m?.T || s.m?.lt)?.use]?.lean || 0) * smooth(s.on) * (s.i ? 1 : -1), 0), x = (SU.lean || 0) - to, e = Math.exp(-14 * dt), c = (SU.lv || 0) + 14 * x; SU.lean = to + (x + c * dt) * e; SU.lv = ((SU.lv || 0) - 14 * c * dt) * e; }   // 頭慢慢靠過去：手已經舉著、直接換手勢時，頭不會一格就歪到位
  for (const s of SU.arm) {
    // 跟著身體走：平移取肩膀的，角度和大小取整個身體左右方向的，整隻手臂不會被身體的扭動拉歪；最上面幾條貼住帽子下緣
    const mx = (v) => (s.i ? 2 * Q.mx - v : v), X0 = mx(884), Y0 = 640, p0 = suitMove(X0, Y0), b0 = SUT.still ? [X0, Y0] : body(X0, Y0), bx = SUT.still ? [X0 + 100, Y0] : body(X0 + 100, Y0), ex = [(bx[0] - b0[0]) / 100, (bx[1] - b0[1]) / 100], ey = [-ex[1], ex[0]];      // ey 取 ex 的垂直方向：身體上下彈的時候手臂不會跟著被壓扁、拉長
    s.z = Math.hypot(ex[0], ex[1]); s.out = (x, y) => { const dx = mx(x) - X0, dy = y - Y0; return [p0[0] + dx * ex[0] + dy * ey[0], p0[1] + dx * ex[1] + dy * ey[1]]; };
    const code = s.q ? waveNow(s.q.m).hand : s.end === '*' ? '' : s.end || '', use = s.q ? (s.q.m.old && s.q.m.k < 0.42 ? s.q.m.old : s.q.m.T).use : SUT.use || (s.end ? s.use : 'wave'); s.use = use; if (INW[use]) s.ku = use; s.hand = s.w < 0.24 && s.k < INHAND ? 'rest' : s.k >= INHAND ? s.ku || 'pray' : code ? HCODE[code] : PALM[use] && s.q?.m.want && s.on < 0.55 ? 'rise1a' : HSHAPE[use] || use;   // 合掌的手是側面，小手臂轉過一半才換；換去別的手勢時，離開胸前以前還是合掌的手
    s.cb = ((CUFF[use] || 0) * smooth(s.on) * Math.PI) / 180;
    if (s.k > 0) { const G = palmFit(T, Q, s.ku || 'pray'), e = s.G && s.k > 0.05 ? 1 - Math.exp(-dt * 8) : 1, w = smooth((s.k - 0.4) / 0.6); s.G = G.map((v, j) => (e < 1 ? s.G[j] + (v - s.G[j]) * e : v)); s.b += s.G[8] * w; s.len += s.G[9] * w; }
    const t = TOUCH[use], on_ = t && s.q?.m.want && s.hand === use, hot = on_ && s.on > 0, f0 = s.f, l0 = s.len, b0_ = s.b; s.rk = on_ ? (INW[use] && s.k < 0.985 && !s.rk ? 0 : Math.min(1, (s.rk || 0) + dt * 5)) : 0;
    if (hot) { armRows(s, T, Q); armReach(s, T, Q, t, (INW[use] ? 1 : smooth(s.on)) * smooth(s.rk)); s.cf = s.f - f0; s.cl = s.len - l0; s.cb_ = s.b - b0_; } else { const k = Math.exp(-dt * 12); s.cf = (s.cf || 0) * k; s.cl = (s.cl || 0) * k; s.cb_ = (s.cb_ || 0) * k; s.f += s.cf; s.len += s.cl; if (s.k) s.b += s.cb_; armRows(s, T, Q); }   // 離開臉的時候，補的角度慢慢退掉
    const P = s.P, F = s.F || (s.F = new Float32Array(R * C * 2)); for (let r = 0; r < R; r++) { const k = [0, 0.25, 0.6, 0.88][r] ?? 1; for (let o = r * C * 2; o < (r + 1) * C * 2; o += 2) { const q = s.out(P[o], P[o + 1]); if (k < 1) { const v = suitMove(mx(P[o]), P[o + 1]); q[0] = v[0] + (q[0] - v[0]) * k; q[1] = v[1] + (q[1] - v[1]) * k; } F[o] = q[0]; F[o + 1] = q[1]; } }
    s.V = tubeSub(F, s.V);
  }
  return SU;
}
const FOLD = [0.3, 0.84], INHAND = 0.55, HCODE = { B: 'rise0', D: 'rise1b', E: 'rise1a', F: 'ease', G: 'down1' }, HSHAPE = { wave: 'wave', palms: 'wave', cheer: 'fist', ganba: 'fist' }, HPIC = { clap: 'pray' };
const fadeA = (w) => 1 - smooth((w - 0.55) / 0.11), fadeB = (w) => smooth((w - 0.35) / 0.3), inFront = (s) => s.w > 0.5 || s.k > 0.03;
const whole = () => TEX[sx('bo')], upIn = (f) => (whole() ? smooth((f + 20) / 12) : smooth((f + 26) / 20)), opOut = (f) => 1 - smooth((f + 8) / 7), trimA = (s) => (whole() ? 1 - smooth((s.f + 102) / 26) : 1);      // whole：打開時整隻袖子（連袖口）都照設定圖的衣服。舉手那張先蓋上來（upIn），蓋滿了底下打開那張才退掉（opOut），中間不會透；trimA＝垂手那張手肘外側多出來的布，換圖前先收進去（tuck），輪廓線才不會變兩條
const settle = (w) => smooth((w - 0.9) / 0.05);                  // 折到定位：換成跟設定圖一樣的硬邊
function tuck(s, k, r0 = -9) {                                              // 垂手那張的袖子，手肘外側比打開那張多出幾點布（原本貼著身體的那一段）：換圖前往裡面收，k＝0 收到剛好，輪廓才接得上
  const V = s.V, n = TB.nc, W = s.W || (s.W = new Float32Array(V.length)); W.set(V);
  for (let j = 0; j < TB.nr; j++) { const o = (j * n + n - 3) * 2, q = 1 - (1 - k) * clamp(j / 4 - r0); for (let c = 2; c < 6; c++) W[o + c] = V[o + (c & 1)] + (V[o + c] - V[o + (c & 1)]) * q; } return W;      // r0：從第幾列才開始收
}
function stripeFit(s, V, k) {                                      // 平常那套：拍手圖的條紋比較彎，跟垂手圖的條紋邊最多差 7 點，直接交替會看到兩條邊。兩張一起慢慢變彎：k＝彎到幾成，垂手那張傳 k，拍手那張傳 k-1，條紋邊從頭到尾重疊
  const n = TB.nc, W = s.W, D = TB.Q.sb, E = ['b1p', 'g1', 'g2', 'b1d'].map((r) => TB.row[r] * 4), a = TB.row.sh2 * 4, z = TB.row.e1 * 4;
  for (let j = a + 1; j < z; j++) { let e = 0; while (e < 4 && j > E[e]) e++; const p = e ? E[e - 1] : a, q = e < 4 ? E[e] : z, f = (j - p) / (q - p);
    for (let i = 0; i < n; i++) { const d = (e ? D[e - 1][i] : 0) * (1 - f) + (e < 4 ? D[e][i] : 0) * f, r = clamp(j + d * k, a, z), r0 = Math.min(z - 1, Math.floor(r)), g = r - r0, o = (j * n + i) * 2, u = (r0 * n + i) * 2; for (let c = 0; c < 2; c++) W[o + c] = V[u + c] * (1 - g) + V[u + 2 * n + c] * g; } }
}
const restA = (s) => (TEX[sx('at')] ? 1 - smooth((Math.max(s.w, s.k) - (SUIT().stand ? 0.006 : 0.012)) / (SUIT().stand ? 0.04 : 0.05)) : 1);      // 手還貼著身體：用垂手原圖 a；一離開就換成內側完整的 at
function tubeDown(s, r0, r1, look, al, over = 1) {                           // 垂手圖。毛衣服有第二張：手離開身體以後，內側換成毛尖。往胸前彎過一半，漸換成手肘有折痕的那張（同一張網格，只換布上的畫）
  const kc = TEX[sx('c')] && s.k > FOLD[0] ? smooth((s.k - FOLD[0]) / (FOLD[1] - FOLD[0])) : 0, al0 = al; al *= 1 - smooth((s.k - FOLD[1]) / 0.1) * (kc > 0 ? 1 : 0);
  const f = restA(s); const m = TB.Q.sb && s.k > 0 ? smooth(s.k) : 0; if (f < 1) { const V = s.V; if (over < 1 || m > 0) s.V = tuck(s, over); if (m > 0) stripeFit(s, V, m); tubeDraw(sx('at'), s, 'uvA', r0, r1, look, al); s.V = V; } if (f > 0) tubeDraw(sx('a'), s, 'uvA', r0, r1, look, al * f);
  if (kc > 0) { const V = s.V, t = smooth((s.k - 0.8) / 0.14); if (t < 1 || m > 0 && m < 1) { s.V = tuck(s, t, TB.row.e2); if (m > 0) stripeFit(s, V, m - 1); } tubeDraw(sx('c'), s, 'uvC', r0, r1, look, al0 * kc); s.V = V; }      // 拍手那張的小手臂比較寬：還在交替時先收進去，邊線由底下垂手那張畫，到定位才放開，不會看到兩條邊。上臂不收，一收布就跟著擠一下
}
function armShut(s) {                                              // 手肘比設定圖多張開幾度時（歡呼、握拳、比一）：上臂底下再墊一份，靠折縫那一側往小手臂底下多伸幾點，兩截中間才不會裂出一條縫。只有墊在下面的這份會動，看得到的上臂不動
  const T = TB.row, g = (SUIT().fold ? 13 : 10) * (s.z || 1) * (whole() ? smooth((s.f + 8) / 7) : smooth((s.f + 26) / 20)) * clamp((8 - s.f + s.u - 24) / 4) * (s.i ? 1 : -1); if (Math.abs(g) < 0.05) return null;
  const V = s.V, n = TB.nc, L = s.L || (s.L = new Float32Array(V.length)); L.set(V);
  for (let j = Math.round(T.b1p * 4); j <= T.b2p * 4; j++) { const w = g * smooth((j / 4 - T.b1p) / (T.b1d - T.b1p)); for (let c = 0; c < n; c++) L[(j * n + c) * 2] += w * (1 - c / (n - 1)); }
  return L;
}
// 上臂（肩膀到最下面那圈毛或條紋）從頭到尾只用一張畫 ua，最後蓋上去；底下只有手肘的布會隨角度換：垂手（at）→ 打開（be）→ 折起來（bs），每次都拉長慢慢換。以前整條上臂跟著換三次畫，抬手時看起來一閃一閃（12-29 亞澤指出）
const openIn = (s) => (TEX[sx('be')] ? smooth((s.f + 148) / 104) : fadeB(s.w));      // 手肘的布從垂手換到打開：小手臂一離開身體就慢慢開始換
function edgeFit(s, X, o, b, v) {                                  // 三張畫的袖子邊緣各差幾點（edge20.py 量的），交替時全部推到同一條線上，才不會看到兩條輪廓。o、b＝手肘換到打開、換到折起來各換了多少；v＝肩膀頂端換了多少
  const G = SUIT().eg; if (!G) return s.V; const V = s.V, n = TB.nc, m = SUIT().C, W = (s.E ||= {})[X] ||= new Float32Array(V.length), mv = (z, q, w) => { W[z] += (V[z + q] - V[z]) * w; W[z + 1] += (V[z + 1 + q] - V[z + 1]) * w; }; W.set(V);
  G.L.A.forEach((a, k) => { const e = G.L.E[k] + (G.L.U[k] - G.L.E[k]) * s.tau, d = a + (e - a) * v - G.L[X][k]; if (Math.abs(d) > 0.004) for (let i = 0, z = (G.L.j + k) * n * 2; i < 9; i++, z += 2) mv(z, 4, d * (1 - smooth((i / 2 - 1) / 3))); });
  G.H.A.forEach((a, k) => { const e = G.H.E[k], u = G.H.U[k], q = a + (e - a) * o, up = a + (e + (u - e) * s.tau - a) * v, d = up + (q + (u - q) * b - up) * clamp((G.H.j + k) / 4 - TB.row.b1d + 1) - G.H[X][k];      // 上臂那幾列看手抬了多高（v），手肘那幾列看換到哪一張（o、b）
    if (Math.abs(d) > 0.004) for (let i = n - 9, z = ((G.H.j + k) * n + i) * 2; i < n; i++, z += 2) mv(z, -4, -d * smooth((i / 2 - m + 5) / 3)); });
  return W;
}
// 上臂（肩膀條紋到最下面那圈毛）從頭到尾只用一張畫 ua，最後蓋上去；肩膀頂端是從帽子底下露出來的，隨手抬起慢慢換成打開（be）或舉手（bs）那張；手肘的布隨角度換：垂手（at）→ 打開（be）→ 折起來（bs），每次都拉長。以前整條上臂跟著換三次畫，抬手時看起來一閃一閃（12-29 亞澤指出）
function armUpper(s, look) {
  const Q = SUIT(), T = TB.row, fd = Q.fold, be = TEX[sx('be')], V0 = s.V, o = openIn(s), b = be ? o * s.tau * smooth((s.f + 66) / 64) : o, full = be ? smooth((s.f + 44) / 16) : smooth((s.w - 0.62) / 0.12), v = be ? smooth((s.up - 0.1) / 0.62) : o, r1 = T.b1d, r2 = T.sh2, one = TEX[sx('ua')], rest = restA(s), on = (1 - rest) * (1 - smooth((s.k - FOLD[0]) / (FOLD[1] - FOLD[0])));
  if (!fd && Q.stand && s.k > 0.5) { const d = s.i ? -3.2 : 3.2; s.V = V0.map((v, i) => v + (i & 1 ? 3.2 : d)); tubeDown(s, T.b1d + 0.5, T.b2p - 0.25, look, smooth((s.k - 0.5) / 0.15)); s.V = V0; }      // 拍手時手肘會一張一合：底下先墊一層往折縫裡移三點的布，小手臂轉開時不會露出縫。只墊兩圈毛之間，連毛圈一起墊的話右端會多一條
  const has = (n) => (TEX[sx(n)] ? 1 : 0), gU = s.go * s.tau * has('us'), gE = (s.go * (1 - s.tau) * has('ue')) / Math.max(0.004, 1 - gU), ds = (n, al) => tubeDraw(sx(n), s, 'uvA', T.sh, T.e3, look, al);      // ue、us＝筆觸跟 ua 一模一樣，只有深淺照打開、舉手那張
  const top = (al) => { if (!one) tubeDraw(sx('at'), s, 'uvA', 0, r1, look, al); else { if (gU < 0.99) { if (gE < 0.99) ds('ua', al); ds('ue', al * Math.min(1, gE)); } ds('us', al * gU); } }, L = b > 0 ? armShut(s) : null; if (L) { s.V = L; tubeDraw(sx(fd ? 'bx' : 'bs'), s, 'uvU', r1, T.b2p, look, b); top(b); s.V = V0; }
  if (on < 1) tubeDown(s, 0, r1, look, 1);
  if (s.k > 0.03 || o <= 0 && v <= 0) { if (on >= 1) tubeDown(s, 0, r2, look, 1); tubeDown(s, r1, T.b2d, look, 1); top(on); return; }
  const fit = (X, f) => { s.V = edgeFit(s, X, o, b, v); f(); s.V = V0; }, swap = smooth((v - 0.92) / 0.08), gone = fd ? smooth((b - 0.9) / 0.1) : 0;
  fit('A', () => { if (on >= 1) { tubeDown(s, 0, r2, look, 1 - swap); if (swap > 0) tubeDown(s, T.cap1, r2, look, 1); }      // 舉手那張的肩膀只畫到小手臂擋住的地方，切口漸淡：底下一直墊著垂手那張，小手臂還沒蓋住時肩膀外緣才是完整的
    tubeDown(s, r1, T.b2d, look, 1 - full); tubeDraw(sx('au'), s, 'uvA', r1, T.b2p, look, smooth((s.w - 0.5) / 0.15)); });
  if (be) fit('E', () => {                                         // 折縫尾端外側的格子會翻面：先畫那一段，讓上面那段蓋住。這張往小手臂底下多墊了布，小手臂蓋得住以前只畫在已經有衣服的地方（atop），不會先露出一角
    const n = smooth((s.f + 72) / 28) * (1 - gone), E = (lk, al) => { tubeDraw(sx('be'), s, 'uvE', T.e3, T.b2p, lk, al); tubeDraw(sx('be'), s, 'uvE', r1, T.e3, lk, al); }; if (n < 0.99) E({ ...look, atop: 1 }, o * (1 - gone)); E(look, n); tubeDraw(sx('be'), s, 'uvE', 0, T.b1p, look, v * (1 - smooth((s.tau - 0.8) / 0.2)));      // gone：fold 的衣服（平常）小手臂折起來以後打開那張要整張淡掉，不然外緣會多一條線
  });
  if (b > 0 || v > 0) fit('U', () => {
    const w = v * s.tau, x = smooth((s.f + 6) / 7), y = smooth((s.f + 14) / 14); tubeDraw(sx('bs'), s, 'uvU', 0, T.b1p, look, w); if (b <= 0) return;
    if (fd) for (const [n, a] of [['bs', b], ['bx', b * y]]) { tubeDraw(sx(n), s, 'uvU', r1, T.e3, look, a); tubeDraw(sx(n), s, 'uvU', T.e3, T.b2p, look, a, 2); }      // bx＝往小手臂底下多延伸一段的布，只在小手臂壓著的角度用
    else if (whole() && !Q.tuft) { tubeDraw(sx('bs'), s, 'uvU', r1, T.e2, look, b); tubeDraw(sx('bs'), s, 'uvU', T.e2, T.b2p, look, b * x); } else { if (x < 1) tubeDraw(sx('bs'), s, 'uvU', r1, T.b2p, { ...look, atop: 1 }, b); if (x > 0) tubeDraw(sx('bs'), s, 'uvU', r1, T.b2p, look, b * x); }      // 舉手那張的末段畫著毛圈繞到手肘後面露出的一角：小手臂折回來蓋得住了才出現，不然毛圈旁邊會多一小撮毛。毛茸茸的 tuft 布分段會有一條線，改成折回來以前只畫在已經有布的地方，末端才不會凸出袖子外面
  });
  fit('A', () => top(on));
}
function armFore(s, look) {
  const Q = SUIT(), T = TB.row, a = fadeA(s.w), b = fadeB(s.w), r0 = Q.fold ? T.b2p - 0.25 : T.e3, r3 = T.b2p - (Q.tuft ? 0.25 : 0);   // fold：布淺、線清楚的衣服，手肘折縫那段輪廓只畫一次。r3＝換到打開那張時小手臂從哪裡畫起：長毛的往回多畫一小格蓋住接縫，毛圈下緣才不會有一條細線
  const back = Q.watch && watchTurn(s) >= 90; if (back) watchDraw(s, look);
  if (Q.fold) tubeDraw(sx('bh'), s, 'uvF', r0, T.lin, look, b * smooth((s.f + 6) / 7) * smooth((s.up - 0.85) / 0.12) * (1 - smooth((Math.abs(s.f - 8) - 6) / 10)));   // 小手臂壓在上臂上的影子，跟著小手臂走
  if (Q.armsh && s.k > 0.1) { const V = s.V, sg = s.i ? -1 : 1, al = Q.armsh[3] * smooth((s.k - 0.1) / 0.5); for (const q of [0.5, 1, 1.6]) { s.V = V.map((v, i) => v + (i & 1 ? 5.5 : 3.2 * sg) * q); tubeDown(s, T.b2p, T.cp, { ...look, atop: 1, tint: [0, 0, 0], add: Q.armsh.slice(0, 3) }, al); } s.V = V; }      // 白毛疊在白毛上：小手臂在身上留一圈淡淡的影子，才分得出前後
  const bo = whole(), op = bo ? smooth((s.f + 10) / 9) : TEX[sx('be')] ? upIn(s.f) : 1, of = bo ? opOut(s.f) : 0, ou = bo ? upIn(s.f) : 1; tubeDown(s, Q.fold ? r0 : bo && !(s.k > 0.03) ? T.b2p : T.e3, T.lin, look, a, trimA(s)); const F = (n, al) => { tubeDraw(sx(n), s, 'uvF', r0, T.b2p, look, al * op); tubeDraw(sx(n), s, 'uvF', r3, T.lin, look, al * ou); }; if (of > 0) tubeDraw(sx('bo'), s, 'uvO', r3, T.lin, look, b * of);      // 手肘張開時（op＝0）毛圈以下那一小段的格子會翻面，改由打開那張（be）畫
  if (s.w < 0.66) F('bq', b); F('bt', 1 - a); F('bf', settle(s.w)); if (op < 1) tubeDraw(sx('bg'), s, 'uvE', r0, T.b2d, { ...look, atop: 1 }, (1 - op) * openIn(s), 2); armPix(s, look);      // bg＝打開那張往小手臂再延伸一小段，越遠越淡。折縫最裡面兩小格會翻面，不畫，不然折痕上會多一條淡淡的斜線
  suitHand(s, look); const kc = TEX[sx('rc')] && s.k > FOLD[0] ? smooth((s.k - FOLD[0]) / (FOLD[1] - FOLD[0])) : 0;
  tubeDraw(sx('ra'), s, 'uvA', T.w2, T.lin, look, a * (kc > 0 ? 1 - smooth((s.k - FOLD[1]) / 0.1) : 1)); if (kc > 0) tubeDraw(sx('rc'), s, 'uvC', T.w2, T.lin, look, a * kc);      // rc：拍手那張自己的袖口前緣
  if (of > 0) tubeDraw(sx('re'), s, 'uvO', T.w2, T.lin, look, b * of); tubeDraw(sx('rb'), s, 'uvF', T.w2, T.lin, look, b * ou); if (Q.watch && !back) watchDraw(s, look);
}
// ----- 手錶（她的左手腕）：正面一張圖；厚度是把側面那格從底座往正面一層層疊出來。抬手時跟著手腕轉到背面，拍手時轉到另一側。螢幕上的愛心、音量條由程式畫
const HEART = ['.XX.XX.', 'XXXXXXX', 'XXXXXXX', '.XXXXX.', '..XXX..', '...X...'];
function watchFace() {                                             // 平常是跳動的像素愛心，說話時換成音量條
  const talk = S.talk && RB.beat > 0.12, b = (S.t * 0.8) % 1, lv = (i) => 1 + Math.round(clamp(RB.beat * 1.7 * (0.72 + 0.38 * Math.sin(S.t * (8 + i * 2.7) + i * 1.9))) * 4), key = talk ? 'v' + [0, 1, 2, 3].map(lv).join('') : !SUT.still && (b < 0.13 || (b > 0.24 && b < 0.36)) ? 'H' : 'h';
  if (SU.wk === key) return SU.wt; SU.wk = key; if (!SU.wc) { SU.wc = document.createElement('canvas'); SU.wc.width = SU.wc.height = 120; } const g = SU.wc.getContext('2d'); g.clearRect(0, 0, 120, 120); g.shadowColor = 'rgba(255,255,255,.9)'; g.shadowBlur = 5; g.fillStyle = 'rgba(244,255,255,.92)';
  for (const [x, y] of [[0, 0], [1, 0], [1, 1], [0, 1]]) { const X = x ? 98 : 22, Y = y ? 98 : 22, u = x ? -1 : 1, v = y ? -1 : 1; g.fillRect(Math.min(X, X + u * 17), Math.min(Y, Y + v * 5), 17, 5); g.fillRect(Math.min(X, X + u * 5), Math.min(Y, Y + v * 17), 5, 17); }
  g.fillStyle = '#fff'; if (talk) [0, 1, 2, 3].forEach((i) => { const h = +key[i + 1]; for (let y = 0; y < h; y++) g.fillRect(37 + i * 12.4, 78 - y * 9, 9, 7.4); }); else { const z = key === 'H' ? 7.2 : 6; HEART.forEach((r, y) => [...r].forEach((c, x) => c === 'X' && g.fillRect(60 + (x - 3.5) * z, 61 + (y - 3) * z, z + 0.4, z + 0.4))); }
  return (SU.wt = texture(SU.wc, SU.wt));
}
const watchTurn = (s) => 25 + 107 * smooth((s.w - 0.12) / 0.5);     // 錶面朝哪裡：25 度＝垂手、90 度＝剛好側面、超過就在手腕背面
function watchDraw(s, look) {
  const W = SUIT().watch, tex = TEX[sx('watch')]; if (!W || !tex || !s.i || SUT.skip?.includes('watch')) return;
  const p = tubeAt(s, W.r, 5), a = tubeAx(s, W.r, 5), ex = [-Math.cos(a), -Math.sin(a)], ey = [-ex[1], ex[0]], k = smooth((s.k - 0.15) / 0.7), z = s.z || 1, M = (n) => [0, 1].map((i) => W.A[n][i] + (W.C[n][i] - W.A[n][i]) * k), g = watchTurn(s), q = (g - 25) / 65, sn = Math.sin((g * Math.PI) / 180), cs = Math.cos((g * Math.PI) / 180);
  let c = M('c'), x = M('x'), y = M('y'), v = M('v'); if (q > 0) { const r = v[0] / 0.4226, b0 = c[0] - v[0], b = g < 90 ? b0 + (W.half - 1 - b0) * smooth(q) : (W.half - 1) * sn, w = Math.max(0.17, Math.abs(cs) / 0.9063), e = 1 - Math.min(1, q); v = [r * sn, v[1] * (0.35 + 0.65 * e)]; c = [b + v[0], c[1]]; x = [x[0] * w, x[1] * e]; y = [y[0] * e, y[1]]; }
  const T = look.tint || [1, 1, 1], n = Math.max(3, Math.ceil(Math.hypot(v[0], v[1]) / 0.7)), at = (t, o) => { const cx = c[0] - v[0] * t, cy = c[1] - v[1] * t, lx = 1 + (2 * o) / Math.hypot(x[0], x[1]), ly = 1 + (2 * o) / Math.hypot(y[0], y[1]); return (u, w) => { const du = (u - 0.5) * lx, dw = (w - 0.5) * ly, X = (cx + x[0] * du + y[0] * dw) * z, Y = (cy + x[1] * du + y[1] * dw) * z; return [p[0] + ex[0] * X + ey[0] * Y, p[1] + ex[1] * X + ey[1] * Y]; }; };
  const put = (tx, uv, t, o, tint) => draw(tx, [0, 0, 1, 1], { move: at(t, o), n: 1, uv, fine: !SUT.rough, ...look, tint: tint.map((m, i) => m * T[i]) }), S1 = [0.5, 0, 1, 1];
  for (let i = n; i >= 0; i--) put(tex, S1, i / n, 1.75, [0.3, 0.2, 0.42]); for (let i = n; i >= 0; i--) put(tex, S1, i / n, 0, [1, 1, 1]);
  if (g < 88) { put(tex, [0, 0, 0.5, 1], 0, 0, [1, 1, 1]); put(watchFace(), [0, 0, 1, 1], 0, 0, [1, 1, 1]); }
}
function handAt(s) {                                               // 手圖上的點 → 畫面。手跟著袖口：手腕藏在袖口裡，擺動時手指慢半拍
  const Q = SUIT(), H = Q.hand, rest = s.hand === 'rest', M = rest ? H.MA : H.MB, F0 = rest ? TB.A : TB.B, rr = TB.row.rim, rc = TB.row.cp, O0 = F0.S[rr], a0 = F0.psi[rc], O = s.fr[rr], a = s.fr[rc][2], W0 = rest ? TB.restW : H.W, bx = rest ? 0 : H.T[0] - W0[0], by = rest ? 1 : H.T[1] - W0[1], B = Math.hypot(bx, by), sc = (rest ? 1 : 0.86 + 0.14 * smooth((Math.max(s.w, s.k) - 0.2) / 0.5)) * s.big, up = rest ? 0 : s.slide || 0;
  // 合掌：手的彎度已經畫在圖裡，只補到兩掌貼齊（手腕最多彎 14 度，不會穿出袖口）。半路上小手臂橫著，手掌先立起來、朝著鏡頭看起來短一點，兩手才不會打叉。換手形以前垂著的手先抬腕（pre），換過去方向才接得上
  const pre = rest && s.k > 0 ? smooth((s.k - 0.24) / (INHAND - 0.24)) : 0, mid = s.k > 0 ? smooth((s.k - 0.54) / 0.12) * (1 - smooth((s.k - 0.66) / 0.34)) : 0, lim = s.k > 0 ? (14 + 20 * mid) * smooth((s.k - 0.53) / 0.17) - 9 * (1 - smooth((s.k - INHAND) / 0.15)) : 14, near = rest ? 0.24 * pre : s.k > 0 ? 0.42 * (1 - smooth((s.k - INHAND) / 0.42)) : 0, flat = PALM[s.hand] ? clamp(PALM[s.hand] - ((d) => d - 360 * Math.round(d / 360))(((a - a0) * 180) / Math.PI), -lim, 14) + (s.hand === 'clap' ? -clapGap(s) * 0.25 : 0) : 0;
  const turn = 1 - 0.5 * Math.exp(-(((s.w - 0.24) / 0.09) ** 2)), un = rest ? 1.7 : 1, h = ((rest ? s.h * (1 - 0.4 * pre) - 22 * pre + (SUT.still ? 0 : 2 * Math.sin(S.t * 1.6 + 1 + s.i)) : s.k > 0 ? clamp(s.h * 0.6 + flat, -lim - 3, 24) : s.h + flat * smooth(s.on)) * Math.PI) / 180, tip = (s.tip * Math.PI) / 180, c0 = Math.cos(a0), n0 = Math.sin(a0), c = Math.cos(a), n = Math.sin(a);
  const deep = Q.stand ? Math.max(4, Math.hypot(O[0] - s.fr[rc][0], O[1] - s.fr[rc][1]) * 0.58 - 20 * Math.abs(Math.sin(h))) / (Math.hypot(M[0][0], M[1][0]) * sc) : 1e9;   // 手腕最多伸到袖口上緣：袖口斜著看變短時，手腕不會從另一頭露出來
  return (x, y) => {
    let far = ((x - W0[0]) * bx + (y - W0[1]) * by) / B; if (far < -deep) { const e = (-deep - far) / B; x += bx * e; y += by * e; far = -deep; } if (near && far > 0) { const e = (near * far) / B; x -= bx * e; y -= by * e; } let q = tip ? armTurn(x, y, [W0[0] + (bx / B) * 186, W0[1] + (by / B) * 186], tip * smooth((far - 124) / 330)) : [x, y]; if (h) q = armTurn(q[0], q[1], W0, h * smooth((far + 10) / (110 * un)));
    const ex = M[0][0] * q[0] + M[0][1] * q[1] + M[0][2] - O0[0], ey = M[1][0] * q[0] + M[1][1] * q[1] + M[1][2] - O0[1], u = (ex * c0 + ey * n0) * turn * sc, v = (-ex * n0 + ey * c0) * sc * (1 - 0.16 * Math.sin(Math.PI * clamp(s.w)) ** 1.5) - up; return s.out(O[0] + u * c - v * n, O[1] + u * n + v * c); };
}
function suitHand(s, look) { if (S.cat && catHand(s, look)) return; const nm = 'suit_h_' + (HPIC[s.hand] || s.hand); if (TEX[nm]) draw(TEX[nm], A.at[nm], { move: handAt(s), n: 14, m: 20, fine: !SUT.rough, ...look }); }
// 像素塊：都由程式畫，永遠是正方形。[x, y, 角度, 邊長, 顏色, 亮不亮, 編號]
let SOFTSQ; const softSq = () => { if (!SOFTSQ) { const c = document.createElement('canvas'); c.width = c.height = 20; const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(1, 1, 18, 18); SOFTSQ = texture(c); } return SOFTSQ; };   // 邊緣留一格透明，轉斜了也不會有鋸齒
let GLOWSQ; const glowTex = () => { if (!GLOWSQ) { const c = document.createElement('canvas'); c.width = c.height = 96; const g = c.getContext('2d'); g.shadowColor = '#fff'; g.shadowOffsetX = 200; g.fillStyle = '#fff'; for (const [b, k] of [[9, 1], [12, 1], [26, 0.75]]) { g.shadowBlur = b; g.globalAlpha = k; g.globalCompositeOperation = 'lighter'; g.fillRect(28 - 200, 28, 40, 40); } GLOWSQ = texture(c); } return GLOWSQ; };   // 方形的光：貼著方塊邊緣亮一圈
function pixDraw(cells, look, hot = 0, halo = 0.85, ink = null) {   // ink：白毛上的字，光改成同色的暈（疊亮在白色上看不見）
  const T = look.tint || [1, 1, 1], z = SUT.still ? 1 : S.lk > 0 ? 1 + (big.her - 1) * smooth(S.lk) : 1;
  for (const lit of [1, 0]) for (const [x, y, a, s0, col, on, id] of cells) {
    if (!on) continue; const s = s0 * z, c = Math.cos(a), n = Math.sin(a), tw = (SUT.still ? 1 : 0.985 + 0.02 * Math.sin(S.t * 2.6 + id * 1.9)) + hot * 0.1, e = s / 2, turn = (px, py) => { const dx = px - x, dy = py - y; return [x + dx * c - dy * n, y + dx * n + dy * c]; };
    if (lit && ink) draw(glowTex(), [x - s * 1.1, y - s * 1.1, s * 2.2, s * 2.2], { move: turn, n: 1, alpha: (0.3 + hot * 0.2) * (look.alpha ?? 1), tint: ink.map((v, j) => v * T[j]) });
    else if (lit) { const m = 0.9 + 0.1 * Math.sin(S.t * 2.6 + id * 1.9) + hot * 0.25, c2 = col[0] > 0.7 ? [0.86, 0.03, 0.72] : [0, 0.52, 0.6]; draw(glowTex(), [x - s * 1.2, y - s * 1.2, s * 2.4, s * 2.4], { move: turn, n: 1, additive: true, alpha: halo * m, tint: c2.map((v, j) => v * T[j]) }); }
    else draw(softSq(), [x - e * 1.111, y - e * 1.111, s * 1.111, s * 1.111], { move: turn, n: 1, ...look, tint: col.map((v, j) => Math.min(1, v * tw) * T[j]) });
  }
}
let HALOSQ; const haloSq = () => { if (!HALOSQ) { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), I = g.createImageData(128, 128); for (let y = 0; y < 128; y++) for (let x = 0; x < 128; x++) { const dx = Math.max(0, Math.abs(x - 63.5) - 19), dy = Math.max(0, Math.abs(y - 63.5) - 19), d = Math.hypot(dx, dy) / 2.9, o = (y * 128 + x) * 4; I.data[o] = I.data[o + 1] = I.data[o + 2] = 255; I.data[o + 3] = 250 * Math.exp(-((d / 3.3) ** 1.25)) * clamp((14.5 - d) / 4); } g.putImageData(I, 0, 0); HALOSQ = texture(c); } return HALOSQ; };   // 光暈：照設定圖量到的衰減，貼邊最濃、八個像素外淡掉
const quadMap = (p, k) => { const cx = (p[0][0] + p[1][0] + p[2][0] + p[3][0]) / 4, cy = (p[0][1] + p[1][1] + p[2][1] + p[3][1]) / 4; return (u, v) => { const a = (1 - u) * (1 - v), b = u * (1 - v), c = u * v, d = (1 - u) * v; return [cx + (a * p[0][0] + b * p[1][0] + c * p[2][0] + d * p[3][0] - cx) * k, cy + (a * p[0][1] + b * p[1][1] + c * p[2][1] + d * p[3][1] - cy) * k]; }; };
function pixQuad(cells, look, halo = 0.96) {                       // 設定圖原本的像素塊：每格一張小圖，四個角各自貼在布上，跟著布歪、跟著布轉
  const T = look.tint || [1, 1, 1], N = SUIT().px, G = SUIT().glow || [[0.7, 0.045, 0.56], [0.05, 0.45, 0.62], 1];   // glow：淺色衣服的光要淡，不然像沾到髒
  for (const lit of [1, 0]) for (const { p, t, c, on, id, h = 1 } of cells) {
    if (!on) continue; const w = SUT.still ? 0 : Math.sin(S.t * 2.6 + id * 1.9);
    if (lit) { const g = c[0] > 0.7 ? G[0] : G[1]; draw(haloSq(), [0, 0, 1, 1], { move: quadMap(p, 3.2), n: 1, alpha: G[2] * halo * h * (0.97 + 0.03 * w) * (look.alpha ?? 1), tint: g.map((v, j) => v * T[j]) }); }
    else draw(TEX[sx('px')], [0, 0, 1, 1], { move: quadMap(p, 1.19), n: 1, uv: [t / N, 0, (t + 1) / N, 1], fine: !SUT.rough, ...look, tint: T.map((v) => v * (1 + 0.025 * w)) });
  }
}
const zigGo = (s) => clamp((Math.max(s.w, s.k) - 0.4) / 0.42);
const quadAt = (s, v, dx = 0) => {                                 // 整格跟著布轉、移，不跟著布擠。cl＝拍手設定圖上的位置，往胸前彎時跟著布上的畫一起換過去
  const one = (v) => { const p = tubeAt(s, v.r, v.k), a = tubeAx(s, v.r, v.k), d = a - v.a, c = Math.cos(d) * s.z, n = Math.sin(d) * s.z, x = p[0] + Math.cos(a) * dx, y = p[1] + Math.sin(a) * dx; return v.q.map(([u, w]) => [x + u * c - w * n, y + u * n + w * c]); }, [f0, f1] = SUIT().fold ? FOLD : [0.1, 0.5], z = v.cl && s.k > f0 ? smooth((s.k - f0) / (f1 - f0)) : 0, A = one(v);
  if (!z) return A; const B = one(v.cl); return A.map((p, i) => [p[0] + (B[i][0] - p[0]) * z, p[1] + (B[i][1] - p[1]) * z]); };   // 整格跟著布轉、移，不跟著布擠
const hopOf = (id, n) => { const b = (S.t + 1.7) / 3.4, k = (b % 1) * 3.4; return !SUT.still && Math.floor(b) % n === id && k < 0.5 ? (Math.round(Math.sin((k / 0.5) * Math.PI) * 2) / 2) * 0.6 : 0; };   // 偶爾有一格跳開再歸位
function armPix(s, look) {                                         // 袖子上的方框、像素、舉手後的字
  const Q = SUIT(), go = Math.max(clamp((s.w - 0.56) / 0.36), s.on), cells = [], n = Q.trio[0].length, m = Q.zig.length;
  if (!s.i && TEX[sx('box')]) { const b = Q.box, r = b.A[0] + (b.B[0] - b.A[0]) * s.w, c = b.A[1] + (b.B[1] - b.A[1]) * s.w, p = tubeAt(s, r, c), a = tubeAx(s, r, c) + (b.a ? b.a[0] + (b.a[1] - b.a[0]) * s.w : -0.208 - 0.092 * s.w), k = Math.cos(a), t = Math.sin(a), z = 1 - (1 - (b.c || 1)) * smooth((s.k - 0.1) / 0.4), gx = (b.g ? 1 + (b.g[0] - 1) * s.w : 1.01 - 0.07 * s.w) * z, gy = (b.g ? 1 + (b.g[1] - 1) * s.w : 1.01 - 0.13 * s.w) * z; draw(TEX[sx('box')], [-b.w / 2, -b.h / 2, b.w, b.h], { move: (x, y) => [p[0] + x * gx * k - y * gy * t, p[1] + x * gx * t + y * gy * k], n: 1, fine: true, ...look }); }
  Q.trio[s.i].forEach((v, k) => cells.push({ ...v, p: quadAt(s, v, hopOf(k, 7) * 13), on: go < (k + 0.6) / (n + 0.4), id: k }));
  if (s.i) Q.zig.forEach((v, k) => { if (v.low || !inFront(s)) cells.push({ ...v, p: quadAt(s, v), on: zigGo(s) < (v.o + 0.6) / (m + 0.4), id: k + 3 }); });
  pixQuad(cells, look); if (go <= 0.02 || !(s.q || SUT.word)) return;
  const word = SUT.word || S.cuff || WORD_OF[S.pose] || WORD[s.use], r = Q.wordr || 14.35, p = tubeAt(s, r, 5); let a = tubeAx(s, r, 5); if (Math.cos(a) < 0) a += Math.PI; const k = Math.cos(a), t = Math.sin(a), W = [];
  const put = (dx, dy, z, g) => W.push([p[0] + dx * k - dy * t, p[1] + dx * t + dy * k, a, z, Q.ink || [1, 0.56, 0.99], go > (g + 0.5) / 3, W.length + 5]);
  if (word === 'bars') for (let i = 0; i < 5; i++) { const z = 5.2, h = 1 + Math.round(clamp(RB.beat * 1.7 * (0.75 + 0.35 * Math.sin(S.t * (9 + i * 2.3) + i * 2.1))) * 3.4); for (let y = 0; y < h; y++) put((i - 2) * z * 1.55, (2 - y) * z, z * 0.92, Math.min(2, Math.floor(i * 0.6))); }
  else if (word) { const wid = [...word].map((ch) => (GLYPH[ch] || ['...'])[0].length), cols = wid.reduce((q, v) => q + v + 1, -1), z = Math.min(4.7, 66 / cols); [...word].forEach((ch, i) => (GLYPH[ch] || []).forEach((row, y) => [...row].forEach((v, x) => { if (v !== 'X') return; const q = wid.slice(0, i).reduce((u, v) => u + v + 1, 0) + x; put((q - (cols - 1) / 2) * z, (y - 2) * z, z * 0.94, Math.min(2, Math.floor((q / cols) * 3))); }))); }
  pixDraw(W, look, s.q ? Math.max(0, Math.sin((S.t - s.q.m.t0) * 7.2)) * 0.8 : 0, 0.55, Q.ink);
}
function zigUpper(s, look) { const Q = SUIT(), m = Q.zig.length; if (s.i && inFront(s)) pixQuad(Q.zig.map((v, k) => ({ ...v, p: quadAt(s, v), on: !v.low && zigGo(s) < (v.o + 0.6) / (m + 0.4), id: k + 3 })), look); }
// ----- 背帶、包包：一張圖。扣環、三顆方塊、包包都是硬的，只會平移和轉；會彎的只有中間的布和右邊繞到背後那段帶子
const SDIR = [0.358, 0.934], SSPAN = [[36, 75], [99, 133], [138, 168.5], [173, 206]], SBAG = 224;
const turnAt = (q, x, y) => { const dx = x - q.c[0], dy = y - q.c[1]; return [q.p[0] + dx * q.k - dy * q.s, q.p[1] + dx * q.s + dy * q.k]; };
function strapNow() {
  const Q = SUIT().strap; if (SU.st === S.t && SU.sb) return SU.sb; SU.st = S.t; const [cx, cy] = Q.ring, T = Q.top, q0 = suitMove(cx, cy), u = suitMove(cx - 60, cy), v = suitMove(cx + 60, cy), z = Math.hypot(v[0] - u[0], v[1] - u[1]) / 120, still = SUT.still;
  const a = Math.atan2(v[1] - u[1], v[0] - u[0]) + (still ? 0 : cap6(RB.bag, 7) * 0.0085 + 0.007 * Math.sin(S.t * 1.3)), sw = still ? [0, 0] : [cap6(RB.strap * 1.5, 7) + cap6(RB.bag * 0.6, 4), cap6(RB.bagy || 0, 6)], bag = { c: Q.ring, p: [q0[0] + sw[0], q0[1] + sw[1]], k: Math.cos(a) * z, s: Math.sin(a) * z };
  const C = [T, ...Q.seg, Q.ring], M = [suitMove(...T), ...Q.seg.map(([x, y, w]) => { const p = suitMove(x, y); return [p[0] + sw[0] * w, p[1] + sw[1] * w]; }), bag.p];
  const seg = Q.seg.map((g, i) => { const b = Math.atan2(M[i + 2][1] - M[i][1], M[i + 2][0] - M[i][0]) - Math.atan2(C[i + 2][1] - C[i][1], C[i + 2][0] - C[i][0]); return { a: SSPAN[i][0], b: SSPAN[i][1], c: [g[0], g[1]], p: M[i + 1], k: Math.cos(b) * z, s: Math.sin(b) * z }; }); seg.push({ ...bag, a: SBAG, b: 9999 });
  return (SU.sb = { seg, bag });
}
function strapMove(x, y) {
  const Q = SUIT().strap, { seg, bag } = strapNow(), z = Q.z || 1, xo = (x - (Q.o?.[0] || 0)) / z, v = ((x - Q.top[0]) * SDIR[0] + (y - Q.top[1]) * SDIR[1]) / z, mix = (a, b, w) => [a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w];
  if (xo > 1022 || v >= SBAG) { const w = smooth((xo - 1169) / 24), R = turnAt(bag, x, y); return w > 0 ? mix(R, suitMove(x, y), w) : R; }
  let lo = null, a0 = 8; for (const q of seg) { if (v < q.a) { const w = clamp((v - a0) / (q.a - a0)); return mix(lo ? turnAt(lo, x, y) : suitMove(x, y), turnAt(q, x, y), w); } if (v <= q.b) return turnAt(q, x, y); lo = q; a0 = q.b; }
  return turnAt(bag, x, y);
}
// ----- 包包上的貓：細亮線。眼睛、嘴巴照她的狀態換，自己會眨眼、左右看。畫在小畫布上，整張跟著包包硬轉
const CATL = [[1159, 570], [1166.6, 567.2], [1169, 571.8], [1175.4, 571.2], [1177, 575.4], [1212.2, 562.7], [1211.4, 558.1], [1216.4, 555.6], [1215.9, 551], [1223, 549], [1235.6, 582.6], [1231.2, 584.8], [1232, 586.9], [1227.8, 586.6], [1229.8, 592.4], [1182, 608.4], [1180.3, 603], [1171.9, 605.1]];
const BCAT_FACE = { smile: ['happy', 'w'], laugh: ['happy', 'open'], happy: ['happy', 'w'], star: ['star', 'open'], love: ['love', 'w'], surprise: ['wide', 'open'], shock: ['wide', 'open'], angry: ['angry', 'frown'], rage: ['angry', 'open'], sad: ['cry', 'frown'], cry: ['cry', 'frown'], worry: ['cry', 'flat'], sleepy: ['shut', 'flat'], smug: ['open', 'w'], focus: ['angry', 'flat'], wry: ['shut', 'w'], holdlaugh: ['happy', 'w'], mischief: ['open', 'w'] };
const CATB = { x: 1140, y: 530, w: 112, h: 96, z: 1.3 };
function suitCat(look) {
  const Q = SUIT().cat, B = CATB, want = BCAT_FACE[S.cat] || BCAT_FACE[S.expr || POSE_FACE[S.pose] || ARM_FACE[S.pose]] || (S.gaze === 'happy' ? BCAT_FACE.happy : null) || ['open', 'flat'], t = S.t + 0.35, bl = !SUT.still && ((t % 4.3 < 0.13) || (t % 4.3 > 0.26 && t % 13 < 0.4 && t % 4.3 < 0.38)), gz = SUT.still ? 0 : Math.sin(S.t * 0.7) > 0.75 ? 1 : Math.sin(S.t * 0.7) < -0.8 ? -1 : 0;
  let [e, mo] = want, lv = 0; if (e === 'open' && bl) e = 'shut'; if (S.talk && RB.beat > 0.16 && mo !== 'frown') { mo = 'talk'; lv = 1 + Math.round(clamp(RB.beat * 1.5) * 2); } const eg = e === 'open' ? gz : 0, key = [e, mo, eg, lv].join();
  if (!SU.cc) { SU.cc = document.createElement('canvas'); SU.cc.width = B.w * B.z; SU.cc.height = B.h * B.z; }
  if (SU.ck !== key) {
    SU.ck = key; const g = SU.cc.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, SU.cc.width, SU.cc.height); g.setTransform(B.z, 0, 0, B.z, -B.x * B.z, -B.y * B.z); g.lineJoin = 'miter'; g.lineCap = 'butt';
    const line = (p, w = 2.7, close) => { g.lineWidth = w; g.beginPath(); p.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); if (close) g.closePath(); g.stroke(); }, rect = (x, y, w, h) => g.fillRect(x - w / 2, y - h / 2, w, h);
    const ink = () => {
      line(CATL, 2.5, true);
      const at = (x, y, f) => { g.save(); g.translate(x, y); g.rotate(Q.a); g.translate(eg * 3, 0); f(); g.restore(); }, eye = (x, y, r) => at(x, y, () => {
        if (e === 'open') { g.globalAlpha = 0.8; rect(0, 0, 10, 6.9); } else if (e === 'shut') rect(0, 1.5, 11, 2.6); else if (e === 'happy') line([[-6, 3], [0, -3], [6, 3]], 2.8); else if (e === 'wide') { rect(0, 0, 10, 10); g.clearRect(-2.4, -2.4, 4.8, 4.8); }
        else if (e === 'cry') { rect(0, -2.6, 11, 2.6); rect(0, 3, 3.2, 8.4); } else if (e === 'angry') { g.beginPath(); g.moveTo(r ? 6 : -6, -4.5); g.lineTo(r ? 6 : -6, 4); g.lineTo(r ? -6 : 6, 4); g.lineTo(r ? -6 : 6, 1.2); g.closePath(); g.fill(); }
        else if (e === 'love') { g.beginPath(); g.moveTo(0, 5.5); g.lineTo(-6, -0.5); g.lineTo(-6, -3); g.lineTo(-3.4, -4.6); g.lineTo(0, -2); g.lineTo(3.4, -4.6); g.lineTo(6, -3); g.lineTo(6, -0.5); g.closePath(); g.fill(); }
        else if (e === 'star') { g.beginPath(); for (let i = 0; i < 8; i++) { const q = (i * Math.PI) / 4, m = i % 2 ? 2.2 : 6.4; g[i ? 'lineTo' : 'moveTo'](Math.sin(q) * m, -Math.cos(q) * m); } g.closePath(); g.fill(); } });
      eye(1182.7, 588.7, 0); eye(1216.8, 577.4, 1);
      at(1202.5, 590.8, () => { if (mo === 'flat') { g.save(); g.shadowBlur = 0; g.fillStyle = 'rgba(224,212,255,.4)'; rect(0, 0, 20.4, 6.6); g.restore(); } else if (mo === 'w') line([[-8, -2], [-4, 2.4], [0, -2], [4, 2.4], [8, -2]], 2.5); else if (mo === 'open') rect(0, 1, 11, 8); else if (mo === 'talk') rect(0, 0.6, 11, 2.2 + lv * 2.2); else line([[-7, 3], [0, -2.4], [7, 3]], 2.5); });
    };
    g.strokeStyle = g.fillStyle = 'rgba(190,220,255,.75)'; g.shadowColor = 'rgba(150,200,255,1)'; for (const b of [10, 5, 5, 5]) { g.shadowBlur = b * B.z; ink(); } g.shadowBlur = 0; g.strokeStyle = g.fillStyle = 'rgba(250,253,255,.95)'; ink(); SU.ct = texture(SU.cc, SU.ct);
  }
  const k = Q.k; draw(SU.ct, [Q.at[0] + (B.x - 1197.9) * k, Q.at[1] + (B.y - 580.1) * k, B.w * k, B.h * k], { move: (x, y) => turnAt(strapNow().bag, x, y), n: 2, tint: look.tint, alpha: look.alpha });
}
// ----- 胸前螢幕：一顆一顆的燈。ERROR 照設定圖的點，其他字用細一點的燈排出來，太長就跑馬燈
const LEDF = { E: ['XXXX', 'X...', 'X...', 'XXXX', 'X...', 'X...', 'XXXX'], R: ['XXX.', 'X..X', 'X..X', 'XXX.', 'X..X', 'X..X', 'X..X'], O: ['.XXX.', 'X...X', 'X...X', 'X...X', 'X...X', 'X...X', '.XXX.'] }, LEDX = [8.9, 29.5, 51.8, 73.8, 96.4], LEDY = [6.9, 11.4, 15.6, 19.6, 23.8, 27.9, 32.1];
function suitLed() {
  const Q = SUIT().led, [text, color] = catBadge(), since = S.t - S.badgeAt, z = 2.4, err = text === 'ERROR', jit = SUT.still ? 0 : err ? (S.t % 1.7 < 0.1 ? (Math.floor(S.t / 1.7) % 2 ? 1 : -1) : 0) : 0, p = 2.12, cols = Math.floor((118.5 - 5) / p), rows = 16, LH = Q.lh || 39, dy = (LH - 39) / 2;
  if (!SU.lc) { SU.lc = document.createElement('canvas'); SU.lc.width = 118.5 * z; SU.lc.height = Math.round(LH * z); SU.lw = document.createElement('canvas'); }
  if (!err && SU.lt !== text) { SU.lt = text; const c = SU.lw, g = c.getContext('2d', { willReadFrequently: true }), f = '900 15px "Noto Sans TC",sans-serif'; g.font = f; c.width = Math.max(1, Math.ceil(g.measureText(text).width)); c.height = rows; g.font = f; g.textBaseline = 'middle'; g.fillStyle = '#fff'; g.fillText(text, 0, rows / 2 + 0.5); SU.ld = g.getImageData(0, 0, c.width, rows); }
  const wd = err ? 0 : SU.ld.width, off = wd <= cols ? -Math.floor((cols - wd) / 2) : Math.floor(since * 24) % (wd + cols) - cols, key = [text, color, jit, off, LH].join('|');
  if (SU.lk !== key) {
    SU.lk = key; if (SU.lc.height !== Math.round(LH * z)) SU.lc.height = Math.round(LH * z); const g = SU.lc.getContext('2d'); g.setTransform(z, 0, 0, z, 0, 0); g.clearRect(0, 0, 118.5, LH); const dot = [], add = (x, y, r) => dot.push([x, y, r]);
    if (err) [...text].forEach((ch, i) => LEDF[ch].forEach((row, y) => [...row].forEach((v, x) => { if (v === 'X') add(LEDX[i] + x * (ch === 'O' ? 3.75 : 4.4) + jit * 4.4, LEDY[y] + dy, 2.15); })));
    else for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) { const q = x + off; if (q >= 0 && q < wd && SU.ld.data[(y * wd + q) * 4 + 3] > 110) add(3.6 + x * p, 3.6 + y * p + dy, 1.02); }
    const hex = (c, q, w) => { const v = [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)); return `rgb(${v.map((n) => Math.round(n * q + (255 - n * q) * w)).join()})`; }, ring = color === '#ff4a4a' ? '#ff2630' : color, all = (k) => { g.beginPath(); for (const [x, y, r] of dot) { g.moveTo(x + r * k, y); g.arc(x, y, r * k, 0, 7); } g.fill(); };
    g.globalAlpha = 1; const pg = g.createLinearGradient(0, 0, 0, LH); pg.addColorStop(0, 'rgba(8,2,5,.72)'); pg.addColorStop(0.5, 'rgba(14,3,7,.5)'); pg.addColorStop(1, 'rgba(6,1,3,.72)'); g.fillStyle = pg; g.fillRect(0, 0, 118.5, LH); g.fillStyle = g.shadowColor = hex(ring, 0.6, 0); g.globalAlpha = 0.6; for (const b of [14, 7, 3.5]) { g.shadowBlur = b * z; all(0.95); } g.globalAlpha = 1; g.fillStyle = g.shadowColor = ring; g.shadowBlur = 0.9 * z; all(1); g.fillStyle = g.shadowColor = hex(ring, 1, err ? 0.3 : 0.45); g.shadowBlur = 0.9 * z; all(0.5); g.shadowBlur = 0; SU.lx = texture(SU.lc, SU.lx);
  }
  draw(SU.lx, [Q.x, Q.y, Q.w, Q.h], { move: suitMove, n: 6, m: 3 });
}
// ----- 全身（畫布夠高才有：FULL）：兩條腿、裙子、側邊吊帶。腳底不動，骨盆跟著上半身，大腿到腳踝慢慢跟上
const lowOn = () => FULL && SUIT().low && TEX[sx('legs')] && TEX[sx('skirt')];
const LOW = { t: -9, skx: 0, sky: 0, tail: 0 };
const hipLocal = (x, y) => (SUT.still ? [x, y] : bodyLocal(x + RB.tw * 0.35 + cap6(RB.hem || 0, 7) * 0.35, y));        // 骨盆：跟著上半身，扭腰只跟三成
function lowStep() {
  if (SUT.still) { LOW.skx = LOW.sky = LOW.tail = 0; return; }
  const dt = clamp(S.t - LOW.t, 0, 0.1); if (!dt) return; if (dt >= 0.1) for (const k of ['skx', 'sky', 'tail']) delete SP['low' + k]; LOW.t = S.t;
  const p = hipLocal(1026, 960), x = p[0] - 1026, y = p[1] - 960;
  LOW.skx = cap6(spring('lowskx', x, 8, 0.22, dt) - x, 9); LOW.sky = cap6(spring('lowsky', y, 10, 0.3, dt) - y, 9); LOW.tail = cap6((spring('lowtail', x, 5, 0.12, dt) - x) * 0.022, 0.2) + 0.02 * Math.sin(S.t * 1.3 + 0.7);      // 裙襬、吊帶慢半拍
}
function legMove(x, y) {
  if (SUT.still) return [x, y]; const L = SUIT().low, w = 1 - smooth((y - 940) / (L.ankle - 940)), p = hipLocal(x, y); return seatMap(x + (p[0] - x) * w, y - S.leap + (p[1] - y + S.leap) * w);
}
function skirtLocal(x, y) {
  if (SUT.still) return [x, y];
  const p = hipLocal(x, y), v = clamp((y - 900) / (SUIT().low.skirt_y - 900)), k = v ** 1.4, u = (x - 1026) / 170;
  return [p[0] + (LOW.skx * 0.9 + 0.9 * Math.sin(S.t * 1.7 + x * 0.035) + u * clamp(-LOW.sky, -4, 6) * 0.8) * k, p[1] + (LOW.sky * 0.5 - Math.abs(LOW.skx) * 0.12 * u * Math.sign(LOW.skx) + 0.5 * Math.sin(S.t * 1.7 + 0.9 + x * 0.05)) * k];
}
const skirtMove = (x, y) => (SUT.still ? [x, y] : seatMap(...skirtLocal(x, y)));
function tailMove(x, y) { if (SUT.still) return [x, y]; const L = SUIT().low, [cx, cy] = L.pin, o = skirtLocal(cx, cy), b = LOW.tail, c = Math.cos(b), n = Math.sin(b), dx = x - cx, dy = y - cy; return seatMap(o[0] + dx * c - dy * n, o[1] + dx * n + dy * c); }
// 襪子上的像素愛心：會跳，開心、害羞時跳得快一點。大腿上的小方塊輪流換位置亮
const HEARTPX = [['.XX.XX.', 'XXXXXXX', 'XXXXXXX', '.XXXXX.', '..XXX..', '...X...'], ['.XX.XX.', 'X..X..X', 'X.....X', '.X...X.', '..X.X..', '...X...']], FASTBEAT = new Set(['shy', 'star', 'happy', 'laugh', 'happycry', 'surprise', 'shock', 'wink']);
const HEARTT = []; const heartTex = (o) => { if (!HEARTT[o]) { const z = 12, c = document.createElement('canvas'); c.width = 9 * z; c.height = 8 * z; const g = c.getContext('2d'); g.fillStyle = '#fff'; HEARTPX[o].forEach((r, j) => [...r].forEach((v, i) => { if (v === 'X') g.fillRect((i + 1) * z, (j + 1) * z, z, z); })); HEARTT[o] = texture(c); } return HEARTT[o]; };
function lowPix(look) {
  const L = SUIT().low, H = L.heart, T = look.tint || [1, 1, 1], pal = L.pal || [[0.62, 0.9, 1], [0.82, 0.74, 1], [1, 0.72, 0.96]], still = SUT.still;
  const run = (k) => (still || !L.pal ? 1 : 1 - 0.62 * Math.exp(-((((S.t * 0.36 + k * 0.077) % 1 - 0.5) / 0.07) ** 2)));      // 冬黑：像素由下往上一塊一塊閃過去
  if (L.pix) pixDraw(L.pix.map(([x, y, s, c], k) => { const h = still ? 0 : hopOf(k, 4) * 5, p = legMove(x + h, y), q = legMove(x + h + 10, y); return [p[0], p[1], Math.atan2(q[1] - p[1], q[0] - p[0]), s * run(k), pal[c], 1, 40 + k]; }), look, 0, 0.42);
  if (!H) return; const fast = FASTBEAT.has(S.expr), f = fast ? 1.9 : 1.15, u = (S.t * f) % 1, beat = still ? 0 : Math.exp(-(((u - 0.12) / 0.07) ** 2)) + 0.6 * Math.exp(-(((u - 0.36) / 0.08) ** 2)), z = 1 + (fast ? 0.16 : 0.1) * beat, w = (H.w * 9) / 7, h = (w * 8) / 9;
  const at = (k) => ({ move: (x, y) => legMove(H.x + (x - H.x) * k, H.y + (y - H.y) * k), n: 2 }); draw(haloTex(), [H.x - 34, H.y - 34, 68, 68], { ...at(z), additive: !H.hollow, alpha: (H.hollow ? 0.12 + 0.22 * beat : 0.3 + 0.35 * beat) * (look.alpha ?? 1), tint: (H.hollow ? [1, 0.62, 0.9] : [0.95, 0.4, 1]).map((v, i) => v * T[i]) });      // 白襪子上疊亮看不見，改成淡粉紅的暈
  draw(heartTex(H.hollow ? 1 : 0), [H.x - w / 2, H.y - h / 2, w, h], { ...at(z), ...look, tint: (H.c || [0.96 + 0.04 * beat, 0.66 + 0.12 * beat, 1]).map((v, i) => v * T[i]) });
  pixDraw(H.dots.map(([x, y, s], k) => { const v = still ? 0 : (S.t * 0.22 + k * 0.27) % 1, up = still ? 0 : 9 * smooth((v - 0.55) / 0.45), p = legMove(x, y - up), a = still ? 1 : 1 - smooth((v - 0.8) / 0.2) + smooth((0.12 - v) / 0.12) * 0; return [p[0], p[1], 0, s * (0.55 + 0.45 * a) * smooth(still ? 1 : v / 0.1 + 0.01), [0.86, 0.68, 1], a > 0.05, 50 + k]; }), look, 0, 0.35);
}
function suitLow(look) {
  lowStep(); const L = SUIT().low, o = (n) => A.at[sx(n)], hem = (x) => { return suitLocal(x, SUIT().hem - 8)[1] - skirtLocal(x, SUIT().hem - 8)[1]; };
  draw(TEX[sx('legs')], o('legs'), { move: legMove, n: 24, m: 60, fine: !SUT.rough, ...look }); lowPix(look);
  draw(TEX[sx('legsh')], o('legsh'), { move: (x, y) => { const p = legMove(x, y), q = skirtLocal(x, L.skirt_y)[1] - hipLocal(x, L.skirt_y)[1]; return [p[0], p[1] + q * SEAT.z]; }, n: 24, m: 8, ...look });
  if (TEX[sx('tail')]) draw(TEX[sx('tail')], o('tail'), { move: tailMove, n: 4, m: 16, fine: !SUT.rough, ...look });
  draw(TEX[sx('skirt')], o('skirt'), { move: skirtMove, n: 40, m: 20, fine: !SUT.rough, ...look });
  draw(TEX[sx('skirtsh')], o('skirtsh'), { move: (x, y) => { const p = skirtMove(x, y); return [p[0], p[1] + hem(x) * SEAT.z]; }, n: 30, m: 6, ...look });      // 帽T下襬落在裙子上的影子：跟著下襬上下
}
// ----- 照順序畫：身體 → 螢幕、胸口三格 → 左手 → 背帶包包 → 右手；抬起來的小手臂等頭髮畫完再畫（suitFront）
function suitBody(look) {
  if (cosOn()) { cosBody(look); return; }
  const Q = SUIT(), [L, R] = suitState().arm; if (lowOn()) suitLow(look); draw(TEX[sx('body')], A.at[sx('body')], { move: suitMove, n: 48, m: 84, fine: !SUT.rough, ...look }); suitLed();
  const chestPix = () => pixQuad(Q.chest.map((v, k) => { const p = v.q.map(([x, y]) => suitMove(x, y)), h = hopOf(k, 5), [hx, hy] = Q.hop || [12, 0]; if (h) for (const c of p) { c[0] += h * hx; c[1] += h * hy; } return { ...v, p, on: 1, id: k + 11 }; }), look);
  if (Q.fold) chestPix();
  for (const s of [L, R]) { const k = s.i ? 'R' : 'L', dn = 1 - smooth(Math.max(s.w, s.k) / 0.5), up = smooth((s.up - 0.1) / 0.75); for (const [n, a] of [['sd' + k, dn], ['su' + k, up]]) if (a > 0.004 && TEX[sx(n)] && !SUT.skip?.includes(n)) draw(TEX[sx(n)], A.at[sx(n)], { move: suitMove, n: 14, m: 30, fine: !SUT.rough, ...look, alpha: a * (look.alpha ?? 1) }); }   // 袖子壓在身體旁的影子、舉手時腋下的折痕
  if (!Q.fold) chestPix();      // 冬黑胸口的像素塊在影子上面，才不會被蓋淡
  if (!SUT.still) draw(haloTex(), [(Q.neck?.[0] ?? 1033) - 18, (Q.neck?.[1] ?? 521.5) - 11.5, 36, 23], { move: suitMove, n: 2, additive: true, alpha: 0.35 + 0.3 * Math.sin(S.t * 2.4), tint: [0.4, 0.95, 1] });
  const pom = Q.cords && WEAR[S.outfit || '']?.cord.fur; LURE.on = false; if (Q.cords && !pom) suitCords(look);                      // 帽繩在背帶底下（照立繪），舉起來的手也蓋得住
  armUpper(L, look); if (!inFront(L)) armFore(L, look);
  const near = SUT.nocells ? null : cellsOf(sx('bag'), 60, 64);
  if (!SUT.skip?.includes('bagsh')) for (const q of [0.45, 0.75, 1.05]) draw(TEX[sx('bag')], A.at[sx('bag')], { move: (x, y) => { const p = strapMove(x, y), k = smooth((x - 975) / 40) * smooth((y - 745) / 40); return [p[0] - (3 - 1.5 * k) * q, p[1] + (3 + 7 * k) * q]; }, n: 60, m: 64, cells: near, tint: [0, 0, 0], add: (Q.cast || [0, 0, 0]).slice(0, 3), alpha: (Q.cast?.[3] ?? 0.17) * (look.alpha ?? 1) });   // 背帶、包包落在衣服上的影子
  draw(TEX[sx('bag')], A.at[sx('bag')], { move: strapMove, fine: !SUT.rough, ...look, n: 90, m: 96, cells: SUT.nocells ? null : cellsOf(sx('bag'), 90, 96) }); suitCat(look);
  if (!SUT.still) Q.strap.seg.slice(1).forEach(([x, y], i) => { const v = Math.max(0, Math.cos((S.t * 1.6 - (2 - i) / 3) * 6.283)) ** 3 * 0.42 + (S.talk ? 0.14 : 0), p = turnAt(strapNow().seg[i + 1], x, y); if (v > 0.02) draw(haloTex(), [p[0] - 30, p[1] - 30, 60, 60], { n: 1, additive: true, alpha: v, tint: [[1, 0.42, 0.85], [0.5, 0.72, 1], [0.35, 0.9, 1]][i] }); });
  armUpper(R, look); zigUpper(R, look); if (pom) suitCords(look); if (!inFront(R)) armFore(R, look);      // 冬裝的帽繩有毛球，垂在背帶和上臂前面（12-26 的樣子）；畫在上臂底下的話，搖頭時毛球會被袖子切平
}
// ----- 帽繩（設定圖上有的衣服才畫，kit.py 的 cords）：繩子自己會擺，跟著帽子走；畫在兩倍大的小畫布上，近景才不會糊
const CORD = { x: 850, y: 530, w: 360, h: 270, z: 2 };
function suitCords(look) {
  const { x, y, w, h, z } = CORD; if (!CORD.c) { CORD.c = document.createElement('canvas'); CORD.c.width = w * z; CORD.c.height = h * z; }
  const g = CORD.c.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, w * z, h * z); g.setTransform(z, 0, 0, z, -x * z, -y * z); drawCords(g, SUIT().cords.map((v, i) => [i, ...v])); CORD.t = texture(CORD.c, CORD.t);
  const C = SUIT().cast || [0, 0, 0]; for (const q of [0.6, 1.1]) draw(CORD.t, [x, y, w, h], { move: (X, Y) => { const p = suitMove(X, Y); return [p[0] + 2.4 * q, p[1] + 3 * q]; }, n: 12, m: 12, tint: [0, 0, 0], add: C.slice(0, 3), alpha: (C[3] ?? 0.17) * (look.alpha ?? 1) });      // 繩子落在衣服上的影子
  draw(CORD.t, [x, y, w, h], { move: suitMove, n: 12, m: 12, tint: look.tint, alpha: look.alpha });
}
function suitFront(look) { if (cosOn()) { cosFront(look); return; } for (const s of suitState().arm) if (inFront(s)) armFore(s, look); }
const suitOn = () => SUIT() && armsUp().every(jointWave);
const jointWave = (q) => q && JOINT[q.i].has(q.m.T?.use) && SUIT();
// 還沒有專屬手勢的 8 種整張姿勢：新身體用最接近的手勢演，才不會一瞬間跳回舊衣服（12-28）
Object.assign(ARMS, { arms: {}, hold: ARMS.pray, detective: ARMS.think, cool: ARMS.thumb, head: ARMS.fluster, cheeks: ARMS.pray, tehe: ARMS.peace, panic: ARMS.fluster });
const WORD_OF = { hold: '♥♥', cheeks: '♥♥', tehe: '^_^' }, EDGE_DO = {};
const atEdge = () => S.edge ?? (!PET_ONLY && (S.lk > 0.5 || S.layout === 'news'));   // 她貼著畫面右緣：直播的大螢幕版面自動算，節目自己排版的用 LAB.S.edge 指定
const edgePose = (P) => (!P || !atEdge() || micUp() || !SUIT() ? P
  : (EDGE_DO[S.pose] ||= P.L && P.R && !TOUCH[P.L.use] ? { L: P.L } : P.R && !P.L && ['peace', 'ganba', 'meow'].includes(P.R.use) ? { L: P.R } : P));
const BOUNCE = { cheer: [8, 6], ganba: [6, 6], thumb: [4, 4], wait: [4, 5], point: [4, 5], pray: [3, 4], clap: [4, 7.5] };   // 用力的動作：整個身體一起往上彈 [幾點, 多快]
const wholeNow = () => (suitRig() ? armsUp()[0]?.w : null);
function rigBody(R, look) {
  const a = armsUp(); if (!a.length) draw(TEX['body' + R.s], A.at['body' + R.s], { move: bodyMove, n: 28, m: 18, ...look }); else draw(TEX['wh_' + a[0].w + R.s], A.at['wh_' + a[0].w + R.s], { move: bodyMove, n: 44, m: 36, ...look });
}
function rigArms(R, look) {                                        // 手與前臂的前層：跟整張身體同一張圖、同一張網格，只是畫在帽繩、頭髮前面
  const a = armsUp(); for (const q of a) { const nm = 'af' + q.k + '_' + q.w + R.s; const hn = 'ah' + q.k + '_' + q.w + R.s, o = { n: 44, m: 36, ...look }; if (TEX[nm]) draw(TEX[nm], A.at[nm], { move: bodyMove, ...o }); if (TEX[hn]) draw(TEX[hn], A.at[hn], { move: handMove(q), ...o }); }
}
// 眉毛自己一層（12-28）：所有表情圖都沒有眉毛，由這裡照 A.brows 的形狀畫，任何表情都能配任何眉毛，換表情時眉形滑過去。
// S.brow＝指定眉毛（表情名稱，或 '左|右' 兩邊不同，例如 'angry|worry'）；沒指定就用那張表情自己的眉毛。
// 說話有力就抬、眨眼和笑會跟著動，歪頭時一高一低。平常的臉另外要 brow_hair（瀏海髮線蓋在眉毛上，只跟著頭動）
const BROW_LOW = {angry: [0.0, 0.0], blank: [10.0, 10.0], confused: [0.0, 10.0], cry: [0.7, 0.0], dizzy: [6.4, 5.2], flat: [0.8, 0.5], focus: [1.5, 1.1], grudge: [0.0, 0.0], guilty: [6.8, 8.7], happycry: [1.3, 0.3], holdlaugh: [8.8, 0.9], huff: [0.0, 0.0], laugh: [10.0, 10.0], mischief: [0.2, 0.0], normal: [10.0, 10.0], pout: [0.0, 0.0], rage: [0.0, 0.0], relief: [10.0, 10.0], shock: [1.2, 2.5], shy: [7.5, 7.1], sleepy: [10.0, 10.0], smug: [0.0, 10.0], star: [10.0, 10.0], sulk: [0.0, 0.0], surprise: [10.0, 10.0], wink: [10.0, 10.0], worry: [3.0, 1.2], wry: [8.2, 0.0]};      // 每種眉形往下移多少（左、右）
const BROW = { l: 0, r: 0, t: -9, cur: null, last: '', c: null, tex: null, at: [928, 296, 200, 116], z: 4 };
function brows(eye, look, face, onHead) {
  const B = A.brows; if (!B || !TEX.nobrow) return;                 // 圖沒載到就維持頭上原本畫的那對，不要出現黑塊
  const gap = S.t - BROW.t, dt = Math.max(0, Math.min(0.1, gap)), k = 1 - Math.exp(-dt * 14); BROW.t = S.t;
  const base = onHead ? { up: -4, happy: -2.5, half: 1.2, blink: 1.8, down: 1.5 }[eye] ?? 0 : 0, voice = (onHead ? -3.2 : -2.4) * Math.min(1, S.open || 0), tilt = Math.max(-2.5, Math.min(2.5, (S.head.a + GEST.now.a) * 0.2)) * (onHead ? 1 : 0.6);
  BROW.l += (base + voice + tilt - BROW.l) * k; BROW.r += (base + voice - tilt - BROW.r) * k;
  const [nl, nr = nl] = String(S.brow || face || 'normal').split('|'), of = (n, d) => (B[n] || B.normal)[d], low = (n, i) => (FACE.on ? (BROW_LOW[n] || BROW_LOW.normal)[i] : 0), to = [[of(nl, 'l'), low(nl, 0)], [of(nr, 'r'), low(nr, 1)]].flatMap(([b, d]) => [b.up, b.dn].map((e) => e.map(([x, y]) => [x, y + d]))).flat(2);
  const kk = !BROW.cur || gap < 0 || gap > 0.5 ? 1 : 1 - Math.exp(-dt * 24); BROW.cur = kk === 1 ? to : BROW.cur.map((v, i) => v + (to[i] - v) * kk);
  const [x0, y0, w, h] = BROW.at, z = BROW.z, n = BROW.cur.length / 4;
  if (!BROW.c) { BROW.c = document.createElement('canvas'); BROW.c.width = w * z; BROW.c.height = h * z; }
  const key = BROW.cur.map((v, i) => Math.round((v + (i % 2 ? (i < n * 2 ? BROW.l : BROW.r) : 0)) * 20)).join();
  if (key !== BROW.last) {
    BROW.last = key; const g = BROW.c.getContext('2d'); g.setTransform(z, 0, 0, z, -x0 * z, -y0 * z); g.clearRect(x0, y0, w, h); g.lineWidth = 0.95; g.lineJoin = g.lineCap = 'round';
    for (const side of [0, 1]) {
      const dy = side ? BROW.r : BROW.l, edge = (e) => { const p = []; for (let i = (side * 2 + e) * n; i < (side * 2 + e + 1) * n; i += 2) p.push([BROW.cur[i], BROW.cur[i + 1] + dy]); return p; }, up = edge(0), dn = edge(1);
      const path = (p, go) => p.forEach(([x, y], i) => (i || go ? g.lineTo(x, y) : g.moveTo(x, y)));
      g.fillStyle = 'rgba(188,212,247,.9)'; g.beginPath(); path(up); path([...dn].reverse(), true); g.closePath(); g.fill();
      g.strokeStyle = 'rgba(126,142,212,.8)'; for (const p of [up, dn]) { g.beginPath(); path(p); g.stroke(); }
    }
    BROW.tex = texture(BROW.c, BROW.tex || undefined);
  }
  draw(BROW.tex, BROW.at, { move: faceMove, n: 16, ...look });
  if (onHead && TEX.brow_hair) draw(TEX.brow_hair, A.at.brow_hair, { move: headMove, n: 16, ...look });
}
const worn = (name) => name === 'body' && newsWear() ? 'body_' + newsWear() : (name === 'head' && S.hat && TEX['head_' + S.hat]) ? 'head_' + S.hat : wornBase(name);
const wornBase = (name) => (S.outfit && TEX[`${name}_${S.outfit}`] ? `${name}_${S.outfit}` : name);
const FLAKES = Array.from({ length: 70 }, (_, i) => [rnd(0, W), rnd(0, H), rnd(1.2, 4.2), rnd(0, 6.28), i % 3]);
function snowfall(g) {                                          // 飄雪：越大片越近、掉得越快；她臉前面不放大片的
  g.save(); g.fillStyle = '#fff';
  for (const [x0, y0, r, ph, k] of FLAKES) {
    const y = (y0 + S.t * (14 + r * 11)) % (H + 20) - 10, x = (x0 + 18 * Math.sin(S.t * 0.6 + ph) + S.t * 5) % W;
    if (r > 2.4 && Math.hypot(x - 1030, (y - 400) * 0.9) < 190) continue;
    g.globalAlpha = 0.35 + 0.15 * k; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
  }
  g.restore();
}
const near = (x, y, cx, cy, r) => Math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (r * r));
// 頭髮自己擺動（12-28 試版）：左側、瀏海、右側各一組彈簧，跟著頭慢半拍；髮根不動，越靠髮尾動越多
const HAIR = { t: 0, on: 1, g: [{ f: 8.2, z: 0.2 }, { f: 11.5, z: 0.26 }, { f: 7.4, z: 0.19 }].map((o) => ({ ...o, x: null, y: 0, vx: 0, vy: 0, dx: 0, dy: 0 })) };
function hairStep() {
  const gap = S.t - HAIR.t; HAIR.t = S.t; const [px, py] = showHead(1026, 330);
  for (const h of HAIR.g) {
    if (h.x === null || gap <= 0 || gap > 0.5) { if (h.x === null || gap) { h.x = px; h.y = py; h.vx = h.vy = 0; h.lx = px; h.ly = py; } }
    else { const n = Math.ceil(gap / 0.008), dt = gap / n; for (let i = 1; i <= n; i++) { const tx = h.lx + ((px - h.lx) * i) / n, ty = h.ly + ((py - h.ly) * i) / n; h.vx += ((tx - h.x) * h.f * h.f - 2 * h.z * h.f * h.vx) * dt; h.vy += ((ty - h.y) * h.f * h.f - 2 * h.z * h.f * h.vy) * dt; h.x += h.vx * dt; h.y += h.vy * dt; } h.lx = px; h.ly = py; }
    h.dx = 20 * Math.tanh((h.x - px) / 20) * showK(); h.dy = 12 * Math.tanh((h.y - py) / 12) * showK();
  }
}
function hairMove(x, y) {
  const q = headFast(x, y); if (!HAIR.on) return q;
  const u = x - 1026, au = Math.abs(u), side = smooth((au - 55) / 45), w = Math.pow(clamp((y - (292 + 18 * side)) / (110 + 125 * side)), 1.5) , out = smooth((au - 105) / 60) * smooth((y - 330) / 90);
  const L = u < 0 ? side : 0, R = u > 0 ? side : 0, C = 1 - side, [l, c, r] = HAIR.g, dx = L * l.dx + C * c.dx * 0.8 + R * r.dx, dy = L * l.dy + C * c.dy * 0.5 + R * r.dy;
  const k = Math.max(w, out * 0.6), a = ((S.head.a + GEST.now.a) * Math.PI) / 180, idle = (1.5 + 1.1 * side) * Math.sin(S.t * 1.7 + x * 0.021) + 0.8 * Math.sin(S.t * 2.9 + x * 0.05);
  return [q[0] + k * (dx * 1.15 + idle - Math.sin(a) * 16 * side), q[1] + k * (dy * 0.9 + Math.cos(S.t * 1.5 + x * 0.03) * 0.8) - out * Math.abs(dx) * 0.12];
}
// 每一束一條彈簧：跟著自己那一段頭髮的位置慢半拍，從髮根彎，長度不變；越靠髮尾彎越多。頭歪的時候自然往下垂
const LOCKS = { t: 0, amp: 1, list: null };
const WIDE_EYES = new Set(['surprise', 'shock']), WIDE_ROOM = { B3: [-2, 4, 14], B2: [-4, 3, 1] };   // 眼睛瞪大時中間兩束讓開：往右、往左的上限，和先往左移多少點
function locksStep() {
  if (!LOCKS.list) LOCKS.list = A.strands.map((s, i) => { const dx = s.t[0] - s.r[0], dy = s.t[1] - s.r[1], len = Math.hypot(dx, dy); return { ...s, i, dx, dy, len, m: [s.r[0] + dx * 0.6, s.r[1] + dy * 0.6], hang: Math.max(0, dy / len), x: null, y: 0, vx: 0, vy: 0, lx: 0, ly: 0, th: 0 }; });
  const gap = S.t - LOCKS.t; LOCKS.t = S.t; const a = ((S.head.a + GEST.now.a) * Math.PI) / 180;
  LOCKS.wide = (LOCKS.wide || 0) + ((WIDE_EYES.has(S.expr) ? 1 : 0) - (LOCKS.wide || 0)) * (1 - Math.exp(-Math.max(0, Math.min(gap, 0.5)) * 14));
  for (const h of LOCKS.list) {
    const [px, py] = showHead(h.m[0], h.m[1]);
    if (h.x === null || gap < 0 || gap > 0.5) { h.x = px; h.y = py; h.vx = h.vy = 0; }
    else if (gap > 0) { const n = Math.ceil(gap / 0.008), dt = gap / n; for (let i = 1; i <= n; i++) { const tx = h.lx + ((px - h.lx) * i) / n, ty = h.ly + ((py - h.ly) * i) / n; h.vx += ((tx - h.x) * h.f * h.f - 2 * h.z * h.f * h.vx) * dt; h.vy += ((ty - h.y) * h.f * h.f - 2 * h.z * h.f * h.vy) * dt; h.x += h.vx * dt; h.y += h.vy * dt; } }
    h.lx = px; h.ly = py;
    const lag = (((h.y - py) * h.dx - (h.x - px) * h.dy) / (h.len * h.len)) * 1.5 * LOCKS.amp, idle = (0.9 / Math.sqrt(h.len)) * (0.22 * Math.sin(S.t * (1.2 + h.f * 0.07) + h.i * 1.9) + 0.1 * Math.sin(S.t * (2.1 + h.f * 0.09) + h.i * 2.7));
    const v = lag - a * 0.45 * h.hang + idle + showWind(h), w = WIDE_ROOM[h.n] ? LOCKS.wide : 0, [lo, hi, off] = w ? h.lim.map((x, i) => x + (WIDE_ROOM[h.n][i] - x) * w).concat(WIDE_ROOM[h.n][2] * w) : [...h.lim, 0], m = (v < 0 ? -lo : hi) / h.len; h.th = off / h.len + m * Math.tanh(v / m);   // 往眼睛那邊的上限比較小
  }
}
// 臉頰的像素塊用程式畫（12-28 亞澤）：平常拼成原本的樣子，換表情時小方塊飛去拼成別的圖案。LAB.cheek('heart', 3) 可以指定
const CHEEK = { t: 0, cells: null, want: null, until: 0, col: [0.45, 0.85, 0.98], pat: 'base', at: 0 };
const PIX = {
  base: { col: [0.45, 0.85, 0.98], big: [[191, 306], [166, 330], [206, 361], [240, 368], [228, 402]] },
  heart: { col: [1, 0.45, 0.68], beat: 1, rows: ['.XX.XX.', 'XXXXXXX', 'XXXXXXX', '.XXXXX.', '..XXX..', '...X...'] },
  bang: { col: [1, 0.72, 0.2], rows: ['XXX', 'XXX', 'XXX', 'XXX', '.X.', '...', 'XXX', 'XXX'] },
  what: { col: [0.62, 0.55, 1], rows: ['.XXXX.', 'XX..XX', '....XX', '...XX.', '..XX..', '......', '..XX..', '..XX..'] },
  anger: { col: [1, 0.36, 0.36], beat: 1, rows: ['..X.X..', '..X.X..', 'XXX.XXX', '.......', 'XXX.XXX', '..X.X..', '..X.X..'] },
  spark: { col: [1, 0.76, 0.22], beat: 0.7, rows: ['...X...', '...X...', '..XXX..', 'XXXXXXX', '..XXX..', '...X...', '...X...'] },
  drop: { col: [0.36, 0.68, 1], rows: ['..X..', '..X..', '.XXX.', 'XXXXX', 'XXXXX', 'XXXXX', '.XXX.'] },
  zzz: { col: [0.5, 0.62, 1], rows: ['XXXXX', '...XX', '..XX.', '.XX..', 'XX...', 'XXXXX'] },
  dots: { col: [0.55, 0.62, 0.82], rows: ['XX.XX.XX', 'XX.XX.XX'] },
};
const PIX_OF = { happy: 'heart', laugh: 'heart', relief: 'heart', shy: 'heart', wink: 'heart', star: 'spark', smug: 'spark', mischief: 'spark', surprise: 'bang', shock: 'bang', confused: 'what', dizzy: 'what', angry: 'anger', rage: 'anger', huff: 'anger',
  cry: 'drop', happycry: 'drop', worry: 'drop', guilty: 'drop', sleepy: 'zzz', flat: 'dots', blank: 'dots', wry: 'dots', sulk: 'dots', sad: 'dots' }, PIX_N = 28, PIX_S = 3.9;
for (const p of Object.values(PIX)) {
  if (p.big) p.pts = p.big.flatMap(([x, y]) => [[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([a, b]) => [845.276 + 0.35044 * (180 + x / 1.1765) + (a * 0.976 + b * 0.218) * PIX_S * 0.5, 251.267 + 0.35044 * (280 + y / 1.1765) + (b * 0.976 - a * 0.218) * PIX_S * 0.5]));
  else p.pts = p.rows.flatMap((r, j) => [...r].map((c, i) => [c, i, j]).filter((v) => v[0] === 'X').map(([, i, j]) => [991 + (i - (r.length - 1) / 2) * PIX_S, 466 + (j - (p.rows.length - 1) / 2) * PIX_S]));
}
let WHITE = null;
function cheekDraw(st, look) {
  if (!WHITE) { const c = document.createElement('canvas'); c.width = c.height = 2; const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 2, 2); WHITE = texture(c); }
  const dt = Math.min(0.1, Math.max(0, S.t - CHEEK.t)); CHEEK.t = S.t; const name = CHEEK.want && S.t < CHEEK.until ? CHEEK.want : PIX_OF[st] || 'base', P = PIX[name];
  if (name !== CHEEK.pat) { CHEEK.pat = name; CHEEK.at = S.t; }
  if (!CHEEK.cells) CHEEK.cells = Array.from({ length: PIX_N }, (_, i) => ({ x: P.pts[i % P.pts.length][0], y: P.pts[i % P.pts.length][1], d: ((i * 7) % PIX_N) / PIX_N * 0.22 }));
  const k = 1 - Math.exp(-dt * 9); for (let j = 0; j < 3; j++) CHEEK.col[j] += (P.col[j] - CHEEK.col[j]) * k;
  const age = S.t - CHEEK.at, b = P.beat ? 1 + 0.13 * P.beat * Math.pow(Math.max(0, Math.sin(S.t * 6.6)), 3) : 1, slot = Math.floor(S.t * 12), glitch = !P.beat && Math.sin(Math.floor(S.t / 2.7) * 12.9) > -0.4 && S.t % 2.7 < 0.25, ang = name === 'base' ? -0.22 : -0.1, co = Math.cos(ang), si = Math.sin(ang);
  CHEEK.cells.forEach((c, i) => {
    const [tx, ty] = P.pts[i % P.pts.length]; if (age > c.d) { const e = 1 - Math.exp(-dt * 13); c.x += (tx - c.x) * e; c.y += (ty - c.y) * e; }
    let x = c.x, y = c.y; if (glitch && ((Math.floor(i / 4) * 5 + slot) % 4 === 0)) x += (slot % 2 ? 3.9 : -3.9);
    if (name !== 'base') { const ox = x - 991, oy = y - 466; x = 991 + (ox * co - oy * si) * b; y = 466 + (ox * si + oy * co) * b; }
    const h = (PIX_S * b) / 2 + 0.12, a2 = -0.22 * (name === 'base' ? 1 : 0.45), c2 = Math.cos(a2), s2 = Math.sin(a2), tw = 0.94 + 0.06 * Math.sin(S.t * 3 + i * 1.7);
    draw(WHITE, [x - h, y - h, h * 2, h * 2], { move: (px, py) => cheekMove(x + (px - x) * c2 - (py - y) * s2, y + (px - x) * s2 + (py - y) * c2), n: 1, ...look, tint: CHEEK.col.map((v, j) => v * tw * (look.tint ? look.tint[j] : 1)) });
  });
}
// 頭髮分層後一格要變形上萬個點：每格先算一張格點表，各層查表內插（畫面差不到半點，省一半以上時間）
const HM = { x0: 684, y0: 108, s: 12, w: 52, h: 42, d: new Float64Array(52 * 42 * 2) };
function headTable() { const { x0, y0, s, w, h, d } = HM; let k = 0; for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const q = headMove(x0 + i * s, y0 + j * s); d[k++] = q[0]; d[k++] = q[1]; } }
function headFast(x, y) {
  const u = (x - HM.x0) / HM.s, v = (y - HM.y0) / HM.s, i = Math.floor(u), j = Math.floor(v); if (i < 0 || j < 0 || i >= HM.w - 1 || j >= HM.h - 1) return headMove(x, y);
  const a = u - i, b = v - j, p = (j * HM.w + i) * 2, q = p + HM.w * 2, d = HM.d, A0 = (1 - a) * (1 - b), A1 = a * (1 - b), A2 = (1 - a) * b, A3 = a * b;
  return [d[p] * A0 + d[p + 2] * A1 + d[q] * A2 + d[q + 2] * A3, d[p + 1] * A0 + d[p + 3] * A1 + d[q + 1] * A2 + d[q + 3] * A3];
}
const FACE = { on: false, x: 1034.5, y: 402, tx: 1031, a: 5.8, e: 0 }, DEG = Math.PI / 180;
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
const lockMove = (h) => (x, y) => {
  const rx = x - h.r[0], ry = y - h.r[1], s = clamp((rx * h.dx + ry * h.dy) / (h.len * h.len), 0, 1.15), a = h.th * Math.pow(s, 1.1), c = Math.cos(a), n = Math.sin(a);
  return headFast(h.r[0] + rx * c - ry * n, h.r[1] + rx * n + ry * c);
};
function headMove(x, y) {
  [x, y] = antMove(x, y);
  const G = GEST.now, a = ((S.head.a + G.a + (SU.lean || 0) + 2.2 * Math.sin(S.t * 0.8) + 1.2 * Math.sin(S.t * 1.7)) * Math.PI) / 180;
  let dx = 0, dy = 0;
  const sway = S.ant.k + 3 * Math.sin(S.t * 2.3);
  const al = near(x, y, 858, 220, 62), ar = near(x, y, 1166, 208, 62), ah = near(x, y, 1008, 178, 46);
  dx += al * sway * 0.9 + ar * sway * 0.8 + ah * (S.ant.k * 1.2 + 5 * Math.sin(S.t * 3.1));
  dy += -al * sway * 0.35 + ar * sway * 0.35 + ah * Math.cos(S.t * 3.1) * 2;
  const hair = smooth((y - 420) / 130) * smooth((Math.abs(x - 1030) - 60) / 120); dx += hair * 3 * Math.sin(S.t * 1.9 + x * 0.02);
  if (S.zap > S.t) { const out = Math.hypot(x - 1030, y - 380); const k = smooth((out - 110) / 90) * 30 * Math.abs(Math.sin(x * 0.11 + y * 0.13 + Math.floor(S.t * 20))); dx += ((x - 1030) / out) * k; dy += ((y - 380) / out) * k; }
  if (S.pat !== undefined && S.t - S.pat < 2) { dy += smooth((330 - y) / 120) * 8 * Math.abs(Math.sin((S.t - S.pat) * 7)); }
  const face = near(x, y, 1026, 400, 120), up = smooth((545 - y) / 90);   // 五官動得比頭多，看起來就有轉頭、低頭的立體感
  dx += G.yaw * (0.35 * up + 0.65 * face); dy += G.pitch * (0.4 * up + 0.6 * face);
  const rx = x - PIV_HEAD[0], ry = y - PIV_HEAD[1], c = Math.cos(a), s = Math.sin(a);
  return body(PIV_HEAD[0] + rx * c - ry * s + dx, PIV_HEAD[1] + rx * s + ry * c + dy);
}
function lamp(g, x, y, w, h, ang, col, k) {
  g.save(); g.translate(x, y); g.rotate(ang); g.globalCompositeOperation = 'source-over';
  g.shadowColor = col; g.shadowBlur = 18 * k; g.fillStyle = col; g.globalAlpha = 0.5 * k; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, 6); g.fill(); g.restore();
}
// 帽繩末端的燈球（12-26 亞澤：像燈籠魚，動來動去有光影）：繩子是單擺，被她身體的移動帶著甩；顏色與明暗跟天線燈同一組，慢半拍
const LURE = { th: [0, 0], om: [0, 0], px: [null, null], vx: [0, 0], t: 0, lv: [0.7, 0.7], col: [[...CYAN], [...CYAN]], at: [[0, 0], [0, 0]] };
const CORDS = [[982, 560, 100, -1, 0], [1106, 560, 108, 1, 2.3]];
function lureStep() {
  const dt = Math.min(0.05, Math.max(0, S.t - LURE.t)); LURE.t = S.t; if (!dt) return;
  CORDS.forEach(([ax, ay], s) => {
    const x = body(ax, ay)[0] + (S.head.a + GEST.now.a) * 1.6 + GEST.now.yaw * 0.8, v = LURE.px[s] === null ? 0 : (x - LURE.px[s]) / dt, acc = clamp((v - LURE.vx[s]) / dt, -2600, 2600); LURE.px[s] = x; LURE.vx[s] = v;
    LURE.om[s] += (-46 * LURE.th[s] - 2.3 * LURE.om[s] - acc * 0.011) * dt; LURE.th[s] = clamp(LURE.th[s] + LURE.om[s] * dt, -0.75, 0.75);
    const c = LED.col[s][1], l = Math.max(...LED.lv[s]), k = 1 - Math.exp(-dt * 7); LURE.lv[s] += (l - LURE.lv[s]) * k; for (let i = 0; i < 3; i++) LURE.col[s][i] += (c[i] - LURE.col[s][i]) * k;
  });
}
const lureRgb = (s, a, up = 0) => `rgba(${LURE.col[s].map((v) => Math.round(255 * Math.min(1, v + (1 - v) * up))).join()},${a})`;
function lure(g, s, x, y, ang) {                                // 燈球：小蓋子、玻璃球、亮芯
  const l = LURE.lv[s]; LURE.at[s] = [x, y];
  g.save(); g.translate(x, y); g.rotate(ang);
  g.fillStyle = '#2c2858'; g.beginPath(); g.roundRect(-6.5, -14, 13, 7, 3); g.fill();
  g.shadowColor = lureRgb(s, 1); g.shadowBlur = 8 + 16 * l; g.fillStyle = lureRgb(s, 1, 0.12 * l); g.beginPath(); g.ellipse(0, 0, 10, 10.5, 0, 0, 7); g.fill(); g.shadowBlur = 0;
  g.strokeStyle = '#2c2858'; g.lineWidth = 1.8; g.stroke();
  const c = g.createRadialGradient(0, 1, 0, 0, 1, 6.5); c.addColorStop(0, `rgba(255,255,255,${0.3 + 0.6 * l})`); c.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = c; g.beginPath(); g.arc(0, 1, 8, 0, 7); g.fill();
  g.fillStyle = 'rgba(255,255,255,.85)'; g.beginPath(); g.ellipse(-4, -4.5, 2.4, 1.6, -0.7, 0, 7); g.fill(); g.restore();
}
const FUR = []; function furBall(g, s, x, y, ang, size) {        // 會發光的毛球：毛是獨立的圖，光用相乘染上去，毛絲還看得見
  const l = LURE.lv[s], im = IMG.pom, N = 128, h = (N * im.height) / im.width, c = FUR[s] || (FUR[s] = Object.assign(document.createElement('canvas'), { width: N, height: 140 })), q = c.getContext('2d'); LURE.at[s] = [x, y];
  q.globalCompositeOperation = 'source-over'; q.clearRect(0, 0, N, 140); q.drawImage(im, 0, 0, N, h);
  const m = q.createRadialGradient(64, 68, 4, 64, 68, 66); m.addColorStop(0, '#fff'); m.addColorStop(0.45, lureRgb(s, 0.5 * l, 0.45)); m.addColorStop(1, lureRgb(s, 0.95 * l, 0.2)); q.globalCompositeOperation = 'multiply'; q.fillStyle = m; q.fillRect(0, 0, N, 140);
  const b = q.createRadialGradient(64, 66, 0, 64, 66, 34); b.addColorStop(0, `rgba(255,255,255,${0.7 * l})`); b.addColorStop(1, 'rgba(255,255,255,0)'); q.globalCompositeOperation = 'source-over'; q.fillStyle = b; q.fillRect(0, 0, N, 140);
  q.globalCompositeOperation = 'destination-in'; q.drawImage(im, 0, 0, N, h);
  const k = size / N; g.save(); g.translate(x, y); g.rotate(ang); g.shadowColor = lureRgb(s, 0.95); g.shadowBlur = 5 + 16 * l; g.drawImage(c, -size / 2, (-h * k) / 2, size, 140 * k); g.restore();
}
// 不發光的末端（預設；S.lure 開了才發光，亞澤 12-26）
function plainBall(g, s, x, y, ang, size) { const im = IMG.pom, h = (size * im.height) / im.width; g.save(); g.translate(x, y); g.rotate(ang); g.shadowColor = 'rgba(40,36,80,.45)'; g.shadowBlur = 5; g.shadowOffsetY = 2; g.drawImage(im, -size / 2, -h / 2, size, h); g.restore(); }
function cordTip(g, s, x, y, ang) {                              // 立繪的繩頭：一圈凸起＋一小截收口，跟繩子同色
  g.save(); g.translate(x, y); g.rotate(ang); g.lineWidth = 2; g.strokeStyle = '#2c2858';
  for (const [w, h, top, r, col] of [[9.6, 12, -5, 2, '#5d5690'], [13.4, 8.6, -12.5, 3.4, '#7770ad']]) { g.fillStyle = col; g.beginPath(); g.roundRect(-w / 2, top, w, h, r); g.fill(); g.stroke(); }
  g.fillStyle = 'rgba(225,220,255,.75)'; g.beginPath(); g.ellipse(-2.4, -9.3, 1.9, 1.3, -0.4, 0, 7); g.fill(); g.restore();
}
function aglet(g, s, x, y, ang) { g.save(); g.translate(x, y); g.rotate(ang); g.lineCap = 'round'; for (const [wd, col] of [[12, '#2c2858'], [9, '#c9d6f4']]) { g.strokeStyle = col; g.lineWidth = wd; g.beginPath(); g.moveTo(0, -11); g.lineTo(0, 1); g.stroke(); } g.restore(); }
function lureLight(g, s, x, y) {                                // 照在衣服上的光：跟著燈球跑
  const l = LURE.lv[s], c = g.createRadialGradient(x, y, 4, x, y, 92); c.addColorStop(0, lureRgb(s, 0.62 * l)); c.addColorStop(0.35, lureRgb(s, 0.34 * l)); c.addColorStop(1, lureRgb(s, 0)); g.fillStyle = c; g.beginPath(); g.arc(x, y, 92, 0, 7); g.fill();
}
let HALO; const haloTex = () => { if (!HALO) { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), d = g.createRadialGradient(64, 64, 0, 64, 64, 64); d.addColorStop(0, 'rgba(255,255,255,1)'); d.addColorStop(0.3, 'rgba(255,255,255,.32)'); d.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = d; g.fillRect(0, 0, 128, 128); HALO = texture(c); } return HALO; };
function drawBodyFx(g) {                                        // 胸牌字、帽繩、背帶方塊、頸飾燈
  g.clearRect(0, 0, W, H);
  LURE.on = false;
  if (newsWear()) { lamp(g, 1046, 527, 16, 10, 0, '#7ff6ff', 0.5 + 0.5 * Math.sin(S.t * 2.4)); return; }   // 西裝和背心沒有胸牌、帽繩、背帶
  const now = wholeNow(), plain_ = now === 'pray' || now === 'clap';   // 合掌、拍手：名牌、背帶照原圖，手才會在它們前面
  const [text, color] = catBadge(), bx = 999, by = 601, bw = 93, bh = 30, since = S.t - S.badgeAt;
  if (!plain_) { g.save(); g.beginPath(); g.rect(bx, by, bw, bh); g.clip(); g.font = '900 20px "Noto Sans TC",sans-serif'; g.textBaseline = 'middle'; g.textAlign = 'left';
  const w = g.measureText(text).width, x = w <= bw - 6 ? bx + (bw - w) / 2 : bx + bw - ((since * 62) % (w + bw));
  g.fillStyle = color; g.shadowColor = color; g.shadowBlur = 9; const jit = since < 0.25 || (text === 'ERROR' && S.t % 1.7 < 0.12) ? rnd(-6, 6) : 0; g.fillText(text, x + jit, by + bh / 2 + 1); g.restore(); }
  const lamps = [[964, 644, '#ff7ae8'], [978, 670, '#8cd8ff'], [993, 697, '#66f0ff']];
  if (!plain_) lamps.forEach(([x, y, c], i) => lamp(g, x + (suitRig() ? sway(x, y) : 0), y, 30, 23, -0.46, c, Math.max(0, Math.cos((S.t * 1.6 - (2 - i) / 3) * 6.283)) ** 3 + (S.talk ? 0.35 : 0)));
  lamp(g, 1046, 527, 16, 10, 0, '#7ff6ff', 0.5 + 0.5 * Math.sin(S.t * 2.4));
  const show_ = { pray: [1, 1], clap: [0, 1], think: [1, 0], whisper: [1, 0], point: [1, 0] }[now];   // 被手臂擋住的帽繩不畫
  drawCords(g, CORDS.map(([x, y, len, ...c], i) => [i, x, y, plain_ ? len - 64 : len, ...c]).filter(([i]) => !show_ || show_[i]));
}
// 姿勢圖上都沒有畫帽繩（12-27 四套補齊）：看得到繩孔的那幾條才畫 [左, 右]，被手臂擋住的不畫
const POSE_CORDS = { cheer: [1, 1], head: [1, 1], peace: [1, 1], arms: [1, 1], panic: [1, 1], cool: [1, 1], wait: [1, 1], detective: [1, 0], point: [1, 0], think: [1, 0], cheeks: [0, 0], hold: [0, 0], pray: [1, 1], wave: [1, 1], clap: [0, 0], tehe: [1, 0], wipe: [1, 0], ganba: [1, 1] };
const POSE_LEN = { panic: -46, arms: -52, pray: -64 };                                // 手在下面：繩子短一點，毛球不蓋住手
const HAND = {                                                   // 手在帽繩前面的姿勢：手的外形（畫布座標），畫完繩子把這塊挖掉
  cool_plain: [[888, 579], [920, 573], [932, 572], [942, 576], [952, 582], [970, 590], [990, 599], [996, 604], [994, 608], [986, 609], [970, 604], [941, 594], [949, 607], [948, 613], [939, 619], [937, 625], [929, 627], [919, 633], [905, 626], [888, 622]],
  cool_xmas: [[888, 579], [920, 573], [932, 572], [942, 576], [952, 582], [970, 590], [990, 599], [996, 604], [994, 608], [986, 609], [970, 604], [941, 594], [949, 607], [948, 613], [939, 619], [937, 625], [929, 627], [919, 633], [905, 626], [888, 622]],
  cool_black: [[890, 580], [930, 575], [940, 578], [950, 584], [970, 591], [990, 600], [995, 605], [993, 609], [985, 610], [970, 606], [942, 596], [948, 609], [946, 616], [939, 620], [937, 626], [929, 628], [925, 633], [918, 634], [905, 627], [890, 624]],
  cool_fox: [[890, 588], [930, 583], [938, 584], [957, 591], [975, 598], [990, 604], [995, 608], [992, 612], [985, 612], [970, 607], [940, 598], [948, 612], [946, 619], [940, 622], [937, 628], [929, 631], [922, 636], [915, 635], [905, 628], [890, 626]] };
function drawCords(g, list) {
  const look = (WEAR[S.outfit] || WEAR['']).cord;
  lureStep(); const tips = [];
  list.forEach(([s, ax, ay, len0, side, ph, out, bare]) => {
    const hang = out != null && !S.lure, len = out != null && S.lure ? 96 : len0, cap = Math.min(0.3, 26 / len), sn = Math.sin(LURE.th[s]), sw = hang ? cap * Math.tanh(sn / cap) : sn, bow = (q) => (hang ? out * q ** 0.6 : 15 * q ** 2);
    const up = Math.max(0, Math.sin((S.t * 6.283) / 5.2 + ph)) ** 6 * Math.min(1, len / 100) ** 2 * (hang ? 0.05 : 1), pts = [];   // 短繩子飄得少，不然整條翻上去
    for (let k = 0; k <= 20; k++) { const q = k / 20, wig = len * 1.05 * sw * q ** 1.25 + 5 * q ** 1.3 * Math.sin(S.t * 2.4 - q * 4.2 + ph); pts.push([ax + side * (bow(q) + 28 * up * q ** 2.2) + wig, ay + len * q - 56 * up * q ** 2.6 + 3 * q * Math.sin(S.t * 2.3 + ph)]); }
    if (!bare) { g.fillStyle = look.hole; g.strokeStyle = look.line; g.lineWidth = 2; g.beginPath(); g.arc(ax, ay, 8, 0, 7); g.fill(); g.stroke(); g.fillStyle = '#28124a'; g.beginPath(); g.arc(ax, ay, 4.5, 0, 7); g.fill(); }   // bare：繩孔已經畫在衣服圖上
    g.lineCap = 'round'; g.lineJoin = 'round';
    for (const [wd, col, o] of hang ? [[11.6, look.line, 0], [8.2, look.cord, 0], [2, 'rgba(190,180,240,.32)', -1.9]] : [[10, look.line, 0], [7, look.cord, 0]]) { g.strokeStyle = col; g.lineWidth = wd; g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x + o, y) : g.moveTo(x + o, y))); g.stroke(); }
    const [a, b] = [pts[17], pts[20]], d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, ex = b[0] + ((b[0] - a[0]) / d) * 12, ey = b[1] + ((b[1] - a[1]) / d) * 12;
    tips.push([s, ex, ey, Math.atan2(b[1] - a[1], b[0] - a[0]) - Math.PI / 2]);
  });
  if (S.lure && tips.length) { g.save(); g.globalCompositeOperation = 'destination-over'; for (const [s, x, y] of tips) lureLight(g, s, x, y); g.restore(); for (const t of tips) (look.fur ? furBall : lure)(g, ...t, look.fur); }
  else for (const t of tips) (look.fur ? plainBall : suitOn() ? cordTip : aglet)(g, ...t, look.fur);
  LURE.on = S.lure && tips.length ? tips.map((t) => t[0]) : false;
}
const BARS = [[868, 190, 22, 0, 0, 0], [1247, 262, 17, 1, 0, 1.7], [880, 420, 14, 2, 1, 3.1], [1236, 196, 19, 3, 1, 4.4], [1252, 470, 25, 0, 1, 2.2], [846, 560, 18, 1, 0, 5.3], [905, 128, 12, 2, 0, 0.9]];
const PAL = ['#8cf0f5', '#fa91eb', '#c396ff', '#a0ffd7'];
function bars(g, front) {
  if (S.lk > 0.5) return;
  BARS.forEach(([x, y, size, col, f, ph], i) => {
    if (f !== front || false) return;
    const jr = Math.sin(Math.floor(S.t * 8) * 31.7 + i * 12.9) * 43758.5453, r = jr - Math.floor(jr);
    if (r < 0.03) return;
    const [bx, by] = front && x < 1025 ? seatMap(x - 34, y) : [x, y], X = bx + 5 * Math.sin(S.t * 0.6 + ph) + (r > 0.96 ? (r - 0.98) * 900 : 0), Y = by + 7 * Math.sin(S.t * 0.9 + ph * 2), w = size * 2.1, h = Math.max(4, size * 0.52);
    g.shadowColor = '#aaf0ff'; g.shadowBlur = 10;
    g.fillStyle = PAL[col]; g.fillRect(X - w / 2, Y - h, w, h); g.fillStyle = PAL[(col + 1) % 4]; g.fillRect(X - w / 2 + (col % 2 ? w * 0.45 : -w * 0.2), Y + 2, w * 0.62, h);
    g.shadowBlur = 0; g.fillStyle = 'rgba(255,255,255,.45)'; g.fillRect(X - w / 2, Y - h, w, h * 0.3);
  });
}
function frame(dt) {
  S.t += dt;
  if (S.layout !== 'news') { if (PET_ONLY && S.wear) S.mic = S.wear === 'reporter'; S.wear = ''; }   // 直式片（film.cjs）用 S.wear 標示連線鏡頭，麥克風是片子自己畫的
  for (let i = timeline.length - 1; i >= 0; i--) if (timeline[i].t <= S.t) { const [e] = timeline.splice(i, 1); e.fn(); }
  if (/^(sad|cry|worry|guilty)$/.test(S.expr)) NYA.sadAt = S.t;      // 難過的臉最後一次在畫面上是什麼時候（hush 用）
  if (S.badge[0] !== 'ERROR' && S.t - S.badgeAt > S.badgeFor && !S.prop && !S.hat && S.t - LIVE.cueAt > 12) badge('ERROR', '#ff4a4a');      // 橋段、戴帽子、拿道具的時候字要留著
  // 彈簧、眨眼、眼神、嘴型
  S.ant.v += (-60 * S.ant.k - 4 * S.ant.v) * dt; S.ant.k += S.ant.v * dt; S.head.v += (-30 * S.head.a - 6 * S.head.v) * dt; S.head.a += S.head.v * dt;
  gestStep(dt); ledStep(dt);
  S.shake = Math.max(0, S.shake - dt); S.glitch = Math.max(0, S.glitch - dt);
  if (S.t > S.nextBlink) { S.blink = S.t; S.nextBlink = S.t + rnd(2, 4.5); }
  const watchingScreen = window.LAB_LIVE && (S.layout !== 'chat' || document.documentElement.classList.contains('mv-playing') || document.documentElement.classList.contains('real-screen'));
  if (S.t > S.nextGaze) {
    if (!S.gaze && !S.talk) {
      S.idleGaze = watchingScreen ? null : ['left', 'down', 'right', 'left'][Math.floor(rnd(0, 4))];
      S.idleUntil = S.t + rnd(0.65, 1.2);
    }
    S.nextGaze = S.t + rnd(2.4, 4);
  }
  if (S.t > S.idleUntil || S.talk) S.idleGaze = null;
  if (S.t > S.glanceUntil) S.glance = null;
  if (S.talk && S.talk.live) {                                  // 真的在講話：嘴型跟著聲音大小
    const l = LIVE.level; S.mouth = l > 0.2 ? ['a', 'o', 'e', 'a', 'u', 'i'][Math.floor(S.t * 14) % 6] : l > 0.07 ? 'u' : 'closed';
  } else if (S.talk?.seq) {                                     // 喵一聲：嘴型照那一聲的起伏
    const u = S.t - S.talk.at; if (S.t >= S.talk.until) { S.talk = null; S.mouth = 'closed'; } else S.mouth = S.talk.seq.findLast(([a]) => a <= u)?.[1] || 'closed';
  } else if (S.talk) { if (S.t >= S.talk.until) { S.talk = null; S.mouth = 'closed'; } else if (S.t >= S.talk.next) { S.mouth = ['a', 'i', 'u', 'e', 'o', 'a', 'e', 'closed'][Math.floor(rnd(0, 8))]; S.talk.next = S.t + rnd(0.08, 0.15); } } else S.mouth = 'closed';
  if (S.talk) S.talkedAt = S.t;
  S.open += ((OPEN[S.mouth] ?? 0) - S.open) * Math.min(1, (S.t - (S.openAt ?? S.t)) * 24); S.openAt = S.t;
  const bd = S.t - S.blink, eyes = bd < 0.04 || (bd > 0.13 && bd < 0.17) ? 'half' : bd < 0.13 ? 'blink' : S.gaze || (watchingScreen
    ? (S.talk?.live && !S.glance ? 'open' : 'left')
    : S.glance || S.idleGaze || 'open');
  S.eyes = eyes; { const h = S.t - (S.hop ?? -9), k = h < 0.14 || h > 1 ? 0 : -Math.cos((h - 0.14) * 17) * Math.exp(-(h - 0.14) * 6); S.leap = FULL ? Math.max(0, k) * 12 : 0; }   // 跳起來時腳離地多少（全身畫面）

  cdStep();
  // 招式原地演；只有偵探模式回到大版面，演完再切回來
  if (BIG_LAYOUTS.has(S.layout)) { shown = S.layout; big = SETS[shown]; }
  const want = BIG_LAYOUTS.has(S.layout) && !(S.t < S.solo) ? 1 : 0; S.lk = clamp(S.lk + (want - S.lk) * Math.min(1, dt * 9)); seatStep(dt);
  $('bubble').classList.toggle('story', want === 1); $('bubble').classList.toggle('chat', want !== 1); $('bubble').dataset.lay = S.layout;
  const sh = Math.min(S.shake, 1) * (S.layout === 'story' ? 3 : 14); S.sx = sh ? rnd(-sh, sh) : 0; S.sy = sh ? rnd(-sh, sh) * 0.6 : 0;
  updateLight(dt); updateCam(dt); vpStep(dt);
  gl.viewport(0, 0, CW, CHT); gl.clearColor(0, 0, 0, PET_ONLY ? 0 : 1); gl.clear(gl.COLOR_BUFFER_BIT);
  // 房間
  const voice = S.talk && S.mouth !== 'closed' ? 0.25 : 0;
  const closeA = closeOn() ? clamp((CAM.z - 1) / 0.15) : 0;    // 特寫背景蓋上來的程度
  camWorld = !PET_ONLY;
  if (showOn()) showBack();                                    // 亮相：房間、螢幕、聊天室都不畫，換成聖堂；她照平常那套畫，位置和大小由鏡頭決定
  else if (PET_ONLY) { /* 只畫角色 */ }
  else if (S.room === 'new') { drawRoom(); roomLights(voice); cdSky(); if (!NO_SCREEN.has(S.layout) && closeA < 1) hologram(); }
  else {
    draw(TEX.room, A.at.room);
    for (const [name, mode, sp, ph] of A.glow) {
      const s = 0.5 + 0.5 * Math.sin(S.t * sp + ph), k = mode === 'breathe' ? 0.2 + 0.8 * s : mode === 'twinkle' ? 0.15 + 0.85 * s ** 3 : Math.min(1, 0.25 + 0.35 * s + voice);
      draw(TEX[name], A.at[name], { alpha: k, additive: true });
    }
  }
  if (!PET_ONLY && !showOn()) {
    BACK.g.clearRect(0, 0, W, H);
    if (closeA > 0) { closeupBack(BACK.g, closeA); camWorld = false; }
    else { bars(BACK.g, 0); cdConfetti(BACK.g); if (S.layout !== 'news') chatWindow(BACK.g); }
    holeLayer(BACK.g); flush(BACK);
  }
  camWorld = false;
  // 她
  const look = showOn() ? showLook() : { deep: cosOn()?.fig?.deep || 0, add: S.add, tint: S.room === 'new' ? S.tint.map((v, i) => v * LIGHT.her[i]) : S.tint };
  const poseImg = S.pose && worn('pose_' + S.pose), AR = suitRig(), noPose = S.hat || newsWear() || reporting() || (AR && ARMS[S.pose]) || (S.outfit && poseImg === 'pose_' + S.pose) || (S.pose && !A.at[poseImg]);   // 這套衣服沒有這張姿勢圖：身體照舊，只換臉
  const face0 = showShut() ? null : noPose ? S.expr || (AR && ARM_FACE[S.pose]) || POSE_FACE[S.pose] : S.expr, eyesOnly = face0 === 'smile' ? 'happy' : justSpoke(0.3) ? SPEAK_EYES[face0] : null;   // smile＝笑眼配一般嘴，看劇情開心時用，不吐舌
  const expr = eyesOnly ? null : face0;
  const speaking = S.t - S.talkedAt < 2.5;   // 講完先合著嘴，過一下才回到原本的表情
  const stretch = (key, move) => {
    const [x, y, w, h] = A.at['mouth_' + key], k = S.open;
    if (k < 0.16) {
      if (SMILE_REST.has(key)) { const [, , sw, sh] = A.at.mouth_hold_xmas; draw(TEX.mouth_hold_xmas, [x + (w - sw) / 2, y + h * 0.2, sw, sh], { move, n: 16, ...look }); return; }
      draw(TEX['mouth_' + key], [x + w * 0.1, y + h * 0.4, w * 0.8, h * 0.16], { move, n: 16, ...look }); return;
    }
    const fw = 0.78 + 0.22 * Math.min(1, k), fh = Math.max(0.2, k);
    draw(TEX['mouth_' + key], [x + (w * (1 - fw)) / 2, y + h * 0.12 * (1 - Math.min(1, k)), w * fw, h * fh], { move, n: 16, ...look });
  };
  const halos = () => { if (LURE.on) for (const s of LURE.on) { const [x, y] = LURE.at[s]; draw(haloTex(), [x - 70, y - 70, 140, 140], { move: body, n: 2, additive: true, alpha: 0.5 * LURE.lv[s], tint: LURE.col[s] }); } };   // 燈球外圈的光暈
  const cat = catOn(); if (cat) { catStep(); catTail(look); }                // 尾巴在身體後面
  if (S.pose && !noPose) {
    const move = (x, y) => body(...antMove(x, y)), key = poseImg.slice(5);
    draw(TEX[poseImg], A.at[poseImg], { move, n: 48, ...look }); drawLeds(poseImg, move, look);
    if (speaking && A.at[poseImg + '_nm']) {
      draw(TEX[poseImg + '_nm'], A.at[poseImg + '_nm'], { move, n: 16, ...look });
      if (POSE_STRETCH.has(key)) stretch(key, move);
      else if (S.mouth !== 'closed') draw(TEX['mouth_cut_' + S.mouth], A.at['mouth_cut_' + S.mouth], { move, n: 16, ...look });
      else draw(TEX['mouth_' + key], A.at['mouth_' + key], { move, n: 16, ...look });
    }
    if (POSE_CORDS[S.pose]?.some(Boolean)) {
      const g = BODYFX.g; g.clearRect(0, 0, W, H); drawCords(g, CORDS.map(([x, y, len, ...c], i) => [i, x, y, len + (POSE_LEN[S.pose] || 0), ...c]).filter(([i]) => POSE_CORDS[S.pose]?.[i]));
      const hand = HAND[`${S.pose}_${S.outfit || 'plain'}`]; if (hand) { g.save(); g.globalCompositeOperation = 'destination-out'; g.beginPath(); hand.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); g.fill(); g.restore(); }
      texture(BODYFX.c, BODYFX.t); draw(BODYFX.t, [0, 0, W, H], { move: body, n: 8 }); halos();
    }
  }
  else {
    if (AR) { rigStep(); if (suitOn()) suitBody(look); else rigBody(AR, look); } else draw(TEX[worn('body')], A.at[worn('body')], { move: body, n: 8, ...look });
    if (newsWear() === 'reporter') { const [ox, oy] = A.at.body_reporter; for (const [x, y, w] of [[196.5, 83.5, 52], [268, 209.5, 47]]) draw(gnnTex(), [ox + x - w / 2, oy + y - w * 0.465, w, w * 0.93], { move: body, n: 4, ...look }); }   // 麥克風牌、記者證
    const suit = AR && suitOn(); if (!suit) { drawBodyFx(BODYFX.g); texture(BODYFX.c, BODYFX.t); draw(BODYFX.t, [0, 0, W, H], { move: AR ? chestMove : body, n: AR ? 24 : 8 }); }
    if (AR && !suit) rigArms(AR, look); if (suit && SUT.nohead) { suitFront(look); return; }
    halos(); if (cat) catBell(look);
    const part = (name) => draw(TEX[name], A.at[name], { move: rig ? (name === 'head_bare' ? faceBack : FACE_PART.test(name) ? faceMove : headFast) : headMove, n: rig && (name === 'head_bare' || name.startsWith('face_')) ? 44 : rig ? (/^(head|hair_(cap|rest))/.test(name) ? 32 : 14) : name.startsWith('head') || name.startsWith('expr') ? 48 : 16, ...look });
    const st = artOf(expr) || (eyesOnly ?? eyes), rig = A.hair && worn('head') === 'head' && TEX['face_' + st] && TEX.head_bare;   // 有分好層的臉才用會擺動的頭髮
    FACE.on = !!rig; FACE.e = FACE_TILT[st] || 0; if (rig) headTable(); part(rig ? 'head_bare' : worn('head')); if (!rig) drawLeds(worn('head'), headMove, look);
    const own = !!REST_MOUTH[expr] || OWN_MOUTH.has(expr) && (STRETCH_MOUTH.has(expr) ? speaking : S.mouth !== 'closed');
    if (rig) {
      hairStep(); locksStep(); const lock = (names, up = '') => { for (const h of LOCKS.list) if (names.includes(h.n)) draw(TEX['hair_' + h.n + up], A.at['hair_' + h.n + up], { move: lockMove(h), n: 14, ...look }); };
      part('hair_rest'); lock(['BL', 'BR']); part('face_' + st); if (own && expr && TEX['face_' + artOf(expr) + '_nm']) part('face_' + artOf(expr) + '_nm'); cheekDraw(ART_OF[expr] ? expr : st, look); draw(TEX.hair_shade, A.at.hair_shade, { move: faceShade, n: 24, ...look });
      lock(['L4', 'R4', 'L5', 'R5', 'L6', 'R6', 'L2', 'R2', 'L3', 'R3']); part('hair_capb'); part('hair_antsh'); if (cat) { catStems(look); catEars(look); } else { part('head_ant'); drawLeds('head', headMove, look); }
      lock(['L1', 'R1']); part('lash_' + st); lock(['B1', 'B4']); lock(['L1', 'R1'], 'u'); lock(['B2', 'B3']); part('hair_cap'); part('head_ahoge');
    }
    if (!rig && TEX.nobrow) part('nobrow');                                 // 乾淨的頭髮與額頭墊在下面；之後每張臉在頭髮的位置都是透明的，眨眼、換表情動不到頭髮（12-28）
    if (expr && !rig) part('expr_' + artOf(expr) + (own ? '_nm' : ''));
    const look0 = eyesOnly ?? eyes;
    if (!expr && !rig) part('eyes_' + look0);
    brows(look0, look, artOf(face0), !expr && !rig);
    if (own && DOWN_TALK.has(expr) && S.mouth !== 'closed' && 'aei'.includes(S.mouth)) stretch('worry', faceMove);
    else if (own && REST_MOUTH[expr] && S.mouth === 'closed') { const [k, x, y, w, h] = REST_MOUTH[expr]; draw(TEX[k], [x, y + h, w, -h], { move: faceMove, n: 16, ...look }); }
    else if (own && STRETCH_MOUTH.has(expr)) {
      stretch(expr, faceMove);
    } else if (own) part('mouth_cut_' + ((expr === 'cry' || expr === 'happycry') && S.mouth === 'a' ? 'e' : SMALL_MOUTH.has(expr) ? { a: 'o', e: 'o', i: 'u' }[S.mouth] || S.mouth : S.mouth));   // 快哭時不張大嘴笑
    else if (S.mouth !== 'closed') part('mouth_' + S.mouth);
    if (cat && rig) catWhiskers(look);                                    // 鬍鬚在臉和頭髮前面、手後面
    if (suit) suitFront(look); else if (AR) rigArms(AR, look);
  }
  if (showOn()) { showFore(); return; }
  if (PET_ONLY) return;
  // 前景
  const g = FRONT.g; g.clearRect(0, 0, W, H); bars(g, 1);
  if (S.outfit === 'xmas') snowfall(g);
  drawProp(g);
  if (S.layout === 'ghost') ghostMood(g);
  if (S.layout === 'news') { if (!(closeA > 0)) newsDesk(g); if (reporting() && !newsWear()) micHand(g); if (!(closeA > 0) || reporting()) newsHud(g); }
  if (closeA > 0 && !reporting()) closeupHud(g, closeA);
  FX = FX.filter((e) => S.t < e.start + e.dur);
  for (const e of FX) if (S.t >= e.start) {
    g.save(); if (e.where === 'her') { camCanvas(g); g.translate(SEAT.x, SEAT.y); g.scale(SEAT.z, SEAT.z); g.translate(-1025, -722); }
    e.draw(g, S.t - e.start, e.start + e.dur - S.t); g.restore();
  }
  vpDraw(g);                                                     // 觀眾特效在最上層
  if (S.glitch > 0) for (let i = 0; i < 9; i++) { g.fillStyle = `rgba(${i % 2 ? '255,80,200' : '80,240,255'},.45)`; if (S.layout === 'story') g.fillRect(rnd(1000, 1190), rnd(340, 700), rnd(30, 120), rnd(3, 9)); else g.fillRect(rnd(820, 1150), rnd(170, 700), rnd(40, 190), rnd(3, 12)); }
  showFlash(g); flush(FRONT);
}

/* ---------- 螢幕拉桿 ---------- */
const SLIDERS = [['w', '大小', 360, 1150, 5], ['x', '左右', 180, 900, 2], ['y', '上下', 140, 460, 2], ['yaw', '轉角', -45, 45, 1], ['roll', '歪斜', -12, 12, 0.5], ['solid', '實心', 0.5, 1, 0.01], ['her', '她的大小', 0.4, 1.05, 0.01]];
function screenControls() {
  const row = document.createElement('div'); row.className = 'row'; row.innerHTML = '<em>螢幕</em>';
  const out = document.createElement('code'), inputs = {}, tabs = {};
  const set = () => SETS[S.layout];
  const show = () => { for (const [k] of SLIDERS) inputs[k].value = set()[k];
    inputs.her.disabled = !BIG_LAYOUTS.has(S.layout); for (const n in tabs) tabs[n].classList.toggle('on', n === S.layout); out.textContent = JSON.stringify(SETS); localStorage.setItem('glitch-screen2', out.textContent); };
  const button = (name, fn) => { const b = document.createElement('button'); b.textContent = name; b.onclick = fn; row.append(b); return b; };
  for (const n in LAYOUTS) tabs[n] = button(LAYOUTS[n][0] + '版面', () => { S.layout = n; reset(); show(); });
  for (const [k, name, min, max, step] of SLIDERS) {
    const l = document.createElement('label'), i = document.createElement('input'); Object.assign(i, { type: 'range', min, max, step, id: 'scr-' + k });
    i.oninput = () => { set()[k] = +i.value; show(); }; inputs[k] = i; l.append(name, i); row.append(l);
  }
  button('還原這個版面', () => { Object.assign(set(), SCREEN0[S.layout]); show(); });
  button('正面', () => { Object.assign(set(), { yaw: 0, roll: 0 }); show(); });
  const copy = button('複製數值', () => navigator.clipboard.writeText(out.textContent).then(() => { copy.textContent = '已複製'; setTimeout(() => (copy.textContent = '複製數值'), 1200); }));
  row.append(out); $('panel').prepend(row); show();
}
if (!LIVE_MODE) screenControls();
function roomControls() {
  const row = document.createElement('div'); row.className = 'row'; row.innerHTML = '<em>房間</em>';
  const saved = JSON.parse(localStorage.getItem('glitch-light') || '{}'); Object.assign(S, saved);
  const list = [['早上', () => Object.assign(S, { time: 'day', focus: false, room: 'new' }), () => S.time === 'day'],
    ['傍晚', () => Object.assign(S, { time: 'dusk', focus: false, room: 'new' }), () => S.time === 'dusk'],
    ['傍晚（暖色）', () => Object.assign(S, { time: 'warm', focus: false, room: 'new' }), () => S.time === 'warm'],
    ['半夜', () => Object.assign(S, { time: 'night', focus: false, room: 'new' }), () => S.time === 'night'],
    ['關燈專注', () => { S.focus = !S.focus; S.room = 'new'; }, () => S.focus],
    ['看劇情／玩遊戲自動關燈', () => { S.autoDark = !S.autoDark; }, () => S.autoDark],
    ['原本的直播房', () => { S.room = S.room === 'old' ? 'new' : 'old'; }, () => S.room === 'old']];
  const buttons = list.map(([name, fn]) => { const b = document.createElement('button'); b.textContent = name; b.onclick = () => { fn(); show(); }; row.append(b); return b; });
  const show = () => { list.forEach(([, , on], i) => buttons[i].classList.toggle('on', on())); localStorage.setItem('glitch-light', JSON.stringify({ time: S.time, focus: S.focus, autoDark: S.autoDark })); };
  $('panel').insertBefore(row, $('panel').children[1]); show();
}
if (!LIVE_MODE) roomControls();
const FAKE = [['阿明', '晚安格莉奇'], ['小雨', '摸摸'], ['路人甲', '這段劇情好虐'], ['糖糖', '給你糖果'], ['Kai', '兇手是誰'], ['米米', '今天心情如何'], ['阿明', '內褲可以種成樹嗎'], ['小雨', '你好可愛']];
let fakeAt = 0;
if (!LIVE_MODE) { const b = document.createElement('button'); b.textContent = '模擬一則觀眾留言'; b.onclick = () => chat(...FAKE[fakeAt++ % FAKE.length]); $('form').append(b); b.type = 'button'; }

/* ---------- 看網頁版面：簡報翻頁 ---------- */
let page = 0;
const turn = (d) => { page = Math.max(0, Math.min(ASSETS.slides - 1, page + d)); S.glitch = 0.06; if (S.layout !== 'web') { S.layout = 'web'; } };
if (!LIVE_MODE) {
  const row = document.createElement('div'); row.className = 'row'; row.innerHTML = '<em>簡報</em>';
  const num = document.createElement('code'); num.style.cssText = 'width:auto;margin:0';
  const show = () => (num.textContent = `${page + 1} / ${ASSETS.slides}`);
  for (const [name, d] of [['上一頁 ←', -1], ['下一頁 →', 1]]) { const b = document.createElement('button'); b.textContent = name; b.onclick = () => { turn(d); show(); }; row.append(b); }
  row.append(num); $('panel').insertBefore(row, $('panel').children[2]); show();
  addEventListener('keydown', (e) => { if (e.target.tagName === 'INPUT') return; const d = { ArrowLeft: -1, ArrowRight: 1, PageUp: -1, PageDown: 1 }[e.key]; if (d) { e.preventDefault(); turn(d); show(); } });
}

/* ---------- 直播接線（lab-pet.js 呼叫） ---------- */
const liveCard = (note = '') => {
  const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d'), [, name, rest] = /^\s*(《[^》]+》)\s*(.*)$/s.exec(note) || [];
  const bg = g.createLinearGradient(0, 0, W, H); bg.addColorStop(0, '#12204a'); bg.addColorStop(1, '#2a1458'); g.fillStyle = bg; g.fillRect(0, 0, W, H);
  if (S.cat) for (let i = 0; i < 11; i++) {      // 貓咪裝：一串往右上走的貓掌印
    const x = 40 + i * 121, y = 640 - i * 56 + (i % 2 ? 62 : -26); g.save(); g.translate(x, y); g.rotate(1.12); g.scale(1.25, 1.25); g.fillStyle = 'rgba(255,154,216,.17)';
    g.beginPath(); g.ellipse(0, 9, 19, 15, 0, 0, 7); g.fill(); for (const [u, v, r] of [[-22, -9, -0.5], [-8, -21, -0.15], [8, -21, 0.15], [22, -9, 0.5]]) { g.beginPath(); g.ellipse(u, v, 6.5, 9, r, 0, 7); g.fill(); } g.restore();
  }
  g.fillStyle = 'rgba(160,240,255,.08)'; for (let y = 0; y < H; y += 6) g.fillRect(0, y, W, 2);
  g.textAlign = 'center'; g.textBaseline = 'middle'; const T = (t, y, font, col, glow = 0) => { g.font = font + ' "Noto Sans TC",sans-serif'; g.fillStyle = col; g.shadowColor = '#5fe8ff'; g.shadowBlur = glow; g.fillText(t, W / 2, y); };
  if (name) {
    let n = 124; do { n -= 4; g.font = `800 ${n}px "Noto Sans TC",sans-serif`; } while (n > 56 && g.measureText(name).width > W * 0.86);
    T('格莉奇直播台', H / 2 - 158, '600 40px', '#8cffbe'); T('今天玩', H / 2 - 88, '500 34px', '#bdf6ff'); T(name, H / 2 + 10, `800 ${n}px`, '#fff', 28); T(rest || '馬上開始', H / 2 + 122, '500 42px', '#bdf6ff');
  } else { T('格莉奇直播台', H / 2 - 30, '700 84px', '#e8fbff', 24); T(CD.at ? '今晚一起跨年' : '陪你看視覺小說', H / 2 + 56, '500 38px', '#bdf6ff'); }
  return c;
};
function blankYet(c) {                                             // 作品載入時底色會「白→灰→黑」換好幾次，中間只有轉圈、片名或兩三個選項：縮成 16×9 格看，整面亮度差不多就還算沒載入好，片名卡先擋著。看到內容一次之後就不再檢查，劇情裡的白畫面照放
  if (LIVE.seen) return false; const cover = document.getElementById('show'), now = performance.now();
  if (cover && !cover.hidden) { LIVE.probe0 = null; return true; }                                       // 待機頁還蓋著先不看，收掉之後才開始算時間
  LIVE.probe0 ??= S.t; if (now - (LIVE.probeAt ?? -1e9) < 250) return true; LIVE.probeAt = now;
  const p = (LIVE.probe ||= Object.assign(document.createElement('canvas'), { width: 16, height: 9 })), g = p.getContext('2d', { willReadFrequently: true }); g.imageSmoothingQuality = 'high'; g.drawImage(c, 0, 0, 16, 9);
  const d = g.getImageData(0, 0, 16, 9).data, v = []; for (let i = 0; i < d.length; i += 4) v.push(Math.max(d[i], d[i + 1], d[i + 2]));
  const m = v.reduce((a, b) => a + b) / v.length, sd = Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / v.length);
  LIVE.dark0 = m < 200 ? LIVE.dark0 ?? S.t : null;                                                       // 真有作品一開頭就是整片黑底：暗的滿 6 秒放行；白的最多擋 3 分鐘
  LIVE.seen = sd > 8 || (LIVE.dark0 != null && S.t - LIVE.dark0 > 6) || S.t - LIVE.probe0 > 180; return !LIVE.seen;
}
// 報票時的票數表：資料來自茶館投票（大腦讀票後跟著台詞送來）
function voteCard(rows) {
  const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d'), font = (n, w = 800) => { g.font = `${w} ${n}px "Noto Sans TC",sans-serif`; };
  const bg = g.createLinearGradient(0, 0, 0, H); bg.addColorStop(0, '#0d1838'); bg.addColorStop(1, '#4a1030'); g.fillStyle = bg; g.fillRect(0, 0, W, H);
  g.textBaseline = 'middle'; g.textAlign = 'left'; g.fillStyle = '#fff'; font(H * 0.085); g.fillText('茶館投票結果', W * 0.06, H * 0.12);
  g.textAlign = 'right'; g.fillStyle = '#ffe3a8'; font(H * 0.045, 600); g.fillText('今晚照票數玩前三名', W * 0.94, H * 0.125);
  const max = Math.max(1, ...rows.map((r) => r.votes)), step = H * 0.76 / Math.max(rows.length, 4);
  rows.forEach((r, i) => {
    const y = H * 0.22 + i * step, h = step * 0.8, on = i < 3 && r.votes > 0;
    g.fillStyle = 'rgba(255,255,255,.09)'; g.beginPath(); g.roundRect(W * 0.05, y, W * 0.9, h, 16); g.fill();
    if (r.votes) { g.fillStyle = on ? '#d8384f' : '#53608f'; g.beginPath(); g.roundRect(W * 0.05, y, Math.max(24, W * 0.9 * r.votes / max), h, 16); g.fill(); }
    g.textAlign = 'left'; g.fillStyle = '#fff'; font(h * 0.5); g.fillText(r.title, W * 0.075, y + h / 2, W * 0.68);
    g.textAlign = 'right'; g.fillStyle = on ? '#ffd35a' : '#dfe4ff'; g.fillText(`${r.votes} 票`, W * 0.93, y + h / 2);
  });
  return c;
}
function xmasCard() {
  const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d');
  const bg = g.createLinearGradient(0, 0, 0, H); bg.addColorStop(0, '#0d1838'); bg.addColorStop(1, '#4a1030'); g.fillStyle = bg; g.fillRect(0, 0, W, H);
  g.fillStyle = 'rgba(255,255,255,.5)'; for (let i = 0; i < 90; i++) { g.beginPath(); g.arc((i * 197) % W, (i * 331) % H, 1.5 + (i % 4), 0, 7); g.fill(); }
  g.strokeStyle = '#2f6b4a'; g.lineWidth = 5; g.beginPath(); for (let x = 0; x <= W; x += 8) g.lineTo(x, 48 + Math.abs(Math.sin(x / W * Math.PI * 5)) * 46); g.stroke();
  for (let i = 0; i < 26; i++) { const x = (i + 0.5) * W / 26, y = 62 + Math.abs(Math.sin(x / W * Math.PI * 5)) * 46, k = ['#ffd35a', '#ff6f7e', '#8cffbe', '#66e8ff'][i % 4]; g.fillStyle = g.shadowColor = k; g.shadowBlur = 26; g.beginPath(); g.arc(x, y, 11, 0, 7); g.fill(); }
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#fff'; g.shadowColor = '#ff5470'; g.shadowBlur = 30;
  g.font = '800 104px "Noto Sans TC",sans-serif'; g.fillText('格莉奇 聖誕特別版', W / 2, H / 2 - 20);
  g.shadowBlur = 0; g.fillStyle = '#ffe3a8'; g.font = '600 46px "Noto Sans TC",sans-serif'; g.fillText('今晚玩 Larch 第五屆挑戰的作品', W / 2, H / 2 + 84);
  return c;
}
// 螢幕上放什麼：有播放器的真實畫面就貼上去（最多每 50 毫秒更新一次），沒有就放節目名卡
function liveCardMissing() { const c = document.createElement('canvas'); c.width = c.height = 4; return c; }
/* ---------- 跨年倒數（直播頁的 countdown 事件；平常不開） ----------
   剩幾秒每一格都拿目標時間減電腦時鐘重算，不自己累加，所以晚到、重新整理、斷線重連都接得上 */
const CD_TAG = 9.5;      // 茶館畫面上來後第幾秒才掛右上角的「2027 新年快樂」小牌子
const CD = { at: 0, left: Infinity, n: 0, view: null, over: false, t0: -99, cheer: -1, was: null, old: null, oldAt: -9, F: {}, tex: {}, now: () => Date.now() };
// 點陣數字：一列 5 格、7 列，每列兩位十六進位
const CD_ROWS = { 0: '0e11111111110e', 1: '040c040404040e', 2: '0e11010204081f', 3: '0e11010601110e', 4: '02060a121f0202', 5: '1f101e0101110e', 6: '0608101e11110e', 7: '1f010204080808', 8: '0e11110e11110e', 9: '0e11110f01020c', ':': '00000100010000' };
const CD_PAL = { cool: [[140, 240, 245], [195, 150, 255], [250, 145, 235]], hot: [[255, 232, 140], [255, 170, 150], [250, 120, 200]], gold: [[255, 247, 210], [255, 216, 74], [255, 160, 190]] };
const CD_FIRE = [[0.45, 0.95, 1], [0.72, 0.52, 1], [1, 0.45, 0.8], [1, 0.8, 0.32]];
// 第幾秒、在哪（b＝大螢幕裡，座標照片名卡 1280×720；s＝窗外，座標照房間）、中心、半徑、形狀、顏色
const CD_SHOW = [[0.05, 'b', 235, 190, 235, 'ball', 3], [0.35, 's', 1166, 190, 66, 'ball', 2], [0.7, 'b', 1045, 185, 225, 'ball', 0], [1.15, 's', 1014, 160, 60, 'ball', 3], [1.6, 'b', 205, 480, 190, 'ball', 2], [2.1, 's', 1176, 236, 60, 'ball', 0], [2.5, 'b', 1080, 480, 195, 'ball', 1],
  [3.2, 's', 1018, 172, 62, 'heart', 2], [3.7, 'b', 225, 215, 210, 'heart', 2], [4.5, 's', 1162, 178, 62, 'ring', 3], [5, 'b', 1050, 205, 215, 'cat', 0], [6, 'b', 215, 470, 195, 'ball', 3], [6.6, 's', 1012, 165, 62, 'ball', 1], [7.6, 'b', 1070, 470, 195, 'heart', 2], [8.6, 's', 1172, 205, 64, 'ball', 0],
  [9.4, 'b', 230, 205, 210, 'cat', 3], [10.8, 'b', 1060, 210, 210, 'ball', 1], [11.8, 's', 1018, 162, 62, 'ball', 2], [13, 'b', 235, 195, 235, 'ball', 3], [13.3, 's', 1166, 195, 68, 'ball', 3], [13.7, 'b', 1045, 195, 235, 'ball', 0], [14.1, 's', 1014, 165, 64, 'ball', 2]];
const cdUV = (x, y) => onQuad(x / W, y / H), cdLerp = (T, y) => { let i = 1; while (i < T.length - 1 && T[i][0] < y) i++; const [a, b] = T[i - 1], [c, d] = T[i]; return b + (d - b) * clamp((y - a) / (c - a)); };
// 窗玻璃：左右兩片，邊是窗簾和窗框（room_night.webp 量的）
const CD_CURL = [[70, 960], [150, 955], [200, 949], [250, 939], [300, 922], [330, 917], [404, 926]], CD_CURR = [[70, 1183], [100, 1185], [150, 1191], [200, 1201], [250, 1219], [300, 1237], [404, 1232]];
const cdPane = (x, y) => y > 96 - (x - 958) * 0.1 && y < 400 && ((x > cdLerp(CD_CURL, y) + 4 && x < 1075) || (x > 1101 && x < cdLerp(CD_CURR, y) - 4));
const cdPoly = (P, n) => { const L = P.map((p, i) => Math.hypot(P[(i + 1) % P.length][0] - p[0], P[(i + 1) % P.length][1] - p[1])), all = L.reduce((a, b) => a + b); return Array.from({ length: n }, (_, k) => { let d = (all * k) / n, i = 0; while (d > L[i]) d -= L[i++]; const [a, b] = [P[i], P[(i + 1) % P.length]], t = d / L[i]; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; }); };
const CD_SHAPE = {
  ball: Array.from({ length: 84 }, (_, i) => { const r = Math.sqrt(0.05 + (0.95 * (i + 0.5)) / 84) * (0.93 + 0.1 * hash(i + 1)), a = i * 2.39996 + hash(i + 2) * 0.3; return [Math.cos(a) * r, Math.sin(a) * r]; }),
  ring: Array.from({ length: 40 }, (_, i) => { const a = (i / 40) * 6.2832; return [Math.cos(a), Math.sin(a) * 0.5 + Math.cos(a) * 0.22]; }).concat(Array.from({ length: 16 }, (_, i) => { const a = i * 2.39996, r = 0.42 * Math.sqrt((i + 1) / 16); return [Math.cos(a) * r, Math.sin(a) * r]; })),
  heart: Array.from({ length: 48 }, (_, i) => { const a = (i / 48) * 6.2832; return [(16 * Math.sin(a) ** 3) / 17, -(13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a)) / 17]; }),
  cat: cdPoly([[-0.86, -0.08], [-0.84, -0.92], [-0.36, -0.56], [0.36, -0.56], [0.84, -0.92], [0.86, -0.08], [0.74, 0.44], [0.34, 0.72], [-0.34, 0.72], [-0.74, 0.44]], 46).concat([[-0.46, 0.06], [-0.34, -0.08], [-0.22, 0.06], [0.22, 0.06], [0.34, -0.08], [0.46, 0.06], [-0.14, 0.3], [0, 0.22], [0.14, 0.3], [-0.07, 0.36], [0.07, 0.36]]),
};
Object.defineProperty(GESTURES, 'beat', { value: { dur: 0.55, f: (u) => ({ pitch: 11 * bell(u), y: 3 * bell(u), ant: [9 * bell(u), 9 * bell(u)] }) } });      // 不列舉：試玩台不多一顆按鈕
function dots(P, col, a) {                                          // 一次畫一大把光點：同顏色同亮度，P＝[x, y, 大小, x, y, 大小…]
  const n = P.length / 3; if (!n || a < 0.004) return; const d = new Float32Array(n * 16), ix = new Uint16Array(n * 6);
  for (let i = 0, k = 0; i < n; i++) {
    const r = P[i * 3 + 2] / 2, [x, y] = camWorld ? camMap(P[i * 3], P[i * 3 + 1]) : [P[i * 3], P[i * 3 + 1]];
    for (let q = 0; q < 4; q++) { const u = q & 1, v = q >> 1; d[k++] = x + (u * 2 - 1) * r; d[k++] = y + (v * 2 - 1) * r; d[k++] = u; d[k++] = v; }
    ix.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 1, i * 4 + 3, i * 4 + 2], i * 6);
  }
  gl.blendFunc(gl.ONE, gl.ONE); gl.bindTexture(gl.TEXTURE_2D, dotTex); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STREAM_DRAW);
  gl.vertexAttribPointer(aP, 2, gl.FLOAT, false, 16, 0); gl.vertexAttribPointer(aU, 2, gl.FLOAT, false, 16, 8); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.STREAM_DRAW);
  gl.uniform4f(uT, col[0], col[1], col[2], clamp(a)); gl.uniform3f(uA, 0, 0, 0); gl.uniform1f(uS, 0); gl.drawElements(gl.TRIANGLES, ix.length, gl.UNSIGNED_SHORT, 0);
}
function cdForget() { CD.tex = {}; CD.was = CD.old = null; }
function cdSet(at) {
  at = Number(at) || 0; if (at === CD.at) return;                    // 主控每分鐘重送同一個時間：不重來
  for (const t of Object.values(CD.tex)) gl.deleteTexture(t);
  if (S.badge[0] === CD.year) badge('ERROR', '#ff4a4a');
  Object.assign(CD, { at, left: (at - CD.now()) / 1000, n: 0, view: null, over: false, hold: false, pic: false, flat: null, peek: null, cut: true, flow: null, flipAt: -9, t0: -99, cheer: -1, was: null, old: null, F: {}, tex: {}, year: String(new Date(at + 7 * 864e5).getUTCFullYear()) });
}
// 大螢幕有沒有別的畫面可以放。黑的或整片同一個顏色滿一秒半、零點過後四秒沒有新的一格（中途斷掉），都當作沒有，改放倒數自己的畫面
function cdScreen(left) {
  const on = document.documentElement.classList, c = LIVE.screen, cover = document.getElementById('show'), now = performance.now(); if (on.contains('mv-playing')) return true;
  if (!on.contains('real-screen') || !c || c.width <= 2 || (cover && !cover.hidden)) { Object.assign(CD, { pic: false, flat: null, peek: null, cut: true, flow: null }); return false; }
  if (now - (CD.peek ?? -1e9) > 500) {
    CD.peek = now; const p = (CD.eye ||= Object.assign(document.createElement('canvas'), { width: 16, height: 9 })), g = p.getContext('2d', { willReadFrequently: true }); g.imageSmoothingQuality = 'high'; g.drawImage(c, 0, 0, 16, 9);
    const d = g.getImageData(0, 0, 16, 9).data, v = []; for (let i = 0; i < d.length; i += 4) v.push(Math.max(d[i], d[i + 1], d[i + 2])); const m = v.reduce((a, b) => a + b) / v.length;
    if (v.reduce((a, b) => a + (b - m) ** 2, 0) / v.length > 6) { CD.pic = true; CD.flat = null; } else if (now - (CD.flat ??= now) > 1500) CD.pic = false;
  }
  if (left > 0) return CD.pic && !blankYet(c);
  if (c.frameAt == null) CD.cut = false; else { const age = now - c.frameAt; CD.flow = age < 1000 ? CD.flow ?? now : null; if (age > 4000) CD.cut = true; else if (CD.flow != null && now - CD.flow > 700) CD.cut = false; }      // 剛上來或斷過的，要連續來 0.7 秒才放
  return CD.pic && !CD.cut;
}
function cdStep() {
  if (!CD.at) return;
  const real = (CD.at - CD.now()) / 1000, left = CD.t0 < 0 ? real : Math.min(0, real), n = Math.max(0, Math.ceil(left)), busy = cdScreen(left);      // 放過煙火就算過了零點，電腦時鐘往回微調也不倒退
  CD.hold = left < 12 && left > -10;
  if (CD.hold) {                                     // 最後 12 秒到歡呼完：觀眾叫的招式、坐高都先停
    if (CD.left >= 12 && (playingMove || waitingMove || S.prop || S.hat || FX.length)) { const talking = S.talk; cancelMoves(); reset(); if (talking?.live) S.talk = talking; }
    LIVE.cueAt = S.t; SEAT.until = Math.min(SEAT.until, S.t); SEAT.next = S.t + 60;
    if (left > 0 && ARMS[S.pose]) S.pose = null;      // 十到一不舉手：比一根、兩根手指或攤開手，看起來像在比別的數字（12-31 錄影：數六時比了一）。說話自己帶的手勢在 talkGesture 擋
  }
  if (CD.left > 0 && left <= 0 && left > -3) cdParty();              // 看著它從正的變成零以下才算準時；一開始就過了零點的不補放
  else if (left > 0 && left <= 10 && n !== CD.n) { badge(String(n), n > 3 ? '#8cffbe' : '#ffd84a', 1.6); gesture('beat'); kick(0.35); }   // 胸前的牌子跟著倒數，頭輕輕點一下打拍子
  CD.view = left > 600 || (busy && left > 60) ? 'chip' : left > 10 ? 'near' : left > 0 ? 'last' : CD.pic && S.layout !== 'chat' && left < -30 ? null : 'new';
  const over = CD.view === 'new' && busy; if (over !== CD.over) { CD.over = over; CD.flipAt = S.t; } if (over) LIVE.seen = true;      // 零點過後大螢幕放的是別的畫面，新年的字讓開
  CD.left = left; CD.n = n;
  if (left < 45 && S.t - (CD.madeAt ?? -9) > 0.7) { const k = ['last', 'new', 'text', 'chip2'].find((x) => !CD.tex[x]); if (k) { CD.madeAt = S.t; cdCard(k); } }      // 零點前後要用的圖先一張一張備好，那一格才不會卡
}
function cdParty() {
  const e = S.expr; CD.t0 = S.t; CD.cheer = S.t + 3.4; pose('cheer', 3.4); if (e) S.expr = e;      // 零點那句話帶的表情留著，手照樣舉
  S.hop = S.t; kick(0.5); led('rainbow', 17); badge(CD.year, '#ffd84a', 240); sfx('跨年');
}
function cdCard(kind) {
  if (CD.tex[kind]) return CD.tex[kind];
  const c = document.createElement('canvas'), chip = kind === 'chip' || kind === 'chip2', text = kind === 'text'; c.width = chip ? 520 : W; c.height = chip ? 108 : H; const g = c.getContext('2d');
  const T = (t, x, y, font, col, glow = 0, tone = '#5fe8ff') => { g.font = font + ' "Noto Sans TC",sans-serif'; g.fillStyle = col; g.shadowColor = tone; g.shadowBlur = glow; g.fillText(t, x, y); g.shadowBlur = 0; };
  g.textAlign = 'center'; g.textBaseline = 'middle';
  if (chip) {
    g.fillStyle = 'rgba(9,16,48,.86)'; g.strokeStyle = 'rgba(140,240,255,.9)'; g.lineWidth = 4; g.beginPath(); g.roundRect(3, 3, 514, 102, 16); g.fill(); g.stroke();
    g.textAlign = 'left'; if (kind === 'chip') T(`距離 ${CD.year}`, 26, 57, '700 45px', '#dff8ff'); else T('新年快樂', 32, 57, '800 50px', '#ffe27a');
  } else if (text) {
    const f = g.createLinearGradient(0, 500, 0, 640); f.addColorStop(0, '#fffbe0'); f.addColorStop(0.5, '#ffd84a'); f.addColorStop(1, '#ff9ac0');
    g.lineJoin = 'round'; g.font = '900 158px "Noto Sans TC",sans-serif'; g.shadowColor = '#ffb84a'; g.shadowBlur = 40; g.strokeStyle = '#3a1450'; g.lineWidth = 16; g.strokeText('新年快樂', W / 2, 572); g.shadowBlur = 0; g.fillStyle = f; g.fillText('新年快樂', W / 2, 572);
  } else {
    const bg = g.createLinearGradient(0, 0, W, H), [a, b] = { near: ['#12204a', '#2a1458'], last: ['#0a1236', '#241046'], new: ['#101a46', '#3a1450'] }[kind]; bg.addColorStop(0, a); bg.addColorStop(1, b); g.fillStyle = bg; g.fillRect(0, 0, W, H);
    const m = g.createRadialGradient(W / 2, H * 0.45, 40, W / 2, H * 0.45, 620); m.addColorStop(0, kind === 'new' ? 'rgba(255,190,110,.20)' : 'rgba(110,170,255,.20)'); m.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = m; g.fillRect(0, 0, W, H);
    for (let i = 0; i < 46; i++) { const s = 5 + hash(i) * 12; g.fillStyle = ['rgba(140,240,245,.13)', 'rgba(195,150,255,.13)', 'rgba(250,145,235,.12)'][i % 3]; g.fillRect(Math.round(hash(i + 9) * W), Math.round(hash(i + 31) * H), s, s); }      // 底上的淡色小方塊
    g.fillStyle = 'rgba(160,240,255,.06)'; for (let y = 0; y < H; y += 6) g.fillRect(0, y, W, 2);
    if (kind === 'near') { T(`距離 ${CD.year} 還有`, W / 2, 112, '800 84px', '#e8fbff', 22); g.textAlign = 'right'; T('台灣時間', W / 2 - 92, 632, '700 52px', '#bdf6ff'); }
  }
  return (CD.tex[kind] = texture(c));
}
const cdSwap = (t) => { if (CD.at && t !== CD.was) { CD.old = CD.was; CD.oldAt = S.t; } return (CD.was = t); };      // 換卡時舊的那張慢慢淡掉
const cdText = (n, h = n >= 3600) => `${h ? Math.floor(n / 3600) + ':' : ''}${h ? String(Math.floor(n / 60) % 60).padStart(2, '0') : Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`;
const cdWide = (t) => [...t].reduce((a, ch) => a + (ch === ':' ? 2 : 6), -1);
// 一組點陣數字：換字時沒變的格子不動，變了的從最近的舊格子移過去
function cdField(id, text, cx, cy, s, pal, dur = 0.34, fly = 0) {
  const key = [text, cx, cy, s].join(), F = (CD.F[id] ||= { key: '', cells: [], gone: [] }); F.live = S.t; if (F.key === key) return F;
  const old = F.cells.map((c) => [c.x, c.y, c.s]), free = new Set(old.keys()), next = []; let c0 = 0; const wide = cdWide(text);
  for (const ch of text) { const n = ch === ':' ? 1 : 5; for (let j = 0; j < 7; j++) for (let i = 0, row = parseInt(CD_ROWS[ch].slice(j * 2, j * 2 + 2), 16); i < n; i++) if ((row >> (n - 1 - i)) & 1) next.push([cx + (c0 + i - (wide - 1) / 2) * s, cy + (j - 3) * s, j]); c0 += n + 1; }
  const cells = next.map(([x, y, j], i) => { const k = old.findIndex((o) => Math.abs(o[0] - x) < 1 && Math.abs(o[1] - y) < 1 && o[2] === s); if (k >= 0) free.delete(k); const q = (j / 6) * 2, P = CD_PAL[pal], a = P[Math.min(1, Math.floor(q))], b = P[Math.min(1, Math.floor(q)) + 1], t = q - Math.min(1, Math.floor(q)); return { x, y, s, i, col: `rgb(${a.map((v, m) => Math.round(v + (b[m] - v) * t))})`, from: k < 0 ? null : old[k] }; });
  for (const c of cells) if (!c.from) {
    let k = -1, best = Infinity; for (const m of free) { const d = (old[m][0] - c.x) ** 2 + (old[m][1] - c.y) ** 2; if (d < best) { best = d; k = m; } }
    if (k >= 0) { c.from = old[k]; free.delete(k); } else if (old.length && fly) { const o = old[(c.i * 7) % old.length]; c.from = [o[0], o[1], o[2] * 0.4]; } else c.from = [c.x, c.y, 0];
  }
  return Object.assign(F, { key, cells, cx, cy, s, pal, dur, fly, at: S.t, gone: [...free].map((k) => old[k]) });
}
function cdLay() {                                                  // 這一格每個方塊在哪：[x, y, 大小, 顏色, 濃淡]
  const v = CD.view, B = (CD.B = []); if (!v) return;
  if (v === 'chip') { const t = cdText(CD.n); cdField('big', t, 1220 - (cdWide(t) * 9) / 2, 93, 9, 'cool', 0.25); }
  if (v === 'near') { cdField('big', cdText(CD.n), W / 2, 366, CD.n >= 600 ? 42 : 48, 'cool', 0.3); const d = new Date(Math.floor(CD.now() / 1000) * 1000 + 288e5); cdField('clock', d.toISOString().slice(11, 19), W / 2 + 140, 632, 9, 'cool', 0.2); }
  if (v === 'last') cdField('big', String(CD.n), W / 2, 318, 74, CD.n > 3 ? 'cool' : 'hot', 0.2, 40);
  const T = S.t - CD.t0, burst = T < 1;
  if (v === 'new' && !CD.over) cdField('big', CD.year, W / 2, 262, 44, 'gold', burst ? 0.95 : 0.4, burst ? 330 : 0);
  if (CD.over && S.t - CD.flipAt > CD_TAG) cdField('big', CD.year, 1234 - (cdWide(CD.year) * 7) / 2, 69, 7, 'gold', 0.5);
  for (const [id, F] of Object.entries(CD.F)) {
    if (F.live < S.t) { delete CD.F[id]; continue; }
    const u = S.t - F.at, z = v === 'last' ? 1 + 0.13 * (1 - clamp(u / 0.24)) ** 2 : 1, X = (x) => F.cx + (x - F.cx) * z, Y = (y) => F.cy + (y - F.cy) * z;
    for (const [x, y, s] of F.gone) { const k = 1 - clamp(u / F.dur); if (k > 0) B.push([X(x), Y(y), s * k, '#c396ff', k]); }
    for (const c of F.cells) {
      const h = hash(c.i + 3), k = 1 - (1 - clamp((u - h * F.dur * 0.3) / (F.dur * 0.7))) ** 3, [x0, y0, s0] = c.from, w = Math.sin(3.1416 * k) * F.fly * (0.4 + h);
      B.push([X(x0 + (c.x - x0) * k + Math.cos(c.i * 2.4) * w), Y(y0 + (c.y - y0) * k + Math.sin(c.i * 2.4) * w), (s0 + (c.s - s0) * k) * z, c.col, 1]);
    }
  }
}
function cdFire(where, mul = 1) {                                            // 煙火：每一朵先有一道往上的光，再散開、慢慢往下掉
  const T = S.t - CD.t0; if (T < 0 || T > 17) return; const scr = where === 'b', K = scr ? SCR.w / W : 1, map = scr ? cdUV : (x, y) => [x, y], ok = scr ? (x, y) => x > 16 && x < W - 16 && y > 16 && y < H - 16 : cdPane;
  for (const [t0, w, cx, cy, R, kind, ci] of CD_SHOW) {
    if (w !== where) continue; const u = T - t0, col = CD_FIRE[ci], life = kind === 'ball' || kind === 'ring' ? 2.3 : 2.8, D = scr ? 27 * K : 8.5; if (u < -0.6 || u > life) continue;
    if (u < 0) { const P = [], y1 = scr ? H : cy + R * 2.2; for (let j = 0; j < 7; j++) { const k = clamp((u + 0.6) / 0.6 - j * 0.05), y = y1 + (cy - y1) * (1 - (1 - k) ** 2), x = cx + Math.sin(y * 0.05) * R * 0.02; if (k > 0 && ok(x, y)) P.push(...map(x, y), D * (1 - j * 0.1)); } dots(P, col, 0.5 * mul); continue; }
    const fade = mul * smooth(clamp((life - u) / (life * 0.55))), at = (a) => { const P = [], k = 1 - Math.exp(-3.4 * a), g = R * 0.13 * a * a; CD_SHAPE[kind].forEach(([dx, dy], i) => { const x = cx + dx * R * k, y = cy + dy * R * k + g; if (ok(x, y)) P.push(...map(x, y), D * (0.75 + 0.5 * hash(i + 5)) * (1 - 0.35 * (a / life))); }); return P; };
    if (u < 0.3) dots([...map(cx, cy), R * K * 1.1], [1, 0.95, 0.9], 0.45 * mul * (1 - u / 0.3));
    if (kind === 'ball') for (let j = 8; j > 0; j--) if (u > j * 0.045) dots(at(u - j * 0.045), col, 0.62 * fade * 0.8 ** j);      // 拖尾
    const P = at(u); dots(P.map((v, i) => (i % 3 === 2 ? v * 2.3 : v)), col, 0.42 * fade); dots(P, [0.35 + col[0] * 0.65, 0.35 + col[1] * 0.65, 0.35 + col[2] * 0.65], fade);
  }
}
function cdSky() {                                                  // 窗外的煙火，光淡淡映進房間；畫在大螢幕、聊天室和她的後面
  const T = S.t - CD.t0; if (!CD.at || T < 0 || T > 17) return; cdFire('s');
  for (const [t0, w, cx, cy, , , ci] of CD_SHOW) { const u = T - t0; if (w === 's' && u > 0 && u < 1.8) glow(cx, cy + 40, 420, 380, CD_FIRE[ci], 0.055 * Math.min(1, u / 0.12) * (1 - u / 1.8)); }
}
function cdBack() {                                                 // 大螢幕的內容上面、數字下面
  if (!CD.at) return; const M = { n: 20, m: 12, move: onQuad }, u = S.t - CD.oldAt, T = S.t - CD.t0;
  if (CD.old && u < 0.45) draw(CD.old, [0, 0, 1, 1], { ...M, alpha: SCR.solid * (1 - u / 0.45), tint: [1.04, 1.07, 1.12] }); else CD.old = null;
  cdLay(); if (!CD.view) return;
  if (CD.view === 'chip') draw(cdCard('chip'), [740 / W, 39 / H, 520 / W, 108 / H], { n: 6, m: 2, move: onQuad });
  const own = CD.view === 'new' && !CD.over, since = clamp((S.t - (CD.flipAt ?? -9)) / 0.4), vis = own ? since : CD.over ? 1 - since : 0;      // 換成茶館畫面或換回來時，自己的煙火和大字淡出淡入
  if (vis > 0) {
    cdFire('b', vis); const P = [], late = T > 30 || T < 0; for (let i = 0; i < 16; i++) { const x = hash(i + 70) * W, y = hash(i + 90) * H; P.push(...cdUV(x, y), 13 * (0.4 + 0.6 * Math.sin(S.t * (0.8 + hash(i) * 0.9) + i * 2) ** 2)); } dots(P, [1, 0.85, 0.5], 0.5 * vis);      // 慢慢閃的小金點
    const k = (late ? 1 : clamp((T - 0.75) / 0.4)) * vis, z = own ? 1 + 0.35 * (1 - k) ** 3 : 1; if (k > 0) draw(cdCard('text'), [0, 0, 1, 1], { ...M, alpha: k, move: (a, b) => onQuad(0.5 + (a - 0.5) * z, 0.794 + (b - 0.794) * z) });
  }
  if (CD.over && S.t - CD.flipAt > CD_TAG) draw(cdCard('chip2'), [862 / W, 28 / H, 396 / W, 82 / H], { n: 6, m: 2, move: onQuad, alpha: clamp((S.t - CD.flipAt - CD_TAG) / 0.4) });
  const K = SCR.w / W, by = {}; for (const [x, y, s, c, a] of CD.B) if (a === 1) (by[c] ||= []).push(...cdUV(x, y), s * K * 2.7); for (const c in by) dots(by[c], c.match(/\d+/g).map((v) => v / 255), 0.2);      // 每個方塊周圍的光
}
function cdInk(g) {                                                 // 方塊本體
  if (!CD.at || !CD.view) return; const Q = (x, y, w, h, c, a) => { const [p, q, r, t] = [cdUV(x - w, y - h), cdUV(x + w, y - h), cdUV(x + w, y + h), cdUV(x - w, y + h)]; g.globalAlpha = a; g.fillStyle = c; g.beginPath(); g.moveTo(...p); g.lineTo(...q); g.lineTo(...r); g.lineTo(...t); g.closePath(); g.fill(); };
  if (CD.view === 'last') { const f = (CD.left % 1 + 1) % 1; for (let i = 0; i < 10; i++) { const on = i < CD.n - 1 ? 1 : i === CD.n - 1 ? f || 1 : 0, w = 45; Q(W / 2 + (i - 4.5) * 104, 648, w, 9, '#8cf0f5', 0.16); if (on) Q(W / 2 + (i - 4.5) * 104 - w * (1 - on), 648, w * on, 9, CD.n > 3 ? '#8cf0f5' : '#ffd84a', 0.95); } }
  for (const [x, y, s, c, a] of CD.B) Q(x, y, s * 0.445, s * 0.445, c, a);
  g.globalAlpha = 1;
}
function cdConfetti(g) {                                            // 彩色小方塊慢慢飄下來：在聊天室和她的後面，飄到聊天室前就收掉
  const u = S.t - CD.t0; if (!CD.at || u < 0 || u > 14) return; const C = ['#8cf0f5', '#c396ff', '#fa91eb', '#ffd84a', '#ffffff'];
  for (let i = 0; i < 160; i++) {
    const h = hash(i * 3.7), a = u - 0.1 - h * 7, x = hash(i * 9.1 + 4) * W + Math.sin(a * 1.7 + i) * 24, y = -14 + a * (95 + hash(i + 50) * 85), s = 6 + hash(i + 7) * 8; if (a < 0 || y > H + 14 || (x < 478 && y > 480) || (CD.over && x < 742 && y < 520)) continue;      // 大螢幕在放茶館的煙火時，前面不飄方塊
    g.globalAlpha = 0.92 * Math.min(1, (14 - u) / 1.5); g.fillStyle = C[i % 5]; g.fillRect(x - (s * Math.abs(Math.cos(a * (1.6 + h * 2) + i))) / 2, y - s / 2, s * Math.abs(Math.cos(a * (1.6 + h * 2) + i)), s);
  }
  g.globalAlpha = 1;
}
function liveContent() {
  if (CD.view && CD.view !== 'chip' && !CD.over) return cdCard(CD.view);
  if (document.documentElement.classList.contains('mv-playing')) {
    const video = document.getElementById('stage-mv');
    if (video?.readyState >= 2) {
      if (!LIVE.mv) LIVE.mv = gl.createTexture();
      if (video.currentTime !== LIVE.mvTime) {
        texture(video, LIVE.mv);
        LIVE.mvTime = video.currentTime;
      }
      return LIVE.mv;
    }
  }
  const real = document.documentElement.classList.contains('real-screen') && LIVE.screen && LIVE.screen.width > 2;
  // 聖誕場：第一部作品開始前播放器是整片空白，改放聖誕標題；進到作品版面滿 3 秒才換成真畫面，之後不再擋
  if (S.outfit === 'xmas' && !LIVE.opened) {
    // 待機畫面蓋著時版面已經是 vn，不能算進作品；開場演過（房間已切）滿 3 秒就換，沒演過（直播頁中途重開）等 20 秒
    const show = document.getElementById('show'), inWork = real && document.documentElement.dataset.layout === 'vn' && !(show && !show.hidden);
    if (!inWork) LIVE.workAt = 0; else LIVE.workAt ||= performance.now();
    if (inWork && performance.now() - LIVE.workAt > (S.xmasRoom ? 3000 : 20000)) LIVE.opened = S.xmasRoom = true;   // 進了作品一定是聖誕房間（直播頁中途重開也一樣）
    else return LIVE.board || (LIVE.xmas ||= texture(xmasCard()));
  }
  if (!real || blankYet(LIVE.screen)) { const note = document.querySelector('#show > p')?.textContent || ''; if (!LIVE.idle || LIVE.idleNote !== note + S.cat + !!CD.at) { LIVE.idle = texture(liveCard(note), LIVE.idle || undefined); LIVE.idleNote = note + S.cat + !!CD.at; } return LIVE.idle; }
  if (!LIVE.tex) LIVE.tex = gl.createTexture();
  const now = performance.now();
  if (now - LIVE.upAt > 50) { texture(LIVE.screen, LIVE.tex); LIVE.upAt = now; }
  return LIVE.tex;
}
// 留言進來：加進聊天室視窗；聊天版面、距上次招式 25 秒以上、不是投票數字才演招式
/* ---------- 招式音效（程式合成，不用素材檔）。看故事時不出聲，免得蓋到配音 ---------- */
function sfxInto(ac, name) {
  const out = ac.createGain(); out.gain.value = 1.3; out.connect(ac.destination);
  const t0 = ac.currentTime + 0.02;
  const env = (at0, dur, vol) => { const g = ac.createGain(); g.gain.setValueAtTime(0.0001, t0 + at0); g.gain.exponentialRampToValueAtTime(vol, t0 + at0 + 0.008); g.gain.exponentialRampToValueAtTime(0.0001, t0 + at0 + dur); g.connect(out); return g; };
  const tone = (at0, dur, f, to = f, vol = 0.3, type = 'sine') => { const o = ac.createOscillator(); o.type = type; o.frequency.setValueAtTime(f, t0 + at0); o.frequency.exponentialRampToValueAtTime(to, t0 + at0 + dur); o.connect(env(at0, dur, vol)); o.start(t0 + at0); o.stop(t0 + at0 + dur); };
  const noise = (at0, dur, f, to = f, vol = 0.3, type = 'bandpass', q = 1) => {
    const n = Math.ceil(ac.sampleRate * dur), buf = ac.createBuffer(1, n, ac.sampleRate), d = buf.getChannelData(0); for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
    const src = ac.createBufferSource(), flt = ac.createBiquadFilter(); src.buffer = buf; flt.type = type; flt.Q.value = q; flt.frequency.setValueAtTime(f, t0 + at0); flt.frequency.exponentialRampToValueAtTime(to, t0 + at0 + dur);
    src.connect(flt).connect(env(at0, dur, vol)); src.start(t0 + at0);
  };
  const click = (at0) => { noise(at0, 0.03, 2500, 2500, 0.9, 'bandpass', 2); tone(at0 + 0.035, 0.05, 180, 90, 0.5, 'square'); };   // 開關喀一聲
  const run = (notes, gap, dur, vol = 0.25, type = 'triangle', at0 = 0) => notes.forEach((f, i) => tone(at0 + i * gap, dur, f, f, vol, type));
  ({
    '跨年': () => {                                             // 輕輕幾聲鈴，加上跟著每一朵的悶響和細碎聲；壓得很低，墊在她說話底下。雜訊只做一份、大家共用，零點那一格才不會卡
      run([1047, 1319, 1568, 2093], 0.09, 1.4, 0.09, 'sine');
      const buf = ac.createBuffer(1, ac.sampleRate, ac.sampleRate), d = buf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
      const pop = (at0, dur, f, to, vol, type, q) => { const src = ac.createBufferSource(), flt = ac.createBiquadFilter(); src.buffer = buf; flt.type = type; flt.Q.value = q; flt.frequency.setValueAtTime(f, t0 + at0); flt.frequency.exponentialRampToValueAtTime(to, t0 + at0 + dur); src.connect(flt).connect(env(at0, dur, vol)); src.start(t0 + at0); src.stop(t0 + at0 + dur); };
      for (const [t, w] of CD_SHOW) { const v = w === 'b' ? 0.13 : 0.075; pop(t, 0.85, 420, 90, v * 2.2, 'lowpass', 0.6); pop(t + 0.16, 0.8, 5200, 3400, v * 0.3, 'bandpass', 0.9); }
    },
    '撞鬼': () => { tone(0.15, 0.2, 70, 45, 0.6); tone(0.45, 0.2, 70, 45, 0.6); click(1.1); click(1.73); [220, 233, 311, 622].forEach((f) => tone(1.77, 1.1, f, f * 0.94, 0.17, 'sawtooth')); noise(1.77, 0.5, 4000, 600, 0.35); },
    '被電到': () => { for (let i = 0; i < 16; i++) { const at0 = i * 0.08 + Math.random() * 0.03; tone(at0, 0.06, 90 + Math.random() * 60, 120, 0.3, 'sawtooth'); noise(at0, 0.04, 5000, 3000, 0.45, 'highpass'); } },
    '摸頭': () => { tone(0.05, 0.18, 620, 940, 0.3); tone(0.32, 0.22, 700, 1150, 0.3); },
    '被誇可愛': () => run([660, 880, 1100, 1480], 0.09, 0.14, 0.25, 'sine'),
    '打招呼': () => run([784, 1047], 0.16, 0.45, 0.3),
    '很帥吧': () => { run([523, 659, 784, 1047, 1319], 0.07, 0.25); noise(0.35, 0.5, 7000, 9000, 0.12, 'highpass'); },
    '糖果雨': () => { for (let i = 0; i < 18; i++) tone(i * 0.09 + Math.random() * 0.05, 0.12, [1047, 1175, 1319, 1568, 1760][Math.floor(Math.random() * 5)], 1000, 0.18, 'triangle'); },
    '黑洞先生': () => {                                          // 咻——越吸越快、越來越大聲，最後啵一聲吞掉
      const swell = ac.createGain(), end = t0 + 2.2; swell.gain.setValueAtTime(0.02, t0); swell.gain.exponentialRampToValueAtTime(1, end); swell.gain.linearRampToValueAtTime(0, end + 0.03); swell.connect(out);
      const wob = ac.createOscillator(), depth = ac.createGain(), trem = ac.createGain(); wob.frequency.setValueAtTime(4, t0); wob.frequency.exponentialRampToValueAtTime(22, end); depth.gain.value = 0.45; trem.gain.value = 0.55; wob.connect(depth).connect(trem.gain); trem.connect(swell); wob.start(t0); wob.stop(end);
      const n = Math.ceil(ac.sampleRate * 2.25), buf = ac.createBuffer(1, n, ac.sampleRate), d = buf.getChannelData(0); for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
      const src = ac.createBufferSource(), flt = ac.createBiquadFilter(); src.buffer = buf; flt.type = 'bandpass'; flt.Q.value = 5; flt.frequency.setValueAtTime(180, t0); flt.frequency.exponentialRampToValueAtTime(3800, end); src.connect(flt).connect(trem); src.start(t0); src.stop(end + 0.05);
      const o = ac.createOscillator(), low = ac.createGain(); o.frequency.setValueAtTime(45, t0); o.frequency.exponentialRampToValueAtTime(420, end); low.gain.value = 0.3; o.connect(low).connect(trem); o.start(t0); o.stop(end);
      tone(2.25, 0.18, 520, 60, 0.8);
    },
    '偵探模式': () => { run([196, 185], 0.35, 0.3, 0.3, 'sawtooth'); tone(0.75, 0.9, 147, 139, 0.3, 'sawtooth'); },
    '當機': () => { run([440, 330], 0.14, 0.13, 0.25, 'square'); noise(0.34, 0.5, 900, 200, 0.3); },
    '逼——嗶！': () => { for (let i = 0; i < 4; i++) tone(i * 0.28, 0.18, 1000, 1000, 0.22, 'square'); },
    '運算過載': () => { for (let i = 0; i < 22; i++) tone(i * 0.06, 0.05, 300 + Math.random() * 1800, 300 + Math.random() * 1800, 0.14, 'square'); },
    '記憶體溢位': () => { for (let i = 0; i < 9; i++) tone(i * 0.11, 0.08, 400 + i * 130, 400 + i * 130, 0.18, 'square'); noise(1.05, 0.35, 1500, 150, 0.6); },
    '過熱': () => noise(0, 1.8, 6000, 2500, 0.28, 'highpass'),
    '系統讀取中': () => { for (let i = 0; i < 8; i++) click(i * 0.28); },
    '404': () => run([523, 415, 330, 247], 0.13, 0.16, 0.22, 'square'),
    '小慌張': () => { for (let i = 0; i < 14; i++) tone(i * 0.08, 0.07, 700 + Math.random() * 700, 1400, 0.16, 'triangle'); },
    '等一下': () => { tone(0, 0.3, 240, 80, 0.6); noise(0, 0.08, 900, 300, 0.5); },
    '存起來': () => { tone(0, 0.09, 988, 988, 0.25, 'square'); tone(0.09, 0.5, 1319, 1319, 0.25, 'square'); },
  })[name]?.();
}
// 這四招用她的聲音（檔案只放本機，不進公開 repo）；她正在講話時不搶話
const VOICED = { '摸頭': 'pat', '被誇可愛': 'cute', '糖果雨': 'candy', '黑洞先生': 'hole' };
let voiceNow = null;                                             // 她開口回話時要停掉的招式語音
const VOICE_DIR = document.currentScript?.src ? new URL('../voice/', document.currentScript.src).href : 'voice/';
let sfxCtx = null;
function sfx(name) {
  if (window.LAB_PET || document.documentElement.dataset.layout !== 'talk') return;
  if (VOICED[name]) {
    if (!S.talk?.live) {
      voiceNow?.pause();
      const clip = new Audio(`${VOICE_DIR}${VOICED[name]}.mp3`);
      voiceNow = clip;
      clip.volume = 0.85;
      if (recording) recording.clip = clip;
      clip.play().catch(() => clip.pause());
    }
    if (name !== '糖果雨' && name !== '黑洞先生') return;          // 這兩招的音效照播，墊在語音下面
  }
  try { sfxCtx ||= new AudioContext(); sfxCtx.resume(); sfxInto(sfxCtx, name); } catch { }
}
/* ---------- 聖誕：帽子當機、拆禮物 ---------- */
// 帽子會變成別的東西，她一開始不知道。直播時台詞由大腦講，可以只用 LAB.hat('chicken') 換帽子
function setHat(name) { S.hat = name || null; document.body.classList.toggle('tall-hat', name === 'tree'); S.glitch = 0.5; S.shake = Math.max(S.shake, 0.35); kick(1.4); }
function hatBack(sec, line) { at(sec, () => { setHat(null); badge('HO HO H', '#ffd35a'); face('wink', 1.6); say(line, 1.8); }); }
Object.assign(MOVES, {
  '帽子變烤雞'() {
    setHat('chicken'); badge('更新完成', '#8cffbe'); S.expr = null; say('聖誕帽更新完成！很適合我吧？', 2.4);
    at(3, () => { face('flat'); steam(1010, 170, 4); say('……怎麼有香味？', 1.8); });
    at(5.4, () => { face('shock', 2.6); S.hop = S.t; S.shake = 0.9; badge('是雞', '#ff8a3a'); const [x, y] = HP(1010, 120); popText('是雞！', x, y, 72, '#ffd35a', 1.8, 0, -0.08); say('我頭上有雞！！', 2); });
    hatBack(8.4, '修好了。……有點餓。');
  },
  '帽子變聖誕樹'() {
    setHat('tree'); badge('收訊滿格', '#8cffbe'); face('star', 2.6); say('咦，收訊變好了欸！', 2.2);
    at(3, () => { face('surprise', 2); S.gaze = 'up'; say('……我是不是長高了？', 2); });
    at(5.4, () => { S.gaze = null; face('shy', 2.6); badge('不要澆水', '#66e8ff'); say('不要掛東西在我頭上啦！', 2.2); kick(2.4); });
    hatBack(8.4, '好了，砍掉了。');
  },
  '戴到黑洞先生的帽子'() {
    setHat('fedora'); badge('沉穩', '#ffd35a'); face('smug', 3); say('我覺得，我今天特別沉穩。', 2.6); HOLE.showUntil = S.t + 9;
    at(3.2, () => holeSay('那頂是我的備用帽。', 2.4));
    at(5.8, () => { face('surprise', 2); badge('ERROR', '#ff4a4a'); say('……難怪有點大。', 1.8); });
    hatBack(8.2, '還你！');
  },
  '帽子材質遺失'() {
    setHat('missing'); badge('hat.png', '#ff54ff'); S.expr = null; say('你們看，我的帽子！', 1.8);
    at(2.6, () => { face('flat'); say('……看不到？', 1.6); });
    at(4.8, () => { face('dizzy', 2.4); S.glitch = 1; badge('找不到檔案', '#ff4a4a'); say('那我現在戴的是什麼？', 2.2); });
    hatBack(7.8, '重新整理一下就好了。');
  },
});
function gift(open) {                                           // 捧著盒子搖一搖，再拆開
  setHat(null); pose('hold'); badge('禮物', '#ff9ad8');
  for (const t of [0.5, 0.9, 1.3]) at(t, () => { S.hop = S.t; });
  at(2, () => { S.pose = null; S.glitch = 0.4; const [x, y] = HP(1030, 470); popText('打開！', x, y, 60, '#ffd35a', 0.9); open(); });
}
Object.assign(MOVES, {
  '禮物一：給最聰明的 AI'() {
    say('上面寫，給最聰明的 AI。', 1.8);
    gift(() => {
      face('star', 2.2); say('那就是我啦！', 1.6);
      fx(6.4, (g, u, left) => { g.save(); g.globalAlpha = fade(u, left); const x = 560, y = 330, k = back(clamp(u / 0.3)); g.translate(x, y); g.rotate(-0.07); g.scale(k, k);
        g.fillStyle = '#ffd35a'; g.strokeStyle = '#2a1648'; g.lineWidth = 6; g.beginPath(); g.roundRect(-125, -165, 250, 330, 14); g.fill(); g.stroke(); g.fillStyle = '#ff6f7e'; g.fillRect(-125, -165, 26, 330);
        txt(g, '小學生', 12, -92, 46, '#fff'); txt(g, '數學', 12, -34, 58, '#fff'); txt(g, '1 + 1 = ?', 12, 72, 40, '#fff', '#2a1648', 7); g.restore(); }, 1.7);
      at(2.6, () => { face('flat'); badge('……', '#9ff7ff'); say('……送錯人了，對吧？', 2); });
      at(5.2, () => { face('smug', 2.4); badge('2', '#8cffbe'); say('而且答案是二。', 1.8); });
    });
  },
  '禮物二：黑洞先生送的'() {
    say('這盒是黑洞先生送的！', 1.8); HOLE.showUntil = S.t + 12;
    gift(() => {
      face('surprise'); say('……空的？', 1.4);
      at(2, () => holeSay('本來有蛋糕。', 2));
      at(4, () => { face('flat'); badge('本來？', '#ffd35a'); say('本來？', 1.2); });
      at(5.8, () => { holeSay('很好吃，謝謝你。', 2.2); });
      at(8, () => { face('angry', 2.2); S.shake = 0.8; say('那是我的禮物！！', 2); });
    });
  },
  '禮物三：給明年的我'() {
    say('最後一盒，是我送我自己的。', 2);
    gift(() => {
      face('star', 1.8); say('裡面有一張卡片！', 1.6);
      fx(6.6, (g, u, left) => { g.save(); g.globalAlpha = fade(u, left); g.translate(560, 320); g.rotate(0.04); const k = back(clamp(u / 0.3)); g.scale(k, k); g.fillStyle = '#fffaf0'; g.strokeStyle = '#d8384f'; g.lineWidth = 8; g.beginPath(); g.roundRect(-220, -110, 440, 220, 14); g.fill(); g.stroke();
        txt(g, '送給明年的我：', 0, -46, 34, '#d8384f', '#fffaf0', 2); txt(g, '這盒去年就打開過了。', 0, 24, 38, '#3a1d66', '#fffaf0', 2); g.restore(); }, 1.8);
      at(5, () => { pose('head', 3); badge('ERROR', '#ff4a4a'); S.shake = 0.9; say('那我去年拆到什麼！！', 2.2); });
    });
  },
});
const wear = (w) => { if ((S.wear || '') !== w) { S.wear = w; S.glitch = 0.35; } };
// 直播用：大腦每句台詞帶一個 cue，播到那一句才換帽子、表情、道具；下一句的 cue 會收掉上一句的道具
const book = (g) => { g.rotate(-0.07); g.fillStyle = '#ffd35a'; g.strokeStyle = '#2a1648'; g.lineWidth = 6; g.beginPath(); g.roundRect(-125, -165, 250, 330, 14); g.fill(); g.stroke(); g.fillStyle = '#ff6f7e'; g.fillRect(-125, -165, 26, 330); txt(g, '小學生', 12, -92, 46, '#fff'); txt(g, '數學', 12, -34, 58, '#fff'); txt(g, '1 + 1 = ?', 12, 72, 40, '#fff', '#2a1648', 7); };
const card = (g) => { g.rotate(0.04); g.fillStyle = '#fffaf0'; g.strokeStyle = '#d8384f'; g.lineWidth = 8; g.beginPath(); g.roundRect(-220, -110, 440, 220, 14); g.fill(); g.stroke(); txt(g, '送給明年的我：', 0, -46, 34, '#d8384f', '#fffaf0', 2); txt(g, '這盒去年就打開過了。', 0, 24, 38, '#3a1d66', '#fffaf0', 2); };
// 「我不是機器人」勾選框：空的→紅叉→綠勾，同一個框一路變；黑洞先生在場時縮小讓到右邊
const CAP = { state: '', at: 0, x: 0, k: 1, who: '' };   // who：第一個打「人」的觀眾
function captcha(g) {
  const hole = S.t < HOLE.showUntil; CAP.x += ((hole ? 88 : 0) - CAP.x) * 0.14; CAP.k += ((hole ? 0.76 : 1) - CAP.k) * 0.14;
  const u = S.t - CAP.at, col = { fail: '#e8364a', pass: '#1fa65a' }[CAP.state], jolt = CAP.state === 'fail' && u < 0.5 ? Math.sin(u * 60) * 12 * (1 - u * 2) : 0;
  g.translate(CAP.x + jolt, 0); g.scale(CAP.k, CAP.k);
  g.shadowColor = 'rgba(8,4,30,.6)'; g.shadowBlur = 30; g.fillStyle = '#fbfaff'; g.beginPath(); g.roundRect(-270, -105, 540, 210, 18); g.fill(); g.shadowBlur = 0;
  g.strokeStyle = col || '#8f86b8'; g.lineWidth = 7; g.stroke();
  g.fillStyle = '#fff'; g.beginPath(); g.roundRect(-235, -62, 96, 96, 12); g.fill(); g.lineWidth = 6; g.stroke();
  txt(g, '我不是機器人', 60, -14, 54, '#2a1f4a', '#fbfaff', 2);
  const sub = CAP.state === 'fail' ? (CAP.who ? `這是${CAP.who}的，不是你的` : '裝得太假了') : CAP.state === 'pass' ? '驗證成功，歡迎你，人類' : CAP.who ? `人力提供者：${CAP.who}` : '請勾選方框';
  g.font = '900 28px "Noto Sans TC",system-ui,sans-serif'; txt(g, sub, 0, 68, Math.min(28, 28 * 480 / Math.max(1, g.measureText(sub).width)), col || (CAP.who ? '#c2367f' : '#8078a4'), '#fbfaff', 2);
  if (!col) return;
  const p = clamp(u / 0.28), line = (pts) => { g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke(); };
  g.strokeStyle = col; g.lineWidth = 19; g.lineCap = g.lineJoin = 'round';
  if (CAP.state === 'fail') { line([[-217, -44], [-217 + 60 * p, -44 + 60 * p]]); if (u > 0.2) { const q = clamp((u - 0.2) / 0.2); line([[-157, -44], [-157 - 60 * q, -44 + 60 * q]]); } }
  else line(p < 0.4 ? [[-222, -18], [-222 + 26 * p / 0.4, -18 + 32 * p / 0.4]] : [[-222, -18], [-196, 14], [-196 + 62 * (p - 0.4) / 0.6, 14 - 74 * (p - 0.4) / 0.6]]);
}
function cap(state) { if (CAP.state !== state) { CAP.state = state; CAP.at = S.t; } }
function prop(draw) { if (S.prop?.draw !== draw) S.prop = draw ? { draw, at: S.t } : null; }
function drawProp(g) {
  if (!S.prop) return;
  const k = back(clamp((S.t - S.prop.at) / 0.3)); g.save(); g.translate(500, 330); g.scale(k, k); S.prop.draw(g); g.restore();
}
const holeOn = (line, sec = 4) => { HOLE.showUntil = S.t + 9; if (line) holeSay(line, sec); };
const shake = () => { for (const t of [0.4, 0.8, 1.2]) at(t, () => { S.hop = S.t; }); };
const CUES = {
  // 開場「我不是機器人」
  captcha() { cap(''); face('surprise'); badge('？？？', '#66e8ff'); }, human() { cap(''); pose('pray'); badge('拜託', '#ff9ad8'); },
  fail() { cap('fail'); face('flat'); S.shake = 0.7; badge('ERROR', '#ff4a4a'); }, 'hole-try'() { cap(''); face('surprise'); badge('……', '#9ff7ff'); holeOn('讓我試試。', 3); },
  pass() { cap('pass'); face('shock'); S.hop = S.t; S.shake = 0.8; badge('？？？', '#ff8a3a'); holeOn('過了。', 3); },
  six() { cap('pass'); face('shock'); S.shake = 0.5; badge('6 隻腳', '#ff8a3a'); holeOn('', 0); },
  'xmas-room'() { S.xmasRoom = true; HOLE.showUntil = 0; HOLE.lineUntil = 0; pose('cheer'); badge('HO HO H', '#ffd35a'); S.shake = 0.6; kick(2.4); },
  close() { S.closeUntil = S.t + 6; face('star'); badge('HO HO H', '#ffd35a'); }, sign() { wear('reporter'); S.closeUntil = S.t + 6; face('smug'); },
  reporter() { wear('reporter'); S.closeUntil = S.t + 14; S.expr = null; },
  anchor() { wear(''); S.expr = null; },
  cheer() { pose('cheer'); badge('HO HO H', '#ffd35a'); }, star() { face('star'); }, wink() { face('wink'); },
  gift() { pose('hold'); badge('禮物', '#ff9ad8'); shake(); }, open() { face('star'); kick(2); },
  book() { face('surprise'); prop(book); }, flat() { face('flat'); badge('……', '#9ff7ff'); }, two() { face('smug'); prop(book); badge('2', '#8cffbe'); },
  chicken() { setHat('chicken'); S.expr = null; badge('更新完成', '#8cffbe'); }, smell() { face('flat'); steam(1010, 170, 3); },
  'is-chicken'() { face('shock'); S.hop = S.t; S.shake = 0.9; badge('是雞', '#ff8a3a'); const [x, y] = HP(1010, 120); popText('是雞！', x, y, 72, '#ffd35a', 1.8, 0, -0.08); },
  fixed() { setHat(null); face('wink'); badge('HO HO H', '#ffd35a'); },
  'gift-hole'() { pose('hold'); badge('禮物', '#ff9ad8'); shake(); holeOn(); }, empty() { face('surprise'); badge('空的', '#9ff7ff'); holeOn(); },
  cake() { face('flat'); holeOn('本來有蛋糕。'); }, had() { face('flat'); badge('本來？', '#ffd35a'); holeOn(); }, tasty() { face('pout'); holeOn('很好吃，謝謝你。'); }, mine() { face('angry'); S.shake = 0.8; holeOn(); },
  fedora() { setHat('fedora'); face('smug'); badge('沉穩', '#ffd35a'); holeOn(); }, spare() { face('surprise'); holeOn('那頂是我的備用帽。'); }, 'too-big'() { face('shy'); at(1.2, () => { if (S.hat === 'fedora') setHat(null); }); },
  card() { face('star'); prop(card); badge('卡片', '#ff9ad8'); }, panic() { pose('head'); prop(card); S.shake = 0.9; badge('ERROR', '#ff4a4a'); },
  missing() { setHat('missing'); S.expr = null; badge('hat.png', '#ff54ff'); }, lost() { face('dizzy'); S.glitch = 1; badge('找不到檔案', '#ff4a4a'); },
  tree() { setHat('tree'); face('star'); badge('收訊滿格', '#8cffbe'); }, grown() { face('surprise'); S.gaze = 'up'; }, 'no-hang'() { S.gaze = null; face('shy'); kick(2.4); badge('不要澆水', '#66e8ff'); },
};
function cue(name, who, board) {
  if (!Object.hasOwn(CUES, name)) return false;
  if (name === 'captcha') LIVE.board = null; else if (Array.isArray(board) && board.length) { LIVE.rows = board; LIVE.board = texture(voteCard(board)); }
  if (name === 'captcha') CAP.who = ''; else if (who) CAP.who = who;
  if (waitingMove || playingMove) cancelMoves();
  LIVE.cueAt = S.t; S.closeUntil = 0;
  const during = S.prop?.draw === captcha && ['flat', 'star'].includes(name);   // 勾選框還沒過關：板臉、星星眼時框要留著
  prop(during ? captcha : { captcha, human: captcha, fail: captcha, 'hole-try': captcha, pass: captcha, six: captcha, book, flat: book, two: book, card, panic: card }[name] || null); S.pose = null; CUES[name](); return true;
}
// 同一段的下一句：表情不變。姿勢圖的嘴不會動，講話時先換成同一種表情，拜託的姿勢講完再擺回去等留言
function cueFollow(sec = 2) {
  const was = S.pose, from = LIVE.cueAt = S.t;
  if (was) { face(POSE_FACE[was] || 'surprise'); if (was === 'pray') at(sec + 0.15, () => { if (LIVE.cueAt === from) pose('pray'); }); }
  return true;
}
const XMAS = ['禮物一：給最聰明的 AI', '帽子變烤雞', '禮物二：黑洞先生送的', '戴到黑洞先生的帽子', '禮物三：給明年的我', '帽子材質遺失', '帽子變聖誕樹'];
MOVES['聖誕橋段（整段）'] = () => {                               // 每拆一盒，帽子就壞一次
  const LEN = [11, 11, 13.5, 11, 11.5, 10.5, 11]; let t = 0;
  XMAS.forEach((n, i) => { at(t, () => MOVES[n]()); t += LEN[i]; });
};
function giftBox(g) {
  g.fillStyle = '#fffaf4'; g.strokeStyle = '#5a1b2c'; g.lineWidth = 4; g.beginPath(); g.roundRect(-44, -36, 88, 76, 8); g.fill(); g.stroke();
  g.fillStyle = '#d8384f'; g.fillRect(-9, -36, 18, 76); g.fillRect(-44, -8, 88, 16); g.beginPath(); g.ellipse(-18, -46, 19, 11, 0.5, 0, 7); g.ellipse(18, -46, 19, 11, -0.5, 0, 7); g.fill();
}
// 聖誕場觀眾叫得到的小招：只在她身邊演，不擋作品螢幕
Object.assign(MOVES, {
  '下雪'() {
    face('surprise', 1.6); S.gaze = 'up'; badge('-4 °C', '#9ff7ff'); at(1.5, () => { S.gaze = null; });
    fx(4.4, (g, u, left) => {                                    // 只下在她頭上的一小片雪，帽子上慢慢積起來
      g.globalAlpha = fade(u, left, 0.3, 0.5); g.fillStyle = '#fff'; g.shadowColor = '#bfe6ff'; g.shadowBlur = 8;
      for (let i = 0; i < 60; i++) { const p = (u * (0.28 + (i % 5) * 0.05) + i * 0.137) % 1; g.beginPath(); g.arc(840 + (i * 97) % 390 + Math.sin(u * 2 + i) * 14, 60 + p * 560, 2.5 + (i % 4) * 1.4, 0, 7); g.fill(); }
      if (u < 2.7) { const h = clamp(u / 2.4) * 26; g.beginPath(); g.ellipse(1050, 176, 74, h, -0.06, Math.PI, 0); g.fill(); }
    }, 0, 'her');
    at(1.9, () => { face('flat'); S.head.v -= 30; }); bigWord('哈……', 1010, 640, 50, '#9ff7ff', 0.7, 1.9, -0.1, { shake: 1, where: 'her' });
    at(2.7, () => { face('shock', 1); S.hop = S.t; S.shake = 0.4; kick(3); badge('ACHOO', '#ff4a4a'); });
    bigWord('哈啾！', 1020, 640, 84, '#ffe27a', 1.2, 2.7, -0.12, { shake: 5, where: 'her' });
    fx(0.9, (g, u, left) => { g.globalAlpha = clamp(left / 0.4); g.fillStyle = '#fff'; for (let i = 0; i < 24; i++) { const a = Math.PI * (1 + i / 23); g.beginPath(); g.arc(1050 + Math.cos(a) * u * 260, 170 + Math.sin(a) * u * 150 + u * u * 200, 9 * (1 - u * 0.7), 0, 7); g.fill(); } }, 2.7, 'her');
    at(3.8, () => face('shy', 1.2));
  },
  '收到禮物'() {
    face('surprise'); S.gaze = 'up'; badge('！', '#ffd35a');
    fx(0.62, (g, u) => {                                          // 小禮物盒掉下來，落到手上就換成捧著的姿勢
      const p = clamp(u / 0.6); g.translate(1030, 40 + p * p * 520); g.rotate((1 - p) * 0.9);
      giftBox(g);
    }, 0, 'her');
    at(0.6, () => { S.gaze = null; pose('hold', 3); badge('謝謝', '#ff9ad8'); S.hop = S.t; kick(1.6); });
    fx(3, (g, u, left) => {                                       // 她開口回話會放下捧著的姿勢，禮物改放在身前
      if (S.pose === 'hold') return;
      g.globalAlpha = clamp(left / 0.3); g.translate(1030, 640); g.scale(1.25, 1.25); giftBox(g);
    }, 0.65, 'her');
    for (let i = 0; i < 10; i++) { const x = 1030 + Math.cos(i * 0.63) * (130 + (i % 3) * 40), y = 540 + Math.sin(i * 0.63) * 110; fx(1.1, (g, u, left) => { g.globalAlpha = clamp(left / 0.3); star5(g, x, y - u * 34, 15 * back(u / 0.25), i % 2 ? '#ffd35a' : '#ff9ad8', u); }, 0.65 + i * 0.13, 'her'); }
    at(3.6, () => face('star', 1.2));
  },
  '聖誕快樂'() {
    face('wink', 3); badge('聖誕快樂', '#ffd35a'); kick(1.6); S.hop = S.t;
    fx(3.2, (g, u, left) => {                                    // 帽子毛球亮成一顆星
      const [x, y] = HP(1130, 203), z = HZ(), a = fade(u, left, 0.2, 0.5), pulse = 1 + 0.16 * Math.sin(u * 9);
      g.translate(x, y); g.scale(z * pulse, z * pulse); g.globalAlpha = a; g.globalCompositeOperation = 'lighter';
      const q = g.createRadialGradient(0, 0, 4, 0, 0, 105); q.addColorStop(0, 'rgba(255,246,200,1)'); q.addColorStop(0.3, 'rgba(255,205,90,.65)'); q.addColorStop(1, 'rgba(255,170,60,0)'); g.fillStyle = q; g.fillRect(-105, -105, 210, 210);
      g.rotate(u * 0.7); g.fillStyle = 'rgba(255,240,180,.85)'; for (let i = 0; i < 8; i++) { g.rotate(Math.PI / 4); g.beginPath(); g.moveTo(-5, 0); g.lineTo(0, -(i % 2 ? 66 : 100)); g.lineTo(5, 0); g.fill(); }
    });
    bigWord('聖誕快樂！', 1000, 640, 62, '#ffd35a', 2.6, 0.25, -0.06, { shake: 2, where: 'her' });
  },
});
const XMAS_SMALL = ['下雪', '收到禮物', '聖誕快樂'];
window.LAB_SFX = sfxInto;
for (const name of Object.keys(MOVES)) { const play = MOVES[name]; MOVES[name] = () => { play(); sfx(name); }; }
// 聊天時冷卻短；看故事時只開不擋畫面的小招、冷卻長
const COOLDOWN = { chat: 10, story: 60 };
const SMALL = ['摸頭', '被誇可愛', '打招呼', '喵一聲'];
/* ==== 喵一聲（接在招式表後面）====
   穿貓咪裝時，觀眾打「喵」，她像招財貓那樣抬一隻貓掌往內勾兩下、回一聲。亞澤 12-30 挑的三種輪流用，連續被叫也不會每次一模一樣。
   聲音是 live/show/voice/meow-*.mp3（只放本機，跟摸頭那幾句一樣），由 cat/meow_cat.py 收進來。玩作品時照規矩不出聲，只動手 */
const MEOWS = [                                                    // [檔名, 表情, 頭的動作, 跳出來的字, 嘴型：第幾秒開成什麼形狀]
  ['meow-sweet', 'wink', 'tilt', '喵～', [[0, 'i'], [0.17, 'a'], [0.4, 'o'], [0.6, 'closed']]],
  ['meow-happy', 'happy', 'bounce', '喵喵～', [[0, 'i'], [0.05, 'a'], [0.22, 'u'], [0.3, 'a'], [0.48, 'o'], [0.62, 'closed']]],
  ['meow-plain', 'smile', 'perk', '喵', [[0, 'i'], [0.08, 'a'], [0.26, 'o'], [0.43, 'closed']]]];
let meowAt = 0;
GLYPH.M ||= ['X...X', 'XX.XX', 'X.X.X', 'X...X', 'X...X']; GLYPH.W ||= ['X...X', 'X...X', 'X.X.X', 'XX.XX', 'X...X'];
ARMS.meow = { R: { use: 'meow', f: ARMS.ganba.R.f } }; HSHAPE.meow = 'fist'; WORD.meow = 'MEOW'; POSE_CORDS.meow = [1, 1]; JOINT.forEach((s) => s.add('meow'));
HOLD.meow = (t) => { const p = Math.max(0, Math.sin(t * 7.4)) ** 2; return { f: 8 + 9 * p, u: 1.5 * p, h: 20 * p }; };      // 往內勾
MOVES['喵一聲'] = () => {
  const [clip, ex, nod, word, seq] = MEOWS[meowAt++ % MEOWS.length]; VOICED['喵一聲'] = clip; POSE_FACE.meow = ARM_FACE.meow = ex;
  pose(suitRig() ? 'meow' : 'ganba', 1.9); gesture(nod); badge('MEOW', '#ff9ad8');
  at(0.42, () => {
    const mute = S.talk?.live || !chatMode(); sfx('喵一聲'); if (!mute) S.talk = { at: S.t, until: S.t + seq.at(-1)[0], seq };
    NYA.twitch = [S.t, S.t]; NYA.tail.flick = S.t; NYA.ear.forEach((e) => { e.f = S.t; });
    if (S.layout === 'chat') { const [x, y] = HP(790, 322); popText(word, x, y, 54, '#ff9ad8', 1.3, 0, -0.1); }
  });
};
KEYS.unshift([{ test: (m) => !!catOn() && !catSad() && /喵|meow/i.test(m) }, '喵一聲']);      // 穿貓咪裝才有這招；「喵喵好可愛」先算喵
/* ---- 講到哪裡動哪裡：她自己開口的那句（字幕框的字；唸作品台詞時是空的）講到耳朵就抖耳朵、講到鬍鬚就抽一下、講到尾巴就甩一下，
   講到鈴鐺怎麼「搖」就真的搖頭讓它響，講到自己變成貓就把兩隻貓掌一起亮出來，自己喵一聲就舉貓掌。感傷的劇情不做；沒穿貓咪裝時不做。
   開場的「歡迎收看」「大家好」、道別的「下次見」「明天見」會揮手，這兩個不管穿什麼都做 ---- */
ARMS.nyan = both({ use: 'meow', f: (t) => ({ y: -3 * Math.sin(t * 3.7) ** 2 }) }); POSE_FACE.nyan = ARM_FACE.nyan = 'star'; POSE_CORDS.nyan = [1, 1];      // 兩隻貓拳舉在臉旁邊
const hail = () => { if (S.pose || S.hat || S.prop) return; const ex = S.expr; pose('wave', 2.6); S.expr = ex; };      // 揮手，臉照原本的表情
const SAYCUT = /[，、。！？…～\s]/g, sayAt = (t, i) => { const q = t.slice(0, i); return 0.12 + q.replace(/[^\p{L}\p{N}]/gu, '').length / 5 + (q.match(SAYCUT) || []).length * 0.16; };      // 第 i 個字大約在開口後幾秒唸到
const SAYS = [                                                     // [講到什麼, 幾秒內不重複, 做什麼, 提早幾秒開始（手抬起來要半秒）, 沒穿貓咪裝也做]
  [/耳朵/, 3, () => NYA.ear.forEach((e) => { e.f = S.t; })],
  [/鬍鬚|鬍子/, 3, () => { NYA.twitch = [S.t, S.t]; }],
  [/尾巴/, 3, () => { NYA.tail.flick = S.t; }],
  [/搖(?=[^，。]*鈴鐺)|(?<=鈴鐺[^，。]*)搖/, 20, () => gesture('no')],
  [/喵(?=[～~嗚，。！!？?\s]|$)/, 7, (t) => { if (S.pose || S.hat || S.prop || S.t - LIVE.lastMove < 7) return; const [, ex, nod] = MEOWS[/喵喵/.test(t) ? 1 : 0]; POSE_FACE.meow = ARM_FACE.meow = ex; pose(suitRig() ? 'meow' : 'ganba', 1.9); gesture(nod); badge('MEOW', '#ff9ad8'); LIVE.lastMove = S.t; }],
  [/變成(?:了)?(?:一隻)?貓|扮(?:成|演)?貓/, 30, () => { if (S.pose || S.hat || S.prop || !suitRig()) return; pose(chatMode() ? 'nyan' : 'meow', 2.1); gesture('perk'); }, 0.45],
  [/^歡迎收看|^大家(?:好(?=[，、。！!～~\s]|$)|晚安|午安|早安)/, 60, hail, 9, true],
  [/(?:下次|明天|下週|下回)見[！!。～~]*$/, 60, hail, 9, true],
].map(([re, rest, go, lead = 0, all = false]) => ({ re, rest, go, lead, all, last: -99 }));
function catSays(text) {
  if (!text) return; const cat = catOn();
  for (const q of SAYS) { const m = (q.cos ? cosOn() : cat || q.all) && q.re.exec(text); if (m) at(Math.max(0.1, sayAt(text, m.index) - q.lead), () => { if (S.t - q.last < q.rest || (!q.all && catSad())) return; q.last = S.t; q.go(text); }); }
}
/* ==== 扮裝的招式：觀眾打「拔劍」「宣誓」、她自己講到「宣誓」「聖騎士」，就把劍叫出來。只在聊天版面做；劇情正難過不做 ==== */
for (const v of ['point', 'think', 'whisper', 'wipe']) JOINT[0].add(v);      // 扮裝時另一隻手握著劍，這四個也由畫面左邊的手做；平常 wholeOf 不會給左手這四個，不受影響
ARMS.oath = both({ use: 'pray', f: () => ({}) }); POSE_CORDS.oath = [1, 1];
MOVES['騎士宣誓'] = () => { cosOath(); };
KEYS.unshift([{ test: (m) => !!cosOn()?.oath && !catSad() && /宣誓|拔劍|舉劍|亮劍|揮劍|聖騎士/.test(m) }, '騎士宣誓']);
SAYS.push({ re: /宣誓|發誓|起誓|拔劍|聖騎士/, rest: 60, lead: 0.9, last: -99, all: false, cos: true, go: () => { if (chatMode()) cosOath(); } });
{ const box = document.getElementById('subtitle-text'); if (box) new MutationObserver(() => catSays(box.textContent)).observe(box, { childList: true, characterData: true, subtree: true }); }
function chatMode() { return document.documentElement.dataset.layout === 'talk'; }
function moveCooldown() { return chatMode() ? COOLDOWN.chat : COOLDOWN.story; }
let waitingMove = null;
let playingMove = null;
function finishMove(job) {
  if (playingMove !== job) return;
  clearInterval(job.timer);
  job.clip?.pause();
  playingMove = null;
  job.report('end');
}
function cancelMoves() {
  if (waitingMove) {
    clearInterval(waitingMove.timer);
    waitingMove.report('skip');
    waitingMove = null;
  }
  if (playingMove) finishMove(playingMove);
}
function liveChat(name, msg, fresh = true, report = () => {}) {
  if (fresh && chatMode() && !playingMove && !S.talk && !(S.t < S.glanceUntil)) {
    S.glance = 'left';
    S.glanceUntil = S.t + 0.9;
  }
  const hit = KEYS.find(([re, m]) => re.test(msg) && (chatMode() || SMALL.includes(m)));
  CHAT.push({ name, msg: msg.slice(0, 40), move: hit && hit[1], at: S.t }); if (CHAT.length > 20) CHAT.shift();
  if (!fresh || !hit || document.getElementById('show')?.hidden === false || /^\s*\d+\s*$/.test(msg) || S.t - LIVE.lastMove < moveCooldown() || S.t - LIVE.cueAt < 6 || S.prop?.draw === captcha || waitingMove || playingMove) {   // 橋段演到一半，留言裡的字不觸發招式
    report('skip'); return null;
  }
  return performMove(hit[1], report);
}
function performMove(move, report) {
  if (!Object.hasOwn(MOVES, move) || waitingMove || playingMove || (move === '喵一聲' && (!catOn() || catSad())) || (move === '騎士宣誓' && (!cosOn() || catSad()))) { report('skip'); return null; }
  if (hush() && SMALL.includes(move)) { LIVE.lastMove = S.t; gesture('nod'); report('skip'); return null; }      // 劇情正難過：不冒愛心，點個頭
  function play() {
    LIVE.lastMove = S.t;
    const talking = S.talk; reset(); if (talking?.live) S.talk = talking;
    if (!chatMode()) { MOVES[move](); report('start',move); report('end'); return; }
    const job = playingMove = { report, until: S.t, start: performance.now() };
    report('start', move);
    during(job, MOVES[move]);
    job.timer = setInterval(() => {
      const audioDone = !job.clip || job.clip.ended || job.clip.error || job.clip.paused;
      if ((S.t >= job.until && audioDone) || performance.now() - job.start >= 12000) finishMove(job);
    }, 40);
  }
  const busy = () => S.talk?.live || document.documentElement.dataset.saying;
  if (chatMode() && busy()) {
    report('queued');
    const start = performance.now();
    let quiet = start;
    const timer = setInterval(() => {
      const now = performance.now();
      if (now - start >= 8000) { cancelMoves(); return; }
      if (busy()) quiet = now;
      else if (now - quiet >= 300) {
        clearInterval(timer); waitingMove = null; play();
      }
    }, 40);
    waitingMove = { report, timer };
  } else play();
  return move;
}
const liveApi = {
  manual: performMove, chat: liveChat, face, tears, laugh, pose, reset, kick, led, gesture,
  move: (name) => { if (MOVES[name]) MOVES[name](); },     // 不先 reset，免得打斷正在講的話
  setScreen: (el) => { LIVE.screen = el; },
  setLevel: (v) => { LIVE.level = v; },
  talk: (on) => { if (on) voiceNow?.pause(); if (on) S.talk = { until: Infinity, next: 0, live: true }; else if (S.talk && S.talk.live) { S.talk = null; S.mouth = 'closed'; } },
  effectActive: () => Boolean(playingMove),
  greet: () => { if (hush() || waitingMove || playingMove || S.t - LIVE.lastMove < 8 || S.t - LIVE.cueAt < 6 || S.t - (LIVE.greetAt ?? -99) < 60) { gesture('nod'); return; } LIVE.greetAt = S.t; MOVES['打招呼'](); },
  gaze: (g) => {
    S.glance = window.LAB_LIVE && g === 'right' ? 'left' : g;
    S.glanceUntil = S.t + 0.85;
    S.idleGaze = null;
  },
  layout: (name) => { if (S.layout !== name) { cancelMoves(); const talking = S.talk; reset(); if (talking && talking.live) S.talk = talking; S.layout = name; } },
  clearChat: () => { cancelMoves(); CHAT.length = 0; },
  countdown: cdSet,
};

/* ---------- 啟動 ---------- */
const XMAS_ALL = ['聖誕橋段（整段）', ...XMAS];
const BUTTONS = {
  衣服: Object.entries(WEAR).map(([o, { name: t }]) => [t, () => { S.outfit = o; S.newsOwn = true; S.glitch = 0.2; }, () => !newsWear() && (S.outfit || '') === o]).concat([['主播裝', 'anchor'], ['記者裝', 'reporter']].map(([t, w]) => [t, () => { S.layout = 'news'; S.newsOwn = false; S.wear = w; S.glitch = 0.2; }, () => newsWear() === w]), [['帽繩發光', () => { S.lure = !S.lure; }, () => !!S.lure]]),
  聖誕: [...XMAS_ALL.concat(XMAS_SMALL).map((k) => [k, () => { reset(); S.outfit = 'xmas'; MOVES[k](); }]), ['穿聖誕裝', () => { reset(); S.outfit = 'xmas'; }], ['聖誕房間', () => { S.xmasRoom = !S.xmasRoom; }, () => S.xmasRoom], ['換回平常', () => { reset(); S.outfit = ''; }]],
  招式: Object.keys(MOVES).filter((k) => !NEW_SMALL.includes(k) && !NEW_BIG.includes(k) && !XMAS_ALL.includes(k) && !XMAS_SMALL.includes(k)).map((k) => [k, () => { reset(); MOVES[k](); }]),
  表情: Object.entries({ shy: '臉紅', surprise: '驚訝', dizzy: '眼睛轉圈', pout: '鼓臉', cry: '快哭', angry: '小生氣', huff: '氣鼓鼓', sulk: '委屈生氣', rage: '氣炸', smug: '得意', star: '星星眼', flat: '無言', wink: '眨單眼', sleepy: '愛睏', shock: '被電',
    laugh: '大笑', happycry: '含淚微笑', holdlaugh: '忍笑', wry: '苦笑', mischief: '壞笑', worry: '擔心', confused: '困惑', focus: '專注', guilty: '心虛', grudge: '不甘心', relief: '鬆一口氣', blank: '放空', sad: '難過' }).map(([k, n]) => [n, () => { reset(); face(k, 4); }]),
  姿勢: Object.entries({ think: '想事情', point: '指鏡頭', cheeks: '捧臉', peace: '比 V', head: '抱頭', detective: '偵探', arms: '抱胸', cheer: '歡呼', cool: '指自己', panic: '硬撐', wait: '伸手擋', hold: '捧著光', pray: '雙手合十', wave: '揮手', clap: '拍手', tehe: '摀嘴偷笑', wipe: '擦眼淚', ganba: '握拳加油' }).map(([k, n]) => [n, () => { reset(); pose(k, 4); }]),
  天線燈: Object.entries(LED_MODES).map(([k, m]) => [m.name, () => led(k, 8)]),
  小動作: Object.entries(GESTURES).map(([k, m]) => [m.name, () => gesture(k)]),
};
if (!LIVE_MODE) for (const [title, list] of Object.entries(BUTTONS)) {
  const row = document.createElement('div'); row.className = 'row'; row.innerHTML = `<em>${title}</em>`;
  for (const [name, fn] of list) { const b = document.createElement('button'); b.textContent = name; b.onclick = fn; row.append(b); }
  if (title === '天線燈' || title === '小動作' || title === '衣服') $('panel').prepend(row); else $('panel').append(row);
}
if (!LIVE_MODE) $('form').onsubmit = (e) => { e.preventDefault(); const m = $('msg').value.trim(); if (!m) return; chat($('name').value.trim() || '路人', m); $('msg').value = ''; };
if (!LIVE_MODE) $('stop').onclick = reset;
if (!LIVE_MODE) addEventListener('keydown', (e) => { if (e.key === 'Escape') reset(); });

/* ---------- 12-22 加：新招式的打字關鍵字、直播可叫的小招、按鈕 ---------- */
KEYS.unshift(
  [/敲|揍|打頭|槌/, '被敲頭'], [/噴嚏|哈啾|感冒/, '打噴嚏'], [/天線|收訊|訊號/, '天線冒煙'], [/臉紅|害羞|告白/, '臉紅冒煙'],
  [/偷笑|嘻嘻|竊笑/, '偷笑'], [/翻白眼|無聊|好煩|很煩/, '翻白眼'], [/哭|嗚嗚|難過|好虐|QQ/i, '瀑布淚'], [/生氣|氣死|青筋|可惡/, '冒青筋'],
  [/震驚|傻眼|！？|!\?/, '震驚'], [/哈哈|笑死|XD|ww/i, '爆笑'], [/登場|出場|參上/, '轟！登場'],
  // 大招（6～8 秒）不接聊天關鍵字：常見字眼會一直觸發、蓋過她講話，只由控制台或大腦叫（12-22）
);
if (S.outfit === 'xmas') KEYS.unshift([/聖誕快樂|merry|メリ/i, '聖誕快樂'], [/禮物|送你/, '收到禮物'], [/雪|好冷/, '下雪']);   // 只打「聖誕」不觸發
SMALL.push(...XMAS_SMALL, '被敲頭', '打噴嚏', '天線冒煙', '臉紅冒煙', '偷笑', '翻白眼', '瀑布淚', '冒青筋');   // 看故事時也能叫：只在她身邊演，不擋螢幕
Object.assign(liveApi, { viewerFx, news: setNews, holeSay, larchCard });
if (!LIVE_MODE) {
  const rows = {
    小招: NEW_SMALL.map((k) => [k, () => { reset(); MOVES[k](); }]),
    大招: NEW_BIG.map((k) => [k, () => { reset(); MOVES[k](); }]),
    觀眾: [['表情雨', () => viewerFx('emoji_rain', { name: '小雨' })], ['丟番茄', () => viewerFx('throw', { item: 'tomato', name: '阿明' })], ['丟雞蛋', () => viewerFx('throw', { item: 'egg', name: '路人甲' })],
      ['丟拖鞋', () => viewerFx('throw', { item: 'slipper', name: 'Kai' })], ['送花', () => viewerFx('throw', { item: 'flower', name: '米米' })], ['丟糖果', () => viewerFx('throw', { item: 'candy', name: '糖糖' })],
      ['掉金幣', () => viewerFx('coins', { name: '糖糖', n: 30 })], ['送愛心', () => viewerFx('hearts', { name: '小雨' })]],
    新聞: [['換下一則', () => { NEWS.custom = null; NEWS.i++; NEWS.at = S.t; }], ['自訂標題', () => { const h = prompt('新聞標題'); if (h) setNews(h, prompt('副標（可空白）') || ''); }], ['黑洞先生說話', () => holeSay('我只吃你們已經忘掉的東西，請放心。', 3)]],
  };
  for (const [title, list] of Object.entries(rows)) {
    const row = document.createElement('div'); row.className = 'row'; row.innerHTML = `<em>${title}</em>`;
    for (const [name, fn] of list) { const b = document.createElement('button'); b.textContent = name; b.onclick = fn; row.append(b); }
    $('panel').append(row);
  }
}

// 首頁桌寵、公開的直播頁（window.LAB_LEAN）只載身上這套衣服，四套全載首頁會從 3 MB 變 7.5 MB。
// 沒設 LAB_LEAN 就全載：開播、試玩台要當場換裝；GNN、GG、小劇場的 film.cjs 用桌寵模式出片，衣服是載入後才指定的
const suitOf = (n) => Object.keys(WEAR).find((o) => o && new RegExp(`_${o}(_nm)?$`).test(n));
const needed = (n) => {
  if (n.startsWith('cos_')) return !!S.cos && n.startsWith(`cos_${S.cos}_`);  // 扮裝：有開才載
  if (n.startsWith('cat_')) return !!S.cat && catHas(n, S.cat);  // 貓咪裝：有開才載
  if (n === 'mouth_hold_xmas') return true;                      // 每套衣服閉嘴微笑都用這張
  const suit = suitOf(n);
  if (PET_ONLY && !/^(suit_|body|head|hair_|face_|lash_|expr_|eyes_|mouth_|pose_|nobrow|brow_|pom$)/.test(n)) return false;   // 桌寵只要角色的圖
  if (/^suit_(legs|legsh|skirt|skirtsh|tail)_/.test(n) && !FULL) return false;   // 下半身：全身畫面才載
  if (!window.LAB_LEAN) return true;
  if (/^suit_/.test(n) && (!A.suit?.[S.outfit || 'plain'] || !(/^suit_h_/.test(n) || n.endsWith('_' + (S.outfit || 'plain'))))) return false;
  if (suit && suit !== S.outfit) return false;
  if (/^suit_h_/.test(n) && !A.suit?.[S.outfit || 'plain']) return false;   // 手：有做新身體的衣服共用
  if (!PET_ONLY) return true;
  if (/^body_(anchor|reporter)/.test(n) || (/^head_(?!bare$|ant$|ahoge$)/.test(n) && !suit)) return false;
  if (A.hair && !A.img['head_' + S.outfit] && /^(expr|eyes)_/.test(n) && A.img[n.replace(/^(expr|eyes)_/, 'face_')]) return false;   // 有分層的臉就不載舊的整張表情；帽子連著頭的衣服（聖誕裝）還要用
  if (A.suit?.[S.outfit || 'plain'] && ARMS[(n.match(/^pose_([a-z]+)/) || [])[1]]) return false;   // 手會動的衣服，這些姿勢不用整張圖
  const nm = n.endsWith('_nm') ? '_nm' : '', worn = `${n.slice(0, n.length - nm.length)}_${S.outfit}${nm}`;
  return !(S.outfit && !suit && /^((body|head)$|pose_|mouth_)/.test(n) && A.img[worn]);   // 有這套衣服的版本，就不載平常的
};
const names = Object.keys(A.img).filter(needed);
let pending = names.length;
// ---------- 顯示卡程序中途重開：電腦太忙、顯示卡十幾秒沒回應時，Chrome 會把它砍掉重開（12-29 彩排因此黑到收播） ----------
// 失聯時停畫，瀏覽器還回畫布後照開頁的順序重建，她的動作和講話都接著走；救不回來就發 lab-broken，直播頁由 lab-pet.js 整頁重開。
// 以後新增「畫一次就留著用」的貼圖或小畫布，要加進 glForget（身體的加在 suitForget）。check/lost20.cjs、check/redo20.cjs 會檢查
const GLN = { timer: 0, next: Infinity };
const glBroken = (why) => { console.warn('試玩台：畫布救不回來', why); window.dispatchEvent(new Event('lab-broken')); };
function glForget() {                                            // 2D 畫布的內容也跟著顯示卡程序一起沒了，所以一律重畫，不沿用
  for (const L of LAYERS) layer(L);
  for (const k in LEDTEX) delete LEDTEX[k];
  GNN_ART = GNN_TEX = WHITE = HALO = null; FUR.length = 0; Object.assign(NEWS, { canvas: null, tex: null, drawn: null }); Object.assign(BROW, { c: null, tex: null, last: '' });
  if (LIVE.board) LIVE.board = texture(voteCard(LIVE.rows)); Object.assign(LIVE, { idle: null, xmas: null, tex: null, mv: null, mvTime: -1, upAt: 0 }); cdForget(); suitForget(); showForget(); NYA.wt = NYA.nt = null;
}
function glRestore() {
  glSetup(); glForget(); if (dotTex) dotTex = texture(DOT());
  for (const n in TEX) TEX[n] = texture(IMG[n]?.naturalWidth ? IMG[n] : liveCardMissing());
  for (let i = 0; i < 9 && gl.getError(); i++);
}
gl.canvas.addEventListener('webglcontextlost', (e) => {
  e.preventDefault(); GLN.next = Infinity; clearTimeout(GLN.timer); GLN.timer = setTimeout(glBroken, 8000, '等了 8 秒'); console.warn('試玩台：畫布失聯，等瀏覽器還回來');
});
gl.canvas.addEventListener('webglcontextrestored', () => {
  clearTimeout(GLN.timer); const t = performance.now(); try { glRestore(); } catch (e) { return glBroken(e); }
  GLN.next = performance.now() + 2000; console.warn('試玩台：畫布重建好了，' + Math.round(performance.now() - t) + ' 毫秒');
});
function start() {
  dotTex = texture(DOT());
  let last = performance.now();
  window.LAB = { sit: (sec = 10) => { SEAT.until = S.t + sec; }, seat: SEAT, suit: { state: suitState, at: tubeAt, on: suitOn, hand: handAt }, live: liveApi, brow, pose, arms: Object.keys(ARMS), rb: RB, hair: HAIR, locks: LOCKS, cheek: (n, sec = 3) => { CHEEK.want = PIX[n] ? n : null; CHEEK.until = S.t + sec; }, outfit: (name = '', inNews = !!S.newsOwn) => { S.outfit = name; S.newsOwn = inNews; }, hat: setHat, cat: setCat, cos: setCos, oath: cosOath, catState: NYA, bellInto, steelInto, windInto, scene: SCENE, cue, cueFollow, S, MOVES, chat, reset, viewerFx, news: setNews, hole: { say: holeSay }, larchCard, step: (sec) => { for (let i = 0; i < sec * 30; i++) { if (gl.isContextLost()) throw Error('試玩台：畫布失聯，這一段不能用'); frame(1 / 30); } }, freeze: false, ready: true };
  const loop = (now) => { const dt = Math.min(0.05, (now - last) / 1000); last = now; if (!window.LAB.freeze && !gl.isContextLost()) frame(dt);
    if (now > GLN.next) { GLN.next = now + 5000; if (gl.getError() === gl.INVALID_OPERATION) glBroken('有貼圖沒重建到'); }      // 重建過才查：漏掉的貼圖會畫錯，寧可整頁重開
    requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
  window.dispatchEvent(new Event('lab-ready'));
}
for (const n of names) {
  IMG[n] = new Image();
  IMG[n].onload = () => { TEX[n] = texture(IMG[n]); if (!--pending) start(); };
  // 簡報圖、別人作品截圖不進公開 repo（.gitignore）：直播模式缺了就用空圖頂著，螢幕內容本來就是播放器畫面
  IMG[n].onerror = () => {
    if (LIVE_MODE && /^(slide|game)/.test(n)) TEX[n] = texture(liveCardMissing()); else console.warn('試玩台：圖載入失敗', n);
    if (!--pending) start();
  };
  IMG[n].src = A.img[n];
}
