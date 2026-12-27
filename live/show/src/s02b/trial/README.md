# 身體拆件試版（2026-12-28，等亞澤看過再裝）

示範影片：`~/glitch-growth/studio/previews/格莉奇身體拆件試版-1228.mp4`。平常、冬黑、冬白三套。

安裝：在 `live/show` 執行 `cp -r src/s02b/trial/{lab.js,body_rig.py,wear_check.py,衣服標準.md,assets} lab/`，接著 `cd lab && python3 wear_check.py`。
先確認 `git diff 2e6c263 -- lab/lab.js lab/assets/assets.json` 是空的；中間有人改過就要先合併。
還原：`git checkout -- lab` 並刪掉新增的部件圖。
