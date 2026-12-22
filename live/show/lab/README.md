# 格莉奇試玩台

直播新畫面的原型：分層角色、招式特效、立體投影螢幕、五種版面（聊天、看劇情、玩遊戲、看網頁、鬼故事）、房間時段。
目前靠按鈕和打字觸發，還沒接語音、嘴型、YouTube 聊天室。

```bash
python3 ../src/restore.py                        # WebP 原圖轉回 PNG
PYTHONPATH=../src/s02 python3 export.py          # 匯出圖層與房間素材到 assets/
python3 mouths.py                                 # 接著跑：自帶漫畫嘴的表情做補臉版與可開合的嘴（12-22）
python3 build.py                                 # 併成單一 HTML（輸出在 ~/Downloads）
```

- `lab.js`、`page.html`：畫面與互動
- `export.py`、`room_assets.py`：素材匯出；簡報圖來自私人 repo 的 `deck.pdf`，遊戲截圖是本機佔位，兩者都不進 git
- `../src/s02/move27.py`：寫實揮手版影片（試玩台已改成漫畫版打招呼）
