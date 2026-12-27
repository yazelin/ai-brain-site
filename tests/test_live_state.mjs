// 直播頁（live/）的單元測試：事件歸約、等待畫面、pet.js 的視線。
// 執行：node --test tests/test_live_state.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { applyEvent, emptyState, validateEvent } from "../live/state.js";
import { viewModel, WAITING_TEXT, LAST_SHOW, safeMediaUrl, createDucker, DUCK_LEVEL, keepAfterGlitchStop, createOwnerHold, OWNER_HOLD_MS, replyLabel } from "../live/stage.js";
import { createFace } from "../glitch2d/pet.js";
import { Motion } from "../glitch2d/engine/motion.js";
import { createStageMotion } from "../live/motion.js";

// ── 與 glitch-vtuber test/events.test.mjs 同一組案例 ──

test("vn_line 更新 state.vn", () => {
  const s = applyEvent(emptyState(), { type: "vn_line", id: "1", speaker: "黑洞先生", text: "早", bg: null, audio: null, duration: 0 });
  assert.deepEqual(s.vn, { speaker: "黑洞先生", text: "早", bg: null });
});

test("vn_choices 後 vn_votes 累積到 choices.counts", () => {
  let s = applyEvent(emptyState(), { type: "vn_choices", id: "c1", options: [{ n: 1, text: "a" }, { n: 2, text: "b" }], endsAt: 123 });
  assert.deepEqual(s.choices.counts, {});
  s = applyEvent(s, { type: "vn_votes", id: "c1", counts: { 1: 2, 2: 1 } });
  assert.deepEqual(s.choices.counts, { 1: 2, 2: 1 });
  assert.equal(s.choices.endsAt, 123);
});

test("vn_choices 的 options 是空陣列表示清掉選項", () => {
  let s = applyEvent(emptyState(), { type: "vn_choices", id: "c1", options: [{ n: 1, text: "a" }], endsAt: 1 });
  s = applyEvent(s, { type: "vn_votes", id: "c1", counts: { 1: 3 } });
  assert.equal(validateEvent({ type: "vn_choices", id: "c1", options: [], endsAt: 2 }).ok, true);
  s = applyEvent(s, { type: "vn_choices", id: "c1", options: [], endsAt: 2 });
  assert.equal(s.choices, null);
  s = applyEvent(s, { type: "vn_votes", id: "c1", counts: { 1: 4 } });
  assert.equal(s.choices, null, "清掉之後晚到的票數不會把選項帶回來");
});

test("投票結束清掉選項後，畫面不再顯示選項框", () => {
  let s = applyEvent(emptyState(), { type: "vn_choices", id: "c1", options: [{ n: 1, text: "a" }], endsAt: 1 });
  s = applyEvent(s, { type: "vn_choices", id: "c1", options: [], endsAt: 2 });
  s = applyEvent(s, { type: "layout", mode: "vn" });
  assert.equal(viewModel(s, 3).choices, null);
});

test("chat 只留最近 20 則", () => {
  let s = emptyState();
  for (let i = 1; i <= 25; i++) s = applyEvent(s, { type: "chat", id: String(i), author: "a", text: "t" + i });
  assert.equal(s.chat.length, 20);
  assert.equal(s.chat[0].id, "6");
});

test("screen 開關記在 state.screen，關掉變 null", () => {
  assert.equal(emptyState().screen, null);
  let s = applyEvent(emptyState(), { type: "screen", on: true, w: 1280, h: 720 });
  assert.deepEqual(s.screen, { w: 1280, h: 720 });
  s = applyEvent(s, { type: "screen", on: false });
  assert.equal(s.screen, null);
});

test("vn_frame 不進狀態（幀太大，不放進快照）", () => {
  const s0 = applyEvent(emptyState(), { type: "screen", on: true, w: 1280, h: 720 });
  const s1 = applyEvent(s0, { type: "vn_frame", id: "1", data: "AAAA", w: 1280, h: 720 });
  assert.equal(s1, s0);
  assert.equal(validateEvent({ type: "vn_frame", id: "1", data: "", w: 1280, h: 720 }).ok, false);
  assert.equal(validateEvent({ type: "screen", on: true }).ok, false);
});

test("未知 type 驗證失敗", () => {
  assert.equal(validateEvent({ type: "x" }).ok, false);
});

test("layout 只接受 vn、choice、talk", () => {
  for (const mode of ["vn", "choice", "talk"]) assert.equal(validateEvent({ type: "layout", mode }).ok, true);
  assert.equal(validateEvent({ type: "layout", mode: "other" }).ok, false);
});

test("applyEvent 回新物件不改原 state", () => {
  const s0 = emptyState();
  const s1 = applyEvent(s0, { type: "status", live: true });
  assert.equal(s0.live, false);
  assert.equal(s1.live, true);
});

// ── 直播頁自己的案例 ──

test("snapshot 事件直接取代整個 state", () => {
  let s = emptyState();
  s = applyEvent(s, { type: "status", live: true });
  s = applyEvent(s, { type: "chat", id: "1", author: "舊", text: "舊留言" });
  s = applyEvent(s, { type: "vn_choices", id: "c0", options: [{ n: 1, text: "舊" }], endsAt: 1 });
  const snap = {
    live: true, layout: "choice",
    vn: { speaker: null, text: "旁白", bg: "https://example.com/bg.webp" },
    choices: null,
    chat: [{ id: "9", author: "新", text: "新留言" }],
    emote: "happy",
    screen: { w: 1280, h: 720 },
    bgm: { src: "https://example.com/bgm.mp3", loop: true, volume: 0.32 },
    segment: { name: "chat" },
  };
  const r = applyEvent(s, { type: "snapshot", state: snap });
  assert.deepEqual(r, { ...snap, now: null, phone: null });   // 快照沒帶的新欄位補成「沒有」
  assert.notEqual(r, snap, "要是新物件，不能直接拿事件裡那份");
});

test("快照會蓋掉正在玩的作品與通話；空標題、off 會收掉", () => {
  let s = applyEvent(emptyState(), { type: "now_playing", title: "某部作品", author: "作者", intro: ["第一句"] });
  assert.deepEqual(s.now, { title: "某部作品", author: "作者", url: "", cover: "", qr: "", intro: ["第一句"] });
  s = applyEvent(s, { type: "phone", state: "ringing", name: "來電的人" });
  assert.deepEqual(s.phone, { state: "ringing", name: "來電的人" });
  const back = applyEvent(emptyState(), { type: "snapshot", state: s });
  assert.deepEqual([back.now, back.phone], [s.now, s.phone]);
  assert.equal(applyEvent(s, { type: "now_playing", title: "" }).now, null);
  assert.equal(applyEvent(s, { type: "phone", state: "off" }).phone, null);
});

test("等待畫面只看有沒有連上中繼：連上了就算沒開播也不顯示（大腦一開就有聊天版面）", () => {
  const s = emptyState();
  assert.equal(s.live, false);
  assert.equal(viewModel(s, 0).waiting, true, "沒說有連上就當沒連上");
  assert.equal(viewModel(s, 0, { connected: false }).waiting, true);
  assert.equal(viewModel(s, 0, { connected: true }).waiting, false, "連上了、沒開播：不顯示等待畫面");
  const live = applyEvent(s, { type: "status", live: true });
  assert.equal(viewModel(live, 0, { connected: true }).waiting, false);
  assert.equal(viewModel(live, 0, { connected: false }).waiting, true, "斷線就顯示等待畫面");
  assert.equal(WAITING_TEXT, "格莉奇還沒開播");
  assert.match(LAST_SHOW.url, /^https:\/\//);
  assert.ok(LAST_SHOW.label.length > 0);
});

test("ON AIR 跟 state.live 走，跟版面無關", () => {
  let s = applyEvent(emptyState(), { type: "layout", mode: "talk" });
  assert.equal(viewModel(s, 0, { connected: true }).onAir, false);
  s = applyEvent(s, { type: "status", live: true });
  assert.equal(viewModel(s, 0, { connected: true }).onAir, true);
  assert.equal(viewModel(applyEvent(s, { type: "layout", mode: "vn" }), 0, { connected: true }).onAir, true);
  assert.equal(viewModel(applyEvent(s, { type: "status", live: false }), 0, { connected: true }).onAir, false);
});

test("index.html：ON AIR 標示綁 on-air（state.live），不再綁等待畫面；talk 版面收起作品區、留言欄與她都在", () => {
  const html = readFileSync(fileURLToPath(new URL("../live/index-old.html", import.meta.url)), "utf8");
  assert.doesNotMatch(html, /html:not\(\.waiting\) #onair/);
  assert.match(html, /html\.on-air[^{]*#onair\{display:inline-flex\}/);
  assert.match(html, /html\[data-layout="talk"\] #vn\{display:none\}/);
  assert.match(html, /html\[data-layout="talk"\] #side>#chat\{[^}]*grid-area:chat/);
  assert.match(html, /html\[data-layout="talk"\] #side>#pet\{[^}]*grid-area:pet/);
  const stage = readFileSync(fileURLToPath(new URL("../live/stage.js", import.meta.url)), "utf8");
  assert.match(stage, /classList\.toggle\('on-air', v\.onAir\)/);
  assert.match(stage, /viewModel\(state, Date\.now\(\), \{ connected \}\)/);
});

test("viewModel 算出選項剩餘秒數與票數", () => {
  let s = applyEvent(emptyState(), { type: "status", live: true });
  s = applyEvent(s, { type: "vn_choices", id: "c1", options: [{ n: 1, text: "留下" }, { n: 2, text: "離開" }], endsAt: 20_000 });
  s = applyEvent(s, { type: "vn_votes", id: "c1", counts: { 1: 3 } });
  const v = viewModel(s, 12_500);
  assert.equal(v.choices.secondsLeft, 8);
  assert.deepEqual(v.choices.options.map((o) => [o.n, o.text, o.votes]), [[1, "留下", 3], [2, "離開", 0]]);
  assert.equal(viewModel(s, 30_000).choices.secondsLeft, 0);
});

test("vn_choices 帶 hint；vn_result 套用到同 id 的 choices", () => {
  const ch = { type: "vn_choices", id: "c1", options: [{ n: 1, text: "a" }, { n: 2, text: "b" }], endsAt: 9, hint: "留言打 1、2 投票" };
  assert.equal(validateEvent(ch).ok, true);
  assert.equal(validateEvent({ ...ch, hint: 5 }).ok, false);
  let s = applyEvent(emptyState(), ch);
  assert.equal(s.choices.hint, "留言打 1、2 投票");
  assert.equal(s.choices.result, null);
  s = applyEvent(s, { type: "vn_result", id: "c1", pick: 2, by: "viewers", votes: 3, tie: false });
  assert.deepEqual(s.choices.result, { pick: 2, by: "viewers", votes: 3, tie: false });
  assert.equal(s.choices.counts && Object.keys(s.choices.counts).length, 0, "結果不動票數");
});

test("vn_result 的 id 不符時忽略（舊投票的結果）", () => {
  let s = applyEvent(emptyState(), { type: "vn_choices", id: "c2", options: [{ n: 1, text: "a" }], endsAt: 9 });
  const after = applyEvent(s, { type: "vn_result", id: "c1", pick: 1, by: "glitch", votes: 0, tie: false });
  assert.equal(after, s);
  assert.equal(after.choices.result, null);
  assert.equal(applyEvent(emptyState(), { type: "vn_result", id: "c1", pick: 1, by: "glitch", votes: 0, tie: false }).choices, null);
});

test("vn_result 驗證欄位型別", () => {
  const ok = { type: "vn_result", id: "c1", pick: 1, by: "glitch", votes: 0, tie: false };
  assert.equal(validateEvent(ok).ok, true);
  assert.equal(validateEvent({ ...ok, by: "x" }).ok, false);
  assert.equal(validateEvent({ ...ok, pick: "1" }).ok, false);
  assert.equal(validateEvent({ ...ok, votes: "3" }).ok, false);
  assert.equal(validateEvent({ ...ok, tie: "no" }).ok, false);
  assert.equal(validateEvent({ ...ok, id: 1 }).ok, false);
});

test("vn_choices 清空時結果跟著消失，晚到的結果不會把它帶回來", () => {
  let s = applyEvent(emptyState(), { type: "vn_choices", id: "c1", options: [{ n: 1, text: "a" }], endsAt: 9 });
  s = applyEvent(s, { type: "vn_result", id: "c1", pick: 1, by: "glitch", votes: 0, tie: false });
  s = applyEvent(s, { type: "vn_choices", id: "c1", options: [], endsAt: 10 });
  assert.equal(s.choices, null);
  s = applyEvent(s, { type: "vn_result", id: "c1", pick: 1, by: "glitch", votes: 0, tie: false });
  assert.equal(s.choices, null);
});

test("viewModel：提示、勝出項、三種結果文字", () => {
  const base = applyEvent(emptyState(), { type: "vn_choices", id: "c1", options: [{ n: 1, text: "留下" }, { n: 2, text: "離開" }], endsAt: 20_000, hint: "留言打 1、2 投票" });
  let v = viewModel(base, 1000).choices;
  assert.equal(v.hint, "留言打 1、2 投票");
  assert.equal(v.label, null);
  assert.deepEqual(v.options.map((o) => o.state), [null, null]);
  const res = (r) => viewModel(applyEvent(base, { type: "vn_result", id: "c1", ...r }), 1000).choices;
  v = res({ pick: 2, by: "viewers", votes: 5, tie: false });
  assert.equal(v.label, "觀眾選的，5 票");
  assert.deepEqual(v.options.map((o) => o.state), ["lose", "win"]);
  assert.equal(res({ pick: 1, by: "glitch", votes: 0, tie: false }).label, "沒人投，格莉奇選的");
  v = res({ pick: 1, by: "glitch", votes: 2, tie: true });
  assert.equal(v.label, "同票，格莉奇選的");
  assert.deepEqual(v.options.map((o) => o.state), ["win", "lose"]);
  assert.equal(viewModel(applyEvent(emptyState(), { type: "vn_choices", id: "c", options: [{ n: 1, text: "a" }], endsAt: 1 }), 0).choices.hint, "");
});

test("state.js 與 glitch-vtuber 的 src/events.mjs 程式本體相同", (t) => {
  const here = fileURLToPath(new URL("../live/state.js", import.meta.url));
  const source = ["../../vtuber/src/events.mjs", "../../glitch-vtuber/src/events.mjs"]
    .map((path) => fileURLToPath(new URL(path, import.meta.url))).find(existsSync);
  if (!source) return t.skip("本機沒有 glitch-vtuber，略過同步檢查");
  const body = (text) => text.slice(text.search(/^const LAYOUTS/m));
  assert.equal(body(readFileSync(here, "utf8")), body(readFileSync(source, "utf8")));
});

// ── pet.js：視線不被表情蓋掉 ──

function fakeMotion() {
  const calls = [];
  return { calls, setParameters(v) { calls.push({ ...v }); }, setSlots() {} };
}

test("gaze 不被表情蓋掉", () => {
  const motion = fakeMotion();
  const face = createFace(motion);
  face.gaze(1, 0);
  face.emote("happy");
  const last = motion.calls.at(-1);
  assert.equal(last.gazeX, 1);
  assert.equal(last.gazeY, 0);
  face.dispose();
});

test("gaze 在 neutral() 之後也還在", () => {
  const motion = fakeMotion();
  const face = createFace(motion);
  face.gaze(-0.6, 0.2);
  face.neutral();
  const last = motion.calls.at(-1);
  assert.equal(last.gazeX, -0.6);
  assert.equal(last.gazeY, 0.2);
  face.dispose();
});

test("沒設過視線時表情自己的視線照舊", () => {
  const motion = fakeMotion();
  const face = createFace(motion);
  face.emote("thinking");
  const merged = Object.assign({}, ...motion.calls);
  assert.equal(merged.gazeX, -1);
  assert.equal(merged.gazeY, -0.85);
  face.dispose();
});

test("gaze 的值夾在 -1 到 1，emote 未知名稱回到平常臉", () => {
  const motion = fakeMotion();
  const face = createFace(motion);
  face.gaze(5, -5);
  assert.deepEqual(motion.calls.at(-1), { gazeX: 1, gazeY: -1 });
  assert.equal(face.emote("nope"), false);
  assert.equal(motion.calls.at(-1).gazeX, 1);
  face.dispose();
});

// ── 中繼網址：公開站不吃 ?relay=，本機只放行本機中繼 ──
import { resolveRelay, PROD_RELAY, DEFAULT_RELAY } from "../live/stage.js";

test("本機頁面＋本機中繼：照用", () => {
  assert.equal(resolveRelay("http://127.0.0.1:8080/live/", "ws://127.0.0.1:9000"), "ws://127.0.0.1:9000");
  assert.equal(resolveRelay("http://localhost:8080/live/", "ws://localhost:8787"), "ws://localhost:8787");
});

test("本機頁面沒帶 relay：用本機預設", () => {
  assert.equal(resolveRelay("http://127.0.0.1:8080/live/", null), DEFAULT_RELAY);
});

test("本機頁面＋外部中繼：拒絕，退回本機預設", () => {
  assert.equal(resolveRelay("http://127.0.0.1:8080/live/", "wss://attacker.example"), DEFAULT_RELAY);
  assert.equal(resolveRelay("http://localhost:8080/live/", "ws://127.0.0.1.attacker.example"), DEFAULT_RELAY);
  assert.equal(resolveRelay("http://localhost:8080/live/", "javascript:alert(1)"), DEFAULT_RELAY);
});

test("公開站：不管 relay 參數，一律用 PROD_RELAY（目前 null）", () => {
  assert.equal(PROD_RELAY, null);
  assert.equal(resolveRelay("https://yazelin.github.io/ai-brain-site/live/", "wss://attacker.example"), PROD_RELAY);
  assert.equal(resolveRelay("https://yazelin.github.io/ai-brain-site/live/", "ws://127.0.0.1:8787"), PROD_RELAY);
  assert.equal(resolveRelay("https://yazelin.github.io/ai-brain-site/live/", null), PROD_RELAY);
});

// ── 真實畫面：何時切換、背壓 ──
import { useRealScreen, createFrameSink } from "../live/stage.js";

test("有 screen、連線中、畫出過一幀才用真實畫面，否則退回重畫", () => {
  const on = applyEvent(emptyState(), { type: "screen", on: true, w: 1280, h: 720 });
  assert.equal(useRealScreen({ state: on, connected: true, hasFrame: true }), true);
  assert.equal(useRealScreen({ state: on, connected: true, hasFrame: false }), false, "還沒收到幀：不顯示黑畫面");
  assert.equal(useRealScreen({ state: on, connected: false, hasFrame: true }), false, "斷線：凍結的畫面不留");
  assert.equal(useRealScreen({ state: emptyState(), connected: true, hasFrame: true }), false, "大腦沒開擷取或擷取失敗");
  const off = applyEvent(on, { type: "screen", on: false });
  assert.equal(useRealScreen({ state: off, connected: true, hasFrame: true }), false);
});

function deferredShow() {
  const shown = [];
  const resolvers = [];
  return {
    shown,
    show: (f) => new Promise((r) => { shown.push(f.id); resolvers.push(r); }),
    finishOne: async () => { resolvers.shift()(); await new Promise((r) => setTimeout(r, 0)); },
  };
}

test("畫面幀：畫的時候又來的幀只留最新一張，被丟的立刻回 ack", async () => {
  const d = deferredShow();
  const acks = [];
  const sink = createFrameSink({ show: d.show, ack: (id) => acks.push(id) });
  for (let i = 1; i <= 5; i++) sink.push({ id: String(i) });
  assert.deepEqual(d.shown, ["1"]);
  assert.deepEqual(acks, ["2", "3", "4"], "2、3、4 被更新的幀蓋掉，馬上回 ack 讓 hub 送下一幀");
  assert.equal(sink.pending.id, "5");
  assert.equal(sink.dropped, 3);
  await d.finishOne();
  assert.deepEqual(acks, ["2", "3", "4", "1"], "畫完才回 ack");
  assert.deepEqual(d.shown, ["1", "5"]);
  await d.finishOne();
  assert.deepEqual(acks.at(-1), "5");
  assert.equal(sink.busy, false);
});

test("畫面幀：解碼失敗也回 ack，不會卡住；reset 丟掉待畫的幀", async () => {
  const acks = [];
  let fail = true;
  const sink = createFrameSink({ show: async () => { if (fail) throw new Error("壞圖"); }, ack: (id) => acks.push(id) });
  sink.push({ id: "1" });
  await new Promise((r) => setTimeout(r, 0));
  assert.deepEqual(acks, ["1"]);
  fail = false;
  const d = deferredShow();
  const sink2 = createFrameSink({ show: d.show, ack: (id) => acks.push(id) });
  sink2.push({ id: "a" });
  sink2.push({ id: "b" });
  sink2.reset();
  assert.equal(sink2.pending, null);
  assert.equal(acks.at(-1), "b");
  await d.finishOne();
  assert.deepEqual(d.shown, ["a"], "reset 之後不再畫 b");
});

// ── 背景音樂、音效、分種類的 stop（與 glitch-vtuber test/events.test.mjs 同一組案例） ──

test("vn_bgm 驗證：src 是非空字串或 null，loop 布林可省，volume 0～1 可省", () => {
  assert.equal(validateEvent({ type: "vn_bgm", src: "https://x/a.mp3", loop: true, volume: 0.32 }).ok, true);
  assert.equal(validateEvent({ type: "vn_bgm", src: null }).ok, true);
  assert.equal(validateEvent({ type: "vn_bgm" }).ok, false);
  assert.equal(validateEvent({ type: "vn_bgm", src: "" }).ok, false);
  assert.equal(validateEvent({ type: "vn_bgm", src: "a", loop: "yes" }).ok, false);
  assert.equal(validateEvent({ type: "vn_bgm", src: "a", volume: 1.5 }).ok, false);
});

test("vn_bgm 進 state.bgm，src null 清掉；vn_sfx 不進狀態", () => {
  let s = applyEvent(emptyState(), { type: "vn_bgm", src: "https://x/a.mp3", loop: true, volume: 0.32 });
  assert.deepEqual(s.bgm, { src: "https://x/a.mp3", loop: true, volume: 0.32 });
  assert.equal(applyEvent(s, { type: "vn_sfx", src: "https://x/door.mp3" }), s);
  assert.equal(validateEvent({ type: "vn_sfx", src: "" }).ok, false);
  s = applyEvent(s, { type: "vn_bgm", src: null });
  assert.equal(s.bgm, null);
});

test("stop：what 只接受 glitch、all 或省略；只有 all（靜音）與收播清掉背景音樂", () => {
  assert.equal(validateEvent({ type: "stop", what: "glitch" }).ok, true);
  assert.equal(validateEvent({ type: "stop", what: "x" }).ok, false);
  const s = applyEvent(emptyState(), { type: "vn_bgm", src: "https://x/a.mp3" });
  assert.equal(applyEvent(s, { type: "stop" }).bgm.src, "https://x/a.mp3");
  assert.equal(applyEvent(s, { type: "stop", what: "glitch" }).bgm.src, "https://x/a.mp3");
  assert.equal(applyEvent(s, { type: "stop", what: "all" }).bgm, null);
  assert.equal(applyEvent(s, { type: "status", live: false }).bgm, null);
});

test("viewModel.bgm：只放行 http(s) 網址，帶 loop 與作品音量", () => {
  const v = (bgm) => viewModel(applyEvent(emptyState(), { type: "vn_bgm", ...bgm }), 0).bgm;
  assert.deepEqual(v({ src: "https://x/a.mp3", loop: true, volume: 0.32 }), { src: "https://x/a.mp3", loop: true, volume: 0.32 });
  assert.deepEqual(v({ src: "https://x/a.mp3", loop: false }), { src: "https://x/a.mp3", loop: false, volume: 1 });
  assert.equal(v({ src: "javascript:alert(1)" }), null);
  assert.equal(v({ src: "data:audio/mp3;base64,AAAA" }), null);
  assert.equal(viewModel(emptyState(), 0).bgm, null);
  assert.equal(safeMediaUrl("/sfx/a.mp3"), "/sfx/a.mp3");
});

test("音量閘：她或亞澤在講時 0.15 秒內降到 0.3，講完 0.5 秒內回到 1", () => {
  const d = createDucker();
  assert.equal(d.update(false, 0), 1);
  // 每 50 毫秒輪詢一次
  let t = 0;
  for (; t <= 150; t += 50) d.update(true, t);
  assert.ok(Math.abs(d.gain - DUCK_LEVEL) < 1e-9, `講話 150 毫秒後應該是 0.3，實際 ${d.gain}`);
  for (; t <= 3000; t += 50) d.update(true, t);
  assert.equal(d.gain, DUCK_LEVEL, "講話中一直維持 0.3，不會更低");
  // 3000 毫秒那一刻之後停了（下一次輪詢才看到）
  const stoppedAt = t - 50;
  const trace = [];
  for (; t <= stoppedAt + 1000; t += 50) trace.push([t - stoppedAt, d.update(false, t)]);
  const back = trace.find(([, g]) => g >= 1);
  assert.ok(back && back[0] <= 500, `講完 ${back && back[0]} 毫秒才回到 1`);
  assert.ok(trace[0][1] < 0.5, "剛講完不會立刻跳回 1（句子之間的空檔不忽大忽小）");
});

test("音量閘：句子之間 50 毫秒的空檔不會讓音樂跳起來", () => {
  const d = createDucker();
  for (let t = 0; t <= 1000; t += 50) d.update(true, t);
  d.update(false, 1050);
  const g = d.update(true, 1100);
  assert.ok(g <= DUCK_LEVEL + 0.01, `空檔後是 ${g}`);
});

test("stop what:glitch 只丟掉排隊中她的句子，作品台詞與亞澤的錄音留著", () => {
  const q = [{ type: "say", audio: "a" }, { type: "vn_line", audio: "b" }, { type: "owner_audio", audio: "c" }, { type: "say", audio: "d" }];
  assert.deepEqual(keepAfterGlitchStop(q).map((j) => j.audio), ["b", "c"]);
});

test("按住講話的音量閘：stop what:glitch 之後一直算在講，亞澤的錄音播完才放開", () => {
  const h = createOwnerHold();
  assert.equal(h.active(0), false);
  h.start(1000);
  assert.equal(h.active(1000), true);
  assert.equal(h.active(20000), true, "還在按、錄音還沒來");
  h.ownerDone(500); // 按下之前就在播的錄音播完：不算
  assert.equal(h.active(20000), true);
  h.ownerDone(21000); // 按下之後才開始播的錄音播完
  assert.equal(h.active(21000), false);
});

test("按住講話的音量閘：錄音一直沒來，30 秒後自己放開；clear（全停）立刻放開", () => {
  assert.equal(OWNER_HOLD_MS, 30000);
  const h = createOwnerHold();
  h.start(0);
  assert.equal(h.active(29999), true);
  assert.equal(h.active(30000), false);
  h.start(40000);
  h.clear();
  assert.equal(h.active(40001), false);
});

test("按住講話時背景音樂降到 0.3，錄音播完 0.5 秒內回到 1（音量閘＋按住閘一起）", () => {
  const d = createDucker();
  const h = createOwnerHold();
  let t = 0;
  for (; t < 1000; t += 50) d.update(h.active(t), t);
  assert.equal(d.gain, 1);
  h.start(t);
  for (; t <= 5000; t += 50) d.update(h.active(t), t);
  assert.equal(d.gain, DUCK_LEVEL, "按住中（還沒有錄音）背景音樂已經降低");
  h.ownerDone(4000);
  const done = t;
  for (; t <= done + 500; t += 50) d.update(h.active(t), t);
  assert.equal(d.gain, 1);
});


test("回覆對象保留暱稱，縮短留言且不中斷代理對", () => {
  const text = "𠮷".repeat(49);
  assert.equal(replyLabel({ author: "小林", text }), `回覆 小林：${"𠮷".repeat(48)}…`);
  assert.equal(replyLabel({ author: "小林", text: "  第一行\n第二行  " }), "回覆 小林：第一行 第二行");
});

test("新動作取代前一個、取消舊姿勢，播完恢復待機", () => {
  const timers = new Map();
  const motion = new Motion();
  const face = createFace(motion);
  const pet = {
    setParameters: (p) => motion.setParameters(p),
    emote: (id) => face.emote(id),
    gaze: (x, y) => face.gaze(x, y),
    setIdle: (on = true) => { motion.idle = on; },
    wave: () => motion.wave(),
    stopWave: () => motion.stopWave(),
  };
  let seq = 0;
  const actions = createStageMotion(() => pet, {
    schedule(f, ms) { timers.set(++seq, { f, ms }); return seq; },
    cancel: (id) => timers.delete(id),
  });
  actions.play("wave");
  assert.ok(motion.waving);
  actions.play("raise-hand");
  assert.equal(motion.waving, false);
  assert.equal(motion.idle, false);
  const fold = [...timers.values()].find((t) => t.ms === 130);
  fold.f();
  for (let i = 0; i < 8; i++) motion.step(.05);
  const lifted = motion.step(.05);
  assert.ok(lifted.armRaise > .9 && lifted.armFold > .9);
  assert.equal(lifted.slots.leftHand, "open");
  actions.play("sad");
  assert.equal(timers.size, 1, "舉手的所有計時已取消");
  assert.equal(motion.target.armRaise, 0);
  assert.equal(motion.target.gazeY, 1);
  [...timers.values()][0].f();
  assert.equal(actions.active, null);
  assert.equal(motion.target.gazeY, 0);
  assert.equal(motion.idle, true);

  actions.play("startled");
  // 受驚：睜大眼、咧開寬嘴（跟驚訝的 O 型嘴區分），身體側縮抬手
  assert.ok(motion.target.eyeOpen > .9 && motion.target.mouthOpen > .4 && motion.target.mouthWide > .8);
  assert.ok(motion.target.headY > 0 && motion.target.arm > 0 && motion.target.gazeY > 0);
  actions.play("surprised");
  assert.equal(timers.size, 1, "受驚的後續姿勢已取消");
  assert.equal(motion.target.arm, 0);
  assert.equal(motion.target.gazeY, 0);
  assert.ok(motion.target.eyeOpen === 1 && motion.target.brow > 0 && motion.target.headY < 0);
  assert.ok(motion.target.mouthOpen > .8 && motion.target.mouthWide < 0);
});
