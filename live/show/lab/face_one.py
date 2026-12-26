"""只匯出指定的表情，不動其他素材：python3 face_one.py 名稱=圖.png …（圖是照 face.png 產的 1024 方圖）
輸出到 assets/expr_<名稱>.webp 並更新 assets.json；接著要跑 mouths.py <名稱> 做說話用的嘴。"""
import os, sys
LAB = os.path.dirname(os.path.abspath(__file__)); jobs = [(k, os.path.abspath(p)) for k, p in (a.split('=', 1) for a in sys.argv[1:])]
code = open(os.path.join(LAB, 'export.py')).read(); s02 = os.path.join(LAB, '../src/s02'); sys.path[:0] = [s02]
G = {'__file__': os.path.join(LAB, 'export.py'), '__name__': 'export'}
exec(code[:code.index('# ---- 房間與燈 ----')], G)
G['A'] = A = G['json'].load(open(f"{G['OUT']}/assets.json"))
cv2, np = G['cv2'], G['np']; x1, y1, x2, y2, P = (G[k] for k in ('x1', 'y1', 'x2', 'y2', 'P'))
for k, path in jobs:
    e = G['load'](os.path.splitext(path)[0]); big = k in ('pout', 'shock', 'surprise', 'huff')
    m = G['region']([((548, 500), (400, 300) if big else (345, 245))])
    pasted = G['base'].copy(); pasted[y1:y2, x1:x2] = cv2.resize((e * m + G['face'] * (1 - m)).astype(np.uint8), (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA)
    mc = np.zeros(G['C'].shape[:2], np.float32); mc[y1 + P:y2 + P, x1:x2] = cv2.resize(m[..., 0], (x2 - x1, y2 - y1))
    out = G['HEAD_A'].copy(); out[..., :3] = (G['pad'](pasted) * mc[..., None] + out[..., :3] * (1 - mc[..., None])).astype(np.uint8); w = G['warp'](out)
    G['crop'](f'expr_{k}', np.dstack([w[..., :3], (w[..., 3] * (cv2.warpAffine(mc, G['M0'], (1280, 720)) > 0.01)).astype(np.uint8)])); print(k, A['at'][f'expr_{k}'])
M = G['M0']; f = (x2 - x1) / 1024; print('1024 圖 → 畫布：x', M[0, 0] * f, M[0, 0] * (x1 + 0) + M[0, 2], 'y', M[1, 1] * f, M[1, 1] * (y1 + P) + M[1, 2])
G['json'].dump(A, open(f"{G['OUT']}/assets.json", 'w'))
