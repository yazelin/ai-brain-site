# 格莉奇日記（Larch）立繪

九張，給 `scripts/larch_pages.py` 的表情鍵用：`plain` `crash` `feature` `happy` `snack` `curious` `panic` `sleepy` `lonely`。
2026-12-30 換成現在直播的臉和身體（之前是 2026-10-30 用產圖服務畫的舊臉）。

## 怎麼來的

- 直接用直播那個會動的她擺好手勢和表情，照一張下來，所以臉、衣服、比例跟直播完全一樣，不用再產圖、去背。
- 在 `live/show/src/s02b/suit/` 跑：
  1. `SET=larch node pets20.cjs 暫存夾`（算九張；只重算幾張加 `ONLY=happy,sleepy`）
  2. `python3 pets20.py 暫存夾 larch`（裁切、對齊，寫進 `larch/sprites/`）
- 手勢、表情、眼睛看哪、袖口像素字都寫在 `pets20.cjs` 的 `LARCH`。
- 對齊：九張用同一個框、同一個倍率。腳底在 y=1558，胸前 ERROR 牌的中心在 x=290，跟舊九張同一個位置，Larch 專案不用重排，換表情也不會跳。
- 輸出 581×1565 RGBA WebP。

## 各張的表情

| 鍵 | 用在 | 樣子 |
|---|---|---|
| plain | 平常說話 | 看著讀者微笑，雙手自然垂下 |
| crash | 當機 | 螺旋眼、波浪嘴、臉上問號、雙手舉起、天線閃爍不齊 |
| feature | 「這不是 Bug，是 Feature」 | 一手食指朝上、眨眼吐舌、臉上愛心 | <!-- speak-tw-ok 角色台詞 -->
| happy | 開心、感動 | 閉眼大笑、雙手合在胸前、天線亮黃燈、袖口 YAY |
| snack | 嘴饞 | 眼睛發亮、雙手合十拜託、袖口 PLZ |
| curious | 好奇 | 眼睛看旁邊、食指抵下巴、臉上問號 |
| panic | 驚訝慌張 | 白眼、鋸齒嘴、雙手舉在肩膀高度 |
| sleepy | 想睡 | 半閉眼、歪頭揉臉、天線垂下、臉上和袖口有 Z |
| lonely | 寂寞 | 眼睛往下、嘴角下垂、天線熄掉 |
