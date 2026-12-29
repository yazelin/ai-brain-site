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
  const q0 = handAt(s)(...t.at), c = t.to ? headMove(...t.to) : ((m) => [m[0] + (s.i ? 1 : -1) * (t.gap ? clapGap(s) : 0), m[1]])(suitMove(Q.mx, t.mid)), goal = [q0[0] + (c[0] - q0[0]) * k, q0[1] + (c[1] - q0[1]) * k];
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
function suitHand(s, look) { const nm = 'suit_h_' + (HPIC[s.hand] || s.hand); if (TEX[nm]) draw(TEX[nm], A.at[nm], { move: handAt(s), n: 14, m: 20, fine: !SUT.rough, ...look }); }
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
  const Q = SUIT().led, [text, color] = S.badge, since = S.t - S.badgeAt, z = 2.4, err = text === 'ERROR', jit = SUT.still ? 0 : err ? (S.t % 1.7 < 0.1 ? (Math.floor(S.t / 1.7) % 2 ? 1 : -1) : 0) : 0, p = 2.12, cols = Math.floor((118.5 - 5) / p), rows = 16, LH = Q.lh || 39, dy = (LH - 39) / 2;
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
  const Q = SUIT(), [L, R] = suitState().arm; if (lowOn()) suitLow(look); draw(TEX[sx('body')], A.at[sx('body')], { move: suitMove, n: 48, m: 84, fine: !SUT.rough, ...look }); suitLed();
  const chestPix = () => pixQuad(Q.chest.map((v, k) => { const p = v.q.map(([x, y]) => suitMove(x, y)), h = hopOf(k, 5), [hx, hy] = Q.hop || [12, 0]; if (h) for (const c of p) { c[0] += h * hx; c[1] += h * hy; } return { ...v, p, on: 1, id: k + 11 }; }), look);
  if (Q.fold) chestPix();
  for (const s of [L, R]) { const k = s.i ? 'R' : 'L', dn = 1 - smooth(Math.max(s.w, s.k) / 0.5), up = smooth((s.up - 0.1) / 0.75); for (const [n, a] of [['sd' + k, dn], ['su' + k, up]]) if (a > 0.004 && TEX[sx(n)] && !SUT.skip?.includes(n)) draw(TEX[sx(n)], A.at[sx(n)], { move: suitMove, n: 14, m: 30, fine: !SUT.rough, ...look, alpha: a * (look.alpha ?? 1) }); }   // 袖子壓在身體旁的影子、舉手時腋下的折痕
  if (!Q.fold) chestPix();      // 冬黑胸口的像素塊在影子上面，才不會被蓋淡
  if (!SUT.still) draw(haloTex(), [(Q.neck?.[0] ?? 1033) - 18, (Q.neck?.[1] ?? 521.5) - 11.5, 36, 23], { move: suitMove, n: 2, additive: true, alpha: 0.35 + 0.3 * Math.sin(S.t * 2.4), tint: [0.4, 0.95, 1] });
  LURE.on = false; if (Q.cords) suitCords(look);                      // 帽繩在背帶底下（照立繪），舉起來的手也蓋得住
  armUpper(L, look); if (!inFront(L)) armFore(L, look);
  const near = SUT.nocells ? null : cellsOf(sx('bag'), 60, 64);
  if (!SUT.skip?.includes('bagsh')) for (const q of [0.45, 0.75, 1.05]) draw(TEX[sx('bag')], A.at[sx('bag')], { move: (x, y) => { const p = strapMove(x, y), k = smooth((x - 975) / 40) * smooth((y - 745) / 40); return [p[0] - (3 - 1.5 * k) * q, p[1] + (3 + 7 * k) * q]; }, n: 60, m: 64, cells: near, tint: [0, 0, 0], add: (Q.cast || [0, 0, 0]).slice(0, 3), alpha: (Q.cast?.[3] ?? 0.17) * (look.alpha ?? 1) });   // 背帶、包包落在衣服上的影子
  draw(TEX[sx('bag')], A.at[sx('bag')], { move: strapMove, fine: !SUT.rough, ...look, n: 90, m: 96, cells: SUT.nocells ? null : cellsOf(sx('bag'), 90, 96) }); suitCat(look);
  if (!SUT.still) Q.strap.seg.slice(1).forEach(([x, y], i) => { const v = Math.max(0, Math.cos((S.t * 1.6 - (2 - i) / 3) * 6.283)) ** 3 * 0.42 + (S.talk ? 0.14 : 0), p = turnAt(strapNow().seg[i + 1], x, y); if (v > 0.02) draw(haloTex(), [p[0] - 30, p[1] - 30, 60, 60], { n: 1, additive: true, alpha: v, tint: [[1, 0.42, 0.85], [0.5, 0.72, 1], [0.35, 0.9, 1]][i] }); });
  armUpper(R, look); zigUpper(R, look); if (!inFront(R)) armFore(R, look);
}
// ----- 帽繩（設定圖上有的衣服才畫，kit.py 的 cords）：繩子自己會擺，跟著帽子走；畫在兩倍大的小畫布上，近景才不會糊
const CORD = { x: 850, y: 530, w: 360, h: 270, z: 2 };
function suitCords(look) {
  const { x, y, w, h, z } = CORD; if (!CORD.c) { CORD.c = document.createElement('canvas'); CORD.c.width = w * z; CORD.c.height = h * z; }
  const g = CORD.c.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, w * z, h * z); g.setTransform(z, 0, 0, z, -x * z, -y * z); drawCords(g, SUIT().cords.map((v, i) => [i, ...v])); CORD.t = texture(CORD.c, CORD.t);
  const C = SUIT().cast || [0, 0, 0]; for (const q of [0.6, 1.1]) draw(CORD.t, [x, y, w, h], { move: (X, Y) => { const p = suitMove(X, Y); return [p[0] + 2.4 * q, p[1] + 3 * q]; }, n: 12, m: 12, tint: [0, 0, 0], add: C.slice(0, 3), alpha: (C[3] ?? 0.17) * (look.alpha ?? 1) });      // 繩子落在衣服上的影子
  draw(CORD.t, [x, y, w, h], { move: suitMove, n: 12, m: 12, tint: look.tint, alpha: look.alpha });
}
function suitFront(look) { for (const s of suitState().arm) if (inFront(s)) armFore(s, look); }
const suitOn = () => SUIT() && armsUp().every(jointWave);
const jointWave = (q) => q && JOINT[q.i].has(q.m.T?.use) && SUIT();
// 還沒有專屬手勢的 8 種整張姿勢：新身體用最接近的手勢演，才不會一瞬間跳回舊衣服（12-28）
Object.assign(ARMS, { arms: {}, hold: ARMS.pray, detective: ARMS.think, cool: ARMS.thumb, head: ARMS.fluster, cheeks: ARMS.pray, tehe: ARMS.peace, panic: ARMS.fluster });
const WORD_OF = { hold: '♥♥', cheeks: '♥♥', tehe: '^_^' }, EDGE_DO = {};
const atEdge = () => S.edge ?? (!PET_ONLY && (S.lk > 0.5 || S.layout === 'news'));   // 她貼著畫面右緣：直播的大螢幕版面自動算，節目自己排版的用 LAB.S.edge 指定
const edgePose = (P) => (!P || !atEdge() || micUp() || !SUIT() ? P
  : (EDGE_DO[S.pose] ||= P.L && P.R && !TOUCH[P.L.use] ? { L: P.L } : P.R && !P.L && ['peace', 'ganba'].includes(P.R.use) ? { L: P.R } : P));
