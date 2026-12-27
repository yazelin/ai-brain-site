"""量每一束往內擺幾個像素（髮尾）會蓋到眼睛或伸進眼睛。+ 是髮尾往畫面左，- 是往右（跟 lab.js 的 th 同號）。"""
import json, math, cv2, numpy as np
A = json.load(open('assets/assets.json')); W, H = 1280, 720
def full(n):
    x, y, w, h = A['at'][n]; im = cv2.imread(f'assets/{n}.webp', cv2.IMREAD_UNCHANGED); im = cv2.resize(im, (round(w * 2), round(h * 2)), interpolation=cv2.INTER_AREA); o = np.zeros((H * 2, W * 2, 4), np.uint8); X, Y = round(x * 2), round(y * 2); hh, ww = im.shape[:2]; o[Y:Y + hh, X:X + ww] = im; return o
def eye(n):   # 眼睛裡面（眼白與眼珠），不含睫毛
    e = full(n); m = (e[..., 3] > 128) & (e[..., 0] > 150); return cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3))) > 0
E = eye('lash_open'); yy, xx = np.mgrid[0:H * 2, 0:W * 2].astype(np.float32); X, Y = xx / 2, yy / 2; print('眼睛裡面', int(E.sum() / 4), 'px')
for s in A['strands']:
    if s['n'] not in ('L1', 'R1', 'B1', 'B4', 'B2', 'B3'): continue
    a0 = full('hair_' + s['n'])[..., 3]; (rx, ry), (tx, ty) = s['r'], s['t']; dx, dy = tx - rx, ty - ry; L = math.hypot(dx, dy); row = []
    for px in (-24, -18, -12, -9, -6, -4, -2, 0, 2, 4, 6, 9, 12, 18, 24):
        u, v = X - rx, Y - ry; t = np.clip((u * dx + v * dy) / L / L, 0, 1.15); an = -(px / L) * t ** 1.1; c, n = np.cos(an), np.sin(an)   # 反向取樣，近似
        m = cv2.remap(a0, ((rx + u * c - v * n) * 2).astype(np.float32), ((ry + u * n + v * c) * 2).astype(np.float32), cv2.INTER_LINEAR); row.append((px, int(((m > 128) & E).sum() / 4)))
    print(s['n'], 'len', round(L), ' '.join(f'{p:+d}:{k}' for p, k in row))
