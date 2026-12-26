"""並排檢查：python3 sheet.py 輸出.jpg 名稱…"""
import sys
from PIL import Image
n = sys.argv[2:]; c = 2 if len(n) <= 4 else 4; w = 1960 // c; h = int(w * .72); o = Image.new('RGB', (w * c, h * -(-len(n) // c)))
for i, k in enumerate(n): im = Image.open(k + '.png').convert('RGB'); im = im.crop((300, 130, 1250, 1024)); im.thumbnail((w - 6, h - 6)); o.paste(im, (i % c * w, i // c * h))
o.save(sys.argv[1], quality=92)
