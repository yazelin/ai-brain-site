import { createMVPlayer } from './mv.js';
import { createStageMotion } from './motion.js';
/* 直播頁的舞台：連上中繼收事件，套進 state.js 的歸約後重畫，聲音依序播。
   事件協定與 state 形狀見 state.js（從 glitch-vtuber 複製）。
   頂層只放純函式與常數，DOM 的部分在 startStage() 裡，node 測試才能直接 import。 */
import { applyEvent, emptyState, validateEvent } from './state.js';
import { createShow } from './show/show.js';

export const DEFAULT_RELAY = 'ws://127.0.0.1:8787';
/* 公開站要連的正式中繼。還沒有，所以是 null：公開站不開任何連線，只顯示等待畫面。 */
export const PROD_RELAY = null;

const LOCAL_HOSTS = new Set(['localhost', '127.0.0.1', '[::1]']);

/* 決定要連哪個中繼。公開站上的 ?relay= 一律不理（不然一條連結就能讓別人的中繼
   在格莉奇的頁面上冒用她的字幕與聲音），只用 PROD_RELAY；頁面開在本機時才看
   ?relay=，而且只放行本機的 ws:／wss:，其他退回 DEFAULT_RELAY。 */
export function resolveRelay(pageHref, relayParam) {
  let page;
  try { page = new URL(pageHref); } catch { return PROD_RELAY; }
  if (!LOCAL_HOSTS.has(page.hostname)) return PROD_RELAY;
  if (!relayParam) return DEFAULT_RELAY;
  try {
    const r = new URL(relayParam);
    if ((r.protocol === 'ws:' || r.protocol === 'wss:') && LOCAL_HOSTS.has(r.hostname)) return relayParam;
  } catch {}
  return DEFAULT_RELAY;
}
export const WAITING_TEXT = '格莉奇還沒開播';
/* 還沒有直播錄影。第一場會帶大家看這部，先連到 Larch 市集的作品頁；
   第一場錄影上了 YouTube 就換成錄影網址。 */
export const LAST_SHOW = Object.freeze({
  label: '她要帶大家看的作品：《格莉奇與黑洞先生》',
  url: 'https://larch.ink/play/market/a2a10427-7326-4a86-b806-c2476fc1c22a',
});

/* 聲音網址（背景音樂、音效）只放行 http(s) 與站內相對路徑。 */
export function safeMediaUrl(url) {
  if (typeof url !== 'string' || !url) return null;
  try {
    const u = new URL(url, 'https://example.invalid/');
    return u.protocol === 'https:' || u.protocol === 'http:' ? url : null;
  } catch { return null; }
}

/* 背景音樂與作品配音在別人講話時降到的音量（亞澤 11-27：講話時降到 0.3，講完 0.5 秒內回到 1）。 */
export const DUCK_LEVEL = 0.3;

/* 背景音樂的音量閘：talking（她或亞澤的聲音正在播）時在 attackMs 內降到 level，
   停下來先等 holdMs（句子之間的短空檔不要忽大忽小），再在 releaseMs 內回到 1。
   update(talking, now) 回這一刻的倍數，頁面每 50 毫秒呼叫一次，乘上作品自己設的音量。
   預設 50＋350 毫秒，加上一次輪詢最多 50 毫秒，講完 0.45 秒內回到 1。 */
export function createDucker({ level = DUCK_LEVEL, attackMs = 150, holdMs = 50, releaseMs = 350 } = {}) {
  let gain = 1;
  let last = null;
  let quietSince = null;
  return {
    update(talking, now) {
      const dt = last == null ? 0 : Math.max(0, now - last);
      last = now;
      if (talking) {
        quietSince = null;
        gain = Math.max(level, gain - ((1 - level) * dt) / attackMs);
      } else {
        if (quietSince == null) quietSince = now - dt; // 上一次輪詢之後的某一刻停的，從上一次算起
        const ramp = Math.min(dt, now - quietSince - holdMs);
        if (ramp > 0) gain = Math.min(1, gain + ((1 - level) * ramp) / releaseMs);
      }
      return gain;
    },
    get gain() { return gain; },
  };
}

/* 亞澤按住講話（stop what:'glitch'）到他的錄音播完：這段時間背景音樂也降低。
   錄音沒來（誤按取消、逾時）就 timeoutMs 後自己放開，跟大腦按住講話的 30 秒逾時一樣。
   ownerDone(startedAt) 只認按下之後才開始播的錄音，按下前就在播的那段播完不算。 */
export const OWNER_HOLD_MS = 30000;
export function createOwnerHold({ timeoutMs = OWNER_HOLD_MS } = {}) {
  let since = null;
  return {
    start(now) { since = now; },
    ownerDone(startedAt) { if (since != null && startedAt >= since) since = null; },
    clear() { since = null; },
    active(now) {
      if (since == null) return false;
      if (now - since >= timeoutMs) { since = null; return false; }
      return true;
    },
  };
}

/* stop what:'glitch'（亞澤按住講話、他的錄音插隊）：排隊中她的句子丟掉，作品台詞與亞澤的錄音留著。 */
export function keepAfterGlitchStop(queue) {
  return queue.filter((job) => job.type !== 'say');
}

/* 把 state 換算成畫面要的資料。now 是 epoch 毫秒，用來算選項還剩幾秒。
   等待畫面只看有沒有連上中繼（connected）：大腦一開就送聊天版面，沒開播也看得到她；
   ON AIR 跟 state.live（控制台的開播、下播）走。 */
export function viewModel(state, now, { connected = false } = {}) {
  const c = state.choices;
  let choices = null;
  if (c) {
    const counts = c.counts || {};
    const r = c.result || null;
    const options = c.options.map((o) => ({
      n: o.n, text: o.text, votes: Number(counts[o.n]) || 0,
      state: r ? (o.n === r.pick ? 'win' : 'lose') : null,
      mine: o.n === c.mine,
    }));
    const total = options.reduce((sum, o) => sum + o.votes, 0);
    const secondsLeft = Number.isFinite(c.endsAt) ? Math.max(0, Math.ceil((c.endsAt - now) / 1000)) : null;
    const label = !r ? null
      : r.by === 'viewers' ? `觀眾選的，${r.votes} 票`
      : r.tie ? '同票，格莉奇選的' : '沒人投，格莉奇選的';
    choices = { id: c.id, options, total, secondsLeft, hint: c.hint || '', label, decided: !!r };
  }
  return {
    waiting: !connected,
    onAir: !!state.live,
    layout: state.layout || 'vn',
    vn: state.vn,
    choices,
    chat: state.chat || [],
    emote: state.emote ?? null,
    bgm: state.bgm && safeMediaUrl(state.bgm.src)
      ? { src: state.bgm.src, loop: state.bgm.loop !== false, volume: Number.isFinite(state.bgm.volume) ? Math.min(1, Math.max(0, state.bgm.volume)) : 1 }
      : null,
  };
}

/* 背景圖只放行 http(s)、站內相對路徑與 data:image。 */
export function safeImageUrl(url) {
  if (typeof url !== 'string' || !url) return null;
  if (/^data:image\//i.test(url)) return url;
  try {
    const u = new URL(url, 'https://example.invalid/');
    return u.protocol === 'https:' || u.protocol === 'http:' ? url : null;
  } catch { return null; }
}

/* 作品區要不要顯示播放器的真實畫面：大腦宣告 screen on、連線還在、而且這次連線已經畫出一幀。
   任何一項不成立（大腦還沒開、擷取失敗、斷線重連中）就退回自己重畫背景、講者與台詞。 */
export function useRealScreen({ state, connected, hasFrame }) {
  return !!(connected && state && state.screen && hasFrame);
}

/* 收畫面幀：一次只畫一幀，畫的時候又來的幀只留最新一張，被蓋掉的立刻回 ack（丟舊幀，不排隊）。
   show(frame) 回 promise，畫完（或失敗）才回這幀的 ack，hub 收到 ack 才送下一幀，這樣頁面忙不過來時
   上游也會跟著少送。 */
export function createFrameSink({ show, ack }) {
  let busy = false;
  let pending = null;
  let dropped = 0;
  async function run(frame) {
    busy = true;
    try { await show(frame); } catch {}
    ack(frame.id);
    busy = false;
    if (pending) {
      const next = pending;
      pending = null;
      run(next);
    }
  }
  return {
    push(frame) {
      if (!busy) { run(frame); return; }
      if (pending) { dropped += 1; ack(pending.id); }
      pending = frame;
    },
    /* 斷線或 screen off：待畫的那幀不畫了 */
    reset() {
      if (pending) { ack(pending.id); pending = null; }
    },
    get busy() { return busy; },
    get pending() { return pending; },
    get dropped() { return dropped; },
  };
}

/* ───────────── 以下是瀏覽器端 ───────────── */

export function replyLabel({ author, text }) {
  const chars = Array.from(text.replace(/\s+/g, ' ').trim());
  const preview = chars.length > 48 ? chars.slice(0, 48).join('') + '…' : chars.join('');
  return `回覆 ${author}：${preview}`;
}

export function startStage({ doc = document, href = location.href, mountPet } = {}) {
  const params = new URL(href).searchParams;
  const $ = (id) => doc.getElementById(id);
  const root = doc.documentElement;
  const broadcast = params.get('broadcast') === '1';
  const relay = resolveRelay(href, params.get('relay'));
  root.classList.toggle('broadcast', broadcast);

  let state = emptyState();
  let connected = false;
  let evFresh = null;
  let socket = null;
  if (broadcast) doc.addEventListener('lab-move', ({ detail }) => {
    if (socket?.readyState === 1) socket.send(JSON.stringify({ type: 'move_ack', ...detail }));
  });
  let hasFrame = false;            // 這次連線畫出過播放器畫面沒有
  let audioOn = broadcast;         // 錄影的 Chrome 開了 autoplay，觀眾要先按「進場」
  let pet = null;
  let wasLive = false;
  let pendingAction = null;
  const motion = createStageMotion(() => pet);
  const playAction = (action) => {
    if (pet) motion.play(action);
    else pendingAction = { action, at: Date.now() };
  };
  const stopAction = () => {
    pendingAction = null;
    motion.stop();
  };
  const stopIdleAction = () => {
    const action = motion.active ?? pendingAction?.action;
    if (action === 'yawn' || action === 'look-around') stopAction();
  };

  // ── 形象 ──
  const petBox = $('pet');
  // 直播頁一律用半身 bust 取景：右下角的格子只放頭到腰，裁切與放大交給 index.html 的 CSS。
  const petView = 'bust';
  if (mountPet) {
    mountPet($('pet-canvas'), { view: petView, onError: (e) => console.warn('直播頁：形象載入失敗', e) })
      .then((handle) => {
        if (!handle) return;
        pet = handle;
        window.petRig = handle;    // 主控台可以直接 petRig.gaze(-0.6, 0.2) 試
        handle.onemote = (id) => petBox.classList.toggle('glitching', id === 'error');
        handle.canvas.hidden = false;
        petBox.classList.add('rigged');
        if (pendingAction && Date.now() - pendingAction.at < 1000) playAction(pendingAction.action);
        pendingAction = null;
      })
      .catch((e) => console.warn('直播頁：形象載入失敗', e));
  }

  // ── 聲音：照收到的順序一則一則播；stop 全清，stop what:'glitch' 只停她的 ──
  const queue = [];
  let generation = 0;
  let running = false;
  let current = null;              // 正在播的 <audio>
  let currentDetach = null;        // 把正在播的作品台詞放開：不停、降低音量播完，排隊接著走
  let playing = null;              // 正在播的那則的種類（say、vn_line、owner_audio）
  let talking = false;             // 她或亞澤的聲音正在播：背景音樂要降低
  const ownerHold = createOwnerHold(); // 亞澤按住講話到錄音播完：背景音樂也降低
  const ducked = () => talking || ownerHold.active(Date.now());
  const lingering = new Set();     // 被放開、降低音量播完的作品台詞
  const sfxPlaying = new Set();
  let subtitleTimer = 0;

  let activeReplyId = null;
  let renderedChat = null;
  const chatList = $('chat-list');

  const highlightReply = (scroll = false) => {
    for (const row of chatList.children) {
      const match = row.dataset.chatId === activeReplyId;
      row.classList.toggle('replying', match);
      if (match && scroll) row.scrollIntoView({ block: 'nearest', container: 'nearest' });
    }
  };
  const showReply = (replyTo) => {
    const label = $('subtitle-reply');
    label.hidden = !replyTo;
    label.textContent = replyTo ? replyLabel(replyTo) : '';
    const id = replyTo?.id ?? null;
    if (activeReplyId === id) return;
    activeReplyId = id;
    highlightReply(true);
  };

  const showSubtitle = (text, replyTo = null) => {
    clearTimeout(subtitleTimer);
    showReply(replyTo);
    $('subtitle-text').textContent = text;
    $('subtitle').classList.toggle('on', !!text);
  };
  const fadeSubtitle = (ms) => {
    clearTimeout(subtitleTimer);
    subtitleTimer = setTimeout(() => showSubtitle(''), ms);
  };

  const playPlain = (url, duration, gen) => new Promise((resolve) => {
    if (!url || !audioOn || gen !== generation) return resolve();
    const a = new Audio(url);
    current = a;
    let settled = false;
    const release = () => { if (current === a) { current = null; currentDetach = null; } };
    const done = () => {
      lingering.delete(a);
      if (settled) return;
      settled = true;
      clearTimeout(guard);
      release();
      resolve();
    };
    // 逾時保險照留：放開之後也會在時間到時停掉
    const guard = setTimeout(() => { a.pause(); done(); }, (Number(duration) || 10) * 1000 + 4000);
    currentDetach = () => {
      release();
      if (settled) return;
      settled = true;
      a.volume = DUCK_LEVEL;
      lingering.add(a);
      resolve();
    };
    a.addEventListener('ended', done);
    a.addEventListener('error', done);
    a.addEventListener('pause', done);
    a.play().catch(done);
  });

  // say 走 pet.speak() 才有嘴型。handle 沒有「播完」的 promise，用 onvoice 等它停。
  const playSay = (url, duration, gen) => {
    if (!pet) return playPlain(url, duration, gen);
    if (!url || !audioOn || gen !== generation) return Promise.resolve();
    return new Promise((resolve) => {
      let started = false;
      const done = () => { clearTimeout(guard); pet.onvoice = null; resolve(); };
      const guard = setTimeout(() => { pet.stopSpeaking(); done(); }, (Number(duration) || 10) * 1000 + 4000);
      pet.onvoice = (s) => {
        if (s === 'playing') started = true;
        else if (started || s === 'error') done();
      };
      pet.speak(url).catch(done);
    });
  };

  let cueRun = false;
  async function pump() {
    if (running) return;
    running = true;
    while (queue.length) {
      const gen = generation;
      const job = queue.shift();
      playing = job.type;
      if (job.type === 'say') root.dataset.saying = '1';
      talking = job.type !== 'vn_line' && !!job.audio && audioOn;
      // 新的作品台詞上來：上一句降低音量還沒播完的停掉，不疊在一起
      if (job.type === 'vn_line') stopLingering();
      if (job.type === 'say') {
        showSubtitle(job.narrate ? '' : job.text, job.replyTo);   // 唸作品台詞：字已經在作品畫面上
        if (job.action) playAction(job.action);
        else stopIdleAction();
        // 橋段：這句自帶帽子、表情、道具；同一段的下一句沒帶 cue，就延續前一句的表情
        const follow = !job.cue && !job.replyTo && cueRun && root.dataset.layout === 'talk';
        const cued = job.cue ? pet?.cue?.(job.cue, job.who, job.board) : follow && pet?.cueFollow?.(job.duration);
        cueRun = !!cued;
        // 她自己的話才更新底色；唸作品台詞不動它
        if (!job.narrate) pet?.rest?.(job.rest?.face ?? null, (job.rest?.ms ?? 0) + (Number(job.duration) || 0) * 1000);
        if (pet && !motion.active && !cued) {
          pet.emote(job.emote ?? null);
          if (job.pose) pet.strike?.(job.pose, job.duration);
          // 大腦送的 gaze 是 {x, y}；亞澤的回覆不帶 gaze，就看鏡頭。
          if (job.replyTo && root.dataset.stage === 'lab') pet.gaze(-0.6, 0.2);
          else if (job.gaze && Number.isFinite(job.gaze.x)) pet.gaze(job.gaze.x, job.gaze.y);
          else pet.gaze(0, 0);
        }
        try { await playSay(job.audio, job.duration, gen); }
        finally { delete root.dataset.saying; }
        if (gen === generation) fadeSubtitle(audioOn && job.audio ? 1500 : Math.max(1500, (job.duration || 3) * 1000));
      } else {
        showReply(null);
        if (job.action) playAction(job.action);
        else stopIdleAction();
        const startedAt = Date.now();
        await playPlain(job.audio, job.duration, gen);
        if (job.type === 'owner_audio') ownerHold.ownerDone(startedAt);
      }
      playing = null;
      talking = false;
    }
    running = false;
  }

  function stopLingering() {
    for (const a of [...lingering]) a.pause();
    lingering.clear();
  }

  // 停所有人聲（她、作品配音、亞澤的錄音）；背景音樂另外看 state.bgm
  function stopAll() {
    generation++;
    queue.length = 0;
    if (current) { current.pause(); current = null; }
    currentDetach = null;
    ownerHold.clear();
    stopLingering();
    if (pet) pet.stopSpeaking();
    showSubtitle('');
    stopAction();
  }

  // 只停她的聲音：作品正在播的台詞降到 0.3 播完，亞澤的錄音照播
  function stopGlitch() {
    ownerHold.start(Date.now());
    showReply(null);
    stopAction();
    const keep = keepAfterGlitchStop(queue);
    queue.length = 0;
    queue.push(...keep);
    if (playing === 'say') {
      generation++;                // 這則的字幕不再淡出計時
      if (pet) pet.stopSpeaking();
      if (current) current.pause();
      showSubtitle('');
    } else if (playing === 'vn_line' && currentDetach) {
      currentDetach();
    }
  }

  // GNN 格莉奇新聞台（亞澤 12-23）：先放片頭音樂再進新聞，播報時墊很小聲的襯底，收播淡出
  let newsBed = null, newsSting = null;
  function newsShow(ev) {
    if (!ev.on) {
      if (root.dataset.news) { delete root.dataset.news; delete root.dataset.manualLayout; }
      const bed = newsBed; newsBed = null; newsSting?.pause(); newsSting = null;
      if (bed) { const t = setInterval(() => { bed.volume = Math.max(0, bed.volume - 0.02); if (!bed.volume) { bed.pause(); clearInterval(t); } }, 60); }
      return;
    }
    root.dataset.news = '1'; root.dataset.manualLayout = 'news';
    window.LAB?.live?.news?.(ev.h, ev.s, ev.k, ev.icon);
    if (!audioOn || newsBed) return;
    newsBed = new Audio(new URL('./show/news_bed.mp3', import.meta.url).href); newsBed.loop = true; newsBed.volume = 0.16;
    const bed = newsBed, roll = () => { if (newsBed === bed) bed.play().catch(() => {}); };
    if (!ev.sting) return roll();
    newsSting = new Audio(new URL('./show/news_sting.mp3', import.meta.url).href); newsSting.volume = 0.8;
    newsSting.addEventListener('ended', roll); newsSting.play().catch(roll);
  }

  function stopSfx() {
    for (const a of sfxPlaying) a.pause();
    sfxPlaying.clear();
  }

  function playSfx(src) {
    const url = safeMediaUrl(src);
    if (!url || !audioOn) return;
    const a = new Audio(url);
    sfxPlaying.add(a);
    const done = () => sfxPlaying.delete(a);
    a.addEventListener('ended', done);
    a.addEventListener('error', done);
    a.addEventListener('pause', done);
    a.play().catch(done);
  }

  // ── 背景音樂：照 state.bgm 一直播；她或亞澤的聲音在播時降低 ──
  const mvDucker = createDucker({level:0.18});
  let lastMV;
  const mv = broadcast && relay && root.dataset.stage === 'lab' ? createMVPlayer(doc, status => {
    if (socket?.readyState === 1 && lastMV !== status) {
      lastMV = status;
      socket.send(JSON.stringify({type:'mv_status',state:status}));
    }
  }, () => mvDucker.update(ducked() || !!window.LAB?.live?.effectActive?.(), Date.now())) : null;
  const ducker = createDucker();
  let bgmEl = null;
  let bgmBase = 1;
  let duckTimer = 0;
  function syncBgm() {
    const want = audioOn && !mv?.active() ? viewModel(state, Date.now()).bgm : null;
    if (!want) {
      if (bgmEl) { bgmEl.pause(); bgmEl = null; }
      clearInterval(duckTimer);
      duckTimer = 0;
      return;
    }
    bgmBase = want.volume;
    if (!bgmEl || bgmEl.dataset.src !== want.src) {
      if (bgmEl) bgmEl.pause();
      const a = new Audio(want.src);
      a.dataset.src = want.src;
      bgmEl = a;
      a.volume = bgmBase * ducker.update(ducked(), Date.now());
      a.play().catch((e) => console.warn('直播頁：背景音樂播不出來', e));
    }
    bgmEl.loop = want.loop;
    if (!duckTimer) {
      duckTimer = setInterval(() => {
        if (bgmEl) bgmEl.volume = Math.min(1, bgmBase * ducker.update(ducked(), Date.now()));
      }, 50);
    }
  }

  // ── 播放器的真實畫面：先在畫面外解碼，再一次畫到 canvas，換幀不會閃 ──
  const screenCanvas = $('vn-screen');
  const screenCtx = screenCanvas && screenCanvas.getContext('2d');
  // 顯示卡程序中途重開時，這張畫布的內容會一起不見；遊戲停在同一幕就不會再送新影格，所以自己把最後一格補回去
  let lastFrame = null;
  screenCanvas?.addEventListener('contextrestored', () => { if (lastFrame && state.screen) screenCtx.drawImage(lastFrame, 0, 0, screenCanvas.width, screenCanvas.height); });
  const sink = createFrameSink({
    async show(f) {
      if (!state.screen || !screenCtx) return;
      const img = new Image();
      img.src = 'data:image/jpeg;base64,' + f.data;
      await img.decode();
      if (!state.screen) return;   // 解碼途中畫面被關掉
      if (screenCanvas.width !== f.w || screenCanvas.height !== f.h) {
        screenCanvas.width = f.w;
        screenCanvas.height = f.h;
      }
      screenCtx.drawImage(img, 0, 0, f.w, f.h);
      lastFrame = img;
      if (!hasFrame) { hasFrame = true; render(); }
    },
    ack: (id) => ackFrame(id),
  });
  function ackFrame(id) {
    if (socket && socket.readyState === 1) socket.send(JSON.stringify({ type: 'frame_ack', id }));
  }
  const dropScreen = () => {
    sink.reset();
    hasFrame = false;
    lastFrame = null;
  };

  // ── 畫面 ──
  let countdown = 0;
  function render() {
    const v = viewModel(state, Date.now(), { connected });
    root.dataset.layout = v.layout;
    mv?.sync(connected && v.layout === 'talk' && !['standby','outro','fault','break','vn','chat'].includes(state.segment?.name));
    root.classList.toggle('real-screen', useRealScreen({ state, connected, hasFrame }));
    root.classList.toggle('waiting', v.waiting);
    root.classList.toggle('on-air', v.onAir);
    $('waiting').hidden = !v.waiting;

    const vn = v.vn;
    const bg = safeImageUrl(vn && vn.bg);
    $('vn-bg').style.backgroundImage = bg ? `url(${JSON.stringify(bg)})` : '';
    $('vn-bg').classList.toggle('empty', !bg);
    $('vn-box').hidden = !vn;
    $('vn-speaker').textContent = vn && vn.speaker ? vn.speaker : '';
    $('vn-speaker').hidden = !(vn && vn.speaker);
    $('vn-box').classList.toggle('narration', !!vn && !vn.speaker);
    $('vn-text').textContent = vn ? vn.text : '';

    const box = $('choices');
    box.hidden = !v.choices;
    clearInterval(countdown);
    if (v.choices) {
      $('choice-hint').textContent = v.choices.hint;
      $('choice-hint').hidden = !v.choices.hint;
      box.classList.toggle('decided', v.choices.decided);
      const list = $('choice-list');
      // 同一輪投票（id 與選項都沒變）沿用既有的 li，只更新寬度與樣式，CSS transition 才播得出來；換一輪才重建。
      const key = `${v.choices.id}|${v.choices.options.map((o) => `${o.n}:${o.text}`).join('|')}`;
      if (list.dataset.key !== key) {
        list.dataset.key = key;
        list.replaceChildren(...v.choices.options.map((o) => {
          const li = doc.createElement('li');
          li.dataset.n = String(o.n);
          const n = doc.createElement('b'); n.className = 'n'; n.textContent = String(o.n);
          const t = doc.createElement('span'); t.className = 't'; t.textContent = o.text;
          const c = doc.createElement('span'); c.className = 'c';
          const m = doc.createElement('em'); m.className = 'm'; m.textContent = '格莉奇想選'; m.hidden = true;
          li.append(n, t, m, c);
          li.style.setProperty('--share', '0');
          return li;
        }));
      }
      v.choices.options.forEach((o, i) => {
        const li = list.children[i];
        li.style.setProperty('--share', String(v.choices.total ? o.votes / v.choices.total : 0));
        if (o.state) li.dataset.state = o.state; else delete li.dataset.state;
        li.querySelector('.m').hidden = !o.mine;
        li.querySelector('.c').textContent = `${o.votes} 票`;
      });
      const tick = () => {
        const cv = viewModel(state, Date.now()).choices;
        const left = cv?.secondsLeft;
        $('choice-timer').textContent = cv?.label ? cv.label : left == null ? '' : left > 0 ? `剩 ${left} 秒` : '投票結束';
      };
      tick();
      countdown = setInterval(tick, 500);
    }

    if (renderedChat !== v.chat) {
      renderedChat = v.chat;
      // 保留既有節點，收到新留言時目前的亮起效果不會重播。
      const rows = new Map([...chatList.children].map((row) => [row.dataset.chatId, row]));
      const newest = [...v.chat].reverse();
      for (const row of rows.values()) if (!newest.some((m) => m.id === row.dataset.chatId)) row.remove();
      let before = chatList.firstChild;
      for (const m of newest) {
        const li = rows.get(m.id) ?? doc.createElement('li');
        li.dataset.chatId = m.id;
        if (evFresh === m.id) li.dataset.fresh = '1';
        if (!rows.has(m.id)) {
          const a = doc.createElement('b'); a.textContent = m.author;
          const t = doc.createElement('span'); t.textContent = m.text;
          li.append(a, t);
        }
        if (li !== before) chatList.insertBefore(li, before);
        before = li.nextSibling;
      }
      if (!activeReplyId) chatList.scrollTop = 0;
      highlightReply();
      $('chat-empty').hidden = v.chat.length > 0;
    }
  }

  const show = createShow(doc);

  // 直播中打電話給亞澤：右上角一張電話牌，撥號中會晃，接通後計時
  let phoneCard = null, phoneTimer = null;
  function showPhone(p) {
    clearInterval(phoneTimer); phoneCard?.remove(); phoneCard = null;
    if (!p) return;
    phoneCard = doc.createElement('div');
    phoneCard.className = `phone-card ${p.state}`;
    phoneCard.style.cssText = 'position:fixed;left:50%;top:18px;transform:translateX(-50%);z-index:60;display:flex;align-items:center;gap:14px;padding:12px 26px;border-radius:99px;background:rgba(6,12,28,.88);border:2px solid #7cf3c0;box-shadow:0 0 24px rgba(124,243,192,.45);color:#eafcff;font:700 24px/1.2 system-ui,"Noto Sans TC",sans-serif;white-space:nowrap';
    const dot = doc.createElement('i'), text = doc.createElement('span');
    dot.style.cssText = `width:14px;height:14px;border-radius:50%;background:${p.state === 'on' ? '#7cf3c0' : '#ffd166'}`;
    dot.animate?.([{ opacity: 1 }, { opacity: 0.25 }, { opacity: 1 }], { duration: p.state === 'on' ? 1600 : 700, iterations: Infinity });
    phoneCard.append(dot, text); doc.body.append(phoneCard);
    const t0 = Date.now();
    const tick = () => { const s = Math.floor((Date.now() - t0) / 1000); text.textContent = p.state === 'on' ? `和${p.name}通話中 ${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}` : `正在打給${p.name}`; };
    tick(); phoneTimer = setInterval(tick, 1000);
  }

  function handle(ev) {
    if (!validateEvent(ev).ok) return console.warn('直播頁：略過看不懂的事件', ev);
    if (ev.type === 'vn_frame') {
      // 幀不進 state、也不用整頁重畫；screen 還沒開（或已經關掉）時直接回 ack 丟掉
      if (state.screen) sink.push(ev); else ackFrame(ev.id);
      return;
    }
    evFresh = ev.type === 'chat' ? ev.id : null;
    state = applyEvent(state, ev);
    if (!state.screen) dropScreen();
    if (ev.type === 'snapshot' && !state.segment && show.current()) show.clear();
    if (ev.type === 'segment' || ev.type === 'snapshot') show.apply(state.segment);
    if (ev.type === 'now_playing' || ev.type === 'snapshot') show.setNow?.(state.now);
    if (ev.type === 'phone' || ev.type === 'snapshot') showPhone(state.phone);
    switch (ev.type) {
      case 'snapshot':
        // 剛連上或重連：畫面照快照，不補播之前的聲音和動作。
        showReply(null);
        stopAction();
        chatList.replaceChildren();
        renderedChat = null;
        break;
      case 'say':
        queue.push(ev);
        pump();
        break;
      case 'vn_line':
      case 'owner_audio':
        if (ev.audio) { queue.push(ev); pump(); }
        break;
      case 'chat':
        if (ev.thanks === true) show.acknowledge(ev.author);
        if (ev.action) playAction(ev.action);
        break;
      case 'action':
        if (ev.action) playAction(ev.action);
        break;
      case 'vn_choices':
      case 'vn_result':
        if (ev.action && state.choices?.id === ev.id) playAction(ev.action);
        break;
      case 'stop':
        if (ev.what === 'glitch') stopGlitch();
        else {
          stopAll();
          if (ev.what === 'all') stopSfx();
        }
        break;
      case 'vn_sfx':
        playSfx(ev.src);
        break;
    }
    syncBgm();
    if (state.live && !wasLive && ev.type === 'status') playAction('wave');
    wasLive = state.live;
    render();
  }

  // ── 連線：斷了就退避重連，重連時中繼會先送快照 ──
  const LOST_MS = 8000;
  let lost;
  let lostArmed = false;
  let delay = 1000;
  const setConn = (s) => {
    $('conn').dataset.state = s;
    const host = relay ? new URL(relay).host : '';
    $('conn').textContent = { connecting: '連線中', open: `已連上 ${host}`, retry: '重新連線中', off: '沒有連線' }[s];
  };
  function connect() {
    setConn(delay > 1000 ? 'retry' : 'connecting');
    let ws;
    try { ws = new WebSocket(relay); } catch { return retry(); }
    socket = ws;
    ws.onopen = () => {
      if (broadcast && root.dataset.stage === 'lab') ws.send(JSON.stringify({ type: 'move_ready' }));
      clearTimeout(lost); lostArmed = false; delay = 1000; connected = true; setConn('open'); render(); };
    ws.onmessage = (m) => {
      let ev;
      try { ev = JSON.parse(m.data); } catch { return; }
      if (broadcast && ev.type === 'stage_room') {
        if (['day','dusk','warm','night','dark'].includes(ev.room)) root.dataset.stageRoom = ev.room;
        return;
      }
      if (broadcast && ev.type === 'stage_layout') {
        if (ev.layout === 'auto') delete root.dataset.manualLayout;
        else if (['chat','story','web','ghost'].includes(ev.layout)) root.dataset.manualLayout = ev.layout;
        return;
      }
      if (broadcast && ev.type === 'news') { newsShow(ev); return; }
      if (broadcast && ev.type === 'stage_move') {
        doc.dispatchEvent(new CustomEvent('stage-move',{detail:ev}));
        return;
      }
      if (ev.type === 'mv_config') { if (mv) show.configureFilm(ev); mv?.configure(ev); syncBgm(); return; }
      handle(ev);
    };
    ws.onclose = () => {
      if (socket === ws) socket = null;
      connected = false;
      lastMV = null;
      newsShow({ on: false });
      delete root.dataset.manualLayout;
      showReply(null);
      stopAction();
      dropScreen();
      render();
      // 大腦掛了送不出指令，頁面自己切故障畫面（節目進行中才切；收播畫面照舊）
      if (show.current() && show.current() !== 'outro' && !lostArmed) {
        lostArmed = true;
        lost = setTimeout(() => show.apply({ name: 'fault' }), LOST_MS);
      }
      retry();
    };
  }
  function retry() {
    setConn('retry');
    setTimeout(connect, delay);
    delay = Math.min(delay * 2, 15000);
  }

  // ── 進場 ──
  const gate = $('gate');
  gate.hidden = broadcast;
  $('enter').addEventListener('click', () => {
    audioOn = true;
    gate.hidden = true;
    syncBgm();
  });

  render();
  // 沒有中繼可連（公開站、正式中繼還沒上）就不開連線，停在等待畫面。
  if (relay) connect(); else setConn('off');
  return {
    get state() { return state; }, handle, stopAll,
    // 給測試與主控台看聲音的狀態
    get audio() { return { bgm: bgmEl && { src: bgmEl.dataset.src, volume: bgmEl.volume, paused: bgmEl.paused, loop: bgmEl.loop, time: bgmEl.currentTime }, sfx: [...sfxPlaying].map((a) => a.src), talking, ownerHold: ownerHold.active(Date.now()), playing, lingering: [...lingering].map((a) => ({ src: a.src, volume: a.volume, paused: a.paused })) }; },
  };
}
