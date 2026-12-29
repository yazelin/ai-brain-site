/* 試玩台版的形象：把 show/lab/lab.js（WebGL 房間、立體投影螢幕、分層角色、招式）當成 stage.js 的 pet。
   stage.js 的聲音佇列、字幕、投票、換幀、背景音樂都照舊，這裡只負責「畫面」：
   - say 的聲音 → 嘴型跟著音量；emote、gaze、動作 → 表情、姿勢、視線
   - #chat-list 的留言 → 聊天室視窗（關鍵字會演招式，聊天時冷卻 10 秒，故事中只演無聲小動作）
   - html[data-layout] → 版面（talk＝聊天，vn／choice＝看劇情）
   - #vn-screen（播放器真實畫面）→ 投影螢幕上的內容 */
const ASSET_DIR = new URL('./show/lab/assets/', import.meta.url);
let emoteSeq = 0;
const EXPR = { happy: 'wink', surprise: 'surprise', error: 'dizzy', sleep: 'sleepy', thinking: 'flat',
  // 玩作品時她看著畫面自己決定的心情（brain 的 MOODS）
  smile: 'smile', laugh: 'laugh', excited: 'star', scared: 'shock', touched: 'cry', cry: 'cry', sad: 'sad', proud: 'smug', shy: 'shy', angry: 'angry', doubt: 'confused',
  // 12-27 第二批表情：名稱跟大腦 glitch-vtuber 的 src/faces.mjs 對得上
  holdlaugh: 'holdlaugh', wry: 'wry', mischief: 'mischief', worry: 'worry', confused: 'confused', focus: 'focus', guilty: 'guilty', grudge: 'grudge', relief: 'relief', blank: 'blank' };
const REST = { laugh: 'smile', touched: 'sad', cry: 'sad' };   // 心情底色要停很久：大笑收成微笑，不一直張著嘴；難過的餘韻收掉眼淚，嘴角微微往下（12-29）
const HOLD = { touched: 6500, cry: 8000, laugh: 4500 };   // 感動的臉留久一點；其他 4 秒
const STRIKES = new Set(['wave', 'clap', 'tehe', 'wipe', 'ganba']);   // 大腦說話時可以叫的姿勢（say 事件的 pose）
let struck = null, strikeUntil = 0;
let moodExpr = null, moodId = null, moodUntil = 0, moodTimer;
let restExpr = null, restShown = null, restUntil = 0;   // 心情的底色：這句的表情收掉後，臉先停在這裡再回平常（12-26）

// 首頁桌寵照日期換衣服，跟 GNN 每日新聞同一套日期：12/1～12/27 聖誕裝，12/28～2 月底黑底白刷毛與白色長毛隔天輪流，其他日子平常帽T
export function petOutfit(now = new Date()) {
  const day = new Date(now.getTime() + 8 * 3600e3), md = day.toISOString().slice(5, 10);   // 台灣時間
  if (md >= '12-01' && md <= '12-27') return 'xmas';
  return md >= '12-28' || md <= '02-29' ? ['black', 'fox'][(Math.floor(day / 864e5) + 719163) % 2] : '';   // 719163＝1970-01-01 的 toordinal，跟 daily.py 同一天穿同一套
}

async function loadLab(petCanvas) {
  const assets = await (await fetch(new URL('assets.json', ASSET_DIR))).json();
  for (const k of Object.keys(assets.img)) assets.img[k] = new URL(assets.img[k], ASSET_DIR).href;
  window.ASSETS = assets;
  if (petCanvas) { window.LAB_PET = true; window.LAB_CANVAS = petCanvas.id; } else window.LAB_LIVE = true;
  await new Promise((resolve, reject) => {
    window.addEventListener('lab-ready', resolve, { once: true });
    const s = document.createElement('script');
    s.src = new URL('./show/lab/lab.js', import.meta.url).href;
    s.onerror = () => reject(new Error('lab.js 載入失敗'));
    document.head.append(s);
  });
  return window.LAB;
}

export async function mountLabPet(canvas, { doc = document, pet = false, byDate = false, width = 1280, height = 720 } = {}) {   // width：她兩手張開要 1450 以上才放得下；height：要拍到包包、下襬就加高（1180 到底）
  if (byDate) { window.LAB_LEAN = true; window.LAB_OUTFIT = petOutfit(); }   // 首頁用：照日期穿、只載那一套
  if (pet) {
    canvas.width = width; canvas.height = height;     // lab.js 照 1280×720 畫，她在 x 1031；加寬的部分都在右邊、加高的都在下面
    if (!doc.getElementById('bubble')) { const b = doc.createElement('div'); b.id = 'bubble'; b.hidden = true; b.style.display = 'none'; doc.body.append(b); }
  }
  // 顯示卡程序重開後畫面救不回來（lab.js 發 lab-broken）：直播頁整頁重開，中繼會送快照，節目接著走。
  // 一直試到好為止：短時間內第二次出事，Chrome 會封鎖這個網頁的 WebGL 約兩分鐘，只試幾次就放棄會黑到收播。前幾次很快重試，之後每 20 秒一次；撐過十分鐘沒事就重新算
  if (!pet && new URLSearchParams(location.search).get('broadcast') === '1') {
    let going = false;
    window.addEventListener('lab-broken', () => {
      if (going) return; going = true;
      const [n = 0, last = 0] = JSON.parse(sessionStorage.getItem('lab-reload') || '[]'), tries = Date.now() - last < 600e3 ? n : 0;
      setTimeout(() => { sessionStorage.setItem('lab-reload', JSON.stringify([tries + 1, Date.now()])); location.reload(); }, [0, 2000, 5000, 10000][tries] ?? 20000);
    });
  }
  const LAB = await loadLab(pet ? canvas : null);
  if (byDate) LAB.S.edge = true;     // 首頁她貼著右緣，往左移會蓋到工具列：兩手的動作只舉左手
  const L = LAB.live;
  const root = doc.documentElement;
  const $ = (id) => doc.getElementById(id);

  if (!pet) {
    // ── 版面 ──
    const syncRoom = () => {
      const room = root.dataset.stageRoom || 'night';
      LAB.S.time = room === 'dark' ? 'night' : room;
      LAB.S.focus = room === 'dark';
    };
    syncRoom();
    new MutationObserver(syncRoom).observe(root, { attributes: true, attributeFilter: ['data-stage-room'] });
    const syncLayout = () => L.layout(root.dataset.manualLayout || (root.dataset.layout === 'talk' ? 'chat' : 'story'));
    doc.addEventListener('stage-move', ({detail:{move,id}}) => {
      L.manual(move, (phase, name) => doc.dispatchEvent(new CustomEvent('lab-move', {detail:{id, phase, move:name}})));
    });
    syncLayout();
    new MutationObserver(syncLayout).observe(root, { attributes: true, attributeFilter: ['data-layout','data-manual-layout'] });

    // ── 螢幕 ──
    L.setScreen($('vn-screen'));

    // ── 留言 ──
    const list = $('chat-list');
    const seen = new Set();
    const read = (li) => [li.querySelector('b')?.textContent ?? '', li.querySelector('span')?.textContent ?? ''];
    const first = [...list.children];
    for (const li of first.reverse()) { seen.add(li.dataset.chatId); L.chat(...read(li), false); }
    new MutationObserver(() => {
      const rows = [...list.children];
      if (!rows.length) { seen.clear(); L.clearChat(); return; }
      // 最新的排在最上面；由舊到新加進去
      for (const li of rows.reverse()) {
        const id = li.dataset.chatId;
        if (!id || seen.has(id)) continue;
        seen.add(id);
        const report = (phase, move) => doc.dispatchEvent(new CustomEvent('lab-move', { detail: { id, phase, move } }));
        L.chat(...read(li), li.dataset.fresh === '1', report);
      }
    }).observe(list, { childList: true });
  }

  // ── 聲音與嘴型 ──
  let audio = null;
  let ctx = null;
  // 她的聲音原本約 -11.5 LUFS，跟作品配音差太多；收 2.5 分貝，嘴型照原音量算
  let out = null;
  const voiceOut = () => { if (!out) { out = ctx.createGain(); out.gain.value = 0.75; out.connect(ctx.destination); } return out; };
  let meter = 0;
  const handle = {
    canvas: pet ? canvas : $('c'),
    onvoice: null,
    onemote: null,
    stopSpeaking() {
      clearInterval(meter);
      meter = 0;
      L.talk(false);
      L.setLevel(0);
      if (audio) { const a = audio; audio = null; a.pause(); }
    },
    speak(url) {
      handle.stopSpeaking();
      // 直播合成的 WAV 先整段解碼，避免媒體元素串接 Web Audio 時漏字。
      if (url.startsWith('data:audio/wav')) {
        return new Promise((resolve) => {
          let src, analyser, finished = false;
          const ticket = { pause() { if (src) src.stop(); finish(); } };
          audio = ticket;
          function finish() {
            if (finished) return;
            finished = true;
            src?.disconnect();
            analyser?.disconnect();
            if (audio === ticket) {
              audio = null;
              clearInterval(meter);
              L.talk(false);
              L.setLevel(0);
              handle.onvoice?.('ended');
            }
            resolve();
          }
          (async () => {
            ctx ??= new AudioContext();
            if (ctx.state === 'suspended') await ctx.resume();
            const bytes = Uint8Array.from(atob(url.split(',')[1]), c => c.charCodeAt(0));
            const buffer = await ctx.decodeAudioData(bytes.buffer);
            if (finished) return;
            src = ctx.createBufferSource();
            src.buffer = buffer;
            analyser = ctx.createAnalyser();
            analyser.fftSize = 512;
            src.connect(analyser).connect(voiceOut());
            src.onended = finish;
            src.start();
            L.talk(true);
            handle.onvoice?.('playing');
            const samples = new Float32Array(512);
            meter = setInterval(() => {
              analyser.getFloatTimeDomainData(samples);
              L.setLevel(Math.min(1, Math.sqrt(samples.reduce((s,v) => s+v*v, 0)/512)*5));
            }, 40);
          })().catch(() => {
            if (finished) return;
            if (src) src.disconnect();
            analyser?.disconnect();
            audio = null;
            finished = true;
            resolve(handle.playMedia(url));
          });
        });
      }
      return handle.playMedia(url);
    },
    playMedia(url) {
      return new Promise((resolve) => {
        const a = new Audio(url);
        audio = a;
        let analyser = null;
        try {
          ctx ??= new AudioContext();
          const src = ctx.createMediaElementSource(a);
          analyser = ctx.createAnalyser();
          analyser.fftSize = 512;
          src.connect(analyser);
          analyser.connect(voiceOut());
          if (ctx.state === 'suspended') ctx.resume().catch(() => {});
        } catch { analyser = null; }
        const buf = new Uint8Array(512);
        const end = (state) => {
          if (audio !== a && state !== 'error') { resolve(); return; }
          clearInterval(meter);
          meter = 0;
          L.talk(false);
          L.setLevel(0);
          if (audio === a) audio = null;
          handle.onvoice?.(state);
          resolve();
        };
        a.addEventListener('playing', () => {
          L.talk(true);
          handle.onvoice?.('playing');
          meter = setInterval(() => {
            if (!analyser) { L.setLevel(0.5); return; }
            analyser.getByteTimeDomainData(buf);
            let sum = 0;
            for (const v of buf) sum += ((v - 128) / 128) ** 2;
            L.setLevel(Math.min(1, Math.sqrt(sum / buf.length) * 5));
          }, 40);
        });
        a.addEventListener('ended', () => end('ended'));
        a.addEventListener('error', () => end('error'));
        a.addEventListener('pause', () => end('ended'));
        a.play().catch(() => end('error'));
      });
    },
    // ── 表情、視線、動作 ──
    emote(id, duration) {
      const expr = id ? EXPR[id] : null;
      if (id === 'error') L.move('被電到');          // 當機＝被電到：身體抖、輪廓被電得變形，先驚嚇再暈（原本只換成最後那個暈的表情）
      else if (expr) {
        const ms = duration || HOLD[id] || 4000, same = LAB.S.expr === expr && moodExpr === expr && moodId === id;
        const posing = struck && LAB.S.pose === struck && Date.now() < strikeUntil;   // 同一段話的下一小句：姿勢擺完再換臉
        if (posing) { /* 臉等姿勢放下再接 */ } else if (!same) { L.face(expr); if (id === 'cry') L.tears?.(ms / 1000 + 1); if (id === 'laugh') L.laugh?.(ms / 1000); }   // 同一則感想拆成幾句：表情接著，不重閃
        moodExpr = expr; moodId = id; moodUntil = Date.now() + ms; clearTimeout(moodTimer);
        const end = () => { const rest = moodUntil - Date.now(); if (rest > 0) { moodTimer = setTimeout(end, rest); return; } if (LAB.S.expr === expr) LAB.S.expr = null; moodExpr = null; settle(); };
        moodTimer = setTimeout(end, ms);
      }
      else if (!id && !(moodExpr && LAB.S.expr === moodExpr && Date.now() < moodUntil)) LAB.S.expr = null;   // 剛換的表情至少留滿時間，下一句沒帶表情也不馬上收
      handle.onemote?.(id);
      // 首頁用 onemote 讓畫布閃爍（glitching）。舊版角色會自己收尾，這邊沒人叫停就閃到下一次表情：時間到要自己通知結束
      const mine = ++emoteSeq;
      setTimeout(() => { if (emoteSeq === mine) handle.onemote?.(null); }, id === 'error' ? 1500 : (duration || 3500));
    },
    // 說話時擺一個姿勢，放下後接回這句話的表情。戴著道具帽、正在演招式時不搶
    strike(name, sec = 3) {
      if (!STRIKES.has(name) || LAB.S.hat || LAB.S.pose) return false;
      const ms = Math.min(4500, Math.max(2400, (Number(sec) || 0) * 1000 + 300));
      struck = name; strikeUntil = Date.now() + ms;
      L.pose(name, ms / 1000);
      setTimeout(() => {
        if (struck !== name || Date.now() < strikeUntil - 50) return;
        struck = null;
        if (LAB.S.pose === name) LAB.S.pose = null;
        if (!LAB.S.pose && !LAB.S.expr && moodExpr && Date.now() < moodUntil) LAB.S.expr = moodExpr;
      }, ms);
      return true;
    },
    rest(face, ms) {
      restExpr = (face && (REST[face] || EXPR[face])) || null;
      restUntil = restExpr ? Date.now() + ms : 0;
      if (restShown && LAB.S.expr === restShown && restShown !== restExpr && !moodExpr) LAB.S.expr = null;
      if (restShown !== restExpr) restShown = null;
    },
    gaze(x) {
      L.gaze(x == null || Math.abs(x) < 0.3 ? null : x < 0 ? 'left' : 'right');
    },
    cue(name, who, board) { return LAB.cue(name, who, board); },
    cueFollow(sec) { return LAB.cueFollow(sec); },
    wave() { LAB.MOVES['打招呼']?.(); },
    stopWave() {},
    setIdle() {},
    // stage 的動作（motion.js）是一組骨架參數，挑最明顯的那個對到試玩台的表情或姿勢
    setParameters(v = {}) {
      if (v.armRaise > 0.5) L.pose('peace', 1.9);
      else if (v.mouthWide > 0.9 && v.smile < -0.5) L.face('shock', 1.5);
      else if (v.brow >= 1 && v.mouthOpen > 0.9) L.face('surprise', 1.6);
      else if (v.mouthOpen >= 1 && v.eyeOpen < 0.3) L.face('sleepy', 1.5);
      else if (v.smile <= -1 && v.headY > 0.5) L.face('cry', 2);
      else if (Math.abs(v.gazeX) > 0.8) L.gaze(v.gazeX < 0 ? 'left' : 'right');
    },
  };
  // 招式和這句的表情優先；臉空下來才放底色，時間到只收自己放的
  function settle() {
    const S = LAB.S;
    if (restExpr && Date.now() < restUntil) {
      if (!S.expr && !S.pose && !['happy', 'up', 'down'].includes(S.gaze)) { S.expr = restExpr; restShown = restExpr; }
    } else if (restShown) {
      if (S.expr === restShown && !moodExpr) S.expr = null;
      restShown = null; restExpr = null;
    }
  }
  setInterval(settle, 250);
  return handle;
}
