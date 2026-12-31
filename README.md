<div align="center">
  <img src="images/avatar.webp" width="128" alt="格莉奇頭像">
  <h1>格莉奇OS · Glitch</h1>
  <p><strong>只有 4KB 記憶體的 AI 機器人女孩 VTuber，把自己的房間做成了一套瀏覽器桌面 OS。</strong></p>
  <p>
    <a href="https://yazelin.github.io/ai-brain-site/"><strong>立即啟動格莉奇OS</strong></a>
    ·
    <a href="https://github.com/yazelin/ai-brain-site/discussions">留言給格莉奇</a>
  </p>
</div>

![格莉奇OS 桌面、角色與關於我視窗](images/glitch-os-preview.jpg)

格莉奇OS 是「AI 腦 · 容量不足」LINE 貼圖角色格莉奇（Glitch）的互動式個人網站。它以 WebOS／桌面環境呈現角色設定、日記、貼圖、留言與 AI 聊天，前端不依賴框架或建置工具，直接由 GitHub Pages 發佈。

## 現有功能

| 功能 | 現況 |
| --- | --- |
| 桌面／手機 OS 體驗 | 桌面版提供可拖曳、縮放與切換層級的視窗；手機版改為四欄 App 主畫面、狀態列、Dock 與全螢幕 App |
| 格莉奇桌寵 | 角色常駐桌面、隨機對話泡泡；點擊即可開啟聊天並揮手。桌寵是**會動的 2D 骨架**（[glitch-2d](https://github.com/yazelin/glitch-2d)），會呼吸、眨眼、講話時嘴型跟著音量走。表情（開心／發呆／當機／睡眠）：聊天回覆夾 `[emote:...]` 標記時切換，閒置時也會偶爾自己換。骨架載不起來就退回原本的靜態立繪 |
| AI 聊天 | LINE 風格介面，由 Cloudflare Worker 注入格莉奇人設，再轉送自架 `gemini-web` |
| 長期記憶 | 聊天歷史與摘要進度存在本機 IndexedDB；每累積 10 則新訊息會自動更新可編輯的記憶摘要 |
| AI 畫圖 | 前端不再用關鍵字判斷；由格莉奇自己決定要不要畫，回覆中夾帶標記即觸發生圖；成品自動存進虛擬 `~/下載/` |
| 專屬音樂 | 「音樂」App 以 iframe 內嵌獨立站 [glitch-music](https://github.com/yazelin/glitch-music)（開窗才載）；獨立站是可安裝的音樂播放器 PWA，支援離線與鎖屏控制 |
| 看圖與檔案 | 圖片可縮放、拖曳、全螢幕與下載；虛擬檔案系統保存在目前瀏覽器 |
| 心情日記 | 依月份與文字／插畫篩選；GitHub Actions 每天從世界新聞與 Giscus 留言取得靈感，自動累積新文章 |
| 格莉奇工作中 | 看 glitch-agent 的即時狀態：上線／休眠、電量（電池樣式）、今天做了什麼與最近 7 天長條圖、玩過的作品、作品製作進度、4KB 記憶體用量、Larch API 巡檢。訪客看公開版；亞澤用狀態台同一組帳密登入後看完整版（處理紀錄、私訊、完整小紙條、作品日誌）。視窗開著才每 60 秒重抓 |
| 角色內容 | 完整角色設定、18 張 LINE 貼圖（格莉奇與黑洞先生各 9 張）、4KB 記憶體狀態與 Giscus 討論區 |
| 自我介紹配音 | 「關於我」視窗裡格莉奇與黑洞先生各有一段自介，按一下就聽得到，逐字稿同時顯示。格莉奇是網站版（現實中的她）：文字在 `persona.json` 的 `siteIntro`，由她在 .11 以自己的聲音（聲音來源：王免，AI 合成）配音並寫回逐字稿。黑洞先生的音檔與逐字稿來自 [glitch-vn](https://github.com/yazelin/glitch-vn)（`tools/gen_intro.py`），用 `scripts/sync_intro.py` 同步過來 |
| 個人化 | 分頁設定中心可完整查看聊天紀錄與記憶摘要，並獨立管理桌布、桌寵與系統資訊 |
| PWA／離線 | 桌面提供「安裝 App」入口；Android／桌面可叫出原生安裝提示，iOS 提供加入主畫面步驟。Service Worker 快取 app shell、專屬單曲與已載入資產，離線仍可開機、聽歌並查看本機聊天歷史 |

> 聊天、記憶摘要、AI 畫圖與 Giscus 留言需要網路。離線模式不會產生新的 AI 回覆。

## 系統架構

```mermaid
flowchart LR
    Browser["瀏覽器 PWA<br>HTML · CSS · JavaScript"]
    IDB["IndexedDB<br>聊天 · 記憶 · 桌布 · 圖片"]
    SW["Service Worker<br>離線 shell 與資產快取"]
    Worker["Cloudflare Worker<br>人設 · CORS · 限流"]
    Gemini["自架 gemini-web<br>文字與圖片生成"]
    Giscus["Giscus<br>GitHub Discussions"]
    Actions["GitHub Actions<br>每日文章與角色素材"]
    Repo["posts.json · images/"]
    Pages["GitHub Pages"]

    Browser <--> IDB
    Browser <--> SW
    Browser -->|/chat · /summarize · /img| Worker
    Worker -->|專用 consumer key| Gemini
    Browser <--> Giscus
    Actions --> Gemini
    Actions --> Repo
    Repo --> Pages
    Pages --> Browser
```

### 前端

- `index.html` 包含完整桌面 UI、視窗管理、聊天、日記、設定、檔案與看圖功能。
- `manifest.webmanifest` 提供 PWA 名稱、主題色與應用程式圖示。
- `index.html` 提供 SEO description、canonical、Open Graph／Twitter Card，以及 Android／iOS PWA 安裝入口。
- `sw.js` 分離短生命週期 shell 與長生命週期 asset cache：先優先快取開機頭像與 app shell，再背景暖載入角色圖片；HTML network-first、動態 JSON stale-while-revalidate、資產 cache-first。
- `scripts/update_sw_hashes.py` 依 shell／asset 真實檔案內容產生兩組 cache hash，不需手動調整 `vN` 版號。
- `posts.json` 與 `wallpapers.json` 是可累積的內容索引。

### 聊天後端

`worker/worker.js` 是公開前端與 AI 服務之間的安全邊界：

1. 確認允許的 Origin，處理 CORS。
2. 以記憶體內計數器限制每個 IP 每分鐘最多 12 次請求。
3. 為聊天注入格莉奇的繁體中文人設與本機記憶摘要。
4. 將 `/chat`、`/summarize`、`/img` 轉送到自架 `gemini-web`；`POST /img` 每人每天限 `IMG_DAILY_LIMIT` 張（存 D1）。
5. 從 Cloudflare secret 注入 `GEMINI_API_KEY`；key 不會進入前端或 Git 歷史。

目前文字模型預設為 `gemini-2.5-flash`，圖片模型預設為 `gemini-2.5-flash-image`，都可透過 Worker vars 覆寫。

### 每日格莉奇日記

`.github/workflows/daily-post.yml` 每天台北時間 22:10 執行 `scripts/generate_post.py`：

1. 使用 Google Search grounding 蒐集不同地區、非災難／政治爭議類的當日新聞。
2. 以 GitHub Comment ID 排除已使用留言，再從最近 12 筆未使用的 Giscus 留言中優先挑選粉絲互動；舊文章則以留言原文相容去重。
3. 奇數日期產生插畫、偶數日期產生文字；手動執行可用 `force_image` 強制畫圖。
4. 為文章保留新聞靈感、引用的粉絲留言與穩定留言 ID，插畫可疊上符合情境的角色貼圖。
5. 將文章附加到 `posts.json`，圖片存入 `images/posts/`，再由 Actions bot commit 與 push。

同一天重跑會新增文章與遞增圖片檔名，不會覆蓋既有內容。

## 本機預覽

前端沒有 npm 相依或編譯步驟；請用 HTTP server 開啟，避免直接讀取 `file://` 導致 Service Worker 或模組行為不同。

```bash
git clone https://github.com/yazelin/ai-brain-site.git
cd ai-brain-site
python3 -m http.server 8000
```

瀏覽 <http://localhost:8000>。靜態介面、IndexedDB 與 PWA 可直接測試；若要讓本機聊天可用，請把精確 Origin（例如 `http://localhost:8000`）加入 Worker 的 `ALLOWED_ORIGINS` 後重新部署。

## 部署與設定

### GitHub Pages

正式站由 `main` 分支根目錄發佈：

- 網址：<https://yazelin.github.io/ai-brain-site/>
- Source：`main` / `/`
- HTTPS：啟用

推送到 `main` 後，GitHub Pages 會自動重建網站。

修改 `index.html`、manifest、JSON 或圖片後，執行 `python scripts/update_sw_hashes.py`。現有內容生成腳本會自動執行它；PR workflow 會檢查 hash，直接推送到 `main` 時也會自動補正並寫回。


### 角色自介配音

格莉奇的自介由每日工作流程同步，詳見下方「格莉奇自己維護首頁自介」。黑洞先生的配音與逐字稿來自 glitch-vn，可用以下指令同步。

```bash
python3 scripts/sync_intro.py        # 複製音檔 + 回填 index.html 的 SAID
python3 scripts/update_sw_hashes.py  # 音檔進 WARM_ASSETS，快取版號要跟著捲
node tests/say_test.mjs              # 真的按下去驗，不是檢查 HTML 有沒有那顆鈕
```

**音檔一定要複製一份進來**，不可以直接指到 `/glitch-vn/` 底下：Service Worker 的
scope 只到這個站，指過去的話離線抓不到，症狀是裝了 App 之後按鈕沒反應。

### 格莉奇的造型描述

`persona.json` 的 `characters.glitch` 拆成三段：

| 欄位 | 內容 |
|---|---|
| `identity` | 不隨服裝變的特徵（髮型、天線裝置、ERROR 牌、choker、手環…）。跟 [ai-comic-starter](https://github.com/yazelin/ai-comic-starter) 的 `story/cast.json` **逐字相同** |
| `outfits.A` | 三視圖 `images/glitch-sheet.webp` 那套：長版帽 T、彩虹垂環、裸腿、無包。日記配圖與漫畫都用這套 |
| `outfits.B` | 桌寵立繪那套（裙、斜背包、單邊過膝襪）。正典是 `images/pet*.webp` 那組立繪本身，**沒有三視圖**——產過三次，每次都在某一項跟立繪對不上，所以改用立繪當準 |

正典是圖：Outfit A 看 `images/glitch-sheet.webp`，Outfit B 看 `images/pet*.webp`。這段文字只是把圖上的東西寫下來。

格莉奇多一張 `images/pet-plain.webp`（清醒、看著鏡頭、平常說話的臉），由
`scripts/generate_pet.py --emote plain` 產生。原本的 `pet.webp` 眼神飄開、嘴微張、
另一隻手垂著，讀起來是「人在這裡但還沒開機完成」——當角色第一印象很準，當不了
正常講話的臉。視覺小說那邊 66 張對話卡有一半掛在它身上，整個遊戲看起來像她八成五
時間半夢半醒，所以補了這張。桌寵本身還是用 `pet.webp`，沒有改。

黑洞先生另外有兩張狀態立繪：`images/pet-blackhole-hungry.webp`（六隻腳、西裝鬆垮）與
`images/pet-blackhole-full.webp`（十隻腳、西裝撐滿），由 `scripts/generate_blackhole_states.py`
產生，給《格莉奇與黑洞先生》那款視覺小說用，網站本身沒有用到，也不在 sw.js 的預快取清單裡。

> 產他的圖時 chroma key 要用洋紅 `#ff00ff`。桌寵那支用的黃色 `#ffff00` 會把他的卡其色禮帽
> 一起去掉，成品的帽子會整片變透明，貼在白底上看起來像「模型把帽子畫成灰色」——生了四輪
> 都以為是生圖不聽話，其實問題在去背。驗法：把去背結果貼到洋紅底上，透明的地方會現形。要改造型，改 `persona.json` 就好，`generate_*.py`
一律透過 `scripts/persona.py` 的 `sheet(outfit)` 取用——各寫一份是造型漂掉的原因。
改完跑 `python3 scripts/check_character_sync.py` 跟漫畫 repo 對一次。

> 改了 `persona.json`（人設、角色表或貼圖清單）之後，除了重跑 `scripts/update_sw_hashes.py`，還必須重新部署 Cloudflare Worker。Worker 是在 build time 用 `import PERSONA from "../persona.json"` 打包進去的，前端則是 runtime `fetch`；只改一邊會讓兩邊的貼圖清單不同步，結果是格莉奇講出來的貼圖編號前端不認得，標記會被靜默丟掉。

### Cloudflare Worker

需要 Node.js 與 Wrangler：

```bash
cd worker
npx wrangler secret put GEMINI_API_KEY
npx wrangler deploy
```

`worker/wrangler.toml` 內的非機密設定：

| Var | 用途 | 預設／範例 |
| --- | --- | --- |
| `GEMINI_WEB_BASE_URL` | `gemini-web` 的 Google GenAI 相容端點 | `https://ching-tech.ddns.net/gemini-web` |
| `MODEL` | 聊天與摘要模型 | `gemini-2.5-flash` |
| `IMAGE_MODEL` | 聊天生圖模型；未設定時使用程式預設 | `gemini-2.5-flash-image` |
| `ALLOWED_ORIGINS` | 可呼叫 Worker 的完整 Origin，逗號分隔；`null` 代表 sandbox iframe（Larch 的 HUD 與小遊戲卡） | `https://yazelin.github.io,http://localhost:*,https://localhost:*,null` |
| `IMG_DAILY_LIMIT` | 每人（同 IP）每天（台北日期）能送幾次 `POST /img`；0 或負數＝不限 | `10` |

若 Worker 網址改變，也要同步修改 `index.html` 中的 `CHAT_URL`、`SUM_URL` 與 `IMG_URL`，以及 `larch/hud/glitch-phone.html` 的 `IMG`。

每日出圖額度存在 D1（跟語音節點同一個庫 `glitch-nodes`，表 `img_quota`、`img_jobs`）。第一次部署或新增 migration 後要先套用：

```bash
cd worker
npx wrangler d1 migrations apply glitch-nodes --remote
npx wrangler deploy
```

沒套 migration 時 Worker 會退回記憶體計數（isolate 回收就歸零、各機房各算各的），不會壞掉，但額度等於沒擋。

**白名單與 `null`。** Larch 的 HUD 與小遊戲卡是 `srcdoc` 加 `sandbox="allow-scripts"`、`referrerpolicy="no-referrer"` 的 iframe，送出的 Origin 是字串 `null`，沒有 Referer（2026-11-16 用 Chrome 照同樣的框實測）。`null` 鎖不到 larch.ink，任何網站的 sandbox iframe 都長這樣，所以真正擋濫用的是每人每天的出圖額度與每分鐘限流。舊版 Worker 對白名單外的 Origin 回 `access-control-allow-origin: null`，瀏覽器會拿它比對 sandbox 的 `Origin: null`，等於一直放行所有 sandbox iframe；現在白名單外不給這個標頭，`null` 要明寫才放行，拿掉就真的關掉。

**額度怎麼算。** 「每人」是同一個 `CF-Connecting-IP`（先做 SHA-256 才存，D1 裡沒有原始 IP），「每天」是台北日期。網站與 Larch 共用同一份額度：只對某個 Origin 設限沒有用，`curl` 可以自己填 Origin。送單前先佔一格（一句 SQL 完成，同時兩個請求不會一起擠過最後一格），上游送單失敗或 job 最後畫失敗就把那格還回去。同一個學校或公司網路的人共用一份；手機換基地台換了 IP 會多拿到額度。

### GitHub Actions secrets 與 variables

| 名稱 | 類型 | 使用位置 | 說明 |
| --- | --- | --- | --- |
| `GEMINI_API_KEY` | Secret | 每日日記 | 與 Cloudflare Worker 共用同一把 `gemini-web` 專用 consumer key |
| `GEMINI_WEB_BASE_URL` | Secret | 每日日記 | 自架 `gemini-web` base URL；未設定時腳本會改打 Google 官方端點 |
| `GEMINI_IMAGE_MODEL` | Repository variable | 每日日記 | 選用；未設定時使用 `gemini-2.5-flash-image` |
| `CODEX_IMAGE_KEY` | Secret | 頭像／桌寵／桌布 workflows | `codex-image-service` 金鑰 |
| `CODEX_IMAGE_BASE_URL` | Secret | 頭像／桌寵／桌布 workflows | `codex-image-service` base URL |
| `GITHUB_TOKEN` | Actions 內建 | 所有會寫回 repo 的 workflow | commit、push 與讀取 Discussions |

手動素材 workflows：

- `generate-avatar.yml`：重建 `images/avatar.png`。
- `generate-pet.yml`：生成桌寵、去除 chroma key 背景並裁切透明邊界；`emote` 輸入可只重生單一表情差分（happy／thinking／error／sleep）。
- `generate-wallpaper.yml`：生成新桌布，附加到 `wallpapers.json`。
- `pwa-cache-hash.yml`：檢查或自動同步 shell／asset 內容 hash。

## 資料、隱私與限制

- 聊天紀錄、記憶摘要、使用者桌布及 AI 生成圖片都存在目前瀏覽器的 IndexedDB，不會同步到其他裝置。
- 使用 AI 功能時，最近 16 則文字訊息與記憶摘要會送往 Cloudflare Worker，再交由 `gemini-web` 處理。
- 清除網站資料會一併刪除本機聊天歷史、記憶、桌布與虛擬下載檔案；目前沒有雲端復原機制。
- Giscus 只在開啟「留言」視窗時載入，留言會公開保存於本 repo 的 GitHub Discussions。
- Worker 的每 IP 每分鐘限流保存在 isolate 記憶體中，isolate 回收後會重置；它是輕量防連點，不是持久配額系統。每天的出圖額度另外存在 D1，不受 isolate 回收影響。
- PWA 快取不包含跨域聊天／生圖 API，因此離線時只能使用已快取內容與本機資料。
- 被別的網站用 sandbox iframe 嵌入時（例如 Larch 的小遊戲卡），瀏覽器不給 localStorage、IndexedDB 與 Service Worker：站會以「網路模式」開機，聊天、日記等照常運作（資料改存在記憶體），但那個環境裡什麼都不會被記住。

## 專案結構

```text
.
├── index.html                  # WebOS UI 與前端邏輯
├── manifest.webmanifest        # PWA manifest
├── sw.js                       # Service Worker
├── persona.json                # 格莉奇（與黑洞先生）人設單一來源：語氣、造型、貼圖清單
├── robots.txt                  # 搜尋引擎爬取規則
├── sitemap.xml                 # 正式站 sitemap
├── posts.json                  # 日記內容索引
├── wallpapers.json             # 桌布索引
├── images/                     # 角色、貼圖、桌布、PWA 圖示與文章圖片（除了 PWA 圖示全是 WebP）
├── js/
│   ├── tags.js                 # 解析聊天回覆裡的 [sticker:...] / [draw:...] / [emote:...] 標記
│   ├── glitch-at-work.js       # 「格莉奇工作中」App 的畫面、輪詢、主人登入
│   └── glitch-at-work-data.js  # 同一個 App 的資料層（抓資料、整理欄位、口吻），純函式有單元測試
├── data/
│   └── glitch-at-work-sample-*.json  # 「格莉奇工作中」的假資料（public／full／empty），只給開發測試用
├── worker/
│   ├── worker.js               # Cloudflare Worker：chat / summarize / img
│   └── wrangler.toml           # Worker 部署設定
├── glitch2d/                   # 桌寵骨架執行期（抄自 glitch-2d，用 sync_glitch2d.py 同步）
│   ├── pet.js                  # 掛載與對外介面：表情、揮手、嘴型、視線、收掉
│   ├── rig.json                # 角色設定，貼圖指向 images/glitch2d/
│   └── engine/                 # motion／geometry／renderer／audio 四支模組
├── live/                       # 直播頁（glitch-vtuber 的畫面）
│   ├── index.html              # 版面：形象、字幕、視覺小說區、留言欄、進場
│   ├── stage.js                # 連中繼、套事件、重畫、依序播聲音
│   └── state.js                # 事件協定與歸約，抄自 glitch-vtuber 的 src/events.mjs
├── scripts/
│   ├── generate_post.py        # 每日新聞／留言驅動的日記產線
│   ├── generate_avatar.py      # 頭像生成
│   ├── generate_pet.py         # 桌寵生成與去背
│   ├── generate_wallpaper.py   # 桌布生成與索引累積
│   ├── update_sw_hashes.py     # 依內容產生 PWA cache hash
│   ├── persona.py              # 讀取 persona.json 的共用角色設定
│   ├── check_character_sync.py # 比對 ai-comic-starter 的角色造型有沒有漂掉
│   ├── sync_glitch2d.py        # 同步／檢查桌寵骨架有沒有跟 glitch-2d 漂掉
│   └── remove_chroma_key.py    # 去背工具
├── tests/
│   ├── test_generate_post.py   # 日記產線與人設載入的單元測試
│   ├── test_tags.mjs           # 標記解析（parseTags）的單元測試
│   ├── test_glitch_at_work.mjs # 「格莉奇工作中」資料層、登入、退回公開版的單元測試
│   ├── test_live_state.mjs     # 直播頁的事件歸約、等待畫面、pet.js 視線的單元測試
│   └── hud_draw_e2e.mjs        # 格莉奇手機畫圖的端到端測試（本機 wrangler＋假上游＋Chrome，不在 CI 跑）
└── .github/workflows/          # 每日與手動素材自動化，以及 CI 檢查
```

## 桌寵是活的：glitch-2d 骨架

桌面右下角那位不再是換圖，是 [glitch-2d](https://github.com/yazelin/glitch-2d) 的原生 2D 骨架在跑：21 個部件、網格形變、WebGL 繪製，執行期沒有 Live2D、Cubism 或 Pixi。她會呼吸、會眨眼、點她會揮手，按「聽我自我介紹」時嘴型跟著音量走。

**怎麼接的。** `glitch2d/pet.js` 匯出 `mountPet(canvas)`，回傳的 handle 有這幾件事：`emote(id,hold)`、`wave()`、`speak(url)`、`stopSpeaking()`、`gaze(x,y)`、`dispose()`，另外有 `blink()`、`setView(name)` 與幾個驗收用的唯讀值（`speaking`、`waving`、`mouthOpen`）。`gaze(x,y)` 是直播頁用的，x、y 介於 -1 到 1（x 負的看畫面左邊），記住的視線在 `emote()` 與回到平常臉之後會疊回去，換表情不會轉回正前方；首頁沒用到。`index.html` 的 `petEmote()` 前面加一段：骨架掛得起來就呼叫它，掛不起來就走原本換圖那條路，兩條路的呼叫介面一樣。handle 也掛在 `window.petRig`，主控台可以直接 `petRig.emote('happy')`、`petRig.wave()` 試。

**三層退路。** WebGL 開不起來換 Canvas 2D；兩個都失敗、或 `rig.json` 與貼圖沒下載完，就維持原本的 `images/pet-*.webp` 靜態立繪，畫面不會開天窗。實測過三種情境都會落在該落的地方。

**表情對應。** `happy` 直接對上骨架的 happy；`thinking` 用 curious 加視線飄開；`sleep` 用 sleepy 加閉眼；`error` 是眼睛半閉、嘴張開，抖動與色偏交給 CSS（開機畫面那組故障感）。**還缺的是螺旋眼**，那要在臉部圖集加一組虹膜差分，不是參數能生出來的。

**素材與離線。** 8 張執行期貼圖從 PNG 8.2 MB 轉成 WebP 共 0.7 MB，放在 `images/glitch2d/`，跟其他角色圖一樣走 asset cache 背景暖載；engine 與 rig.json 進 shell cache。改完貼圖或 engine 記得跑 `python3 scripts/update_sw_hashes.py`。

**更新方式。** glitch-2d 有新版就跑 `python3 scripts/sync_glitch2d.py --write`，再跑一次 `update_sw_hashes.py`。不帶 `--write` 是檢查模式，會告訴你哪一份漂掉了。

**耗電。** 桌寵是常駐的，所以畫面更新壓在 32fps，捲出視窗或分頁切走就不畫；`prefers-reduced-motion` 會關掉待機晃動與當機抖動。

## Larch 版《格莉奇日記》

日記每晚也同步成 Larch 作品《格莉奇日記》（`larch/config.json` 的 `project_id`）：一個月一章，打開是月曆，點一天，格莉奇把那天的日記一句一句講給你聽。

- **每晚同步**：`daily-post.yml` 發完日記後跑 `scripts/larch_sync.py`，先產日記頁背景（`larch/bg/`）和月曆的 200px 縮圖（`larch/thumbs/`）推上去，等 Pages 部署好再更新 Larch 的白板、標題畫面與對話框（`larch/ui/`）、月曆（`larch/calendar.html`）。有新日記的晚上自動更新市集版，版號是日期（`v26.11.04`）。
- **介面**：格莉奇OS 的全息桌面。四個畫面共用一張生圖的全息壓克力視窗框（`larch/ui/window.webp`，CSS 與 Pillow 都照 `130 77 82 75` 切九格）。標題畫面先跑 BIOS 開機；月曆是「記憶體磁區」，文字日放一張貼圖；日記頁左欄是標題、右邊是插畫，文字日的內文交給對話框逐句講。
- **本機預覽**：`python3 scripts/larch_sync.py --local _preview.json`，再用 larch-preview 開 `_preview.json`，不會連 Larch。
- **格莉奇手機**（右上角 HUD，`larch/hud/glitch-phone.html`）：聊天走 phone-chat-relay；讀者請她畫圖時，她在回覆裡放跟格莉奇OS 同一套的 `[draw:glitch|英文 prompt]` 或 `[draw:none|…]` 標記（手機版不疊貼圖），HUD 照網站的先打後查：`POST /img` 拿 jobId，每 3 秒 `GET /img?job=` 查到完成或失敗，最多等 10 分鐘。
  - **jobId 存在對話紀錄裡**（跨週目保留的 `glitch_chat` 變數），圖本身只放記憶體：一張圖的 data URL 動輒上 MB，Larch 的字串變數超過 10 萬字會整筆丟掉。重新整理或關掉再來時，畫到一半的馬上接著查，畫好的等打開手機才用 jobId 回 Worker 重新載入。收起手機時輪詢照跑。網路斷了連續 5 次就先停，狀態留著，下次打開再接。gemini-web 目前不清舊 job，所以畫好的圖之後也載得回來；哪天上游開始清，就會顯示「這張圖已經找不到了」。
  - **看大圖與另存**：點圖開燈箱，HUD 框撐到 Larch 允許的最大 640×640，圖保持比例放大，下面一行「按右鍵或長按可以另存」；點背景或按 Esc 關回原尺寸，點圖本身不關。沒有下載鈕：Larch 的框沒有 `allow-downloads`，框裡的 `<a download>` 會被瀏覽器靜默擋掉（2026-11-16 用 Chrome 實測，拿掉 sandbox 的同一個連結就下載得到）。
  - **測試**：`node tests/hud_draw_e2e.mjs`，起本機 `wrangler dev`（本機 D1、假 gemini-web、假轉接站）和一個照 Larch 播放器建框的假宿主（額度用 `--var IMG_DAILY_LIMIT:3` 壓小，少畫幾張就測到上限），涵蓋送出、輪詢、完成、燈箱、失敗、上游掛掉、額度用完、重新整理與收起後接回，以及 Worker 重開後額度仍在。把白名單的 `null` 拿掉再跑（`E2E_ALLOWED_ORIGINS=https://yazelin.github.io`）畫圖相關項目應該全部失敗。

## 格莉奇工作中

資料來自 .11 上的 glitch-agent，格式照 glitch-agent 的 `docs/公開狀態資料.md`（version 1）。

| 用途 | 網址 |
|---|---|
| 公開版 | `GET https://ching-tech.ddns.net/glitch/public/status.json`（404＝她還沒開始回報） |
| 完整版 | `GET https://ching-tech.ddns.net/glitch/api/full.json`，帶 `Authorization: Bearer <通行證>` |
| 主人登入 | `POST https://ching-tech.ddns.net/glitch/_glitch/token`，body `{user, password}`，回 `{token, expiresAt}`；401 帳密錯、429 錯太多次 |
| 登出 | `POST https://ching-tech.ddns.net/glitch/_glitch/token/revoke`，帶同一個 Bearer |

- 密碼只在送出那一下使用，送完就清掉輸入框，不存任何地方。這台瀏覽器只記通行證：localStorage `glitch-at-work-owner-token`，值是 `{token, expiresAt}`，過期就當沒登入。
- 完整版回 401／403：清掉本機通行證、提示「登入過期，請重新登入」、退回公開版。完整版連不到：退回公開版並標示，通行證留著。
- 公開網址回來的資料就算帶了 `full: true` 也只照公開版整理，私人欄位一律不收。外來文字一律用 `textContent` 放進畫面，連結只放行 http(s)。
- 開發測試：網址加 `?glitchAtWorkFixture=public|full|empty` 改讀 `data/` 裡的假資料。
- 測試：`node --test tests/test_tags.mjs tests/test_glitch_at_work.mjs`。

## 幫格莉奇換裝

桌面的「幫格莉奇換裝」App。玩家選的衣服和半身／全身存在自己的瀏覽器（localStorage `glos-closet`），首頁右下角的她跟著換；沒選過就照日期輪流（`live/lab-pet.js` 的 `petOutfit`）。

- `live/closet.json`：衣服清單。新增一套就加一筆：`outfit` 是 `lab.js` 的衣服代號，`full` 是有沒有下半身，`thumb` 是縮圖；穿在別套骨架上的扮裝加 `cos`（聖騎士是 `outfit: black`＋`cos: knight`）。別人作品的角色要填 `from`（作品、作者與連結）。衣服正本在私人 repo `glitch-wardrobe`。
- `live/pet.html`：只放會動的她，背景透明，首頁和更衣室用 iframe 嵌入。`lab.js` 一個頁面只能跑一份，換衣服、換顯示方式都是換一張這個頁面。
- `js/glitch-closet.js` 管選擇、網址和嵌入；`js/glitch-closet-app.js` 畫更衣室。更衣室開著時，首頁的她先收起來。
- 聖騎士的「騎士宣誓」是 `lab.js` 裡 16:9 的聖堂鏡頭：`pet.html` 的 `petOath()` 開演，切進切出時發 `pet-scene`，更衣室把畫面放大到整個視窗。首頁不演。直播 90 秒內只演一次，更衣室用 `LAB.S.oathGap = 0` 放開。
- 首頁拿到的 `petRig` 是 iframe 裡的物件，給它的檔案網址要用完整網址，相對路徑會從 `live/` 算起。
- 她的程式（`live/`、更衣室）不在 `sw.js` 的 shell 清單，走 network-first；改成 cache-first 會讓回訪的人新舊程式混用（12-31 聖騎士穿成冬黑）。`pet.html` 發現自己拿到舊的會清快取重載一次。
- 測試：`node --test tests/test_closet.mjs`。

## 直播頁

`live/` 是 [glitch-vtuber](https://github.com/yazelin/glitch-vtuber) 的畫面：格莉奇帶大家看視覺小說、讀留言聊天時，觀眾開這頁看。大腦把事件推到中繼，直播頁用 WebSocket 收，套進 `live/state.js` 的歸約後重畫。

- **網址參數**：`?relay=` 指定中繼，只在頁面開在本機（localhost、127.0.0.1）時有效，而且只放行本機的中繼，其他一律退回預設 `ws://127.0.0.1:8787`。公開站上不理 `?relay=`，只連 `live/stage.js` 的 `PROD_RELAY`；正式中繼還沒有，所以是 `null`，公開站不開任何連線，只顯示等待畫面（免得一條連結就能讓別人的中繼冒用格莉奇的字幕與聲音）。連上時右上角顯示中繼主機。`?broadcast=1` 給錄影用，不顯示進場按鈕與連線狀態，版面固定 1280×720，錄影的 Chrome 要開 `--autoplay-policy=no-user-gesture-required`。
- **版面**：左欄是標題列、視覺小說區（背景、講者、台詞、選項與票數）、字幕；右欄上面是留言、下面是格莉奇半身。視覺小說區固定 16:9、整塊不被任何區塊蓋到，1280×720 時約 952×536，右欄 304 寬。形象固定用 `rig.json` 的 `bust` 取景，再由 `live/index.html` 的 CSS 放大畫布、只露出頭頂到腰（取景框是 `#pet` 上的 `--fx`、`--fy`、`--fw`、`--fh`），揮手舉起的手留在框內。大腦送 `layout` 事件換版面：`vn` 一般、`choice` 把選項放大、`talk`（沒在帶看：大腦一開、開播後聊天、一章看完）收起視覺小說區，她站到左邊中間照高度放大到頭頂到腰，留言欄拉成整條右欄，字幕在她腳下。投票結束時大腦送 `options` 為空陣列的 `vn_choices`，選項框收起來。手機寬度改成上下排、整頁捲動，背景保持 16:9，台詞與選項排在背景下方，半身與留言並排。
- **聲音**：照收到的順序一則一則播。`say` 走 `pet.speak()` 帶嘴型，`vn_line` 的作品音檔與亞澤的 `owner_audio` 用一般 `<audio>`；`stop` 立刻停掉人聲並清掉排隊；`stop` 帶 `what: 'glitch'`（亞澤按住講話）只停格莉奇的聲音，作品正在播的台詞降到 0.3 音量播完，亞澤的錄音照播；`what: 'all'`（靜音）連背景音樂一起停。`vn_bgm` 是播放器的背景音樂，照作品設的音量一直循環播，格莉奇或亞澤的聲音在播時降到 0.3 倍，講完 0.5 秒內回來（`createDucker`）；收到 `stop what:'glitch'`（亞澤按住講話）起也降低，直到他的錄音播完或 30 秒逾時（`createOwnerHold`）；`vn_sfx` 是音效，播一次。背景音樂記在狀態裡，重連時從快照接著播。觀眾要先按「進場」瀏覽器才准播聲音，沒按也看得到字幕與台詞。
- **形象**：`say` 的 `emote` 交給 `pet.emote()`，`gaze`（`{x, y}`）交給 `pet.gaze()`；沒帶 gaze 的句子（回亞澤的）看鏡頭。開播那一刻揮一次手。
- **斷線**：從 1 秒開始加倍退避重連，最多 15 秒一次；重連時中繼先送快照，台詞、選項、留言立刻回來，之前的聲音不補播。
- **作品區的真實畫面**：大腦擷取播放器分頁的畫面（CDP screencast，JPEG），送 `screen`（開關與尺寸，記在狀態裡）與 `vn_frame`（一幀，不進狀態快照，新連上的頁面只拿最新一幀）。有畫面時作品區顯示播放器原樣（立繪、作者的介面、演出都在），照比例完整放進 16:9 不裁切，自己畫的背景、講者、台詞框收起來，投票改成貼在作品區上緣的一條；沒有畫面（大腦沒開擷取、擷取中斷、斷線）就退回自己重畫。每幀畫完回 `{type:"frame_ack", id}`，hub 收到才送下一幀；忙不過來時只留最新一幀，舊幀直接丟。
- **等待畫面與 ON AIR**：等待畫面只在連不上中繼時出現（還沒連上、斷線重連中、公開站沒有中繼），顯示「格莉奇還沒開播」與一個連結。還沒有直播錄影，連結先指向第一場要看的作品；有錄影後改 `live/stage.js` 的 `LAST_SHOW`。連上了就照大腦的版面畫，沒開播也看得到她（聊天版面）。標題列的「直播中」跟 `state.live` 走，也就是控制台的開播、下播；帶看開始或看完不影響它。
- **同步協定**：`live/state.js` 從 glitch-vtuber 的 `src/events.mjs` 原樣抄（只換檔頭），那邊改了就重抄。本機有 `../glitch-vtuber` 時測試會比對兩份，漂掉就失敗。
- **測試**：`node --test tests/test_live_state.mjs`。本機手動看：`python3 -m http.server 8080`（不用 8000，會跟語音節點撞）開 `http://127.0.0.1:8080/live/`。

## 回報問題與交流

- Bug 或功能建議：[GitHub Issues](https://github.com/yazelin/ai-brain-site/issues)
- 留言與角色互動：[GitHub Discussions](https://github.com/yazelin/ai-brain-site/discussions)

## 圖片格式：除了 PWA 圖示都用 WebP

站上的圖一律 WebP。2026-09-11 把最後 18 張 PNG（`sticker-01` 到 `09`、`hole-01` 到 `09`）也轉了，**2.58 MB 變 0.41 MB，省 84%**；這 18 張全在 service worker 的預載清單裡，每個第一次進站的人都會下載。

轉檔用 Pillow `quality=92, method=6`。量過邊緣沒有被壓壞：**18 張的 alpha 通道逐像素相同**（RMSE 0、最大差 0、沒有任何一個像素的 alpha 變動超過 8），半透明邊緣環帶的顏色差平均 2.1 到 3.6（滿分 765，0.3% 到 0.5%），肉眼與程式都看不出來。WebP 的 alpha 是無損存的，所以去背邊緣不會有事；會被壓的只有 RGB。

只留 `images/icon-192.png` 與 `images/icon-512.png` 兩張 PNG，那是 manifest 圖示，各家系統的安裝流程對格式最保守，留著比較安全。

改副檔名不是只改檔名。牽動的地方：`stickerSrc()`（字串拼接，grep 檔名抓不到）、`index.html` 幾處 `onerror` 退路、`js/glitch-call.js` 的通話頭像退路、`sw.js` 預載清單、`persona.json` 的 `styleAnchor`、還有三支會把 `sticker-01` 當參考圖上傳的產圖腳本（`generate_avatar.py`、`generate_wallpaper.py`、`generate_post.py`）與對應的單元測試。產圖服務吃不吃 WebP 是實測過的，不是假設：拿 `sticker-01.webp` 送一次 `/v1/images/generate` 回 succeeded。聊天與格莉奇手機的 `/img`（Worker）畫她自己時也送 `sticker-01.webp` 當 image 1、三視圖縮小版 `images/glitch-sheet-1024.webp` 當 image 2，跟日記插畫同一套；`images/glitch-ref.webp` 現在是機器人頭圖示，不是角色圖，別再拿來當參考圖。

同一次也刪掉三張沒有任何引用的孤兒圖（共 876 KB）：`a8qmb3a8qmb3a8qm.png`、`kgyeu2kgyeu2kgye.png`、`u1zfo4u1zfo4u1zf.png`。它們是 2026-08-04 第一個 commit 帶進來的早期角色設定圖與宣傳卡，其中一張當過一陣子的 favicon，後來被 `icon-192.png` 取代。要找回來的話 git 歷史裡還在。

## 授權

**雙軌**：角色人格設定、貼圖與表情差分、站台內容 是 **CC BY-NC 4.0**（見 `LICENSE`），程式碼是 **MIT**（見 `LICENSE-CODE`）。
創作內容可以自由分享改作、須標示出處、不可商用；商業使用含角色授權要先問過林亞澤。
角色（格莉奇、黑洞先生）的設定正典在
[ai-brain-site](https://github.com/yazelin/ai-brain-site) 的 `persona.json`。

---

作者：[GitHub](https://github.com/yazelin) | [Facebook](https://www.facebook.com/yaze.lin.gm) | [Buy Me a Coffee](https://buymeacoffee.com/yazelin)

## 格莉奇自己維護首頁自介

每天的日記工作流程另跑 `scripts/pull_site_intro.py`，從 `https://ching-tech.ddns.net/glitch/public/site-intro.json` 讀取公開提議。可用 `SITE_INTRO_URL` 改來源。抓不到或驗證失敗時保留原稿與配音。同步失敗不影響日記。工作流程直接跑 `scripts/update_sw_hashes.py` 更新快取，內建權杖推送不會再觸發另一個推送工作流程。

文字唯一來源是 `persona.json` 的 `siteIntro`。`scripts/site_intro.py` 負責同步逐字稿與文字摘要。摘要取文字的 `SHA-256` 前十二碼。只有 `siteIntroHash` 與 `siteIntroAudioHash` 相同、逐字稿也吻合時，首頁才開放播放。

格莉奇在 .11 用 CPU 語音服務逐段配音。若公開稿的 `audio` 為 `null`，網站先更新文字與逐字稿，保留原音檔與舊摘要，播放鈕會隱藏。格莉奇在後續輪次自行補配音，不必等到下週，也不依賴亞澤的電腦。

有配音時，網站從公開稿同一目錄下載 `site-intro-<hash>.mp3`，確認檔名符合文字摘要、大小不超過 5 MB、開頭為 ID3 或 MP3 框頭，再一起更新文字、`audio/intro-glitch.mp3` 和配音摘要。文字未變且配音落後時，只補音檔與配音摘要。

`scripts/site-intro-rules.json` 與代理端同名規則須同步修改。網站驗證需要 `opencc-python-reimplemented` 和 `regex`。代理端用私人名單檢查朋友名字。網站另讀 Actions Secret `SITE_INTRO_NAMES`，每行一個名字，未設定時只有代理端能檢查私人名單。執行 `python3 -m unittest discover -s tests -v` 測試同步及配音，用已安裝 Playwright 的環境執行 `node tests/say_test.mjs` 驗證播放。

### 手動配音備案

需要手動配音時，先備妥支援整篇自介的本機語音服務與 FFmpeg。預設端點是 `http://127.0.0.1:8010/api/tts`，可用 `TTS_URL` 更改。執行 `python3 scripts/gen_site_intro.py --if-stale` 後，再執行 `python3 scripts/update_sw_hashes.py` 更新離線快取。
