s = open('move.py').read()
def sub(a, b):
    global s; assert a in s, a; s = s.replace(a, b)
sub("def deform(layer, p):\n", """IRIS = np.clip(soft(ell((772, 408), (33, 36)), 7) + soft(ell((940, 392), (33, 36)), 7), 0, 1)
# 視線：(秒, 左右, 上下)，負的左右＝看她左手邊的螢幕
LOOK = [(0, 0, 0), (2.4, -11, -2), (4.4, 0, 0), (7.4, -11, -2), (9.4, 9, 0), (10.2, 0, 4), (11.0, 0, 0)]
def look_at(t):
    cur = prev = (0.0, 0.0); since = 0
    for t0, x, y in LOOK:
        if t >= t0: prev, cur, since = cur, (x, y), t0
    u = min(1, (t - since) / 0.12); return prev[0] + (cur[0] - prev[0]) * u, prev[1] + (cur[1] - prev[1]) * u
def deform(layer, p):
""")
sub("    pre = layer.astype(np.float32)", """    iw = cv2.remap(IRIS, mx, my, cv2.INTER_LINEAR) * p['open']
    mx = (mx - p['gx'] * iw).astype(np.float32); my = (my - p['gy'] * iw).astype(np.float32)
    pre = layer.astype(np.float32)""")
sub("ff.stdin.write(place(deform(cache[(m, e)], pose(n)), n / 30).tobytes())", """p = pose(n); p['gx'], p['gy'] = look_at(n / 30); p['open'] = 1.0 if e == 'open' else 0.0
    ff.stdin.write(place(deform(cache[(m, e)], p), n / 30).tobytes())""")
sub("格莉奇新版-會歪頭抖天線.mp4", "格莉奇新版-會動.mp4")
open('move2.py', 'w').write(s)

sub("H0, W0 = base.shape[:2]; scale = 560 / H0\n", '''H0, W0 = base.shape[:2]; scale = 560 / H0
P = 120; H0 = H0 + P
from PIL import Image, ImageDraw, ImageFont
_ah = cv2.resize(cv2.imread('ah_out.png'), (420, 420), interpolation=cv2.INTER_AREA).astype(np.float32)
def pad(im):
    c = np.vstack([np.full((P, W0, 3), im[5, 660], np.uint8), im])
    a = np.zeros((420, 420), np.float32); a[:190, 25:395] = 1; a = cv2.GaussianBlur(a, (0, 0), 6, borderType=cv2.BORDER_REPLICATE)[..., None]
    c[0:420, 620:1040] = (_ah * a + c[0:420, 620:1040] * (1 - a)).astype(np.uint8); return c
_F = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 17, index=3)
BW, BH = 156, 50
def badge(text, color):
    t = Image.new('L', (BW // 2, BH // 2), 0); d = ImageDraw.Draw(t)
    l, tp, r, b = d.textbbox((0, 0), text, font=_F); d.text(((BW // 2 - (r - l)) // 2 - l, (BH // 2 - (b - tp)) // 2 - tp), text, 255, font=_F)
    m = np.array(t.resize((BW, BH), Image.NEAREST)) > 110
    out = np.full((BH, BW, 3), (30, 18, 22), np.uint8); out[::4] = (44, 28, 34)
    glow = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3)[..., None]
    out = np.clip(out + glow * np.array(color) * 0.9, 0, 255); out[m] = color
    return out.astype(np.uint8)
RED, MINT, PINK, CYAN = (60, 60, 255), (190, 255, 140), (190, 120, 255), (255, 220, 90)
BADGE = [(0, 'ERROR', RED), (2.6, 'LIVE', PINK), (5.0, '4KB', CYAN), (7.2, '投票中', MINT), (9.8, 'ERROR', RED)]
def put_badge(layer, t):
    i = max(k for k, b in enumerate(BADGE) if t >= b[0]); start, text, color = BADGE[i]
    im = badge(text, color)
    if (i > 0 and t - start < 0.25) or (text == 'ERROR' and t % 1.7 < 0.12):      # 橫條錯位＋紅藍分色
        rng = np.random.default_rng(int(t * 30))
        for y in range(0, BH, 6): im[y:y + 6] = np.roll(im[y:y + 6], int(rng.integers(-14, 15)), axis=1)
        im = np.dstack([np.roll(im[..., 0], 5, 1), im[..., 1], np.roll(im[..., 2], -5, 1)])
    elif text == 'ERROR' and int(t * 2.2) % 2: im = (im * 0.45).astype(np.uint8)
    out = layer.copy(); x, y = 793, 738 + P; out[y:y + BH, x:x + BW, :3] = im; out[y:y + BH, x:x + BW, 3] = 255; return out
''')
sub("cache[(m, e)] = rgba(frame(m, e))", "cache[(m, e)] = rgba(pad(frame(m, e)))")
sub("ff.stdin.write(place(deform(cache[(m, e)], p), n / 30).tobytes())", "ff.stdin.write(place(deform(put_badge(cache[(m, e)], n / 30), p), n / 30).tobytes())")
for a, b in (("(668 - yy) / 78", "(668 + P - yy) / 78"), ("(yy - 250) / 320", "(yy - 250 - P) / 320"), ("(680 - yy) / 70", "(680 + P - yy) / 70"),
             ("(545, 430)", "(545, 430 + P)"), ("(1125, 430)", "(1125, 430 + P)"), ("(650, 196), (1018, 192)", "(650, 196 + P), (1018, 192 + P)"),
             ("(555, 60), 75", "(555, 60 + P), 75"), ("(1100, 45), 75", "(1100, 45 + P), 75"), ("AHO = (805, 112)", "AHO = (805, 112 + P)"), ("(860, 5), 60, 8", "(860, -30 + P), 70, 8"),
             ("(838, 625), p['head']", "(838, 625 + P), p['head']"), ("(772, 408)", "(772, 408 + P)"), ("(940, 392)", "(940, 392 + P)")):
    sub(a, b)
sub("格莉奇新版-會動.mp4", "格莉奇新版-胸牌呆毛.mp4")
open('move3.py', 'w').write(s)
