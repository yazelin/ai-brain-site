# 身體與手臂（第二十版）

照設定圖拆身體、袖子、背帶包包和手，讓她能抬手；全身畫面另外有裙子、腿、襪子、鞋。冬黑（`black`）、冬白（`fox`）、平常帽T（`plain`）已裝進正式版。新增一套看 `../trial/衣服標準.md`。

2026-12-29 起，三套的大小、位置一律以**站正設定圖**為準：

| 衣服 | 垂手 | 舉右手 | 手臂往外打開 | 拍手（近拍） | 下半身 |
|---|---|---|---|---|---|
| 平常 | `sheetF_plain_c` | `sheetU_plain_b` | `sheetE_plain_a` | `sheetC_plain_a` | 同垂手那張 |
| 冬黑 | `sheetF_black_c` | `sheetU_black_b` | `sheetE_black_b` | `sheetC_black_c`（毛圈多畫一圈，只參考外形） | `sheetL_black_c` 黑白反轉 |
| 冬白 | `sheetF_fox_c` | `sheetU_fox_b` | `sheetE_fox_a` | `sheetC_fox_a` | `sheetL_fox_b` 冰格紋 |

圖都在 `joint/`。三件事不照設定圖，是亞澤看過以後定的：

- 包包和背帶維持現在的位置，不搬低。
- 臉維持原來的圓臉、微微抬頭，只轉正。
- 裙子和腿的左右位置照上衣和頭的中線（x=1030）。設定圖的裙子自己畫偏左約 8 點，照著對會歪。

## 重建

```bash
cd live/show/src/s02b/suit
bash build20.sh                   # 三套全部匯出，約一分半。只做一套：bash build20.sh fox
for o in black fox plain; do python3 check/same.py $o; done   # 只改程式、沒打算改圖時，必須「不同的圖 沒有」
bash check/std20.sh fox           # 跟設定圖並排、疊圖、量寬度 → work/look/std/fox.png
python3 install20.py              # 組一份可以實測的正式版 → work/rel
python3 install20.py ../../../lab # 裝進正式版（本機直播、彩排下次開頁就會用到，先看過直播版面）
python3 mic20.py install          # 改過膚色或麥克風手才要跑
```

- 只靠版控裡的檔案就能重建，`work/` 整個刪掉也沒關係。
- 三套要一套一套跑（`build20.sh` 已經這樣做），同時跑會搶寫同一份 `assets.json`。
- 只改下半身時跑 `SUITN=fox python3 lowparts20.py 檢查圖.png` 就好，檢查圖左邊是設定圖、右邊是現在。反過來不行：單獨跑 `suit20.py` 會丟掉下半身的資料，後面一定要再跑 `lowparts20.py`。
- 只調 `rowsB`、`rowsE` 的數字時，跑 `python3 open20.py`，不用重新匯出圖。
- 只改動作（`suit20.js`、`patch20.py`）時，跑 `python3 patch20.py` 就好。
- 圖是故意改的，看過以後用 `python3 check/same.py fox save` 更新基準（`check/ref/`）。
- 要換回 12-29 以前的身體：`git checkout 674e2eb -- live/show/lab`（在 repo 最上層下）。`KITV=old` 是當時比對用的，缺中間產物，現在跑不起來。
- 新聞要更新 .11 才會換：`~/glitch-growth/studio/variants/news/gnn/deploy11/sync.sh`，每次都要亞澤同意。

## 座標

畫布上 V 領尖端是 (1031, 597)，她的中線是 x=1030。設定圖換到畫布：

| 圖 | X | Y |
|---|---|---|
| 站正設定圖 `sheetF_*`、`sheetU_*`、`sheetE_*`、`sheetL_*`（1024×1536 全身） | 1031＋(x−512)×1.063 | 597＋(y−411)×1.063 |
| 拍手設定圖 `sheetC_*`、底圖 `hole_s2*`（1024×1536 上半身） | 1031＋(x−512)÷1.4733 | 597＋(y−506.33)÷1.4733 |
| 下半身拆層圖 `refL_*`、`hole_s26_*`（1024×1536） | 684.667＋x÷1.5 | 782＋y÷1.5 |
| 立繪 `sprite-glitch.png` | 1031＋(x−292)×1.06 | 597＋(y−424)×1.06 |

`check/pp20.py` 會自動換算，把設定圖和現在的樣子裁同一塊放大並排。

右手是左手鏡射的，鏡射軸是 `kit.py` 的 `mx`。設定圖兩隻手畫得不對稱時（冬白的右手比較靠身體），調這個數字，兩邊才會都貼上。

## 檔案

| 檔案 | 做什麼 |
|---|---|
| `build20.sh` | 一次匯出三套，照順序叫下面幾支 |
| `kit.py` | 每套衣服自己的圖檔與數字，用環境變數 `SUITN` 選 |
| `suit20.py` | 上半身匯出主程式 |
| `stand20.py` | 照站正設定圖做身體層；拼給 .11 重畫的底稿；像素塊、手錶的位置 |
| `lowparts20.py`、`low20.py` | 裙子、腿、吊帶和它們的影子；設定圖放大成底稿（`SUITN=fox python3 low20.py ref`） |
| `open25.py`、`open20.py` | 手臂往外打開那張：底稿與對位；只重算格點 |
| `regist20.py` | .11 單獨重畫一件衣服常會自己放大一兩成，用這支對位縮回設定圖 |
| `trace20.py` | 沿著圖上的深色線描出精確位置，量切線用 |
| `rows20.py` | 袖子格點：垂手、舉手各一組，量自設定圖 |
| `arm20.py` | 袖子貼圖：垂手、往外打開、舉手、漸入用的柔邊版 |
| `clap20.py` | 拍手、拜託時袖子的格點（第三組），量自拍手設定圖 |
| `ref_clap.py` | 照格點把袖子彎好，當底稿送 .11 畫手肘 |
| `clapart.py` | 把 .11 畫好的拍手袖子攤平回格子 → `suit_c_<衣服>.webp`；冬裝另外輸出拍手自己的圓袖口 `suit_rc_<衣服>.webp`；`suit20.py` 匯出時會自動跑 |
| `clapalign.py` | 產回來的動作設定圖跟原設定圖對不對得齊 |
| `body20.py` | 空的衣服（帽子、胸口、口袋、下襬） |
| `bag20.py` | 背帶、方塊、扣環、包包 |
| `shade20.py` | 袖子影子、腋下折痕 |
| `pix20.py` | 像素塊的四個角與貼圖 |
| `hands21.json` | 每個手勢採用哪一張手圖、手腕畫低了多少 |
| `skin20.py` | 把手、脖子、胸口的膚色對到臉；直接執行會重做標準手 `joint/ref20m_hand.webp` |
| `mic20.py`、`mic/` | 拿麥克風的手（直播新聞連線和 GNN 共用）：原圖在 `mic/`，對好膚色後裝到兩邊 |
| `handfit20.py`、`handfit.json` | 手的大小和角度對到這套衣服的站正設定圖（`hand20.json` 是舊尺寸冬裝用的） |
| `stdmap.py` | 設定圖 → 畫布座標，去掉灰底 |
| `suit20.js` | 動作程式 |
| `lab.base.js` | 還沒接上身體之前的 `lab.js` |
| `patch20.py` | 把 `suit20.js` 接進 `lab.base.js`；抬手節奏、難過的臉、臉轉正也在這裡 |
| `install20.py` | 裝進正式版，或先組一份實測用的 `work/rel` |
| `ref20.py`、`short20.py`、`winter20.py` | 做底稿用的舊工具：裁設定圖、縮短衣長、冬裝全身 |
| `paths.py` | 路徑；本機有 PNG 原圖就用原圖，沒有就用 WebP |

## 檢查

都在 `check/`，輸出到 `work/look/`。用 `LABD=<lab 資料夾>` 指定要測哪一份；直播、首頁預設 `work/rel`，其他預設 `work/lab`。

| 看什麼 | 工具 |
|---|---|
| 站正、舉手、拍手跟設定圖並排、疊圖，印每個高度的寬度 | `bash check/std20.sh fox` |
| 所有手勢停住的樣子，一張總覽 | `SUITN=fox node check/gall20.cjs 輸出.jpg "cheer,clap,…" 600,250,1462,1180 .62 4` |
| 兩隻手的袖口近拍 | `cuff20.cjs` |
| 手勢進行中，某一塊每隔幾格放大 | `zseq20.cjs` |
| 設定圖和現在，同一塊放大並排 | `python3 check/pp20.py 輸出.jpg 3 "檔.png:左,上,右,下" "h:joint/sheetF_fox_c:左,上,右,下"` |
| 某一條線、某一塊灰是哪一層畫的 | `lay20.cjs` 拿掉幾層各拍一張；`who20.cjs` 逐層拿掉看顏色變化 |
| 袖子兩張圖的外緣對不對得齊（差太多會看到兩條輪廓線） | `python3 check/edge20.py` |
| 全身動作短片，順便抓突然跳一格 | `bash check/film20.sh fox 輸出.mp4` |
| 新舊兩版每格花多久 | `node check/perf20.cjs 舊lab夾 新lab夾 fox` |
| 沒有顯示卡時每格花多久（GNN 出片用） | `node check/soft20.cjs 日期夾 舊lab夾 新lab夾 5 25`，只讀日期夾、不寫檔 |
| 直播頁整頁實跑，看有沒有錯誤、每秒幾格 | `node check/stage20.cjs 輸出.jpg fox` |
| 難過的臉、餘韻、抬手次數 | `moodlive20.cjs`、`gestsim20.cjs` |
| 整條臉緣順不順（連頭髮蓋住的部分），所有表情和頭部動作 | `SUITN=fox node check/faceout20.cjs 輸出.jpg`，凹超過 2 點就不合格 |
| 臉的近拍，表情和說話的嘴形 | `SUITN=fox node check/face20.cjs 輸出.png "cry,cry+a,sad"` |
| 每個手勢從抬到放的接觸表 | `rows.sh 輸出名 "wave cheer …"` |
| 停住那一格放大 | `hold.sh 輸出名 "wave …"` |
| 16 個手勢停格，手和臉同框 | `bash check/all16.sh plain` |
| 每隻手的手腕、手指粗細，膚色跟臉差多少 | `python3 check/handsize.py` |
| 小手臂有沒有被拉長、合掌有沒有碰到 | `SUITN=black node check/len20.cjs` |
| 介紹姿勢的整隻袖子跟打開設定圖差多少：輪廓、手肘最低點、每圈毛或條紋的位置與斜度（約 10 秒） | `python3 check/openfit20.py black fox`，合格：輪廓平均 3 點、毛圈 6.5 點、斜 6° 內 |
| 上臂有沒有變細：每個手勢、兩隻手，跟垂手的寬度比 | `SUITN=black node check/width20.cjs` |
| 身材曲線，裙子和腿有沒有對在身體中線（3 點內） | `python3 check/curve20.py 輸出.png 標題:lab夾:衣服:全身圖.png` |
| 墊在底下的那層袖子有沒有凸出來變成雙線 | `SUITN=plain node check/over20.cjs` |
| 手勢停住時的整張透明畫布，改前改後並排用 | `SUITN=plain CH=1900 HEAD=1 node check/pose20.cjs 前綴 "present,cheer"` |
| 手舉著直接換手勢，頭和手有沒有一格就跳過去（240 種換法，約 30 秒） | `SUITN=fox node check/snap20.cjs` |
| 任何一段動作，可指定範圍、倍率、底色、提亮 | `sh20.cjs` |
| 身體裡透出背景的小洞 | `hole20.cjs`；設 `JSON_OUT` 存檔後，`holediff.py 新.json 舊.json` 只列新冒出來的 |
| 換手形那一瞬間，每格 1/100 秒放大看 | `slow20.cjs 輸出.jpg clap 850,640,1212,920 .9 6 "up:28-39;down:22-33"` |
| 換手形時手的方向、長度有沒有接上（每格轉超過 12 度就看得到跳） | `SUITN=black node check/wrist20.cjs clap` |
| 改了動作程式，其他手勢有沒有被影響（要是 0） | `python3 check/regpose.py black wave,cheer,…` |
| 上半身近拍影片，看得到手肘，可慢動作 | `SUITN=black node check/clip20.cjs 輸出.mp4 "clap:拍手:3,-:放下:1,clap:慢動作:3:0.3"` |
| 手腕每格移動多少，抓突跳 | `spd8.cjs`；說話時用 `talk20.cjs` |
| 改程式之後素材有沒有變 | `same.py <衣服> [save]` |
| 直播各版面 | `live20.cjs 輸出.jpg black "chat:wave,story:cheer,chat:sit"` |
| 首頁照日期只載一套 | `home20.cjs 輸出.jpg 2026-12-29T04:00:00Z` |
| 沒換新身體的衣服有沒有被影響 | `live20.cjs` 新舊各拍一次相減；`reg20.cjs` |
| 像素塊的光暈、形狀、方框角度 | `glow20.py`、`pxcmp.py`、`boxang.py` |
| 錄一段、合成影片 | `rec20.cjs`、`film20.py` |
| 直播版面的動作總覽影片，字幕標動作名稱 | `demo20.cjs 輸出.mp4 "plain:chat:wave:揮手:2,…"` |
| 袖子格線、切線疊在補圖上，量 `kit.py` 的數字用 | `SUITN=plain python3 check/grid20.py` → `work/look/grid.png` |

給亞澤看之前：`std20.sh` 疊圖兩條線幾乎重合、`width20.cjs` 沒有不合格、`curve20.py` 沒有印「偏」、每個手勢逐格看過、深色提亮過、直播與 GNN 版面實拍過。設定圖沒達到就不要開給他看。

## 新增或重畫一隻手

1. `gen_joint.py` 的 `HAND21` 加一句手勢說明。底稿固定是標準手 `joint/ref20m_hand.webp`，只畫她的右手（畫面左邊），左手由程式鏡射。
2. 走 .11 產，先看手指數量和左右手。掌心朝觀眾時拇指在畫面右邊，手背朝觀眾時在左邊。
3. 選定的寫進 `hands21.json`，跑 `SUITN=black python3 suit20.py`，三套衣服共用。
4. `check/handsize.py` 不能有「跟揮手差太多」，`check/all16.sh` 三套都看過，`check/len20.cjs` 沒有標記，`check/snap20.cjs` 合格。
5. 指尖要碰到臉的，在 `suit20.js` 的 `TOUCH` 寫手圖上的點和臉上的點。太高碰不到就加 `lean` 讓頭靠過去，不拉長手臂。

## 手臂往外打開（介紹、招手路過的角度）

2026-12-29 亞澤指出介紹的時候上手臂太細。舉手那張設定圖的小手臂擋住半條上臂，照著量的格點只有露出來的那半邊；小手臂一往外開，就只剩一條細的。

- 每套多一張設定圖 `sheetE_*`，照它重畫一張完整的上臂（`hole_s25_open_*`，用 `open25.py` 對位成 `hole_s25_openfit_*`）。
- 同一張網格，布上的畫依角度漸換：垂手（`at`）、往外打開（`be`）、小手臂直立（`bs`、`bu`，折縫 `bx`、`bh`）。
- 平常那套布薄、有輪廓線，另外兩個處理：小手臂折起來時，打開那張的手肘要淡掉，不然外緣有兩條線（肩膀內側那段留著，不然會破洞）；接縫用 `bg` 往小手臂多延伸一段，越遠越淡。
- 改完跑 `openfit20.py`（平常只印數字、不判定）、`width20.cjs`、`over20.cjs`、`hole20.cjs`、`snap20.cjs`，三套都要過。

### 有毛圈、條紋的袖子：整隻都要照打開那張

同一天下午亞澤又指出冬黑、冬白的手肘扭了一塊，跟設定圖不一樣。早上只有上臂換成打開那張，手肘以下還是舉手那張：手肘的布被壓扁，毛圈疊在布上，位置跟設定圖差 41～46 點。平常那套布薄、沒有毛圈，看起來是對的，所以沒動。

- 設定裡有 `OE`、`boxO`、`E_LOW` 的衣服（冬黑、冬白），`rowsE` 要從肩膀一路量到袖口（`cp`、`rim`、`lin`），`e1`～`e3` 照手肘的布走向排成扇形。打開的底圖往左加寬，整隻小手臂和袖口都要在圖裡（`OE=676`，圖寬 1120）。
- 多三樣：`bo`（打開那張的小手臂連袖口）、`re`（打開那張的袖口前緣，畫在手前面）、`uvO`（這兩張用的貼圖座標）。
- 角度到打開附近時，整隻手臂的骨架往設定圖靠（`openGap`、`TB.D`、`armRows` 的 `ek`）。離開打開角度時要慢慢收回，收太快，直接換到拍手會有一格多動，`snap20.cjs` 抓得到。
- 換圖的角度寫在 `upIn`、`opOut`、`armShut`、`trimA`。太早換，手停下來前衝過頭的那幾格會看到兩層布。
- 垂手那張的手肘外側布比較多，抬起途中要往裡收（`tuck`），不然下緣會多一條半透明的邊。

## 新增兩手在胸口的動作（拍手、拜託，之後的結印也走這裡）

2026-12-28 亞澤定的順序：先生成她做這個動作的設定圖，再照那張圖對手臂。直接轉關節會把手肘捲成一團。

1. **生設定圖**：`gen_joint.py` 的 `sheetC_*`，底稿用這套衣服的站正設定圖近拍（`joint/ref22_rest_*`），提示詞只寫手臂和手怎麼擺，衣服照舊。挑上臂往外張、手肘圓順的那張，`python3 clapalign.py <圖名>` 要對得齊（中位誤差 1 像素內）。
2. **量格點**：照圖上的條紋、折縫量每條橫線，寫進 `clap20.py`。手肘那幾條要照布的走向彎，不能交叉。
3. **畫手肘**：`python3 ref_clap.py black fox plain` 做底稿，送 .11 只補手肘那段布，選好的填進 `clapart.py` 的 `PICK`。
4. **貼回同一張網格**：`python3 clapart.py`。袖口用拍手那張自己的圓袖口，不要沿用垂手那張，會被切平。動作走到一半時從垂手那張慢慢換過去，不能直接換圖。
5. **換手形要接得上**：切換那一格，兩種手的方向差 10 度內、長度差一成內。小手臂朝著鏡頭時畫面上會縮短，手也要一起縮短（`handAt` 的 `near`），兩手才不會打叉。
6. 跑 `wrist20.cjs`、`slow20.cjs`、`len20.cjs`、`snap20.cjs`、`hole20.cjs`、`regpose.py`，三套都要過。

結印如果兩手交叉，兩隻手畫成一張圖，不要拆開用程式疊。

## 全身

畫布高度超過 1300 才會載入下半身的圖（`mountLabPet(canvas, { pet: true, width: 1500, height: 1900 })`），直播和 GNN 不會多下載。

三套各有自己的下半身（冬黑、冬白是亞澤 12-29 從五款裡挑的）：

| 衣服 | 裙子 | 腿 | 程式畫的 |
|---|---|---|---|
| 平常 | 深紫百褶裙、粉紫條，有小貓和愛心 | 一腳貼 OK 繃、一腳深紫過膝襪加腿環，兩腳都有白色泡泡襪 | 大腿像素塊、襪子愛心；側邊吊帶會晃 |
| 冬黑 | 白毛短裙、兩條黑線 | 黑褲襪、白毛圈腿套 | 腿側 13 塊像素由下往上輪流閃 |
| 冬白 | 冰藍紫格裙 | 一腳白長襪配紫襪套、一腳毛圈白過膝襪，毛圈雪靴 | 襪子上的空心愛心 |

### 設計新的下半身

1. **生設計**：`gen_joint.py` 的 `sheetL_*`，底稿用這套的站正設定圖，只換下襬以下。配色跟上衣一起想，一次生幾款讓亞澤挑。
2. **放大當底稿**：選定的填進 `low20.py` 的 `SHEETL`，跑 `SUITN=<衣服> python3 low20.py ref`，得到 `joint/refL_<衣服>.png`。
3. **拆兩層**：走 .11 照底稿原位重畫「只有兩條腿」「只有裙子」。裙子單獨畫容易整件重新設計，先把看得到的部分貼好、缺的補個大概（`refL_skirt_*`），再請它原位畫乾淨。
4. **寫設定**：`kit.py` 的 `KITS['<衣服>']['low']`，再跑 `lowparts20.py`。
5. **檢查**：`std20.sh` 疊圖、`curve20.py` 量中線，拍一輪介紹、歡呼、拍手、跳一下。

`low` 的設定：

| 鍵 | 用途 |
|---|---|
| `legs`、`skirt` | 採用的兩張拆層圖 |
| `skirt_y`、`short_y`、`skin_y` | 裙子下緣、安全褲下緣、露出皮膚到哪個高度 |
| `shift` | 腿、裙子各往右、往下挪多少，對到身體中線和同一個地面 |
| `nomatch` | 對位時不看的範圍：設定圖上已經畫了像素塊、愛心的地方 |
| `lum` | 深色和淺色分開對色，黑白混搭的要開 |
| `rim` | 白毛最外圈去綠以後改成淡紫灰，數字是深淺 |
| `skirt_line` | 裙子的線條比設定圖深時，提亮多少 |
| `hemc`、`hem_c` | 上衣下襬的弧線、它落在裙子上的影子顏色 |
| `cast`、`cast_c`、`cast_skin` | 裙子落在腿上的影子：往下幾點、布上的顏色、皮膚上的顏色（偏粉） |
| `pix`、`pal`、`heart` | 程式畫的像素塊（x、y、大小、第幾色）、色盤、愛心（`hollow` 是空心） |

想沿用平常的下半身，`low` 照抄 `plain`、只改 `hemc`。

## 還沒做

- 像舊立繪那樣歪著站：腰和下半身要另外做網格。
- 羊羔絨、厚毛邊、聖誕裝還是舊身體；聖誕裝的臉也還沒轉正。
- 抱胸、捧著光、偵探等 8 種姿勢沒有專屬手勢，先用最接近的手勢演。
- 平常這套拿麥克風的手（3 月起新聞才用到）還是舊袖口。
