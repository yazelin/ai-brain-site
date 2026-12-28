# 身體與手臂（第二十版）

照設定圖拆身體、袖子、背帶包包和手，讓她能抬手。冬黑（`black`）、冬白（`fox`）、平常帽T（`plain`）已裝進正式版；新增一套看 `../trial/衣服標準.md`。工作檔在 `work/`，不進版控。

## 重建

```bash
cd live/show/src/s02b/suit
SUITN=black python3 suit20.py     # 冬黑素材（手形也在這一份）→ work/lab/assets/suit_*，約 10 秒
SUITN=fox python3 suit20.py       # 冬白素材
SUITN=plain python3 suit20.py     # 平常帽T素材（三套要一個一個跑，同時跑會搶寫同一份 assets.json）
python3 patch20.py                # 把 suit20.js 接進 work/base/lab.js → work/lab/lab.js
python3 install20.py              # 組一份可以實測的正式版 → work/rel
python3 check/same.py black       # 跟亞澤看過的那版逐張比，必須「不同的圖 沒有」；fox、plain 也各跑一次
python3 install20.py ../../../lab # 裝進正式版（本機直播馬上會用到，先看過直播版面）
```

- 只改動作（`suit20.js`、`patch20.py`）時不用跑 `suit20.py`。
- 新聞要更新 .11 才會換：`~/glitch-growth/studio/variants/news/gnn/deploy11/sync.sh`，每次都要亞澤同意。
- `work/` 不見了：解開 `~/glitch-growth/studio/backup/身體第二十版-工作區-1228.tar.zst`。

## 檔案

| 檔案 | 做什麼 |
|---|---|
| `kit.py` | 每套衣服自己的圖檔與數字，用環境變數 `SUITN` 選 |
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
| `install20.py` | 裝進正式版，或先組一份實測用的 `work/rel` |
| `ref20.py` | 從設定圖裁出補圖用的底稿 |
| `paths.py` | 路徑；本機有 PNG 原圖就用原圖，沒有就用 WebP |

## 檢查

都在 `check/`，輸出到 `work/look/`；直播、首頁、GNN 三支可用 `LABD=<lab 資料夾>` 指定要測哪一份，預設 `work/rel`。

| 看什麼 | 工具 |
|---|---|
| 四個標準姿勢跟設定圖疊圖，印輪廓重合與色差 | `SUITN=fox bash check/std20.sh` |
| 每個手勢從抬到放的接觸表 | `rows.sh 輸出名 "wave cheer …"` |
| 停住那一格放大 | `hold.sh 輸出名 "wave …"` |
| 任何一段動作，可指定範圍、倍率、底色、提亮 | `sh20.cjs` |
| 身體裡透出背景的小洞 | `hole20.cjs` |
| 手腕每格移動多少，抓突跳 | `spd8.cjs`；說話時用 `talk20.cjs` |
| 改程式之後素材有沒有變 | `same.py <衣服> [save]` |
| 直播各版面 | `live20.cjs 輸出.jpg black "chat:wave,story:cheer,chat:sit"` |
| 首頁照日期只載一套 | `home20.cjs 輸出.jpg 2026-12-29T04:00:00Z` |
| 沒換新身體的衣服有沒有被影響 | `live20.cjs` 新舊各拍一次相減；`reg20.cjs` |
| 像素塊的光暈、形狀、方框角度 | `glow20.py`、`pxcmp.py`、`boxang.py` |
| 錄一段、合成影片 | `rec20.cjs`、`film20.py` |
| 直播版面的動作總覽影片，字幕標動作名稱 | `demo20.cjs 輸出.mp4 "plain:chat:wave:揮手:2,…"` |
| 袖子格線、切線疊在補圖上，量 `kit.py` 的數字用 | `SUITN=plain python3 check/grid20.py` → `work/look/grid.png` |

給亞澤看之前：每個手勢逐格看過、深色提亮過、四個標準姿勢的數字沒有變差、直播與 GNN 版面實拍過。

## 還沒做

- 羊羔絨、厚毛邊、聖誕裝還是舊身體。
- 抱胸、捧著光、偵探等 8 種姿勢沒有專屬手勢，先用最接近的手勢演。
