import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { parseChoice, resolve, petUrl, FRAME } from "../js/glitch-closet.js";

const root = new URL("../", import.meta.url);
const { items } = JSON.parse(readFileSync(new URL("live/closet.json", root), "utf8"));
const auto = { wear: "auto", view: "half" };
const day = (s) => new Date(`${s}T12:00:00+08:00`);

test("沒選過、存壞了、衣服不在了、還沒開放：都跟著日期換", () => {
  for (const raw of [null, "", "{", "null", "3", '{"wear":"gone"}', '{"wear":"knight"}']) assert.deepEqual(parseChoice(raw, items), auto, String(raw));
});
test("衣服和顯示方式各自檢查，一個壞掉不影響另一個", () => {
  assert.deepEqual(parseChoice('{"wear":"fox","view":"full"}', items), { wear: "fox", view: "full" });
  assert.deepEqual(parseChoice('{"wear":"gone","view":"full"}', items), { wear: "auto", view: "full" });
  assert.deepEqual(parseChoice('{"wear":"fox","view":"x"}', items), { wear: "fox", view: "half" });
});
test("跟著日期換沿用首頁原本的輪流", () => {
  assert.equal(resolve(auto, items, day("2026-07-01")).outfit, "");
  assert.deepEqual(new Set([resolve(auto, items, day("2027-01-05")).outfit, resolve(auto, items, day("2027-01-06")).outfit]), new Set(["black", "fox"]));
});
test("聖誕裝沒有全身圖，選全身也改半身", () => {
  assert.deepEqual(resolve({ wear: "auto", view: "full" }, items, day("2026-12-20")), { outfit: "xmas", view: "half" });
  assert.deepEqual(resolve({ wear: "black", view: "full" }, items, day("2026-12-20")), { outfit: "black", view: "full" });
});
test("網址一定帶 outfit，平常那套是空字串", () => {
  assert.equal(petUrl({ outfit: "", view: "full" }), "live/pet.html?outfit=&view=full");
  assert.equal(petUrl({ outfit: "fox", view: "half" }, { edge: true }), "live/pet.html?outfit=fox&view=half&edge=1");
});
test("清單：能穿的都有縮圖和素材；別人作品的角色都附作品與作者連結", () => {
  const { img, suit } = JSON.parse(readFileSync(new URL("live/show/lab/assets/assets.json", root), "utf8"));
  assert.equal(new Set(items.map((i) => i.id)).size, items.length);
  for (const i of items) {
    if (i.from) { assert.ok(i.from.work && i.from.author); for (const u of [i.from.workUrl, i.from.authorUrl]) assert.match(u, /^https:\/\/larch\.ink\//); }
    if (i.soon) continue;
    assert.ok(existsSync(new URL(i.thumb, root)), i.thumb);
    assert.ok(suit[i.outfit || "plain"], i.id);
    if (i.full) assert.ok(img[`suit_legs_${i.outfit || "plain"}`], i.id);
  }
});
test("畫布高度超過 1300 才有下半身", () => {
  for (const f of Object.values(FRAME)) { assert.ok(f.full.ch > 1300); assert.ok(f.half.ch <= 1300); for (const v of Object.values(f)) assert.ok(v.x + v.w <= v.cw && v.y + v.h <= v.ch); }
});
