"""把螢幕畫回桌布：scripts/wall-src/ 的三張原圖（無螢幕）＋ screen.webp（螢幕裡的畫面）→ images/wallpaper*.webp。
螢幕的位置、大小、斜度跟直播頁的投影螢幕（聊天版面）一樣：live/show/lab/lab.js 的 SCREEN0.chat（x430 y278 w660 yaw18）。
換螢幕畫面：換掉 wall-src/screen.webp 再跑 python3 scripts/wall_screen.py。
海報左邊的格莉奇是現用立繪 images/pet-plain.webp 貼上去的：換臉、換身體之後先跑 python3 scripts/wall_screen.py glitch 換掉海報裡的她，再照上面跑一次。
座標換算：lab 房間圖（1280×720）＝桌布縮成 1280 寬再從上面切掉 30 像素，所以 桌布座標＝(x*1.2, (y+30)*1.2)（以 1536 寬計）。"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'scripts' / 'wall-src'
SCR = dict(x=430, y=278, w=660, yaw=18, roll=0, solid=0.97)            # 同 lab.js 的 SCREEN0.chat
LOOK = {'wallpaper': (1.0, 0.5), 'wallpaper-day': (0.97, 0.2), 'wallpaper-night': (0.62, 0.75)}   # 亮度、四周泛光

def quad_lab():
    f = 1200; a = math.radians(SCR['yaw']); hw = SCR['w'] / 2; hh = SCR['w'] * 9 / 32
    out = []
    for x, y in [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]:
        k = f / (f + x * math.sin(a))
        out.append((SCR['x'] + x * math.cos(a) * k, SCR['y'] + y * k))
    return out

def homography(src, dst):
    """解 8x8：dst 四點 → src 四點（PIL 的 PERSPECTIVE 要的是輸出座標對輸入座標）"""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    n = 8
    M = [r + [b] for r, b in zip(A, B)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i])); M[i], M[p] = M[p], M[i]
        for r in range(n):
            if r != i:
                f = M[r][i] / M[i][i]
                M[r] = [a - f * b for a, b in zip(M[r], M[i])]
    return [M[i][n] / M[i][i] for i in range(n)]

def face(shot, bright):
    """16:9 的螢幕畫面：圖放中間、邊框一圈青色、淡淡的掃描線與斜光"""
    W, H = 1280, 720
    s = Image.new('RGB', (W, H), (6, 10, 22))
    sh = ImageEnhance.Brightness(shot).enhance(bright)
    sc = min(W / sh.width, H / sh.height)
    sh = sh.resize((round(sh.width * sc), round(sh.height * sc)), Image.LANCZOS)
    s.paste(sh, ((W - sh.width) // 2, (H - sh.height) // 2))
    d = ImageDraw.Draw(s, 'RGBA')
    for y in range(0, H, 6):
        d.rectangle((0, y, W, y + 1), fill=(150, 235, 255, 14))
    d.polygon([(0, 0), (W * .35, 0), (W * .15, H), (0, H)], fill=(255, 255, 255, 12))
    d.rectangle((0, 0, W - 1, H - 1), outline=(120, 235, 255, 255), width=8)
    return s

def build(name):
    wall = Image.open(SRC / f'{name}.webp').convert('RGB')
    s = wall.width / 1536
    pts = [((x * 1.2) * s, ((y + 30) * 1.2) * s) for x, y in quad_lab()]
    bright, glow = LOOK[name]
    shot = Image.open(SRC / 'screen.webp').convert('RGB')
    S = face(shot, bright)
    # 泛光
    halo = Image.new('RGBA', wall.size, (0, 0, 0, 0))
    ImageDraw.Draw(halo).polygon(pts, fill=(110, 200, 255, int(255 * glow)))
    halo = halo.filter(ImageFilter.GaussianBlur(34 * s))
    wall = Image.alpha_composite(wall.convert('RGBA'), halo)
    # 透視貼上
    coeffs = homography([(0, 0), (S.width, 0), (S.width, S.height), (0, S.height)], pts)
    big = S.convert('RGBA'); big.putalpha(round(255 * SCR['solid']))
    warped = big.transform(wall.size, Image.PERSPECTIVE, coeffs, Image.BICUBIC)
    return Image.alpha_composite(wall, warped).convert('RGB')

def glitch():
    """海報左邊那個人換成現用立繪：原本的範圍（x32～228、y57～560）塗回底色，同高、同中線貼上新的，底下的彩色線不動"""
    s = Image.open(SRC / 'screen.webp').convert('RGB')
    p = Image.open(ROOT / 'images' / 'pet-plain.webp').convert('RGBA')
    p = p.crop(p.getchannel('A').point(lambda v: 255 if v > 6 else 0).getbbox())
    h = 503; p = p.convert('RGBa').resize((round(p.width * h / p.height), h), Image.LANCZOS).convert('RGBA')
    s.paste(s.getpixel((20, 20)), (0, 0, 250, 561))
    s.paste(p, (130 - p.width // 2, 561 - h), p)
    s.save(SRC / 'screen.webp', lossless=True)

if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['glitch']:
        glitch(); print('ok 海報裡的她'); sys.exit()
    for n in LOOK:
        build(n).save(ROOT / 'images' / f'{n}.webp', quality=88, method=6)
        print('ok', n)
