import cv2, numpy as np, json, subprocess
FR = 'fr/'; SHOW = '/home/ct/ai-brain-site/live/show/'
base = cv2.imread('base.png'); face = cv2.imread('face.png')
x1, y1, x2, y2 = map(int, open('box.txt').read().split(','))
g = lambda i: cv2.cvtColor(i, cv2.COLOR_BGR2GRAY)
def load(k):
    im = cv2.resize(cv2.imread(f'{k}.png'), (1024, 1024), interpolation=cv2.INTER_AREA); w = np.eye(2, 3, dtype=np.float32)
    m = np.zeros(face.shape[:2], np.uint8); cv2.rectangle(m, (150, 100), (880, 950), 255, -1); cv2.ellipse(m, (548, 600), (90, 60), 0, 0, 360, 0, -1); cv2.rectangle(m, (320, 340), (780, 500), 0, -1)
    cc, w = cv2.findTransformECC(g(face), g(im), w, cv2.MOTION_TRANSLATION, (3, 100, 1e-6), m, 5); print(k, round(cc, 3), w[:, 2].round(1))
    return cv2.warpAffine(im, w, (1024, 1024), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
def region(ells):
    a = np.zeros((1024, 1024), np.float32)
    for c, ax in ells: cv2.ellipse(a, c, ax, 0, 0, 360, 1, -1)
    return cv2.GaussianBlur(a, (0, 0), 8)[..., None]
MOUTH = region([((550, 600), (80, 55))])
_e = np.zeros((1024, 1024), np.float32); cv2.rectangle(_e, (222, 318), (878, 530), 1, -1); EYES = cv2.GaussianBlur(_e, (0, 0), 8)[..., None]
V = {k: load(k) for k in ['a', 'i', 'u', 'e', 'o', 'half', 'blink', 'happy']}
def frame(mouth, eyes):
    f = face.astype(np.float32)
    if mouth != 'closed': f = V[mouth] * MOUTH + f * (1 - MOUTH)
    if eyes != 'open': f = V[eyes] * EYES + f * (1 - EYES)
    out = base.copy(); out[y1:y2, x1:x2] = cv2.resize(f.astype(np.uint8), (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA); return out
def rgba(im):
    b, gr, r = [c.astype(np.float32) for c in cv2.split(im)]
    spill = gr - np.maximum(r, b)
    alpha = np.clip((110 - spill) / 80, 0, 1)
    gr = np.where(spill > 0, np.maximum(r, b) + np.minimum(spill, 6), gr)      # 去掉綠邊
    return np.dstack([b, gr, r, alpha * 255]).astype(np.uint8)
room = cv2.imread(SHOW + 'studio.webp', cv2.IMREAD_UNCHANGED)
vn = cv2.resize(cv2.imread(SHOW + 'vn-sample.jpg'), (1280, 720))
screen = np.full((720, 1280, 3), (60, 30, 35), np.uint8)
ys, xs = np.where(room[..., 3] < 128); sx, sy, ex, ey = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
screen[sy:ey, sx:ex] = cv2.resize(vn, (ex - sx, ey - sy))
al = room[..., 3:] / 255.0; bg = (room[..., :3] * al + screen * (1 - al)).astype(np.uint8)
H0, W0 = base.shape[:2]; scale = 560 / H0
P = 120; H0 = H0 + P
from PIL import Image, ImageDraw, ImageFont, ImageFilter
_ah = cv2.resize(cv2.imread('ah_out.png'), (420, 420), interpolation=cv2.INTER_AREA).astype(np.float32)
def pad(im):
    c = np.vstack([np.full((P, W0, 3), im[5, 660], np.uint8), im])
    a = np.zeros((420, 420), np.float32); a[:190, 25:395] = 1; a = cv2.GaussianBlur(a, (0, 0), 6, borderType=cv2.BORDER_REPLICATE)[..., None]
    c[0:420, 620:1040] = (_ah * a + c[0:420, 620:1040] * (1 - a)).astype(np.uint8); return c
_F = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 17, index=3)
BW, BH = 156, 50
def badge(text, color, since=0.0):
    t = Image.new('L', (BW // 2, BH // 2), 0); d = ImageDraw.Draw(t)
    l, tp, r, b = d.textbbox((0, 0), text, font=_F); w = r - l
    x = (BW // 2 - w) // 2 if w <= BW // 2 - 4 else BW // 2 - int(since * 46) % (w + BW // 2)
    d.text((x - l, (BH // 2 - (b - tp)) // 2 - tp), text, 255, font=_F)
    m = np.array(t.resize((BW, BH), Image.NEAREST)) > 110
    out = np.full((BH, BW, 3), (30, 18, 22), np.uint8); out[::4] = (44, 28, 34)
    glow = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3)[..., None]
    out = np.clip(out + glow * np.array(color) * 0.9, 0, 255); out[m] = color
    return out.astype(np.uint8)
C = pad(base); _top = 1115 - C.shape[0]
_fg = lambda im: (im[..., 1].astype(int) - np.maximum(im[..., 0], im[..., 2])) < 60
def layer(name, mask_box):
    im = cv2.resize(cv2.imread(f'layer_{name}.png'), (1672, 1115), interpolation=cv2.INTER_LANCZOS4)[_top:]
    m = np.zeros(C.shape[:2], np.uint8); x0, y0, x1, y1 = mask_box; m[y0:y1, x0:x1] = 255
    w = np.eye(2, 3, dtype=np.float32); cc, w = cv2.findTransformECC(g(C), g(im), w, cv2.MOTION_AFFINE, (3, 200, 1e-7), m, 5)
    im = cv2.warpAffine(im, w, (C.shape[1], C.shape[0]), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    diff = cv2.GaussianBlur(np.abs(im.astype(np.float32) - C).mean(2), (0, 0), 3)
    same = ((diff < 22) & _fg(C) & _fg(im)).astype(np.uint8)
    same = cv2.GaussianBlur(cv2.erode(same, np.ones((3, 3))).astype(np.float32), (0, 0), 1.5)[..., None]
    print(name, 'align', round(cc, 3), 'original pixels share', round(float((same[..., 0] > 0.9).sum() / _fg(im).sum()), 2))
    return (C * same + im * (1 - same)).astype(np.uint8)
BODY = layer('body', (450, 760, 1220, 1060)); HEADL = layer('head', (600, 250, 1080, 720))
def clean(a):
    # 去背邊緣一圈：把混到的綠色壓掉（青色髮尾也算），再往內收 1 格
    al = a[..., 3]
    band = (cv2.dilate((al < 40).astype(np.uint8), np.ones((15, 15))) > 0) & (al > 0)
    b, gr, r = [a[..., i].astype(np.int16) for i in range(3)]
    limit = np.maximum(r, b - 28)
    out = a.copy(); hit = band & (gr > limit)
    out[..., 1][hit] = limit[hit].clip(0, 255)
    print('fringe pixels', int(hit.sum())); return out
BODY_A = clean(rgba(BODY)); HEAD_A = clean(rgba(HEADL))
def degreen(a, top):
    # 髮尾下緣：暗色描邊混到綠底會變青綠，改成跟旁邊頭髮一樣的藍紫（亮的青色髮絲不動）
    b, gr, r = [a[..., i].astype(np.int16) for i in range(3)]
    hit = (gr - r > 14) & (np.maximum(gr, b) < 190) & (a[..., 3] > 0); hit[:top] = False
    a[..., 1][hit] = (r + (b - r).clip(0, 255) * 0.15)[hit].clip(0, 255).astype(np.uint8)
    a[..., 0][hit] = np.maximum(b, gr)[hit].clip(0, 255).astype(np.uint8)
    print('teal pixels', int(hit.sum())); return a
HEAD_A = degreen(HEAD_A, 520 + P)
# 眼睛三層：眼白（沒眼珠的生成圖）→ 眼珠（原圖像素，可移動）→ 眼眶遮罩外維持原圖（睫毛不動）
NOI = load('noiris'); _diff = cv2.GaussianBlur(np.abs(NOI.astype(np.float32) - face).mean(2), (0, 0), 1)
# 眼眶（睫毛內緣）與眼珠是照 4 倍放大圖手描的座標
def _pts(p, ox, oy): return np.array([(ox + x / 4, oy + y / 4) for x, y in p], np.float32)
EYE_L = _pts([(40,560),(80,480),(120,430),(180,370),(260,325),(340,300),(420,297),(500,310),(580,340),(650,385),(695,440),(690,520),(670,600),(630,660),(560,690),(480,715),(400,742),(300,762),(230,755),(160,720),(110,680),(70,620)], 290, 320)
EYE_R = _pts([(200,380),(260,310),(340,265),(440,242),(520,240),(600,255),(680,290),(750,345),(800,400),(808,430),(795,500),(760,560),(700,620),(640,660),(560,672),(440,665),(340,660),(280,650),(230,590),(195,500)], 570, 300)
def _fill(polys):
    m = np.zeros((4096, 4096), np.uint8)
    for p in polys: cv2.fillPoly(m, [(p * 4).astype(np.int32)], 255)
    return cv2.resize(m, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
_open = _fill([EYE_L, EYE_R]); OPEN = (_open > 0.5).astype(np.uint8)
_el = np.zeros((1024, 1024), np.uint8); cv2.ellipse(_el, (396, 450), (57, 59), 0, 0, 360, 1, -1); cv2.ellipse(_el, (689, 414), (57, 56), 0, 0, 360, 1, -1)
IRIS_M = _el & OPEN
OPEN_A = _open[..., None]
_sprite = face.copy(); _sm = cv2.erode(IRIS_M, np.ones((3, 3)))
for _ in range(14):                                                      # 眼珠上緣被眼皮蓋住的部分往上延伸，往下看才不會露出缺口
    for d in (-1, 1):
        more = np.roll(_sm, d, 0) & (1 - _sm) & _el; _sprite[more > 0] = np.roll(_sprite, d, 0)[more > 0]; _sm |= more
SPR_A = cv2.GaussianBlur(_sm.astype(np.float32), (0, 0), 0.8)[..., None]
cv2.imwrite('eye_masks.png', np.hstack([face, cv2.cvtColor(OPEN * 255, cv2.COLOR_GRAY2BGR), cv2.cvtColor(IRIS_M * 255, cv2.COLOR_GRAY2BGR)])[250:600])
GAZE = [0.0, 0.0]
_frame0 = frame
def frame(m, e):
    out = _frame0(m, e)
    if e != 'open' or (GAZE[0] == 0 and GAZE[1] == 0): return out
    M = np.float32([[1, 0, GAZE[0] * 1.7], [0, 1, GAZE[1] * 1.7]])
    spr = cv2.warpAffine(_sprite, M, (1024, 1024)).astype(np.float32); sa = cv2.warpAffine(SPR_A, M, (1024, 1024))[..., None]
    eye = spr * sa + NOI * (1 - sa)
    fc = face.astype(np.float32); eye = eye * OPEN_A + fc * (1 - OPEN_A)
    part = cv2.resize(eye.astype(np.uint8), (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA)
    orig = cv2.resize(face, (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA)
    ch = cv2.dilate((np.abs(part.astype(int) - orig).sum(2) > 6).astype(np.uint8), np.ones((3, 3))) > 0
    out[y1:y2, x1:x2][ch] = part[ch]; return out
def head_frame(m, e):
    f = pad(frame(m, e)); patched = np.abs(f.astype(int) - C).sum(2) > 6
    area = np.zeros(patched.shape, bool); k = (x2 - x1) / 1024
    area[int(y1 + 315 * k) + P:int(y1 + 668 * k) + P, int(x1 + 225 * k):int(x1 + 880 * k)] = True; patched &= area
    out = HEAD_A.copy(); out[..., :3][patched] = f[patched]; return out
def over(top, bottom):
    a = top[..., 3:].astype(np.float32) / 255; b = bottom[..., 3:].astype(np.float32) / 255; oa = a + b * (1 - a)
    rgb = (top[..., :3] * a + bottom[..., :3] * b * (1 - a)) / np.maximum(oa, 1e-6)
    return np.dstack([rgb, oa * 255]).astype(np.uint8)
RED, MINT, PINK, CYAN = (60, 60, 255), (190, 255, 140), (190, 120, 255), (255, 220, 90)
BADGE = [(0, 'ERROR', RED), (2.2, '@小雨 歡迎回來！', MINT), (6.6, '@阿明 這題選 2 的人最多喔', CYAN), (11.0, 'ERROR', RED)]
def put_badge(layer, t):
    i = max(k for k, b in enumerate(BADGE) if t >= b[0]); start, text, color = BADGE[i]
    im = badge(text, color, t - start)
    if (i > 0 and t - start < 0.25) or (text == 'ERROR' and t % 1.7 < 0.12):      # 橫條錯位＋紅藍分色
        rng = np.random.default_rng(int(t * 30))
        for y in range(0, BH, 6): im[y:y + 6] = np.roll(im[y:y + 6], int(rng.integers(-14, 15)), axis=1)
        im = np.dstack([np.roll(im[..., 0], 5, 1), im[..., 1], np.roll(im[..., 2], -5, 1)])
    elif text == 'ERROR' and int(t * 2.2) % 2: im = (im * 0.45).astype(np.uint8)
    out = layer.copy(); x, y = 793, 738 + P; out[y:y + BH, x:x + BW, :3] = im; out[y:y + BH, x:x + BW, 3] = 255; return out
def place(layer, t):
    s = scale * (1 + 0.004 * np.sin(t * 2.1))
    M = cv2.getRotationMatrix2D((W0 / 2, H0), 0.6 * np.sin(t * 1.1), s)
    M[0, 2] += 1025 - W0 / 2; M[1, 2] += 722 - H0 + 1.5 * np.sin(t * 2.1)
    w = cv2.warpAffine(layer, M, (1280, 720), flags=cv2.INTER_AREA if s < 0.5 else cv2.INTER_LINEAR, borderValue=0)
    a = w[..., 3:] / 255.0; return (w[..., :3] * a + bg * (1 - a)).astype(np.uint8)
cache = {}
# ---- 局部變形：不切圖、不補圖，只把像素推一推 ----
X0, X1 = 380, 1300
gx, gy = np.meshgrid(np.arange(X0, X1, dtype=np.float32), np.arange(H0, dtype=np.float32))
def soft(shape, sigma):
    m = np.zeros((H0, W0), np.float32); shape(m); return cv2.GaussianBlur(m, (0, 0), sigma)
def ell(c, ax, ang=0): return lambda m: cv2.ellipse(m, c, ax, ang, 0, 360, 1, -1)
yy = np.arange(H0, dtype=np.float32)[:, None]
HEAD = np.ones((H0, W0), np.float32)          # 脖子以上跟著頭，領口漸層接回身體
def along(base_pt, tip_pt, radius, sigma=14):
    # 從根部往尖端權重 0→1：根部不動，接縫就不會裂
    b, t = np.array(base_pt, np.float32), np.array(tip_pt, np.float32); d = t - b; L = float(np.linalg.norm(d)); u = d / L
    m = soft(ell(tuple(((b + t) / 2 + d * 0.12).astype(int)), (int(L * 0.72), radius), float(np.degrees(np.arctan2(d[1], d[0])))), sigma)
    xs, ys_ = np.meshgrid(np.arange(W0, dtype=np.float32), np.arange(H0, dtype=np.float32))
    return (m * np.clip(((xs - b[0]) * u[0] + (ys_ - b[1]) * u[1]) / (L * 0.35), 0, 1)).astype(np.float32)
ANT_L, ANT_R = (650, 196 + P), (1018, 192 + P)
W_AL = along(ANT_L, (555, 60 + P), 75); W_AR = along(ANT_R, (1100, 45 + P), 75)
AHO = (805, 112 + P); W_AH = along(AHO, (860, -30 + P), 70, 8)
hy = np.clip((yy - 250 - P) / 320, 0, 1) * np.clip((680 + P - yy) / 70, 0, 1)
W_HL = (soft(ell((545, 430 + P), (100, 210)), 22) * hy).astype(np.float32); W_HR = (soft(ell((1125, 430 + P), (100, 210)), 22) * hy).astype(np.float32)
def turn(mx, my, p, deg, W):
    w = cv2.remap(W, mx, my, cv2.INTER_LINEAR)
    a = np.radians(deg) * w; c, s = np.cos(a), np.sin(a); dx, dy = mx - p[0], my - p[1]
    return (p[0] + c * dx - s * dy).astype(np.float32), (p[1] + s * dx + c * dy).astype(np.float32)   # deg 正＝畫面上逆時針
IRIS = np.clip(soft(ell((772, 408 + P), (33, 36)), 7) + soft(ell((940, 392 + P), (33, 36)), 7), 0, 1)
# 視線：(秒, 左右, 上下)，負的左右＝看她左手邊的螢幕
LOOK = [(0, 0, 0), (2.4, -11, -2), (4.4, 0, 0), (5.05, 11, -4), (6.0, 0, 0), (7.4, -11, -2), (9.4, 9, 0), (10.2, 0, 4), (11.0, 0, 0)]
def look_at(t):
    cur = prev = (0.0, 0.0); since = 0
    for t0, x, y in LOOK:
        if t >= t0: prev, cur, since = cur, (x, y), t0
    u = min(1, (t - since) / 0.12); return prev[0] + (cur[0] - prev[0]) * u, prev[1] + (cur[1] - prev[1]) * u
def deform(layer, p):
    mx, my = turn(gx, gy, (838, 585 + P), p['head'], HEAD)
    for pt, key, W in ((ANT_L, 'al', W_AL), (ANT_R, 'ar', W_AR), (AHO, 'ah', W_AH)): mx, my = turn(mx, my, pt, p[key], W)
    mx = (mx + p['hl'] * cv2.remap(W_HL, mx, my, cv2.INTER_LINEAR) + p['hr'] * cv2.remap(W_HR, mx, my, cv2.INTER_LINEAR)).astype(np.float32)
    iw = cv2.remap(IRIS, mx, my, cv2.INTER_LINEAR) * p['open']
    mx = (mx - p['gx'] * iw).astype(np.float32); my = (my - p['gy'] * iw).astype(np.float32)
    pre = layer.astype(np.float32); pre[..., :3] *= pre[..., 3:] / 255
    w = cv2.remap(pre, mx, my, cv2.INTER_CUBIC, borderValue=0)
    a = np.clip(w[..., 3:], 0, 255); rgb = np.divide(w[..., :3] * 255, a, out=np.zeros_like(w[..., :3]), where=a > 1)
    out = np.zeros_like(layer); out[:, X0:X1] = np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8); return out
# 頭：偶爾歪一下；天線、呆毛：跟著頭慢半拍彈，偶爾自己抖
TILT = [(0, 0), (1.2, 4.5), (3.0, 0), (4.6, -5), (6.4, 0), (8.2, 3.5), (9.6, 3.5), (10.8, 0)]
def head_at(t):
    for (t0, a0), (t1, a1) in zip(TILT, TILT[1:]):
        if t0 <= t < t1:
            u = min(1, (t - t0) / 0.7); return a0_prev(t0) + (a0 - a0_prev(t0)) * u * u * (3 - 2 * u)
    return TILT[-1][1]
def a0_prev(t0):
    i = [a for a, _ in TILT].index(t0); return TILT[i - 1][1] if i else 0
class Spring:
    def __init__(s, k, c): s.k, s.c, s.a, s.v = k, c, 0.0, 0.0
    def step(s, target, kick=0.0):
        s.v += kick; s.v += (s.k * (target - s.a) - s.c * s.v) / 30; s.a += s.v / 30; return s.a
head_s, al, ar, ah = Spring(60, 11), Spring(150, 5), Spring(150, 5), Spring(90, 3.5)
def pose(n):
    t = n / 30
    h = head_s.step(head_at(t) + 0.8 * np.sin(t * 1.7))
    lag = -head_s.v * 0.9
    return {'head': h,
            'al': al.step(lag * 0.25, kick={66: 110, 72: -70, 210: 100}.get(n, 0)),
            'ar': ar.step(lag * 0.25, kick={150: -110, 156: 70, 213: -100}.get(n, 0)),
            'ah': ah.step(lag * 0.4, kick={20: 80, 240: -90}.get(n, 0)),
            'hl': 3.5 * np.sin(t * 2.0) + head_s.v * 0.5, 'hr': 3.5 * np.sin(t * 2.0 - 1.1) + head_s.v * 0.5}
seq = json.load(open(FR + 'seq.json'))
# 亮燈：脖子的燈呼吸；背帶三顆方塊，講話跟音量跳、安靜時輪流閃
import wave
_w = wave.open(FR + 'say.wav'); _au = np.frombuffer(_w.readframes(_w.getnframes()), np.int16).astype(float) / 32768; _sr = _w.getframerate()
VOL = [float(np.sqrt(np.mean(_au[int(i * _sr / 30):int((i + 1) * _sr / 30)] ** 2))) if int((i + 1) * _sr / 30) <= len(_au) else 0.0 for i in range(360)]
_vmax = np.percentile([v for v in VOL if v > 0.02], 85)
def _lamp(cx, cy, hw, hh, ang):
    m = np.zeros(BODY_A.shape[:2], np.uint8)
    cv2.fillPoly(m, [cv2.boxPoints(((cx, cy + P), (hw * 2, hh * 2), ang)).astype(np.int32)], 255)
    x0, y0 = int(cx - 60), int(cy + P - 60); x1_, y1_ = min(int(cx + 60), m.shape[1]), min(int(cy + P + 60), m.shape[0])
    core = cv2.GaussianBlur(m[y0:y1_, x0:x1_].astype(np.float32) / 255, (0, 0), 2)
    halo = cv2.GaussianBlur(m[y0:y1_, x0:x1_].astype(np.float32) / 255, (0, 0), 11)
    return (slice(y0, y1_), slice(x0, x1_)), core[..., None], halo[..., None]
# 三顆方塊照 6 倍放大圖量的四個角
def _quad(pts):
    c = np.array([(660 + x / 6, 760 + y / 6) for x, y in pts], np.float32)
    (cx, cy), (w, h), ang = cv2.minAreaRect(c); return _lamp(cx, cy, w / 2, h / 2, ang)
CUBES = [_quad([(220, 250), (545, 108), (665, 345), (345, 500)]), _quad([(355, 500), (680, 355), (815, 625), (505, 785)]), _quad([(510, 790), (815, 635), (945, 870), (640, 1030)])]
CCOL = [(255, 130, 250), (255, 215, 140), (255, 230, 80)]
NECK = _lamp(871, 613, 16, 9, 0)
def glow(img, lamp, color, k):
    roi, core, halo = lamp
    reg = img[roi]; rgb = reg[..., :3].astype(np.float32)
    rgb = rgb * (1 - 0.35 * (1 - k) * core)                                  # 暗的時候壓低
    tint = np.array(color, np.float32)
    rgb = rgb + k * core * (255 - rgb) * (tint / 255) * 0.3                  # 亮的時候提亮自己的顏色，花紋留著
    rgb = rgb + k * halo * (1 - core) * tint * 0.6                           # 光暈只往外散
    reg[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
def lights(img, n):
    t = n / 30; glow(img, NECK, (255, 230, 90), 0.5 + 0.5 * np.sin(t * 2.6))
    v = VOL[n] / _vmax if n < len(VOL) else 0
    for i, (lamp, col) in enumerate(zip(CUBES, CCOL)):
        k = float(np.clip((v - (2 - i) * 0.28) * 3.5, 0, 1)) if v > 0.12 else max(0.0, np.cos((t * 1.6 - (2 - i) / 3) * 2 * np.pi)) ** 3
        glow(img, lamp, col, k)
    return img
# ---- 懸浮像素方塊（畫面座標 1280x720）----
PAL = [(150, 235, 255), (255, 170, 225), (195, 165, 255), (165, 255, 215)]          # RGB：青、粉、紫、薄荷
def cube(d, x, y, size, color, ang, alpha):
    # 照封面圖：扁的水平小橫條，一長一短錯開，不旋轉
    w, h = size * 2.1, max(4.0, size * 0.52)
    def bar(bx, by, bw, col, a):
        d.rectangle([bx * 3, by * 3, (bx + bw) * 3, (by + h) * 3], fill=col + (int(235 * a),))
        d.rectangle([bx * 3, by * 3, (bx + bw) * 3, (by + h * 0.3) * 3], fill=(255, 255, 255, int(110 * a)))
    k = PAL.index(color)
    bar(x - w / 2, y - h, w, color, alpha)
    bar(x - w / 2 + (w * 0.45 if k % 2 else -w * 0.2), y + 2, w * 0.62, PAL[(k + 1) % 4], alpha * 0.9)
PAL = [(140, 240, 245), (250, 145, 235), (195, 150, 255), (160, 255, 215)]
# (x, y, 大小, 顏色, 前景?, 相位)
CUBES_F = [(868, 190, 22, 0, False, 0.0), (1247, 262, 17, 1, False, 1.7), (880, 420, 14, 2, True, 3.1),
           (1236, 196, 19, 3, True, 4.4), (1252, 470, 25, 0, True, 2.2), (846, 560, 18, 1, False, 5.3), (905, 128, 12, 2, False, 0.9)]
kickx = kicky = vx = vy = 0.0
def cubes(n):
    global kickx, kicky, vx, vy
    t = n / 30; v = min(1.0, (VOL[n] / _vmax) if n < len(VOL) else 0)
    if n == 152: vx, vy = 190.0, -260.0                                             # 天線彈到右上那顆
    vx += (-22 * kickx - 3.2 * vx) / 30; vy += (-22 * kicky - 3.2 * vy) / 30; kickx += vx / 30; kicky += vy / 30
    layers = [Image.new('RGBA', (3840, 2160)), Image.new('RGBA', (3840, 2160))]
    for i, (x, y, size, col, front, ph) in enumerate(CUBES_F):
        x += 5 * np.sin(t * 0.6 + ph); y += 7 * np.sin(t * 0.9 + ph * 2)     # 她講話時跟著彈
        jr = np.random.default_rng(int(t * 8) * 31 + i)                              # 偶爾整條跳一下、閃掉一瞬間，像訊號跳針
        if jr.random() < 0.04: x += jr.integers(-18, 19)
        if jr.random() < 0.03: continue
        ang = 0.35 * np.sin(t * 0.8 + ph)
        if i == 3: x += kickx; y += kicky; ang += kickx * 0.05
        cube(ImageDraw.Draw(layers[front], 'RGBA'), x, y, size, PAL[col], ang, 1.0)
    d = ImageDraw.Draw(layers[1], 'RGBA')
    u = t - 9.9                                                                      # 4KB：忘記一小塊，碎掉掉下去
    if 0 <= u < 1.4:
        for k in range(9):
            gx_, gy_ = k % 3 - 1, k // 3 - 1
            cube(d, 1178 + gx_ * (9 + 34 * u), 176 + gy_ * 9 - 40 * u + 260 * u * u + 6 * (k % 2), 8 * (1 - u / 1.8), PAL[k % 4], u * (k - 4), max(0.0, 1 - u / 1.4))
    out = []
    for l in layers:
        sm = l.resize((1280, 720), Image.LANCZOS)
        a = sm.getchannel('A').filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, int(v * 1.5)))
        halo = Image.new('RGBA', sm.size, (170, 240, 255, 0)); halo.putalpha(a); halo.alpha_composite(sm); out.append(np.array(halo))
    return out
def overlay(img, rgba_):
    a = rgba_[..., 3:] / 255.0; return (rgba_[..., 2::-1] * a + img * (1 - a)).astype(np.uint8)
BG0 = bg
# 揮手：整個身體換成「同一隻手舉起來」的姿勢（從肩膀連著），前臂繞手肘擺；換姿勢那幾格抖一下訊號
WAVE_BODY = clean(rgba(layer('wave', (450, 760, 900, 1060))))
SIDE_BODY = clean(rgba(layer('side', (450, 760, 900, 1060))))
ELBOW, WRIST = (1152, 955), (1112, 700)
W_FORE = along(ELBOW, (1112, 520), 165, 16)
WAVES = [(0.25, 2.7), (6.55, 8.8)]
# 手掌單獨切出來（袖口以上），才能做側面→正面的轉手
_hm = np.zeros(C.shape[:2], np.float32); cv2.fillPoly(_hm, [np.array([(1035, 450), (1270, 450), (1270, 704), (1035, 704)])], 1)
HAND_M = cv2.GaussianBlur(_hm, (0, 0), 1.5)
def cut(img):
    o = img.copy(); o[..., 3] = (o[..., 3] * HAND_M).astype(np.uint8); return o
PALM, SIDE = cut(WAVE_BODY), cut(SIDE_BODY)
NOHAND = WAVE_BODY.copy(); NOHAND[..., 3] = (NOHAND[..., 3] * (1 - HAND_M)).astype(np.uint8)
FOLD = 118.0                                                                      # 收著時前臂倒向前方偏下（度，0 是直立）
FOCAL = 1050.0
def tilt(phi):
    # 前臂繞手肘的水平軸翻：越指向鏡頭，越短、越大
    px, py = PIV; q = np.float32([[px - 160, py - 420], [px + 160, py - 420], [px + 160, py], [px - 160, py]])
    c, sn = np.cos(np.radians(phi)), np.sin(np.radians(phi)); out = []
    for x, y in q:
        d = py - y; k = FOCAL / max(120.0, FOCAL - d * sn)
        out.append([px + (x - px) * k, py - d * c * k])
    return cv2.getPerspectiveTransform(q, np.float32(out))
def wave_state(t):
    for t0, t1 in WAVES:
        if t0 <= t < t1:
            u, left = t - t0, t1 - t
            up = min(1.0, u / 0.35); down = min(1.0, left / 0.3); ease = 1 - (1 - min(up, down)) ** 3
            side = u < 0.42 or left < 0.34                                             # 舉起、放下是側面
            turn_d = min(abs(u - 0.42), abs(left - 0.34))
            squash = 0.55 + 0.45 * min(1.0, turn_d / 0.1) if not side else 1.0          # 轉正那一下由窄變寬
            beat = max(0.0, u - 0.52)
            swing = 10 * np.sin(beat * 2 * np.pi * 1.7) * min(1.0, beat / 0.2) * min(1.0, max(0.0, left - 0.34) / 0.2)
            return float(-20 * (1 - ease) + swing), side, squash, min(u, left) < 0.08
    return None
def swung(img, deg):
    mx, my = turn(gx, gy, ELBOW, deg, W_FORE)
    pre = img.astype(np.float32); pre[..., :3] *= pre[..., 3:] / 255
    w = cv2.remap(pre, mx, my, cv2.INTER_CUBIC, borderValue=0)
    al = np.clip(w[..., 3:], 0, 255); rgb = np.divide(w[..., :3] * 255, al, out=np.zeros_like(w[..., :3]), where=al > 1)
    full = img.copy(); full[:, X0:X1] = np.dstack([np.clip(rgb, 0, 255), al]).astype(np.uint8); return full
def glitch(img, n):
    rng = np.random.default_rng(n); out = img.copy()
    for y in range(500, img.shape[0], 34): out[y:y + 17] = np.roll(out[y:y + 17], int(rng.integers(-16, 17)), axis=1)
    return out
def _poly(pts, dy=0, blur=1.2):
    m = np.zeros(C.shape[:2], np.float32); cv2.fillPoly(m, [np.array([(x, y + dy) for x, y in pts], np.int32)], 1); return cv2.GaussianBlur(m, (0, 0), blur)
_hand_ext = _poly([(1060, 450), (1270, 450), (1270, 704), (1150, 726), (1074, 726), (1060, 704)])
def cut2(img):
    o = img.copy(); o[..., 3] = (o[..., 3] * np.maximum(HAND_M, _hand_ext)).astype(np.uint8); return o
PALM, SIDE = cut2(WAVE_BODY), cut2(SIDE_BODY)
CUFF = WAVE_BODY.copy(); CUFF[..., 3] = (CUFF[..., 3] * _poly([(1052, 708), (1170, 704), (1180, 770), (1050, 775)])).astype(np.uint8)
# 帽繩：先把原本畫死的兩條擦掉，再照原色畫兩條會自己動的
_NS = layer('nostr', (450, 760, 1220, 1060))
def _strip(img):
    # 舊繩子的範圍貼上「沒有繩子」的那張圖，顏色用周圍一圈校正
    cor = np.zeros(C.shape[:2], np.uint8)
    for pts, w in (([(763, 660), (756, 730), (747, 792)], 38), ([(724, 850), (712, 900), (703, 955)], 44), ([(973, 660), (986, 735), (997, 805), (1008, 875), (1018, 940)], 42)):
        cv2.polylines(cor, [np.array([(x, y + P) for x, y in pts], np.int32)], False, 255, w)
    cv2.circle(cor, (763, 668 + P), 27, 255, -1); cv2.circle(cor, (973, 668 + P), 27, 255, -1)
    cor[(_STRAP > 0.5) | (_poly([(786, 728), (962, 728), (962, 812), (786, 812)], P) > 0.5)] = 0
    ring = (cv2.dilate(cor, np.ones((13, 13))) > 0) & (cor == 0) & (_STRAP < 0.1)
    old, new = img[..., :3].astype(np.float32), _NS.astype(np.float32)
    ring &= np.abs(old - new).mean(2) < 14
    fix = np.zeros_like(old)
    w = ring.astype(np.float32); acc = cv2.GaussianBlur((old - new) * w[..., None], (0, 0), 12); den = cv2.GaussianBlur(w, (0, 0), 12)[..., None]
    fix = np.where(den > 0.01, acc / np.maximum(den, 0.01), 0)
    m = cv2.GaussianBlur(cor.astype(np.float32) / 255, (0, 0), 2)[..., None]
    out = img.copy(); out[..., :3] = np.clip((new + fix) * m + old * (1 - m), 0, 255).astype(np.uint8); return out
_STRAP = np.maximum(_poly([(640, 650), (708, 688), (724, 732), (755, 780), (772, 812), (798, 858), (822, 902), (862, 965), (772, 965), (742, 895), (716, 845), (694, 802), (676, 758), (646, 718)], P),
                    _poly([(898, 938), (1040, 885), (1065, 965), (900, 965)], P))
def _over_strap(src):
    o = src.copy(); o[..., 3] = (o[..., 3] * _STRAP).astype(np.uint8); return o
BODY_A = _strip(BODY_A); NOHAND = _strip(NOHAND)
CORD = [((763, 668 + P), 215, -1, 0.0), ((972, 668 + P), 228, 1, 2.3)]      # 繩孔位置、長度、往哪邊翹、相位
def cord_points(i, n):
    (ax, ay), length, side, ph = CORD[i]; t = n / 30
    v = float(np.mean(VOL[max(0, n - 6):n + 1]))
    up = max(0.0, np.sin(t * 2 * np.pi / 5.2 + ph)) ** 6                      # 偶爾像尾巴一樣翹起來東張西望
    pts = []
    for k in range(25):
        q = k / 24
        wig = 13 * q ** 1.3 * np.sin(t * 2.4 - q * 4.2 + ph)
        x = ax + side * (26 * q ** 2 + 48 * up * q ** 2.2) + wig
        y = ay + length * q - 95 * up * q ** 2.6 + 5 * q * np.sin(t * 2.3 + ph)
        pts.append((x, y))
    return np.array(pts, np.float32)
def cords(layer, n):
    x0, y0, x1, y1 = 620, 640 + P - 40, 1110, 960 + P - 20
    y1 = min(y1, C.shape[0]); S = 3
    canvas = np.zeros(((y1 - y0) * S, (x1 - x0) * S, 4), np.uint8)
    for i in range(2):
        c = tuple(int(v) for v in ((np.array(CORD[i][0]) - (x0, y0)) * S))
        cv2.circle(canvas, c, 15 * S, (110, 30, 62, 255), -1, cv2.LINE_AA); cv2.circle(canvas, c, 13 * S, (225, 180, 195, 255), -1, cv2.LINE_AA); cv2.circle(canvas, c, 9 * S, (70, 18, 40, 255), -1, cv2.LINE_AA)
    for i in range(2):
        q = ((cord_points(i, n) - (x0, y0)) * S).astype(np.int32)
        cv2.polylines(canvas, [q], False, (110, 30, 62, 255), 17 * S, cv2.LINE_AA)
        cv2.polylines(canvas, [q], False, (178, 68, 112, 255), 12 * S, cv2.LINE_AA)
        cv2.polylines(canvas, [q - (3 * S, 0)], False, (214, 118, 160, 255), 3 * S, cv2.LINE_AA)
        tip, d = q[-1], (q[-1] - q[-4]).astype(np.float32); d /= max(1e-3, np.linalg.norm(d))
        end = (tip + d * 20 * S).astype(np.int32)
        cv2.line(canvas, tip, end, (110, 30, 62, 255), 21 * S, cv2.LINE_AA); cv2.line(canvas, tip, end, (240, 205, 190, 255), 15 * S, cv2.LINE_AA)
        cv2.circle(canvas, end, 5 * S, (255, 240, 120, 255), -1, cv2.LINE_AA)        # 末端小光點，像有自己的眼睛
    small = cv2.resize(canvas, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    out = layer.copy(); out[y0:y1, x0:x1] = over(small, layer[y0:y1, x0:x1]); return out

# 手掌照膚色單獨挖出來（不帶背景、不帶帽 T），底下換成「袖子在、手不在」那張
_wb = WAVE_BODY.astype(np.int16); _b, _g, _r = _wb[..., 0], _wb[..., 1], _wb[..., 2]
_box = _poly([(1000, 430), (1290, 430), (1290, 760), (1000, 760)], 0, 0.1) > 0.5
_skin = (_box & (_wb[..., 3] > 200) & (_r > 170) & (_r - _b > 12) & (_r >= _g) & (_g > 110)).astype(np.uint8)
_n, _lab, _st, _ = cv2.connectedComponentsWithStats(_skin)
_skin = (_lab == 1 + int(np.argmax(_st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
_cnt, _ = cv2.findContours(_skin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(_skin, _cnt, -1, 1, -1)
_near = cv2.dilate(_skin, np.ones((7, 7))) > 0
_line = _near & (_wb[..., 3] > 40) & (_r >= _b - 6) & (_r > _g)                    # 手的暗紅描邊
_hand = (_skin > 0) | _line
_alpha = cv2.GaussianBlur(_hand.astype(np.float32), (0, 0), 0.7)
PALM = WAVE_BODY.copy(); PALM[..., 3] = np.minimum(PALM[..., 3], _alpha * 255).astype(np.uint8)
ys, xs = np.nonzero(_hand); CUT_Y = int(ys.max()); WR = (float(xs[ys > CUT_Y - 12].mean()), float(CUT_Y - 6))
# 手的邊緣去掉綠幕反光
_pa = PALM[..., 3]; _edge = (cv2.dilate((_pa < 40).astype(np.uint8), np.ones((7, 7))) > 0) & (_pa > 0)
_pb, _pr = PALM[..., 0].astype(np.float32), PALM[..., 2].astype(np.float32)
_lim = np.clip(_pb + (_pr - _pb) * 0.3, 0, 255)
PALM[..., 1][_edge] = np.minimum(PALM[..., 1], _lim.astype(np.uint8))[_edge]
_row = PALM[CUT_Y - 5].copy()
for y in range(CUT_Y - 4, CUT_Y + 20): PALM[y] = _row                               # 手腕往袖口裡多接一段，轉的時候不露縫
_NH = clean(rgba(layer('nohand', (450, 760, 900, 1060))))
_area = cv2.GaussianBlur((cv2.dilate(_hand.astype(np.uint8), np.ones((25, 25))) | (_poly([(1040, 690), (1200, 690), (1200, 790), (1040, 790)], 0, 0.1) > 0.5).astype(np.uint8)).astype(np.float32), (0, 0), 3)[..., None]
NOHAND = (WAVE_BODY * (1 - _area) + _NH * _area).astype(np.uint8)
_k = NOHAND.astype(np.int16)
_purple = ((_k[..., 0] - _k[..., 1] > 45) & (_k[..., 3] > 200) & (_poly([(1040, 690), (1200, 690), (1200, 780), (1040, 780)], 0, 0.1) > 0.5)).astype(np.uint8)
_cnt, _ = cv2.findContours(cv2.morphologyEx(_purple, cv2.MORPH_CLOSE, np.ones((7, 7))), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
_cm = np.zeros(C.shape[:2], np.uint8); cv2.drawContours(_cm, [max(_cnt, key=cv2.contourArea)], -1, 1, -1)
# 袖口前緣蓋住手腕；洞口後緣在手的後面
_front = _cm.copy(); _ty = np.nonzero(_cm)[0].min(); _front[:_ty + 14] = 0
CUFF = NOHAND.copy(); CUFF[..., 3] = (CUFF[..., 3] * cv2.GaussianBlur(_front.astype(np.float32), (0, 0), 1)).astype(np.uint8)
print('wrist', WR, 'cuff top', _ty)
def compose(head, n):
    t = n / 30; st = wave_state(t)
    if st is None: return over(head, cords(lights(put_badge(BODY_A, t), n), n))
    deg, side, squash, flick = st
    if side: squash, side = 0.8, False                    # 手一出現就是掌心，不用手刀
    deg = float(np.clip(deg, -14, 14))
    body = cords(lights(put_badge(NOHAND, t), n), n)
    M = cv2.getRotationMatrix2D(WR, -deg, 1.0)
    if squash < 0.999: M[0] *= squash; M[0, 2] += WR[0] * (1 - squash)
    hand = PALM
    pre = hand.astype(np.float32); pre[..., :3] *= pre[..., 3:] / 255
    w = cv2.warpAffine(pre, M, (hand.shape[1], hand.shape[0]), flags=cv2.INTER_CUBIC)
    al = np.clip(w[..., 3:], 0, 255); rgb = np.divide(w[..., :3] * 255, al, out=np.zeros_like(w[..., :3]), where=al > 1)
    hand = np.dstack([np.clip(rgb, 0, 255), al]).astype(np.uint8)
    out = over(CUFF, over(hand, over(head, body)))
    return glitch(out, n) if flick else out
import lights_room
ROOM = lights_room.build(BG0)
# 揮手（作者在調整台定的位置）：arm2 整層蓋在最前面，手掌延遲彎、指尖再慢半拍、袖子微微飄
_a = cv2.resize(cv2.imread('arm2.png'), (1672, 1115), interpolation=cv2.INTER_LANCZOS4)
_k = clean(rgba(_a)); _ys, _xs = np.nonzero(_k[..., 3] > 128)
_k = _k[_ys.min() - 4:_ys.max() + 1, _xs.min() - 4:_xs.max() + 5]
ARM = cv2.resize(_k, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
AH, AW = ARM.shape[:2]; PAD = 50
ARMP = np.zeros((AH + 2 * PAD, AW + 2 * PAD, 4), np.float32); ARMP[PAD:-PAD, PAD:-PAD] = ARM
ARMP[..., :3] *= ARMP[..., 3:] / 255
WR = np.array([97.0 + PAD, 152.0 + PAD])                                           # 手腕（手臂圖座標）
UX, UY, UR, US, SWING = 809.0, 602.0, -1.0, 1.06, 14.0                             # 作者給的位置、角度、大小、擺幅
PIV = (809.0, 807.0); HZ = 1.7
_ay, _ax = np.mgrid[0:ARMP.shape[0], 0:ARMP.shape[1]].astype(np.float32)
def _smooth(v): v = np.clip(v, 0, 1); return v * v * (3 - 2 * v)
_wh = _smooth((WR[1] + 8 - _ay) / 34)                                              # 手掌權重
_wf = _smooth((WR[1] - 50 - _ay) / 60)                                             # 指尖權重
_ws = _smooth((_ay - WR[1] - 12) / 70)                                             # 袖子權重（袖口不動，往下才飄）
def soft(ph, amp, trail=0.0):
    th = np.radians(amp * (11 * np.sin(ph - 1.1) * _wh + 8 * np.sin(ph - 1.9) * _wf) - trail * (_wh + 0.5 * _wf))
    c_, sn = np.cos(th), np.sin(th); dx, dy = _ax - WR[0], _ay - WR[1]
    mx = WR[0] + c_ * dx + sn * dy; my = WR[1] - sn * dx + c_ * dy                   # 反向取樣：畫面上是順時針轉 th
    mx = mx - amp * _ws * (3.6 * np.sin(ph - 0.7 - (_ay - WR[1]) * 0.028) + 1.6 * np.sin(ph * 2 - (_ay - WR[1]) * 0.06))
    return cv2.remap(ARMP, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderValue=0)
FOLD = 118.0                                                                      # 收著時前臂倒向前方偏下（度，0 是直立）
FOCAL = 1050.0
def tilt(phi):
    # 前臂繞手肘的水平軸翻：越指向鏡頭，越短、越大
    px, py = PIV; q = np.float32([[px - 160, py - 420], [px + 160, py - 420], [px + 160, py], [px - 160, py]])
    c, sn = np.cos(np.radians(phi)), np.sin(np.radians(phi)); out = []
    for x, y in q:
        d = py - y; k = FOCAL / max(120.0, FOCAL - d * sn)
        out.append([px + (x - px) * k, py - d * c * k])
    return cv2.getPerspectiveTransform(q, np.float32(out))
def wave_state(t):
    for t0, t1 in WAVES:
        if t0 <= t < t1:
            u, left = t - t0, t1 - t
            up = min(1.0, u / 0.5); down = min(1.0, max(0.0, left) / 0.45)
            eu = up * up * (3 - 2 * up)                                              # 平順翻上來
            ed = down * down * (3 - 2 * down)
            beat = max(0.0, u - 0.4); amp = min(1.0, beat / 0.25) * min(1.0, max(0.0, left - 0.45) / 0.25)
            lift = FOLD * (1 - eu * ed)
            trail = 16 * np.sin(np.pi * up) if up < 1 else (-16 * np.sin(np.pi * down) if down < 1 else 0.0)   # 掃動時手掌拖在後面
            return float(beat * 2 * np.pi * HZ), float(amp), float(lift), 0.0
    return None
def arm_on(frame_, t):
    st = wave_state(t)
    if st is None: return frame_
    ph, amp, lift, trail = st
    spr = soft(ph, amp, trail)
    deg = UR + SWING * np.sin(ph) * amp
    # 跟調整台同一套：以支點旋轉，圖中心放在 (UX, UY)
    R = cv2.getRotationMatrix2D(PIV, -deg, 1.0)
    cx, cy = spr.shape[1] / 2, spr.shape[0] / 2
    B = np.float32([[US, 0, UX - US * cx], [0, US, UY - US * cy]])
    M = (np.vstack([R, [0, 0, 1]]) @ np.vstack([B, [0, 0, 1]]))[:2].astype(np.float32)
    M[1, 2] += 1.5 * np.sin(t * 2.1)
    k = 1 - lift / FOLD
    H3 = np.float64([[1, 0, 34 * (1 - k) + 6 * np.sin(ph - 0.6) * amp * -1], [0, 1, 0], [0, 0, 1]]) @ tilt(lift) @ np.vstack([M, [0, 0, 1]])
    w = cv2.warpPerspective(spr, H3, (1280, 720), flags=cv2.INTER_CUBIC)
    al = np.clip(w[..., 3:], 0, 255) / 255; rgb = np.clip(w[..., :3], 0, 255)
    out = frame_.astype(np.float32) * (1 - al) + rgb
    if abs(lift) < 3 and amp > 0.6 and abs(np.sin(ph)) > 0.55:                           # 揮動線：畫在手剛掃過的那一側
        hc = M @ np.array([WR[0], WR[1] - 75, 1.0]); c = (int(hc[0] * 3), int(hc[1] * 3))
        out = np.clip(out, 0, 255).astype(np.uint8); big = cv2.resize(out, None, fx=3, fy=3)
        a0, a1 = (188, 236) if np.sin(ph) > 0 else (304, 352)
        for rr, sh, th in ((82, 0, 4), (102, 9, 3)):
            cv2.ellipse(big, c, (rr * 3, rr * 3), 0, a0 + sh, a1 - sh, (150, 60, 110), (th + 3) * 3, cv2.LINE_AA)
            cv2.ellipse(big, c, (rr * 3, rr * 3), 0, a0 + sh, a1 - sh, (255, 255, 255), th * 3, cv2.LINE_AA)
        return cv2.resize(big, (1280, 720), interpolation=cv2.INTER_AREA)
    return np.clip(out, 0, 255).astype(np.uint8)
# 上手臂連動：只推身體左側袖子下半段（帽子、胸口、背帶不動）
_ux0, _ux1, _uy0 = 330, 760, 780
_gy, _gx = np.mgrid[_uy0:C.shape[0], _ux0:_ux1].astype(np.float32)
_uw = _smooth((715 - _gx) / 150) * _smooth((_gy - 800) / 190)
def upper(body, k):
    mx = _gx - _ux0 + 34 * k * _uw                                                  # 往外撐
    my = _gy - _uy0 - 12 * k * _uw * _smooth((_gy - 880) / 150)                      # 手肘那段略往前下鼓
    out = body.copy(); roi = body[_uy0:, _ux0:_ux1].astype(np.float32); roi[..., :3] *= roi[..., 3:] / 255
    w = cv2.remap(roi, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    al = np.clip(w[..., 3:], 0, 255); rgb = np.divide(w[..., :3] * 255, al, out=np.zeros_like(w[..., :3]), where=al > 1)
    out[_uy0:, _ux0:_ux1] = np.dstack([np.clip(rgb, 0, 255), al]).astype(np.uint8); return out
def lift_k(t):
    st = wave_state(t)
    if st is None: return 0.0
    ph, amp, lift, _ = st
    return float(1 - lift / FOLD) + 0.22 * np.sin(ph - 0.6) * amp
def compose(head, n):
    t = n / 30
    body = cords(lights(put_badge(BODY_A, t), n), n); k = lift_k(t)
    if abs(k) > 0.01: body = upper(body, k)
    return over(head, body)
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1280x720', '-r', '30', '-i', '-', '-i', FR + 'say.wav', '-af', 'apad', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', '/home/ct/Downloads/格莉奇新版-揮手10.mp4'], stdin=subprocess.PIPE)
N = 360
BLINK = {s + i: k for s in (45, 120, 225, 312) for i, k in enumerate(['half', 'blink', 'blink', 'blink', 'half'])}
for n in range(N):
    m = seq[n] if n < len(seq) else 'closed'
    e = BLINK.get(n, 'happy' if len(seq) + 8 <= n < len(seq) + 62 else 'open')
    gz = look_at(n / 30) if e == 'open' else (0.0, 0.0); GAZE[0], GAZE[1] = round(gz[0]), round(gz[1])
    key = (m, e, GAZE[0], GAZE[1])
    if key not in cache: cache[key] = head_frame(m, e)
    p = pose(n); p['gx'], p['gy'] = look_at(n / 30); p['open'] = 0.0
    back, front = cubes(n)
    if wave_state(n / 30): front = front.copy(); front[280:560, 1120:, 3] = 0
    bg = overlay(lights_room.apply(BG0, ROOM, n / 30, float(np.mean(VOL[max(0, n - 3):n + 1]))), back)
    ff.stdin.write(overlay(arm_on(place(compose(deform(cache[key], p), n), n / 30), n / 30), front).tobytes())
ff.stdin.close(); ff.wait(); print(N / 30, 's')
