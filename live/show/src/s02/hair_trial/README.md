# 頭髮獨立擺動（12-28 試版，還沒裝進正式 lab）
- 圖層由下到上：head_bare（沒有前髮）→ face_* → hair_shade → hair_all → lash_*（眼睛睫毛）→ hair_bangs → head_top（天線、呆毛）→ 眉毛
- `lab.patch` 套在 3e98a27 的 lab.js；`hair_rig.py` 放到 lab/ 裡跑，讀 layers/ 的 head_*.png（webp 要先轉回 png）與 head_box.txt；head_bare_2 就是這裡的 head_bare
- 擺動參數在 lab.js 的 HAIR（f 快慢、z 收斂）與 hairMove（幅度）
- 還缺：其餘 23 種表情、張嘴說話、帽子、其他衣服
