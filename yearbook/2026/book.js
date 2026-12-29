'use strict';
const $ = (q, r = document) => r.querySelector(q), $$ = (q, r = document) => [...r.querySelectorAll(q)];
const B = document.body, book = $('#book'), LAST = 3, calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const tall = matchMedia('(max-aspect-ratio:1/1)');
for (const e of $$('[data-t]')) { const [p, k] = e.dataset.t.split('.'); e.textContent = TEXT[p]?.[k] || ''; if (!e.textContent) e.hidden = true; }
const pages = [0, 1, 2, 3].map((n) => $$(`.pg[data-s="${n}"]`)); // [左, 右]
for (const p of pages.flat()) p.append(Object.assign(document.createElement('div'), { className: 'shade' }));

// ── 聲音：預設關，全部現場合成
let ac = null, snd = false;
$('#snd').onclick = (e) => { snd = !snd; ac ||= new AudioContext(); ac.resume(); e.target.textContent = snd ? '聲音 開' : '聲音 關'; e.target.setAttribute('aria-pressed', snd); if (snd) beep(880, .08); };
function beep(f, d = .07, type = 'square', to = f, v = .045) { if (!snd) return; const t = ac.currentTime, o = ac.createOscillator(), g = ac.createGain(); o.type = type; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(to, t + d); g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.0001, t + d); o.connect(g).connect(ac.destination); o.start(); o.stop(t + d); }
function hiss(d, v = .08, freq = 900) { if (!snd) return; const n = ac.sampleRate * d | 0, b = ac.createBuffer(1, n, ac.sampleRate), a = b.getChannelData(0); for (let i = 0; i < n; i++) a[i] = (Math.random() * 2 - 1) * (1 - i / n) ** 2; const s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(); s.buffer = b; f.type = 'lowpass'; f.frequency.value = freq; g.gain.value = v; s.connect(f).connect(g).connect(ac.destination); s.start(); }

// ── 翻頁：a 是前面那頁、b 是後面那頁，p 從 0（看到 a）到 1（看到 b）
let cur = 0, busy = false;
function pose(a, b, p) {
  for (const [n, s] of pages.entries()) for (const e of s) { e.classList.toggle('show', n === a || n === b); e.style.transform = ''; e.style.zIndex = n === a ? 1 : 0; e.lastChild.style.opacity = 0; }
  const [aL, aR] = pages[a], [bL, bR] = pages[b];
  if (tall.matches) { for (const e of [aL, aR]) { e.style.transform = `rotateY(${-100 * p}deg)`; e.style.zIndex = 3; } for (const e of [bL, bR]) e.lastChild.style.opacity = .45 * (1 - p); return; }
  aR.style.zIndex = 3; bL.style.zIndex = 3; bR.style.zIndex = 0; aL.style.zIndex = 1;
  aR.style.transform = `rotateY(${Math.max(-90, -180 * p)}deg)`; bL.style.transform = `rotateY(${Math.min(90, 180 - 180 * p)}deg)`;
  aR.style.visibility = p < .5 ? '' : 'hidden'; bL.style.visibility = p >= .5 ? '' : 'hidden';
  aR.lastChild.style.opacity = p * .7; bL.lastChild.style.opacity = (1 - p) * .7; bR.lastChild.style.opacity = .4 * (1 - p); aL.lastChild.style.opacity = .35 * p;
}
function rest(n) {
  cur = n; B.dataset.s = n;
  for (const [k, s] of pages.entries()) for (const e of s) { e.classList.toggle('show', k === n); e.style.transform = e.style.zIndex = e.style.visibility = ''; e.lastChild.style.opacity = 0; }
  $('#prev').disabled = !n; $('#next').disabled = n === LAST; $$('#cells button').forEach((b, i) => i === n ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
  sky(n === 3);
}
function glide(a, b, from, to) {
  busy = true; const t0 = performance.now(), d = calm ? 1 : 780 * Math.max(.35, Math.abs(to - from)); hiss(.35, .1, 1400); B.dataset.s = to ? b : a;
  (function f(t) { const k = Math.min(1, Math.max(0, (t - t0) / d)), e = k < .5 ? 2 * k * k : 1 - (2 - 2 * k) ** 2 / 2; pose(a, b, from + (to - from) * e); if (k < 1) requestAnimationFrame(f); else { busy = false; rest(to ? b : a); } })(t0);
}
const go = (n) => { if (busy || n === cur || n < 0 || n > LAST) return; n > cur ? glide(cur, n, 0, 1) : glide(n, cur, 1, 0); };
$('#prev').onclick = () => go(cur - 1); $('#next').onclick = () => go(cur + 1);
const NAMES = ['封面', '開機', '記憶體', '跨年'];
NAMES.forEach((t, i) => { const li = document.createElement('li'), b = document.createElement('button'); b.setAttribute('aria-label', t); b.title = t; b.onclick = () => go(i); li.append(b); $('#cells').append(li); });
addEventListener('keydown', (e) => { if (e.key === 'ArrowRight') go(cur + 1); if (e.key === 'ArrowLeft') go(cur - 1); });
let drag = null, moved = false;
book.addEventListener('pointerdown', (e) => { moved = false; if (!busy && e.isPrimary) drag = { x: e.clientX, y: e.clientY, on: false, id: e.pointerId }; });
addEventListener('pointermove', (e) => {
  if (!drag || e.pointerId !== drag.id) return; const dx = e.clientX - drag.x;
  if (!drag.on) { if (Math.abs(dx) < 14 || Math.abs(dx) < Math.abs(e.clientY - drag.y)) return; const f = dx < 0; if (f ? cur === LAST : !cur) { drag = null; return; } Object.assign(drag, { on: true, a: f ? cur : cur - 1, b: f ? cur + 1 : cur, f, x: e.clientX }); moved = true; }
  const p = Math.min(1, Math.abs(Math.min(0, drag.f ? e.clientX - drag.x : drag.x - e.clientX)) / (book.offsetWidth * .7)); drag.p = drag.f ? p : 1 - p; pose(drag.a, drag.b, drag.p);
});
const drop = () => { const d = drag; drag = null; if (d?.on) { const go2 = d.f ? d.p > .18 : d.p > .82; glide(d.a, d.b, d.p ?? 0, go2 ? 1 : 0); } };
addEventListener('pointerup', drop); addEventListener('pointercancel', drop);
book.addEventListener('click', (e) => { if (moved) { e.stopPropagation(); e.preventDefault(); moved = false; } }, true);

// ── 封面：胸前那隻像素貓（照設定圖）與會故障的牌子
const CAT = 'OOO.........OOO OKKO.......OKKO OKKKO.....OKKKO OKKWWOOOOOWWKKO OKMWWWWWWWWWMKO OMMWWWWWWWWWMMO OMWWWWWWWWWWWMO OWWOOWWWWWOOWWO OWWWKWWOWWKWWWO OWWWWOOKOOWWWWO OMWWWWWWWWWWKKO OMMWWWWWWWWWKKO .OMWWWWWWWWWWO. ..OOOOOOOOOOO..'.split(' ');
{ const g = $('.cat').getContext('2d'), c = { O: '#6664a3', K: '#f4aee2', W: '#f6fbff', M: '#bdeeed' }; CAT.forEach((r, y) => [...r].forEach((k, x) => { if (c[k]) { g.fillStyle = c[k]; g.fillRect(x, y, 1, 1); } })); }
const tag = $('.badge span'); let tagT = 0;
const flick = () => { clearInterval(tagT); let n = 0; const to = tag.textContent === '2026' ? 'ERROR' : '2026'; tagT = setInterval(() => { tag.textContent = ++n > 7 ? to : [...'ERROR2026#%'].sort(() => Math.random() - .5).slice(0, 5).join(''); beep(300 + Math.random() * 900, .03); if (n > 7) clearInterval(tagT); }, 55); };
$('.badge').onclick = flick; if (!calm) setInterval(() => cur === 0 && !busy && flick(), 4200);

// ── 開機
$('#power').onclick = async () => {
  if (B.classList.contains('wake')) return; B.classList.add('wake'); beep(220, .3, 'square', 880);
  const log = $('#log'), nap = (ms) => new Promise((r) => setTimeout(r, calm ? 60 : ms));
  for (const s of ['GLITCH OS', '記憶體檢查　4KB', '讀取大家的名字']) { log.textContent += s + '\n'; beep(660); await nap(480); }
  for (let i = 0; i < 9; i++) { log.textContent += 'undefined' + (i % 2 ? '\n' : '　'); beep(180, .05); await nap(130); }
  await nap(700); B.classList.add('on'); beep(520, .5, 'triangle', 1040, .08); await nap(1700); $('.boot.R .touch').classList.add('in');
};
$('.boot.R').addEventListener('click', (e) => { if (!B.classList.contains('on') || e.target.closest('#power')) return; B.classList.add('yay'); beep(980, .12, 'triangle', 1500); clearTimeout(B.y); B.y = setTimeout(() => B.classList.remove('yay'), 1300); });

// ── 記憶體：十六格，滿了就擠掉一篇
const slots = Array.from({ length: 16 }, () => { const d = document.createElement('div'); d.className = 'slot'; $('#slots').append(d); return d; });
let idx = 0, lost = 0, run = 0; const dropped = []; const TINT = ['#bdeeed', '#f8cdec', '#d9cffb', '#fbe8b0'];
const dress = (el, d, n) => { if (d[2] != null) { el.style.backgroundImage = 'url(img/diary.webp)'; el.style.backgroundPosition = `${d[2] % 10 / 9 * 100}% ${(d[2] / 10 | 0) / 6 * 100}%`; } else { el.classList.add('t'); el.style.background = TINT[n % 4]; el.textContent = [...d[1]].slice(0, 9).join(''); } };
function put(quick) {
  if (idx >= DIARY.length) return false;
  const free = slots.findIndex((s) => !s.firstChild), k = free >= 0 ? free : Math.random() * 16 | 0, s = slots[k], d = DIARY[idx];
  if (s.firstChild) { const o = s.firstChild, pg = $('.mem.R'), a = o.getBoundingClientRect(), b = pg.getBoundingClientRect(); lost++; dropped.push(o.n); $('#pick').disabled = false;
    const f = document.createElement('div'); f.className = 'fall'; dress(f, DIARY[o.n], o.n); f.style.cssText += `;left:${a.x - b.x}px;top:${a.y - b.y}px;width:${a.width}px;height:${a.height}px;--dx:${(Math.random() - .5) * 120}px;--r:${(Math.random() - .5) * 200}deg`; f.onanimationend = () => f.remove(); pg.append(f); o.remove(); beep(300, .22, 'square', 90, .03); }
  const c = document.createElement('div'); c.className = 'card'; c.n = idx; dress(c, d, idx); s.append(c); beep(620 + k * 40, .05);
  $('.now').style.background = ''; $('#mdate').textContent = d[0]; $('#mtitle').textContent = d[1]; idx++;
  $('#count').textContent = `寫了 ${idx} 篇　記得 ${idx - lost} 篇　掉了 ${lost} 篇`;
  if (lost && !quick || idx === DIARY.length) $('.mem.L .touch').classList.add('in');
  if (idx === DIARY.length) { $('#put').disabled = true; $('#all').textContent = '再來一次'; }
  return true;
}
$('#put').onclick = () => put();
$('#pick').onclick = () => { const d = DIARY[dropped[Math.random() * dropped.length | 0]]; $('#mdate').textContent = `${d[0]}　撿回來的`; $('#mtitle').textContent = d[1]; $('.now').style.background = '#ffe6f6'; beep(500, .2, 'triangle', 1200, .06); };
$('#all').onclick = () => { if (run) return; if (idx >= DIARY.length) { idx = lost = 0; slots.forEach((s) => s.replaceChildren()); $('#put').disabled = false; $('#all').textContent = '全部塞'; dropped.length = 0; $('#pick').disabled = true; $('.mem.L .touch').classList.remove('in'); intro(); return; }
  run = setInterval(() => { if (!put(true) || idx >= DIARY.length) { clearInterval(run); run = 0; } }, 65); };
function intro() { for (let i = 0; i < 5; i++) put(true); } intro();

// ── 跨年：她的三發煙火，左右兩頁共用同一片天
const cv = $$('.sky'), shots = []; let on = false, fired = 0, W = 0, H = 0, halves = [];
const pics = FIREWORKS.map((f) => { const p = f.map((v) => [v % 64, (v / 64 | 0) % 64, '#' + (v / 4096 | 0).toString(16).padStart(3, '0')]), xs = p.map((d) => d[0]), ys = p.map((d) => d[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), n = Math.max(x1 - x0, y1 - y0) + 1; return { n, p: p.map(([x, y, c]) => [(x - (x0 + x1) / 2) / n, (y - (y0 + y1) / 2) / n, c, Math.random()]) }; });
const rnd = (n) => { const x = Math.sin(n * 127.1) * 43758.5; return x - Math.floor(x); };
function size() { const dpr = Math.min(2, devicePixelRatio || 1); W = book.offsetWidth; H = book.offsetHeight; halves = cv.map((c, i) => { const e = c.parentElement, w = e.offsetWidth, h = e.offsetHeight; c.width = w * dpr; c.height = h * dpr; return { g: c.getContext('2d'), x: e.offsetLeft, y: e.offsetTop, w, h, dpr }; }); }
function paint(g, now) {
  const sk = g.createLinearGradient(0, 0, 0, H); sk.addColorStop(0, '#0d0d30'); sk.addColorStop(.7, '#2a2468'); sk.addColorStop(1, '#5a3f8c'); g.fillStyle = sk; g.fillRect(0, 0, W, H);
  for (let i = 0; i < 70; i++) { g.fillStyle = `rgba(220,235,255,${.25 + .5 * Math.abs(Math.sin(now / 1400 + i * 3))})`; g.fillRect(rnd(i) * W | 0, rnd(i + 99) * H * .7 | 0, 2, 2); }
  const u = H / 46; for (let i = 0, x = 0; x < W; i++) { const w = (3 + rnd(i) * 4 | 0) * u, h = (3 + rnd(i + 40) * 9 | 0) * u; g.fillStyle = '#17153f'; g.fillRect(x, H - h, w + 1, h); for (let a = u * .8; a < w - u * .6; a += u) for (let b = u * .8; b < h - u * .5; b += u * 1.3) if (rnd(i * 71 + a + b * 3) > .62) { g.fillStyle = rnd(a + b) > .5 ? '#ffd98a' : '#8fe9ff'; g.fillRect(x + a, H - h + b, u * .4, u * .5); } x += w; }
  for (const s of shots) {
    const t = (now - s.t) / 1000;
    if (t < .75) { const k = 1 - (1 - t / .75) ** 2, y = H + (s.y - H) * k; for (let j = 0; j < 9; j++) { g.globalAlpha = 1 - j / 9; g.fillStyle = '#ffe9b0'; g.fillRect(s.x - 2, y + j * 9, 4, 5); } g.globalAlpha = 1; continue; }
    if (!s.boom) { s.boom = 1; hiss(.9, .35, 420); beep(1400, .4, 'triangle', 500, .03); }
    const q = t - .75, e = 1 - (1 - Math.min(1, q / .8)) ** 4, fade = q > 2.6 ? Math.max(0, 1 - (q - 2.6) / 1.5) : 1, r = s.r / s.pic.n * .44;
    if (q < .25) { g.fillStyle = `rgba(255,255,255,${.3 * (1 - q / .25)})`; g.fillRect(0, 0, W, H); }
    for (const [dx, dy, c, z] of s.pic.p) { const tw = q > 1.6 && Math.sin(now / 60 + z * 40) > .75 ? .35 : 1; g.globalAlpha = Math.max(0, fade * tw * (q > 2.6 ? 1 - z * .4 : 1)); g.fillStyle = c; const y = s.y + dy * s.r * e + (q > 2.2 ? (q - 2.2) ** 2 * 26 * (.6 + z) : 0); g.beginPath(); g.arc(s.x + dx * s.r * e, y, Math.max(1, r), 0, 7); g.fill(); }
    g.globalAlpha = 1;
  }
}
function frame(now) { if (!on) return; for (const h of halves) { h.g.setTransform(h.dpr, 0, 0, h.dpr, -h.x * h.dpr, -h.y * h.dpr); paint(h.g, now); } while (shots[0] && now - shots[0].t > 5000) shots.shift(); pages[3][0].classList.toggle('lit', shots.some((s) => now - s.t > 500 && now - s.t < 4300)); requestAnimationFrame(frame); }
function sky(v) { if (v && !on) { size(); on = true; requestAnimationFrame(frame); } else if (!v) on = false; }
for (const e of pages[3]) e.addEventListener('click', (ev) => { const b = book.getBoundingClientRect(), r = Math.min(H * .6, W * (tall.matches ? .74 : .4)); const cl = (v, a, z) => Math.min(z, Math.max(a, v)); shots.push({ t: performance.now(), x: cl(ev.clientX - b.x, r * .55, W - r * .55), y: cl(ev.clientY - b.y, r * .56, H * .62), r, pic: pics[fired % 3] }); if (shots.length > 4) shots.shift(); beep(300, .7, 'sine', 1300, .03); if (++fired >= 1) $('.night.R .tip').hidden = true; if (fired === 3) setTimeout(() => $('.night.L .touch').classList.add('in'), 2600); });
addEventListener('resize', () => { if (on) size(); });
if (document.location.hash) rest(Math.min(LAST, +location.hash.slice(1) || 0)); else rest(0);
