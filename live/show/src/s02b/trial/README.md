# 身體試版第二版（2026-12-28，等亞澤看過再裝）

示範影片：`~/glitch-growth/studio/previews/格莉奇身體試版2-1228.mp4`。平常、冬黑、冬白三套。

跟第一版的差別：手臂改成從肩膀到手指一整隻，照原姿勢圖的那一隻手重生；身體不再把帽子、胸口、袖子分開畫，陰影照原圖。上一層的 `arm_*`、`chest_*`、`hood_*`、`sleeves_*`、`hands_*` 是第一版的圖，已不使用。

安裝：在 `live/show` 執行 `cp -r src/s02b/trial/{lab.js,body_rig.py,wear_check.py,衣服標準.md,assets} lab/`，接著 `cd lab && python3 wear_check.py`。
先確認 `git diff 2e6c263 -- lab/lab.js lab/assets/assets.json` 是空的；中間有人改過就要先合併。
還原：`git checkout -- lab` 並刪掉新增的 `arm*`、`af*`、`torso*` 圖。
