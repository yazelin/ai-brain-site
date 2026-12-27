# 頭髮獨立擺動（12-28 試版，還沒裝進正式 lab）
- 一束一條彈簧（12-28 亞澤）：共 18 條，16 束加最後面左右兩片。`strand_guides.py` 畫紅色標記 → `face_layers.py lock_*` 在 .11 重生每一束（含被壓住的部分）→ `hair_rig.py` 匯出；採用 lock_a_3、b_2、c_2、d、e_2、f_3、g
- 圖層由下到上：head_bare（沒有前髮）→ hair_rest（補空隙，不動）→ 最後面 BL BR → face_* → hair_shade → 側髮各束 → lash_*（眼睛睫毛）→ 瀏海 B1 B4 → 臉頰那束的上半（含髮夾）→ 瀏海 B2 B3 → hair_cap（髮頂，不動）→ head_top（天線、呆毛）→ 眉毛
- `lab.patch` 套在 3e98a27 的 lab.js；`hair_rig.py` 放到 lab/ 裡跑，讀 layers/ 的 head_*.png（webp 要先轉回 png）與 head_box.txt；head_bare_2 就是這裡的 head_bare
- 每束的髮根、髮尾、快慢 f、收斂 z 在 hair_rig.py 的 STR；整體幅度是 lab.js 的 LOCKS.amp；HAIR 只剩影子在用
- 還缺：其餘 23 種表情、張嘴說話、帽子、其他衣服
