/* 節目流程的畫面：待機、暫離、收播三張全畫面，加上換段時的過場。
   大腦（或預覽腳本）送 {type:'segment', name, note?, endsAt?}，這裡只負責畫。 */
export const SEGMENTS = {
  standby: { label: '待機', title: '馬上開始', art: 'standby.webp', full: true },
  open: { label: '開場' },
  chat: { label: '閒聊' },
  vn: { label: '帶看' },
  mid: { label: '中場' },
  break: { label: '暫離', title: '馬上回來', art: 'break.webp', full: true },
  close: { label: '收尾' },
  outro: { label: '收播', title: '今天就到這裡', art: 'outro.webp', full: true },
  // 故障：沒有底圖，整片藍屏。大腦自己切過來，或大腦斷線時頁面自己切。
  fault: { label: '故障', title: ':( 格莉奇遇到問題', note: '正在重新啟動，亞澤處理中', full: true, quiet: true },
};

/* 推廣牌：直播中在右欄上方輪播，待機、暫離、收播時三張並排。畫面上點不到連結，所以放 QR。 */
export const PROMOS = [
  // 作品：右半直接放市集封面（片名已經在封面上）
  { kind: 'work', qr: 'qr-work.svg', art: 'brand-work.webp', main: '《格莉奇與黑洞先生》' },
  // Larch：他們官網的米白、墨綠與小幽靈標誌
  { kind: 'larch', qr: 'qr-larch.svg', art: 'brand-larch.webp', main: 'Larch', sub: '掃碼註冊\n各得 50 松果幣', note: '推廣連結・沒有贊助' },
  { kind: 'glitch', qr: 'qr-glitch.svg', art: 'brand-glitch.webp', main: '訂閱\n格莉奇' },
  { kind: 'tips', main: '聊天時間打打看', sub: '鬼・糖・黑洞・摸摸\n格莉奇會有反應' },
];
const PROMO_MS = 8000;

const CSS = `
.promo{display:flex;align-items:center;gap:8px;padding:6px;border-radius:12px;min-width:0;overflow:hidden;border:2px solid transparent}
.promo .qr{width:98px;height:98px;border-radius:6px;flex:none}
.promo div{flex:1;min-width:0;display:flex;flex-direction:column;line-height:1.35}
.promo b{font-size:1.05rem}
.promo span{font-size:.7rem;white-space:pre-line}
.promo small{align-self:flex-start;margin-top:4px;font-size:.66rem;padding:0 7px;border-radius:99px;border:1px solid currentColor;opacity:.75}
.promo-work{background:#04080c;border-color:#25c2e8}
.promo-work .art{flex:1;min-width:0;height:100%;object-fit:contain}
.promo-larch{background:#f6f0e4;border-color:#4d6b46;color:#191c17}
.promo-larch .art{width:56px;height:56px;flex:none;order:1}
.promo-larch b{font-size:1.5rem;letter-spacing:1px}
.promo-larch span{color:#4d6b46;font-weight:700}
.promo-glitch{background:#3b1f7a;border-color:#ff8fc7;color:#fff}
.promo-glitch .art{flex:1;min-width:0;height:100%;object-fit:cover;object-position:right center;border-radius:6px}
.promo-glitch{position:relative}
.promo-tips{background:#122a3a;border-color:#7cf3c0;color:#fff;justify-content:center;text-align:center;min-height:98px}
.promo-tips b{font-size:1.15rem;color:#7cf3c0}
.promo-tips span{font-size:1rem;font-weight:700}
.promo-glitch div{position:absolute;left:121px;bottom:13px;text-shadow:0 0 4px #2a0f4e,0 0 8px #2a0f4e}
.promo-glitch b{font-size:.95rem;line-height:1.3;white-space:pre-line}
.promo-glitch span{display:none}
#board{flex:none;height:114px;position:relative;z-index:4}
@media (min-width:761px){
  #side>#chat{height:40%}
  #side>#pet{height:62%}
  html[data-layout="talk"] #side>#pet{height:auto}
  html[data-layout="talk"] #stage{grid-template-rows:var(--top-h) auto minmax(0,1fr) auto;grid-template-areas:"top board" "pet board" "pet chat" "sub chat"}
  html[data-layout="talk"] #board{grid-area:board}
}
@media (max-width:760px){#board{display:none}}
#show-promos{display:flex;gap:12px;justify-content:flex-end;margin-top:14px}
#show-promos .promo{width:300px}
#show{position:fixed;inset:0;z-index:12;background:#0b0820 center/cover no-repeat;display:flex;flex-direction:column;justify-content:flex-end;padding:40px 48px}
#show[hidden],#show-stinger[hidden]{display:none}
#show::before{content:"";position:absolute;inset:0;background:linear-gradient(0deg,rgba(6,4,20,.88),rgba(6,4,20,0) 55%)}
#show>*{position:relative}
#show h1{font-size:64px;line-height:1.2;letter-spacing:4px;text-shadow:0 0 18px rgba(255,143,199,.8),3px 0 0 rgba(37,194,232,.55)}
#show p{font-size:26px;color:#e8f4ff}
#show.is-fault{background:#1540c8;justify-content:center;padding-left:120px}
#show.is-fault::before{background:repeating-linear-gradient(0deg,rgba(255,255,255,.05) 0 2px,transparent 2px 5px)}
#show.is-fault h1{animation:show-shake 2.6s steps(1) infinite}
#show.is-fault p{font-family:ui-monospace,monospace}
#show.is-fault #show-promos{display:none}
@keyframes show-shake{0%,92%{transform:none}94%{transform:translateX(-9px) skewX(-6deg)}96%{transform:translateX(7px)}98%{transform:translateX(-3px)}}
#show-count{font-size:40px;color:#7cf3c0;font-variant-numeric:tabular-nums;font-weight:700}
#show-chat{position:absolute;right:28px;top:28px;width:320px;list-style:none;display:flex;flex-direction:column-reverse;gap:8px}
#show-chat li{background:rgba(6,4,20,.7);border-radius:10px;padding:6px 12px;font-size:18px}
#show-chat b{color:#25c2e8;margin-right:8px}
#show-badge{margin-left:4px;padding:0 10px;border-radius:99px;background:rgba(183,139,255,.22);color:#e6d8ff;font-size:.8rem}
#show-stinger{position:fixed;inset:0;z-index:15;overflow:hidden;pointer-events:none}
#show-stinger i{position:absolute;left:0;width:100%;height:12.6%;transform:translateX(-101%);animation:show-bar 1.1s cubic-bezier(.7,0,.3,1) forwards}
#show-stinger b{position:absolute;inset:0;display:grid;place-items:center;font-size:44px;letter-spacing:8px;color:#fff;opacity:0;animation:show-word 1.1s steps(1) forwards;text-shadow:4px 0 #25c2e8,-4px 0 #ff8fc7}
@keyframes show-bar{0%{transform:translateX(-101%)}38%,58%{transform:translateX(0)}100%{transform:translateX(101%)}}
@keyframes show-word{0%{opacity:0}38%{opacity:1}44%{opacity:.2}48%{opacity:1}64%{opacity:0}}
`;

export function createShow(doc, { base = new URL('./', import.meta.url).href } = {}) {
  const el = (tag, id, parent) => {
    const n = doc.createElement(tag);
    if (id) n.id = id;
    parent?.append(n);
    return n;
  };
  el('style', '', doc.head).textContent = CSS;
  const box = el('div', 'show', doc.body); box.hidden = true;
  const chat = el('ul', 'show-chat', box);
  const count = el('div', 'show-count', box);
  const title = el('h1', '', box);
  const note = el('p', '', box);
  const badge = el('span', 'show-badge');
  doc.querySelector('#top .brand')?.after(badge);
  const stinger = el('div', 'show-stinger', doc.body); stinger.hidden = true;
  // 房間底圖蓋在作品上面，螢幕那一塊是透明的；沒在帶看時螢幕顯示節目名。
  // 試玩台版（lab.html）自己畫房間，不疊房間底圖
  if (doc.documentElement.dataset.stage !== 'lab') {
    const idle = el('div', 'idle', doc.body);
    idle.append(Object.assign(doc.createElement('b'), { textContent: '格莉奇直播台' }), Object.assign(doc.createElement('span'), { textContent: '陪你看視覺小說' }));
    Object.assign(el('img', 'room', doc.body), { src: base + 'studio.webp', alt: '' });
  }

  const card = (p) => {
    const c = Object.assign(doc.createElement('div'), { className: `promo promo-${p.kind}` });
    const img = (cls, src, alt) => Object.assign(doc.createElement('img'), { className: cls, src: base + src, alt });
    if (p.qr) c.append(img('qr', p.qr, p.main), img('art', p.art, p.kind === 'work' ? p.main : ''));
    if (p.kind !== 'work') {
      const text = doc.createElement('div');
      for (const [tag, v] of [['b', p.main], ['span', p.sub], ['small', p.note]]) if (v) text.append(Object.assign(doc.createElement(tag), { textContent: v }));
      c.append(text);
    }
    return c;
  };
  el('div', 'show-promos', box).append(...PROMOS.map(card));
  const side = doc.getElementById('side');
  const board = doc.createElement('div');
  board.id = 'board';
  side?.prepend(board);
  let at = 0;
  const turn = () => board.replaceChildren(Object.assign(card(PROMOS[at++ % PROMOS.length]), { style: 'height:100%' }));
  turn();
  let spin = setInterval(turn, PROMO_MS);
  // 她講到 Larch 的那幾秒，牌子停在 Larch 那張，觀眾才掃得到她說的碼。
  const said = doc.getElementById('subtitle-text');
  let held = false;
  if (said) new MutationObserver(() => {
    const talking = said.textContent.includes('Larch');
    if (talking === held) return;
    held = talking;
    clearInterval(spin);
    if (held) at = PROMOS.findIndex((p) => p.kind === 'larch');
    turn();
    // 講完之後再停一輪才換下一張
    spin = setInterval(turn, PROMO_MS);
  }).observe(said, { childList: true, characterData: true, subtree: true });

  const bgm = new Audio(base + 'bgm.mp3');
  bgm.loop = true;
  bgm.volume = 0;
  let fade;
  const music = (on) => {
    clearInterval(fade);
    if (on) bgm.play().catch(() => {});
    fade = setInterval(() => {
      bgm.volume = Math.max(0, Math.min(0.8, bgm.volume + (on ? 0.04 : -0.04)));
      if (bgm.volume >= 0.8 && on) clearInterval(fade);
      if (bgm.volume <= 0 && !on) { bgm.pause(); clearInterval(fade); }
    }, 60);
  };

  /* 過場音效：一聲往上掃的電子音，接兩下短嗶。 */
  let ac;
  const whoosh = () => {
    ac ??= new AudioContext();
    const beep = (at, from, to, len, type) => {
      const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime + at;
      o.type = type;
      o.frequency.setValueAtTime(from, t);
      o.frequency.exponentialRampToValueAtTime(to, t + len);
      g.gain.setValueAtTime(0.12, t);
      g.gain.exponentialRampToValueAtTime(0.001, t + len);
      o.connect(g).connect(ac.destination);
      o.start(t);
      o.stop(t + len);
    };
    beep(0, 180, 1400, 0.4, 'sawtooth');
    beep(0.45, 880, 880, 0.08, 'square');
    beep(0.56, 1320, 1320, 0.1, 'square');
  };

  // 留言照樣看得到：把留言欄最新四則抄到全畫面上。
  const list = doc.getElementById('chat-list');
  const mirror = () => chat.replaceChildren(...[...list.children].slice(0, 4).map((li) => li.cloneNode(true)));
  new MutationObserver(mirror).observe(list, { childList: true });

  let timer;
  let current = null;
  function paint(seg) {
    const s = SEGMENTS[seg.name];
    badge.textContent = s.label;
    box.hidden = !s.full;
    box.classList.toggle('is-fault', seg.name === 'fault');
    clearInterval(timer);
    if (s.full) {
      box.style.backgroundImage = s.art ? `url("${base}${s.art}")` : 'none';
      title.textContent = s.title;
      note.textContent = seg.note ?? s.note ?? '';
      const tick = () => {
        const left = seg.endsAt ? Math.max(0, Math.ceil((seg.endsAt - Date.now()) / 1000)) : null;
        count.textContent = left ? `${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}` : '';
      };
      tick();
      timer = setInterval(tick, 250);
    }
    music(!!s.full && !s.quiet);
  }

  return {
    current: () => current,
    // 大腦重開、沒有節目在跑：把畫面收掉
    clear() {
      current = null;
      clearInterval(timer);
      box.hidden = true;
      badge.textContent = '';
      music(false);
    },
    apply(seg) {
      if (!seg || !SEGMENTS[seg.name]) return;
      const first = current === null;
      const changed = current !== seg.name;
      current = seg.name;
      if (first || !changed) return paint(seg);
      stinger.hidden = false;
      stinger.replaceChildren(...Array.from({ length: 8 }, (_, i) => {
        const bar = doc.createElement('i');
        bar.style.top = `${i * 12.5}%`;
        bar.style.background = ['#2a1458', '#3b1f7a', '#1b3d6e', '#4a1d5e'][i % 4];
        bar.style.animationDelay = `${(i % 3) * 0.04}s`;
        return bar;
      }), Object.assign(doc.createElement('b'), { textContent: SEGMENTS[seg.name].label }));
      whoosh();
      // 長條蓋滿畫面的時候換底下的內容
      setTimeout(() => paint(seg), 500);
      setTimeout(() => { stinger.hidden = true; }, 1250);
    },
  };
}
