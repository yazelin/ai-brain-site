"""把螢幕畫回桌布：scripts/wall-src/ 的三張原圖（無螢幕）＋ screen.webp（螢幕裡的畫面）→ images/wallpaper*.webp。
換螢幕畫面：換掉 wall-src/screen.webp 再跑 python3 scripts/wall_screen.py。
座標以 1536 寬的桌布為準：牆上書架下、霓虹線上，檯燈與伺服器櫃之間。"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'scripts' / 'wall-src'
X, Y, W = 212, 336, 392                        # 螢幕左上角與寬（畫面本身）
BEZEL = 9
LOOK = {'wallpaper': (1.0, 0.45), 'wallpaper-day': (0.97, 0.18), 'wallpaper-night': (0.62, 0.7)}   # 亮度、四周泛光
def build(name):
    wall = Image.open(SRC / f'{name}.webp').convert('RGB')
    s = wall.width / 1536
    shot = Image.open(SRC / 'screen.webp').convert('RGB')
    h = round(W * shot.height / shot.width)
    bright, glow = LOOK[name]
    shot = ImageEnhance.Brightness(shot.resize((round(W * s), round(h * s)), Image.LANCZOS)).enhance(bright)
    x, y, b = round(X * s), round(Y * s), round(BEZEL * s)
    # 泛光（牆被螢幕照亮）
    halo = Image.new('RGBA', wall.size, (0, 0, 0, 0))
    ImageDraw.Draw(halo).rectangle((x - b, y - b, x + shot.width + b, y + shot.height + b), fill=(120, 190, 255, int(255 * glow)))
    halo = halo.filter(ImageFilter.GaussianBlur(40 * s))
    wall = Image.alpha_composite(wall.convert('RGBA'), halo).convert('RGB')
    # 影子與邊框
    d = Image.new('RGBA', wall.size, (0, 0, 0, 0))
    ImageDraw.Draw(d).rounded_rectangle((x - b + 6, y - b + 10, x + shot.width + b + 6, y + shot.height + b + 12), 10, fill=(0, 0, 0, 110))
    wall = Image.alpha_composite(wall.convert('RGBA'), d.filter(ImageFilter.GaussianBlur(7 * s))).convert('RGB')
    dr = ImageDraw.Draw(wall)
    dr.rounded_rectangle((x - b, y - b, x + shot.width + b, y + shot.height + b), round(8 * s), fill=(24, 28, 40), outline=(90, 110, 140), width=max(1, round(2 * s)))
    wall.paste(shot, (x, y))
    # 螢幕玻璃的一道斜光
    gl = Image.new('RGBA', shot.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).polygon([(0, 0), (shot.width * .42, 0), (shot.width * .22, shot.height), (0, shot.height)], fill=(255, 255, 255, 14))
    wall.paste(Image.alpha_composite(shot.convert('RGBA'), gl).convert('RGB'), (x, y))
    # 底下一顆電源燈
    dr.ellipse((x + shot.width / 2 - 3 * s, y + shot.height + b / 2 - 1.5 * s, x + shot.width / 2 + 3 * s, y + shot.height + b / 2 + 2.5 * s), fill=(110, 255, 200))
    return wall
if __name__ == '__main__':
    for n in LOOK:
        build(n).save(ROOT / 'images' / f'{n}.webp', quality=88, method=6)
        print('ok', n)
