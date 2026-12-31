/* 幫格莉奇換裝：玩家的選擇、衣服清單（live/closet.json）、她那張頁面（live/pet.html）的網址。
   畫面在 js/glitch-closet-app.js，首頁右下角在 index.html 的 mountHomePet。 */
import { petOutfit } from '../live/lab-pet.js';

const KEY = 'glos-closet';
/* cw、ch＝畫布大小，x、y、w、h＝要露出來的那一塊。她站在 x 1031；高度超過 1300 才會載下半身。
   home：貼著畫面右緣，半身的右手本來就切在 1280；左邊留給往外打開的手。
   cape：聖騎士的披風拖到地上，全身要拉遠。scene：騎士宣誓的聖堂鏡頭，lab.js 固定畫在左上角 1280×720。 */
export const FRAME = {
  home: { half: { cw: 1280, ch: 720, x: 544, y: 150, w: 736, h: 570 }, full: { cw: 1500, ch: 1900, x: 560, y: 120, w: 800, h: 1690 }, cape: { cw: 1760, ch: 2120, x: 321, y: 120, w: 1420, h: 1980 } },
  closet: { half: { cw: 1500, ch: 900, x: 591, y: 110, w: 880, h: 790 }, full: { cw: 1500, ch: 1900, x: 591, y: 110, w: 880, h: 1700 }, cape: { cw: 1760, ch: 2120, x: 321, y: 110, w: 1420, h: 1990 } },
  scene: { x: 0, y: 0, w: 1280, h: 720 },
};

const ready = (items, id) => items.find((i) => i.id === id);

export function parseChoice(raw, items) {
  let v = null;
  try { v = JSON.parse(raw); } catch { /* 存壞了就當沒選過 */ }
  return { wear: ready(items, v?.wear) ? v.wear : 'auto', view: v?.view === 'full' ? 'full' : 'half' };
}

export function resolve(choice, items, now = new Date()) {
  const item = ready(items, choice.wear);
  const outfit = item ? item.outfit : petOutfit(now);
  const full = (item ?? items.find((i) => i.outfit === outfit && !i.cos))?.full;   // 聖誕裝沒畫下半身
  return { outfit, cos: item?.cos ?? '', view: choice.view === 'full' && full ? 'full' : 'half' };
}

export const petUrl = ({ outfit, cos, view }, { edge = false } = {}) => `live/pet.html?outfit=${outfit}${cos ? `&cos=${cos}` : ''}&view=${view}${edge ? '&edge=1' : ''}`;

let list;
export const loadItems = () => (list ??= fetch('live/closet.json').then((r) => { if (!r.ok) throw Error(`HTTP ${r.status}`); return r.json(); }).then((d) => d.items)
  .catch((e) => { list = null; throw e; }));

let memo = null;                                   // 瀏覽器不給存（無痕、封鎖）時，至少這次開著的期間記得
export function loadChoice(items) {
  let raw = memo;
  try { raw = localStorage.getItem(KEY) ?? memo; } catch { /* 用 memo */ }
  return parseChoice(raw, items);
}
export function saveChoice(choice) {
  memo = JSON.stringify(choice);
  try { localStorage.setItem(KEY, memo); return true; } catch { return false; }
}

/* 把她那張頁面放進 host。ready 給 { handle, lab }；載不進來、逾時、離線時拿到的不是這張頁面，都算失敗。
   remove() 之後 ready 不會再有結果，連點好幾套時舊的不會蓋掉新的。 */
export function mountPet(host, url, { onLost, timeout = 45000 } = {}) {
  const frame = document.createElement('iframe');
  let gone = false, timer = 0;
  frame.title = '格莉奇'; frame.tabIndex = -1; frame.setAttribute('aria-hidden', 'true');
  frame.className = 'pet-frame'; frame.allow = 'autoplay';
  const remove = () => { gone = true; clearTimeout(timer); frame.remove(); };
  const ready = new Promise((ok, fail) => {
    const lose = (why) => { if (gone) return; remove(); fail(Error(why)); };
    timer = setTimeout(lose, timeout, '逾時');
    frame.addEventListener('load', () => {
      const win = frame.contentWindow;
      if (gone) return;
      let hers = false;
      try { hers = !!win.isPetPage; } catch { /* 斷線時瀏覽器放的錯誤頁讀不到 */ }
      if (!hers) return lose('拿到的不是格莉奇那張頁面');
      const done = () => { if (gone) return; clearTimeout(timer); win.addEventListener('pet-failed', () => { if (!gone) { remove(); onLost?.(); } }); ok({ handle: win.petHandle, lab: win.LAB, win }); };
      if (win.petState === 'pet-ready') return done();
      if (win.petState === 'pet-failed') return lose('載入失敗');
      win.addEventListener('pet-ready', done, { once: true });
      win.addEventListener('pet-failed', () => lose('載入失敗'), { once: true });
    });
  });
  frame.src = url; host.append(frame);
  return { frame, ready, remove };
}
