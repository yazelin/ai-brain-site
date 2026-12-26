"""天線燈片的六角外框：拿標準六角形去貼每張頭部圖、姿勢圖，座標寫進 assets.json 的 leds。加了新姿勢圖或新頭圖就重跑。
用法：python3 leds.py [檢查圖路徑]"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.optimize import minimize
os.chdir(os.path.dirname(os.path.abspath(__file__)))
A = json.load(open('assets/assets.json')); K = 4
STD = [([[850.7, 216], [859, 208], [894, 229.3], [893, 236.7], [877.3, 252.7], [867.3, 250]], (874.4, 233.1)),
       ([[1176, 196.7], [1185, 205.3], [1173.3, 238.3], [1162.7, 242], [1143.3, 227.3], [1144, 220.7]], (1161.1, 222.8))]
out, tiles = {}, []
names = [k for k in A['at'] if (k == 'head' or k.startswith(('head_', 'pose_'))) and not k.endswith('_nm')]
for name in names:
    x, y, w, h = A['at'][name]; im = Image.open(f'assets/{name}.webp').convert('RGBA'); out[name] = []
    for std, c in STD:
        x0, y0 = round(c[0]) - 42, round(c[1]) - 42
        crop = Image.new('RGBA', (84, 84)); crop.paste(im, (x - x0, y - y0)); big = crop.resize((84 * K, 84 * K), Image.BICUBIC)
        a = np.asarray(big).astype(float); r, g, b = a[..., 0], a[..., 1], a[..., 2]; cy = np.minimum(g, b) - r
        lab = np.clip((cy - 48) / 30, -1, 1); lab[a[..., 3] < 200] = -1
        yy, xx = np.mgrid[:84 * K, :84 * K]; m = cy > 100; cx0, cy0 = xx[m].mean() / K, yy[m].mean() / K
        lab[np.hypot(xx - cx0 * K, yy - cy0 * K) < 15 * K] = 1                    # 中間白菱形也算燈片
        S0 = np.array(std) - [x0, y0]; mid = S0.mean(0); S0 = S0 + [cx0 - (c[0] - x0), cy0 - (c[1] - y0)]; mid = S0.mean(0)
        def poly(p):
            t = p[2]; R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]); return ((S0 - mid) * p[3]) @ R.T + mid + p[:2]
        def score(P):
            q = Image.new('L', (84 * K, 84 * K)); ImageDraw.Draw(q).polygon([tuple(v * K) for v in P], fill=1); return -(lab * np.asarray(q)).sum()
        best = min((minimize(lambda p: score(poly(p)), [0, 0, t, s], method='Nelder-Mead', options=dict(initial_simplex=[[0, 0, t, s], [2, 0, t, s], [0, 2, t, s], [0, 0, t + .1, s], [0, 0, t, s * 1.08]], maxiter=160)) for t in (-.12, 0, .12) for s in (1.0,)), key=lambda q: q.fun)
        P = poly(best.x); base = P.copy()
        for step in (1.5, .75, .4):                                              # 每個角再各自微調，最多離標準形 3 點
            for i in range(6):
                for d in np.array([[1, 0], [-1, 0], [0, 1], [0, -1], [.7, .7], [-.7, .7], [.7, -.7], [-.7, -.7]]) * step:
                    Q = P.copy(); Q[i] += d
                    if np.hypot(*(Q[i] - base[i])) <= 3 and score(Q) < score(P) - 6: P = Q
        out[name].append([[round(float(px + x0), 1), round(float(py + y0), 1)] for px, py in P])
        t = crop.resize((336, 336), Image.LANCZOS).convert('RGB'); ImageDraw.Draw(t).polygon([tuple(v * 4) for v in P], outline=(255, 0, 0)); tiles.append(t.crop((60, 60, 290, 290)))
A['leds'] = out; json.dump(A, open('assets/assets.json', 'w'), ensure_ascii=False, separators=(',', ':'))
if len(sys.argv) > 1:
    n = 12; o = Image.new('RGB', (n * 150, -(-len(tiles) // n) * 150))
    for i, t in enumerate(tiles): o.paste(t.resize((146, 146)), (i % n * 150, i // n * 150))
    o.save(sys.argv[1])
print(len(out), '張')
