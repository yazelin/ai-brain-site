# 身體與手臂（第二十版）

照設定圖拆身體、袖子、背帶包包和手，讓她能抬手。產物先放在 `work/`（不進版控），亞澤點頭後才裝進 `live/show/lab/`。

## 重建

```bash
cd live/show/src/s02b/suit
python3 suit20.py                 # 素材 → work/lab/assets/suit_*_black.webp、assets.json（約 10 秒）
python3 patch20.py                # 把 suit20.js 接進 work/base/lab.js → work/lab/lab.js
node --check work/lab/lab.js
bash check/std20.sh               # 四個標準姿勢跟設定圖疊圖，印出輪廓重合與色差（約 7 秒）
```

只改動作（`suit20.js`、`patch20.py`）時不用跑 `suit20.py`。

`work/` 不見了：解開 `~/glitch-growth/studio/backup/冬黑第二十版-工作區-1228.tar.zst`，把 `r5/lab` 放到 `work/base`、`r8/lab/assets` 放到 `work/lab/assets`、`look/std_*.png` 放到 `work/look`。

## 檔案

| 檔案 | 做什麼 |
|---|---|
| `suit20.py` | 匯出主程式，叫下面幾支 |
| `rows20.py` | 袖子格點：垂手、舉手各一組，量自設定圖 |
| `arm20.py` | 袖子貼圖：垂手、舉手、漸入用的柔邊版 |
| `body20.py` | 空的衣服（帽子、胸口、口袋、下襬） |
| `bag20.py` | 背帶、方塊、扣環、包包 |
| `shade20.py` | 袖子影子、腋下折痕 |
| `pix20.py` | 像素塊的四個角與貼圖 |
| `handfit20.py`、`hand20.json` | 手形對到袖口的位置和大小 |
| `stdmap.py` | 設定圖 → 畫布座標，去掉灰底 |
| `suit20.js` | 動作程式 |
| `patch20.py` | 接進 `lab.js`，抬手節奏的對照表也在這裡 |
| `paths.py` | 路徑；本機有 PNG 原圖就用原圖，沒有就用 WebP |

## 檢查

都在 `check/`，輸出到 `work/look/`。

- `sh20.cjs`：任何一段動作的接觸表，可以指定範圍、倍率、底色、提亮，約 8 秒。最常用。
- `side20.py`：設定圖和現在並排、提亮。
- `glow20.py`、`pxcmp.py`：像素塊的光暈和形狀。`boxang.py`：白色方框的角度和大小。
- `rec20.cjs` 錄一段（`CW=1560`），`chk20.py` 逐格量袖寬、突跳、偏綠，`film20.py` 合成給亞澤看的影片。
- `path20.cjs`、`spd20.cjs`：肩、肘、腕每格移動多少。`warp20.cjs`：重算抬手節奏。

給亞澤看之前：八段動作逐格看過、深色提亮過、四個標準姿勢的數字沒有變差。

## 還沒做

- 8 個動作還沒換成這套袖子，做這些動作時會退回舊身體：想到了、想一想、悄悄話、擦眼淚、合掌、拍手、伸手介紹、等一下。
- 平常、冬白兩套。
- 裝正式版時要一起改取景：畫布至少寬 1500、高 1180。
