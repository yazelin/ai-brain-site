/* 「幫格莉奇換裝」App 的畫面。衣服清單、選擇、她那張頁面都在 js/glitch-closet.js。 */
import { loadItems, loadChoice, saveChoice, resolve, petUrl, mountPet } from './glitch-closet.js';

const ACTS = [
  ['揮手', (p) => p.lab.live.pose('wave', 3)],
  ['比耶', (p) => p.lab.live.pose('peace', 3)],
  ['拍手', (p) => p.lab.live.pose('clap', 3)],
  ['害羞', (p) => p.handle.emote('shy', 3500)],
  ['大笑', (p) => p.handle.emote('laugh', 3500)],
  ['被電到', (p) => p.handle.emote('error', 1500)],
];
const TAPS = [['shy', 3000], ['surprise', 2200], ['happy', 2500], ['excited', 3000]];

const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };
const link = (text, href) => el('a', { textContent: text, href, target: '_blank', rel: 'noopener' });

export function mountCloset(root, { homeHint = () => '' } = {}) {
  let items = null, choice = null, pet = null, live = null, isOpen = false, shown = '', taps = 0;
  const stage = el('div', { className: 'cl-stage' }), status = el('p', { className: 'cl-status', role: 'status' });
  const tap = el('button', { className: 'cl-tap', type: 'button' }); tap.setAttribute('aria-label', '點格莉奇一下');
  const views = el('div', { className: 'cl-views', role: 'group' }), wear = el('div', { className: 'cl-wear', role: 'group' }), acts = el('div', { className: 'cl-acts', role: 'group' }), hint = el('p', { className: 'cl-hint' });
  views.setAttribute('aria-label', '顯示方式'); wear.setAttribute('aria-label', '衣服'); acts.setAttribute('aria-label', '動作');
  stage.append(status, tap);
  root.replaceChildren(stage, el('div', { className: 'cl-side' }, el('h3', { textContent: '衣服' }), wear, el('h3', { textContent: '顯示方式' }), views, el('h3', { textContent: '請她做動作' }), acts, hint));

  const actBtns = ACTS.map(([name, run]) => { const b = el('button', { className: 'btn', type: 'button', textContent: name, disabled: true }); b.addEventListener('click', () => live && run(live)); acts.append(b); return b; });
  tap.addEventListener('click', () => { if (live) live.handle.emote(...TAPS[taps++ % TAPS.length]); });

  const pick = (part) => { choice = { ...choice, ...part }; const kept = saveChoice(choice); paint(); dress(); if (!kept) hint.textContent = '這個瀏覽器不給存設定，關掉網頁後會回到「跟著日期換」。'; };

  function card(id, name, note, thumb) {
    const b = el('button', { className: 'cl-card', type: 'button' });
    if (thumb) b.append(el('img', { src: thumb, alt: '', loading: 'lazy' }));
    b.append(el('span', {}, el('b', { textContent: name }), el('small', { textContent: note })));
    b.setAttribute('aria-pressed', String(choice.wear === id));
    b.addEventListener('click', () => pick({ wear: id }));
    return b;
  }
  function soonCard({ name, from }) {
    const text = el('span', {}, el('b', {}, name, el('i', { textContent: '準備中' })));
    if (from) text.append(el('small', {}, '來自', link(`《${from.work}》`, from.workUrl)), el('small', {}, '作者：', link(from.author, from.authorUrl)));
    return el('div', { className: 'cl-card soon' }, text);
  }
  function paint() {
    const had = root.contains(document.activeElement) ? document.activeElement.dataset.key : null;
    const today = resolve({ wear: 'auto', view: 'half' }, items), now = resolve(choice, items);
    const todayName = items.find((i) => !i.soon && i.outfit === today.outfit)?.name ?? (today.outfit === 'xmas' ? '聖誕裝' : '平常');
    const auto = card('auto', '跟著日期換', `今天穿${todayName}`); auto.dataset.key = 'auto';
    wear.replaceChildren(auto, ...items.map((i) => { const c = i.soon ? soonCard(i) : card(i.id, i.name, i.note, i.thumb); c.dataset.key = i.id; return c; }));
    views.replaceChildren(...[['half', '半身'], ['full', '全身']].map(([v, t]) => { const b = el('button', { className: 'btn', type: 'button', textContent: t }); b.dataset.key = v; b.setAttribute('aria-pressed', String(choice.view === v)); b.addEventListener('click', () => pick({ view: v })); return b; }));
    hint.textContent = choice.view === 'full' && now.view === 'half' ? '這套只有半身，換別套就能看全身。' : homeHint();
    if (had) root.querySelector(`[data-key="${had}"]`)?.focus();
  }
  function dress() {
    const url = petUrl(resolve(choice, items));
    if (url === shown && pet) return;
    shown = url; live = null; actBtns.forEach((b) => { b.disabled = true; });
    const old = pet, lost = () => { pet = null; live = null; shown = ''; actBtns.forEach((b) => { b.disabled = true; }); retry('她載不進來，可能是網路斷了，或這台裝置畫不出來。'); };
    if (old && !old.ok) old.remove();              // 還沒載好就又換：直接丟掉
    const prev = old?.ok ? old : old?.prev;        // 已經站在台上的那個，等新的好了再換下來
    status.textContent = '換衣服中…'; stage.classList.toggle('empty', !prev);
    const mine = (pet = mountPet(stage, url, { onLost: lost })); mine.prev = prev; mine.frame.classList.add('coming');
    mine.ready.then((p) => { mine.ok = true; mine.prev = null; prev?.remove(); mine.frame.classList.remove('coming'); stage.classList.remove('empty'); live = p; status.textContent = ''; actBtns.forEach((b) => { b.disabled = false; }); },
      () => { prev?.remove(); lost(); });
  }
  function retry(why) {
    const b = el('button', { className: 'btn', type: 'button', textContent: '再試一次' });
    b.addEventListener('click', () => { status.textContent = ''; show(); });
    stage.classList.add('empty'); status.replaceChildren(why, b);
  }
  async function show() {
    isOpen = true;
    try { items = await loadItems(); } catch { if (isOpen) retry('衣服清單載不進來，可能是網路斷了。'); return; }
    if (!isOpen) return;
    choice = loadChoice(items); paint(); dress();
  }
  function hide() { isOpen = false; pet?.prev?.remove(); pet?.remove(); pet = live = null; shown = ''; actBtns.forEach((b) => { b.disabled = true; }); }
  return { show, hide };
}
