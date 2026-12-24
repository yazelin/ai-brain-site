/* 節目流程的畫面：待機、暫離、收播三張全畫面，加上換段時的過場。
   大腦（或預覽腳本）送 {type:'segment', name, note?, endsAt?}，這裡只負責畫。 */
export const SEGMENTS = {
  standby: { label: '待機', title: '馬上開始', art: 'standby.webp', full: true },
  open: { label: '開場' },
  chat: { label: '聊天' },
  vn: { label: '玩遊戲' },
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
// 聖誕場（outfit=xmas）：作品那張換成第五屆挑戰賽，其他三張照舊
const CHALLENGE = { kind: 'challenge', qr: 'qr-challenge.svg', art: 'brand-challenge.webp', main: '第五屆挑戰\n搬家', sub: '掃碼去投票' };
const XMAS_TIPS = { kind: 'tips', main: '直播中打打看', sub: '雪・禮物・聖誕快樂・摸摸\n格莉奇會有反應' };
const PROMO_MS = 8000;
const NOW_MS = 40000;       // 正在玩的作品牌停久一點，中途進來的人掃得到（亞澤 12-23）
const LINE_MS = 7000;       // 下緣資訊條的簡介一次一句

const CSS = `
#show.xmas-standby::before{background:linear-gradient(0deg,#1a0710e6,transparent 45%),linear-gradient(90deg,#1a0710d0 0%,#1a071090 24%,transparent 44%)}
#show.xmas-standby h1,#show.xmas-standby p{text-shadow:0 2px 10px #1a0710,0 0 3px #1a0710}
#show.xmas-standby p{font-size:40px;font-weight:800;line-height:1.35;color:#fff}
#show.xmas-standby p mark{background:none;color:#ffd35a;font-size:1.25em}
#show.xmas-standby #show-count{color:#ffd35a;text-shadow:0 2px 10px #1a0710}
#show.finale{color:white;padding:0 0 62px 70px;box-sizing:border-box}
#show.finale::before{background:linear-gradient(0deg,#070b26ee,transparent 43%),linear-gradient(270deg,#101331d6 0%,#14173b91 36%,transparent 45%)}
#show.finale h1{font-size:46px;letter-spacing:6px;text-shadow:0 2px 16px #101332}
#show.finale p{font-size:21px;letter-spacing:2px;margin:12px 0 0;color:#cfd9f9}
#show.finale #show-chat,#show.finale #show-promos .promo:not(.promo-glitch),#show.finale .promo-glitch>*:not(.qr){display:none}
#show.finale #show-promos{position:absolute;bottom:44px;right:58px;margin:0}
#show.finale .promo-glitch{width:auto;height:auto;background:none;border:none;padding:0;box-shadow:none}
#show.finale .promo-glitch:before{content:'訂閱格莉奇';font-size:20px;letter-spacing:3px}
#show.finale .promo-glitch .qr{width:84px;height:84px}
#show #thanks{position:absolute;right:3%;width:40%;top:10%;height:60%;color:white;text-align:center}
#thanks header{display:flex;align-items:center;justify-content:center;gap:16px;font-size:27px;font-weight:600;letter-spacing:4px;color:#fff3f9}
#thanks header:before,#thanks header:after{content:'';width:58px;height:1px;background:linear-gradient(90deg,transparent,#ffb4db)}
#thanks header:after{transform:rotate(180deg)}
#thanks small{position:absolute;bottom:0;left:0;width:100%;font:17px system-ui;color:#d0ddff;letter-spacing:3px}
#thanks section{display:flex;flex-wrap:wrap;justify-content:center;align-content:center;height:calc(100% - 65px);margin-top:14px}
#thanks article{width:33%;height:49%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px}
#thanks i{display:flex;align-items:center;justify-content:center;height:84px;flex:none;filter:drop-shadow(0 0 5px #ff57ce) drop-shadow(0 0 13px #ff49b5bb);animation:heart-glow 3.6s ease-in-out infinite alternate}
#thanks i svg{width:var(--w);height:auto;overflow:visible}
#thanks article:nth-child(even) i{animation-delay:-2s}
#thanks article:nth-child(3n) i{animation-delay:-1s}
@keyframes heart-glow{to{filter:drop-shadow(0 0 8px #ff79d3) drop-shadow(0 0 17px #fc41bead);transform:translateY(-3px)}}
#thanks article{justify-content:flex-start;padding-top:12px}
#thanks article b{font:500 21px/1.25 system-ui;max-width:96%;overflow-wrap:anywhere;unicode-bidi:isolate;text-shadow:0 1px 5px #060421,0 1px 14px #060421}
#show.finale #show-count{position:absolute;right:29%;bottom:71px;color:#d7e0fa;font:20px system-ui;font-variant-numeric:tabular-nums}
#show.finale #show-count:not(:empty):before{content:"晚安倒數　"}
#heart-receipt{position:fixed;bottom:9%;left:5%;padding:12px 24px;border-radius:32px;background:#171334ef;border:1px solid #f7badb;color:#fff1fd;font-size:23px;z-index:11;max-width:60%;overflow-wrap:anywhere}

/* 帽子變聖誕樹時讓開，樹頂的星星才看得到 */
#board{transition:opacity .25s}
body.tall-hat #board{opacity:0}
.promo{display:flex;align-items:center;gap:8px;padding:6px;border-radius:12px;min-width:0;overflow:hidden;border:2px solid transparent}
.promo .qr{width:98px;height:98px;border-radius:6px;flex:none}
.promo div{flex:1;min-width:0;display:flex;flex-direction:column;line-height:1.35}
.promo b{font-size:1.05rem}
.promo span{font-size:.7rem;white-space:pre-line}
.promo small{align-self:flex-start;margin-top:4px;font-size:.66rem;padding:0 7px;border-radius:99px;border:1px solid currentColor;opacity:.75}
.promo-work{background:#04080c;border-color:#25c2e8}
.promo-work .art{flex:1;min-width:0;height:100%;object-fit:contain}
.promo-challenge{position:relative;background:#101a4d;border-color:#ffd35a;color:#fff}
.promo-challenge .qr{position:relative;z-index:1}
.promo-challenge .art{position:absolute;right:0;top:0;width:calc(100% - 104px);height:100%;object-fit:cover;object-position:100% 30%}
.promo-challenge div{position:relative;align-self:flex-end;margin:-6px -6px -6px -14px;padding:14px 6px 7px 16px;background:linear-gradient(90deg,#0b1240e8 35%,#0b1240a0 60%,transparent 85%);align-self:stretch;justify-content:flex-end}
.promo-challenge b{font-size:1.05rem;line-height:1.25;white-space:pre-line;text-shadow:0 1px 4px #0b1240}
.promo-challenge span{font-size:.95rem;font-weight:700;color:#ffd35a;margin-top:2px;text-shadow:0 1px 4px #0b1240}
.promo-now{position:relative;background:#0b0820;border-color:#66e8ff;color:#fff}
.promo-now .qr{position:relative;z-index:2}
.promo-now .art{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.promo-now div{position:relative;z-index:1;align-self:stretch;justify-content:center;margin:-6px -6px -6px -112px;padding:8px 10px 8px 114px;background:linear-gradient(90deg,#0b0820f2 45%,#0b0820b8 75%,#0b082066)}
.promo-now small{border:none;padding:0;margin:0;opacity:1;color:#8cffbe;font-weight:700;font-size:.78rem;order:-1}
.promo-now b{font-size:1.12rem;line-height:1.25;text-shadow:0 1px 5px #000;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}
.promo-now span{font-size:.84rem;margin-top:3px;text-shadow:0 1px 4px #000;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#now-bar{position:fixed;left:20px;top:656px;width:900px;height:44px;z-index:6;display:flex;align-items:center;gap:14px;padding:0 16px;box-sizing:border-box;border-radius:10px;border:1px solid #66e8ff80;background:#0b0820e0;color:#fff;font-size:18px;opacity:0;transition:opacity .5s;pointer-events:none}
#now-bar.on{opacity:1}
#now-bar b{flex:none;max-width:440px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:#8cffbe}
#now-bar span{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding-left:14px;border-left:1px solid #66e8ff60;transition:opacity .4s}
.promo-larch{background:#f6f0e4;border-color:#4d6b46;color:#191c17}
.promo-larch .art{width:46px;height:46px;flex:none;order:1}
.promo-larch b{font-size:1.5rem;letter-spacing:1px}
.promo-larch span{color:#4d6b46;font-weight:700}
.promo-larch small{white-space:nowrap;padding:0 5px}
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
#show #opening-film{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#05050c;z-index:2}
#show.film #show-count{position:absolute;top:20px;right:28px;font-size:26px;padding:4px 14px;background:#060414cc;border-radius:10px;z-index:3}
#show.film #show-count::before{content:"開場倒數 ";font-size:18px}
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
  const wall = el('div','thanks',box);
  wall.hidden = true;
  wall.innerHTML = '<header>謝謝你們陪我到最後<small></small></header><section></section>';
  // 方塊輪廓、亮邊和碎光沿用片尾插畫的配色。SVG 只含固定圖案，暱稱另外用 textContent 顯示。
  const pixelHeart = `<svg viewBox="0 0 90 80" aria-hidden="true" shape-rendering="crispEdges">
    <path fill="#f491d9" d="M10 0h20v10h10v10h10V10h10V0h20v10h10v30H80v10H70v10H60v10H50v10H40V70H30V60H20V50H10V40H0V10h10Z"/>
    <path fill="#ffe3f7" d="M10 0h20v10H10zM0 10h10v30H0zM30 10h10v10H30zM40 20h10v10H40zM50 10h10v10H50zM60 0h20v10H60zM80 10h10v30H80zM10 40h10v10H10zM20 50h10v10H20zM30 60h10v10H30zM40 70h10v10H40zM50 60h10v10H50zM60 50h10v10H60zM70 40h10v10H70z"/>
    <path fill="#fffaff" d="M10 0h10v10H10zM0 10h10v10H0zM20 50h10v10H20zM50 60h10v10H50z"/>
    <path fill="#ffb8ea" d="M10 10h10v10H10zM60 10h10v10H60zM30 50h10v10H30z"/>
    <path fill="#ff87d8" d="M14 65h5v5h-5zM3 73h3v3H3zM23 76h4v4h-4zM-5 82h3v3h-3z"/>
  </svg>`;
  const receipt = el('div','heart-receipt',doc.body);
  receipt.hidden = true;
  let receiptTimer, turnPage;
  function thanks(hearts = []) {
    clearInterval(turnPage);
    wall.hidden = !hearts.length;

    const grid = wall.querySelector('section');
    grid.replaceChildren();
    if (wall.hidden) return;
    let page = 0;
    const pages = Math.ceil(hearts.length / 6);
    const draw = () => {
      grid.replaceChildren();
      wall.querySelector('small').textContent = pages > 1 ? (page+1)+' / '+pages : '';
      for (const {name,size} of hearts.slice(page*6,page*6+6)) {
        const card = el('article','',grid);
        card.style.setProperty('--w',[0,45,63,81][size]+'px');
        el('i','',card).innerHTML = pixelHeart;
        const label = el('b','',card);
        label.textContent = name;
        label.style.fontSize = Array.from(name).length > 14 ? '17px' : '21px';
      }
      page = (page+1)%pages;
    };
    draw();
    if (pages > 1) turnPage = setInterval(draw,10000);
  }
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

  const xmas = new URLSearchParams(doc.defaultView?.location?.search ?? '').get('outfit') === 'xmas';
  const promos = xmas ? PROMOS.map((p) => ({ work: CHALLENGE, tips: XMAS_TIPS }[p.kind] ?? p)) : PROMOS;
  const card = (p) => {
    const c = Object.assign(doc.createElement('div'), { className: `promo promo-${p.kind}` });
    const img = (cls, src, alt) => Object.assign(doc.createElement('img'), { className: cls, src: /^(https:|data:)/.test(src) ? src : base + src, alt });
    if (p.qr) c.append(img('qr', p.qr, p.main));
    if (p.art) c.append(img('art', p.art, p.kind === 'work' ? p.main : ''));
    if (p.kind !== 'work') {
      const text = doc.createElement('div');
      for (const [tag, v] of [['b', p.main], ['span', p.sub], ['small', p.note]]) if (v) text.append(Object.assign(doc.createElement(tag), { textContent: v }));
      c.append(text);
    }
    return c;
  };
  el('div', 'show-promos', box).append(...promos.map(card));
  const side = doc.getElementById('side');
  const board = doc.createElement('div');
  board.id = 'board';
  side?.prepend(board);
  let at = 0, spin, playing = null;
  // 玩作品時：作品牌跟其他推廣牌交替，不放「打什麼會有反應」（她在唸劇情，大招式也叫不動；亞澤 12-23）
  let deck = promos;
  const turn = () => {
    clearTimeout(spin);
    const p = deck[at++ % deck.length];
    board.replaceChildren(Object.assign(card(p), { style: 'height:100%' }));
    spin = setTimeout(turn, p.kind === 'now' ? NOW_MS : PROMO_MS);
  };
  turn();
  // 下緣資訊條：左邊固定作品與作者，右邊簡介一次一句淡入淡出
  const bar = el('div', 'now-bar', doc.body), barName = doc.createElement('b'), barLine = doc.createElement('span');
  bar.append(barName, barLine);
  let lineTimer, lineAt = 0;
  const nextLine = () => {
    const lines = playing?.intro ?? [];
    barLine.hidden = !lines.length;
    if (!lines.length) return;
    barLine.style.opacity = 0;
    setTimeout(() => { barLine.textContent = lines[lineAt++ % lines.length]; barLine.style.opacity = 1; }, 400);
  };
  const setNow = (now) => {
    // 作者名比作品名晚到，同一部再來一次時要更新（12-24 測試直播整場沒有作者）
    if ((now?.url ?? null) === (playing?.url ?? null) && (now?.author ?? '') === (playing?.author ?? '')) return;
    playing = now;
    clearInterval(lineTimer);
    bar.classList.toggle('on', !!now);
    if (now) {
      barName.textContent = `正在玩《${now.title}》${now.author ? `　作者 ${now.author}` : ''}`;
      lineAt = 0; nextLine(); lineTimer = setInterval(nextLine, LINE_MS);
      const others = promos.filter((p) => p.kind !== 'tips');
      const mine = { kind: 'now', qr: now.qr, art: now.cover, main: `《${now.title}》`, sub: now.author && `作者 ${now.author}`, note: now.qr ? '正在玩・掃碼一起玩' : '正在玩' };
      deck = others.flatMap((p) => [mine, p]);
    } else deck = promos;
    at = 0; turn();
  };
  // 她講到 Larch 的那幾秒，牌子停在 Larch 那張，觀眾才掃得到她說的碼。
  const said = doc.getElementById('subtitle-text');
  let held = false;
  if (said) new MutationObserver(() => {
    const talking = said.textContent.includes('Larch');
    if (talking === held) return;
    held = talking;
    if (held) at = deck.findIndex((p) => p.kind === 'larch');
    turn();   // 講完之後再停一輪才換下一張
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
  let film, config, standbyEnd, served, paintTimer, filmTimer;
  const FILM_LEAD = 210000;   // 待機剩 3 分 30 秒才放 MV（長 3 分 15 秒），播完留 15 秒接開場；前面留給確認串流
  function finishFilm(resume) {
    if (!film) return;
    const old=film;
    film=null;
    old.pause();
    old.remove();
    box.classList.remove('film');
    if (resume && current && SEGMENTS[current].full && !SEGMENTS[current].quiet) music(true);
  }
  function startFilm() {
    clearTimeout(filmTimer);
    if (!config || film) return;
    const wait = current === 'standby' && served !== standbyEnd ? standbyEnd - Date.now() - FILM_LEAD : 0;
    if (wait > 0) { filmTimer = setTimeout(startFilm, wait); return; }
    const before = current === 'standby' && standbyEnd-Date.now() >= 196000 && served !== standbyEnd;
    const after = current === 'outro' && config.enabled;
    if (!before && !after) return;
    if (before) served=standbyEnd;
    const v=film=el('video','opening-film',box);
    v.hidden=true;
    v.playsInline=true;
    v.crossOrigin='anonymous';
    v.volume=config.volume/100;
    v.onplaying=()=>{
      if (film!==v) return;
      clearInterval(fade); bgm.pause(); bgm.volume=0;
      box.classList.add('film');
      v.hidden=false;
    };
    v.onended=v.onerror=()=>{if(film===v) finishFilm(true);};
    v.src='http://127.0.0.1:'+config.port+'/mv.mp4';
    v.play().catch(v.onerror);
  }
  function paint(seg) {
    const s = SEGMENTS[seg.name];
    box.classList.toggle('finale',seg.name === 'outro');
    receipt.hidden = true;
    thanks(seg.name === 'outro' ? seg.hearts : []);
    badge.textContent = s.label;
    box.hidden = !s.full;
    box.classList.toggle('is-fault', seg.name === 'fault');
    clearInterval(timer);
    if (s.full) {
      box.classList.toggle('xmas-standby', xmas && seg.name === 'standby');
      const art = seg.name === 'standby' && xmas ? 'standby_xmas.webp' : s.art;
      box.style.backgroundImage = art ? `url("${base}${art}")` : 'none';
      title.textContent = s.title;
      note.textContent = seg.note ?? s.note ?? '';
      // 聖誕待機：驚嘆號後換行、要打的「人」標黃，手機上也看得清楚（亞澤 12-23）
      if (xmas && seg.name === 'standby') note.replaceChildren(...note.textContent.split(/(?<=！)(?=.)|(「人」)/).filter(Boolean)
        .flatMap((t) => (t === '「人」' ? [Object.assign(doc.createElement('mark'), { textContent: t })] : t.endsWith('！') ? [t, doc.createElement('br')] : [t])));
      const tick = () => {
        const left = seg.endsAt ? Math.max(0, Math.ceil((seg.endsAt - Date.now()) / 1000)) : null;
        count.textContent = left ? `${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}` : '';
      };
      tick();
      timer = setInterval(tick, 250);
    }
    standbyEnd = seg.endsAt;
    if (!film) music(!!s.full && !s.quiet);
    startFilm();
  }

  return {
    setNow,
    current: () => current,
    acknowledge(name) {
      if (current !== 'close') return;
      receipt.textContent = '♡　' + name + '　收進愛心牆了';
      receipt.hidden = false;
      clearTimeout(receiptTimer);
      receiptTimer = setTimeout(() => { receipt.hidden = true; },3500);
    },
    configureFilm(next) {
      if (!Number.isInteger(next.port)) return;
      const restart=config && next.revision!==config.revision;
      config=next;
      if (current==='outro' && (!next.enabled || restart)) finishFilm(true);
      if (film) film.volume=next.volume/100;
      else startFilm();
    },
    // 大腦重開、沒有節目在跑：把畫面收掉
    clear() {
      clearTimeout(paintTimer);
      clearTimeout(filmTimer);
      finishFilm(false);
      receipt.hidden = true;
      thanks();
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
      clearTimeout(paintTimer);
      if (changed) finishFilm(false);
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
      paintTimer = setTimeout(() => paint(seg), 500);
      setTimeout(() => { stinger.hidden = true; }, 1250);
    },
  };
}
