# 格莉奇試玩台

直播新畫面的原型：分層角色、招式特效、立體投影螢幕、八種版面（聊天、看劇情、玩遊戲、看網頁、鬼故事，12-22 加新聞台、大頭特寫、和黑洞先生同框）、房間時段。
12-22 另加：鏡頭推近（特寫與招式用）、11 個 1～3 秒的小招（被敲頭、打噴嚏、天線冒煙、臉紅冒煙、偷笑、翻白眼、瀑布淚、冒青筋、震驚、爆笑、轟！登場）、3 個大招（黑洞先生吃記憶、情緒雲霄飛車、超級變身）、Larch 邀請卡（自畫 QR，9 秒自動收起），以及觀眾特效雛形 `LAB.viewerFx(種類, { name, n, chars, item })`：`emoji_rain` 表情雨、`throw` 丟東西（tomato、egg、slipper、flower、candy，她會反應）、`coins` 掉金幣、`hearts` 愛心。其他介面：`LAB.news(標題, 副標)`、`LAB.hole.say(台詞)`、`LAB.larchCard(秒)`，直播接線也掛在 `LAB.live` 上。
目前靠按鈕和打字觸發，還沒接語音、嘴型、YouTube 聊天室。`preview-fx/` 是本機驗收截圖，不進 git。

```bash
python3 ../src/restore.py                        # WebP 原圖轉回 PNG
PYTHONPATH=../src/s02 python3 export.py          # 匯出圖層與房間素材到 assets/
python3 mouths.py                                 # 接著跑：自帶漫畫嘴的表情做補臉版與可開合的嘴（12-22）
(cd ../src/s02 && python3 expr_nobrow.py 名稱)      # 新表情先放 src/s02/expr/，這支在 .11 重生成「沒有眉毛」的 expr_nb/（12-28）。表情圖一律不畫眉毛，不用程式擦、補
(cd ../src/s02 && python3 face_layers.py 名稱)       # 再重生成「臉上沒有頭髮」的 layers/（12-28）。圖層由下到上：臉 → 側髮 → 眼睛睫毛 → 瀏海 → 眉毛；頭髮只有 layers/hair 一份，合成在 face_hair.py
python3 face_one.py 名稱                          # 再匯出一個表情（不給名稱＝全部），之後跑 mouths.py 名稱；新表情要在 brow_shapes.json 加同名眉形
(cd ../src/s02 && python3 face_layers.py np_名稱_5 np_名稱_6 名稱_5)   # 眼睛畫得不好、只重畫眼睛和嘴（12-29 無言、苦笑、忍笑、愛睏）：先在 EYES 加一段描述，挑一張去掉編號存回 np_名稱、名稱（png、1024 的 webp、json）
FACES=名稱 python3 hair_rig.py                    # 接著 face_one.py、mouths.py，最後跑 ../src/s02b/suit/patch20.py 重算眉毛高度。看三件事：縮小後瞳孔還看得到、汗滴離側髮遠一點、腮紅不要變重（說話補嘴時會切出一條邊）
python3 face_one.py --brows                      # 重做平常臉：nobrow（乾淨的頭髮與額頭，墊在每張臉下面）、eyes_*、brow_hair，並把 brow_shapes.json 寫進 assets.json
                                                 # 眉毛是獨立一層：LAB.brow('worry') 換眉毛、LAB.brow('angry|worry', 2) 左右不同維持 2 秒；換表情會還原。姿勢圖的眉毛還是畫死的
python3 recolor.py 檢查圖.jpg                     # 衣服調回定稿的冰藍白（12-26）；加了新姿勢圖要跑，原圖在 src/color_orig
python3 leds.py                                   # 量天線燈片的外框；加了新的頭部圖、姿勢圖要重跑（12-26）
S02=<src/s02 絕對路徑> python3 export_winter.py    # 冬裝（12-26）：很冷穿 fox 白色長毛、沒那麼冷穿 black 黑底白刷毛；各 12 個姿勢。產圖在 ../src/s02w/gen.py
python3 export_winter.py pray_fox arms_xmas          # 只做指定的 姿勢_衣服（12-27）：plain 平常、xmas 聖誕、black、fox，四套都是 13 個姿勢；plain 做完要再跑 recolor.py
                                                 # 衣服圖一律不畫帽繩，繩子和毛球由 lab.js drawCords 畫；之後要重跑 leds.py 和 mouths.py 姿勢名
# 12-27 第二批：12 張表情（../src/s02/expr2.py 產圖）、5 個新姿勢 wave clap tehe wipe ganba（../src/s02w/gen.py 的 NEWP，先畫 _plain 再換三套）
# 加新姿勢的順序：gen.py → export_winter.py 姿勢_衣服 → recolor.py（袖口蓋到頭髮要在 SLEEVE 標範圍）→ mouths.py（POSE_BOX 量嘴框）→ leds.py → lab.js 的 POSE_FACE、POSE_CORDS、按鈕
python3 hair_rig.py                               # 頭髮 18 片各一條彈簧、天線、27 種臉與睫毛、說話用的嘴部補丁（12-28）。只重做幾張臉：FACES=laugh,shock python3 hair_rig.py
                                                 # 沒有頭髮、沒有像素塊的臉先用 ../src/s02/face_layers.py np_名稱 重生；像素塊由 lab.js 的 PIX、PIX_OF 畫
python3 wear_check.py 代號                         # 新衣服檢查；怎麼新增一套看 衣服標準.md，設定都在 lab.js 的 WEAR 表
python3 build.py                                 # 併成單一 HTML（輸出在 ~/Downloads）
```

- `lab.js`、`page.html`：畫面與互動
- 身體、袖子、手、包包、裙子以下（`assets/suit_*`）和 `lab.js` 裡的動作程式，由 `../src/s02b/suit/` 匯出後裝進來（`build20.sh` → `install20.py`），不要直接改這裡的檔案；說明在那裡的 `README.md`
- 首頁桌寵與觀眾開的直播頁只載身上那套衣服（`lab.js` 的 `needed`）；開播 `?broadcast=1`、試玩台、各支 `film.cjs`（桌寵模式出片）全載，不要改掉這個預設。首頁穿哪套看日期（`live/lab-pet.js` 的 `petOutfit`，跟 GNN 每日新聞同一套），網址加 `?outfit=fox` 可以指定
- `export.py`、`room_assets.py`：素材匯出；簡報圖來自私人 repo 的 `deck.pdf`，遊戲截圖是本機佔位，兩者都不進 git
- `../src/s02/move27.py`：寫實揮手版影片（試玩台已改成漫畫版打招呼）
