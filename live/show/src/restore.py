"""repo 裡的原圖是 WebP；要重跑 s02 或 room 的腳本前，跑這支轉回 PNG。已存在的 PNG 不覆蓋。"""
from pathlib import Path
from PIL import Image
for w in Path(__file__).parent.rglob('*.webp'):
    p = w.with_suffix('.png')
    if not p.exists():
        Image.open(w).save(p)
