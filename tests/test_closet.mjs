import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { parseChoice, resolve, petUrl, FRAME } from "../js/glitch-closet.js";

const root = new URL("../", import.meta.url);
const { items } = JSON.parse(readFileSync(new URL("live/closet.json", root), "utf8"));
const auto = { wear: "auto", view: "half" };
const day = (s) => new Date(`${s}T12:00:00+08:00`);

test("沒選過、存壞了、衣服不在了：都跟著日期換", () => {
  for (const raw of [null, "", "{", "null", "3", '{"wear":"gone"}']) assert.deepEqual(parseChoice(raw, items), auto, String(raw));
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
  assert.deepEqual(resolve({ wear: "auto", view: "full" }, items, day("2026-12-20")), { outfit: "xmas", cos: "", view: "half" });
  assert.deepEqual(resolve({ wear: "black", view: "full" }, items, day("2026-12-20")), { outfit: "black", cos: "", view: "full" });
});
test("網址一定帶 outfit，平常那套是空字串", () => {
  assert.equal(petUrl({ outfit: "", view: "full" }), "live/pet.html?outfit=&view=full");
  assert.equal(petUrl({ outfit: "fox", view: "half" }, { edge: true }), "live/pet.html?outfit=fox&view=half&edge=1");
});
test("聖騎士穿在冬黑的骨架上；日期輪到冬黑時不會變成聖騎士", () => {
  const k = resolve({ wear: "knight", view: "full" }, items);
  assert.deepEqual(k, { outfit: "black", cos: "knight", view: "full" });
  assert.equal(petUrl(k), "live/pet.html?outfit=black&cos=knight&view=full");
  for (const d of ["2027-01-05", "2027-01-06"]) assert.equal(resolve(auto, items, day(d)).cos, "");
});
test("清單：能穿的都有縮圖和素材；別人作品的角色都附作品與作者連結", () => {
  const { img, suit, cos } = JSON.parse(readFileSync(new URL("live/show/lab/assets/assets.json", root), "utf8"));
  assert.equal(new Set(items.map((i) => i.id)).size, items.length);
  for (const i of items) {
    if (i.from) { assert.ok(i.from.work && i.from.author); for (const u of [i.from.workUrl, i.from.authorUrl]) assert.match(u, /^https:\/\/larch\.ink\//); }
    assert.ok(existsSync(new URL(i.thumb, root)), i.thumb);
    assert.ok(suit[i.outfit || "plain"], i.id);
    if (i.cos) {
      assert.equal(cos[i.cos].base, i.outfit);
      const files = Object.entries(img).filter(([n]) => n.startsWith(`cos_${i.cos}_`)); assert.ok(files.length > 50);
      for (const [n, f] of files) assert.ok(existsSync(new URL(`live/show/lab/assets/${f.split("/").pop()}`, root)), n);
    }
    if (i.full) assert.ok(img[`suit_legs_${i.outfit || "plain"}`], i.id);
  }
});
test("畫布高度超過 1300 才有下半身", () => {
  for (const f of [FRAME.home, FRAME.closet]) { assert.ok(f.cape.ch > 1300); assert.ok(f.full.ch > 1300); assert.ok(f.half.ch <= 1300); for (const v of Object.values(f)) assert.ok(v.x + v.w <= v.cw && v.y + v.h <= v.ch); }
});
