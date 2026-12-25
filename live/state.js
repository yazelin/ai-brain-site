/* 直播頁的事件協定與狀態歸約。
   來源：glitch-vtuber 的 src/events.mjs（https://github.com/yazelin/glitch-vtuber），
   從 const LAYOUTS 那行起原樣複製，只換掉這段檔頭。跟 glitch2d/ 一樣把相依打包進
   repo，直播頁不必另外載 glitch-vtuber。
   同步方式：events.mjs 改了就把 const LAYOUTS 以下整段重新貼過來；本機有
   ../glitch-vtuber 時，node --test tests/test_live_state.mjs 會比對兩邊，
   漂掉就失敗。 */
const LAYOUTS = ['vn', 'choice', 'talk'];
const CHAT_MAX = 20;
const SEGMENT_NAMES = ['standby', 'open', 'chat', 'vn', 'mid', 'break', 'close', 'outro', 'fault'];
const FRAME_MAX = 4 * 1024 * 1024; // 一幀 base64 的上限（字元）；實測 960 寬畫質 50 約 4.3 萬、1280 寬畫質 60 約 8.5 萬

const isObj = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const isStr = (v) => typeof v === 'string';
const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
const STOP_WHAT = ['glitch', 'all'];

// 動作跟著觸發它的事件走。只有冷場沒有其他可依附的事件。
const ACTIONS = {
  action: ['yawn', 'look-around'],
  chat: ['wave'],
  owner_audio: ['listen'],
  say: ['head-tilt', 'startled', 'sad'],
  vn_choices: ['raise-hand'],
  vn_result: ['happy', 'surprised'],
};
const checks = {
  snapshot: (e) => isObj(e.state),
  action: (e) => isStr(e.id) && ACTIONS.action.includes(e.action),
  say: (e) => isStr(e.id) && isStr(e.text) && (e.replyTo === undefined
    || (isObj(e.replyTo) && isStr(e.replyTo.id) && isStr(e.replyTo.author) && isStr(e.replyTo.text))),
  owner_audio: (e) => isStr(e.id) && isStr(e.audio),
  vn_line: (e) => isStr(e.id) && isStr(e.text),
  vn_choices: (e) => isStr(e.id) && Array.isArray(e.options) && e.options.every((o) => isObj(o) && isNum(o.n) && isStr(o.text))
    && (e.hint === undefined || isStr(e.hint)),
  vn_votes: (e) => isStr(e.id) && isObj(e.counts),
  vn_result: (e) => isStr(e.id) && isNum(e.pick) && (e.by === 'viewers' || e.by === 'glitch')
    && isNum(e.votes) && typeof e.tie === 'boolean',
  phone: (e) => ['ringing', 'on', 'off'].includes(e.state) && (e.name === undefined || isStr(e.name)),
  chat: (e) => isStr(e.id) && isStr(e.author) && isStr(e.text),
  // 正在玩哪一部；title 空字串＝收掉
  now_playing: (e) => isStr(e.title) && ['author', 'url', 'cover', 'qr'].every((k) => e[k] === undefined || isStr(e[k])) && (e.intro === undefined || (Array.isArray(e.intro) && e.intro.every(isStr))),
  layout: (e) => LAYOUTS.includes(e.mode),
  // 節目流程走到哪一段（待機、開場、閒聊、帶看、中場、暫離、收尾、收播、故障）
  segment: (e) => SEGMENT_NAMES.includes(e.name)
    && (e.hearts === undefined || (e.name === 'outro' && Array.isArray(e.hearts)
      && e.hearts.every(h => isObj(h) && isStr(h.name) && h.name.length <= 64 && [1,2,3].includes(h.size)))) && (e.note === undefined || isStr(e.note)) && (e.endsAt === undefined || isNum(e.endsAt)),
  // what：'glitch' 只停她的聲音（作品配音降低音量播完）；沒有 what 停所有人聲；'all' 連背景音樂一起停（靜音）。
  stop: (e) => e.what === undefined || STOP_WHAT.includes(e.what),
  // 播放器播的背景音樂（src 為 null 表示停）與音效（播一次）。volume 是作品自己設的音量（0～1），直播頁拿它當基準再降低。
  vn_bgm: (e) => (e.src === null || (isStr(e.src) && e.src.length > 0)) && (e.loop === undefined || typeof e.loop === 'boolean')
    && (e.volume === undefined || (isNum(e.volume) && e.volume >= 0 && e.volume <= 1)),
  vn_sfx: (e) => isStr(e.src) && e.src.length > 0,
  status: (e) => typeof e.live === 'boolean',
  // 播放器分頁的即時畫面。screen 是開關（狀態裡只記尺寸）；vn_frame 是一幀 JPEG（base64），不進狀態。
  screen: (e) => typeof e.on === 'boolean' && (!e.on || (isNum(e.w) && e.w > 0 && isNum(e.h) && e.h > 0)),
  vn_frame: (e) => isStr(e.id) && isStr(e.data) && e.data.length > 0 && e.data.length <= FRAME_MAX
    && isNum(e.w) && e.w > 0 && isNum(e.h) && e.h > 0,
};

export function validateEvent(ev) {
  if (!isObj(ev)) return { ok: false, error: 'event must be an object' };
  const check = Object.prototype.hasOwnProperty.call(checks, ev.type) ? checks[ev.type] : null;
  if (!check) return { ok: false, error: `unknown event type: ${String(ev.type)}` };
  if (!check(ev) || (ev.action !== undefined && !ACTIONS[ev.type]?.includes(ev.action))) return { ok: false, error: `invalid ${ev.type} event` };
  return { ok: true };
}

export function emptyState() {
  return { live: false, layout: 'vn', vn: null, choices: null, chat: [], emote: null, screen: null, bgm: null, segment: null, now: null, phone: null };
}

export function applyEvent(state, ev) {
  switch (ev.type) {
    case 'snapshot':
      return { ...emptyState(), ...ev.state };
    case 'status':
      // 收播時背景音樂一起停
      return ev.live ? { ...state, live: true } : { ...state, live: false, bgm: null };
    case 'layout':
      return { ...state, layout: ev.mode };
    case 'segment':
      return { ...state, segment: { name: ev.name, note: ev.note, endsAt: ev.endsAt, ...(ev.hearts ? {hearts:ev.hearts} : {}) } };
    case 'now_playing':
      return { ...state, now: ev.title ? { title: ev.title, author: ev.author ?? '', url: ev.url ?? '', cover: ev.cover ?? '', qr: ev.qr ?? '', intro: ev.intro ?? [] } : null };
    case 'phone':
      return { ...state, phone: ev.state === 'off' ? null : { state: ev.state, name: ev.name ?? '' } };
    case 'say':
      return { ...state, emote: ev.emote ?? null };
    case 'vn_line':
      return { ...state, vn: { speaker: ev.speaker, text: ev.text, bg: ev.bg ?? null } };
    case 'vn_choices':
      // options 是空陣列表示投票結束、清掉選項框
      if (!ev.options.length) return { ...state, choices: null };
      return { ...state, choices: { id: ev.id, options: ev.options, endsAt: ev.endsAt, hint: ev.hint ?? '', counts: {}, result: null } };
    case 'vn_votes':
      if (!state.choices || state.choices.id !== ev.id) return state;
      return { ...state, choices: { ...state.choices, counts: { ...ev.counts }, mine: ev.mine ?? state.choices.mine } };
    case 'vn_result':
      if (!state.choices || state.choices.id !== ev.id) return state;
      return { ...state, choices: { ...state.choices, result: { pick: ev.pick, by: ev.by, votes: ev.votes, tie: ev.tie } } };
    case 'screen':
      return { ...state, screen: ev.on ? { w: ev.w, h: ev.h } : null };
    case 'vn_bgm':
      // 背景音樂進狀態：新連上的頁面從快照接著播
      return { ...state, bgm: ev.src ? { src: ev.src, loop: ev.loop !== false, volume: ev.volume ?? 1 } : null };
    case 'stop':
      return ev.what === 'all' ? { ...state, bgm: null } : state;
    case 'vn_frame':
      // 畫面幀太大，不進狀態快照；hub 另外記最新一幀給新連上的頁面。音效只播一次，也不進狀態。
    case 'vn_sfx':
      return state;
    case 'chat':
      return { ...state, chat: [...state.chat, { id: ev.id, author: ev.author, text: ev.text }].slice(-CHAT_MAX) };
    default:
      return state;
  }
}
