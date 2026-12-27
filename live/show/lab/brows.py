"""平常的眉毛層（12-28 重做）：python3 brows.py
從 head.webp 直接做三層，眉毛動的時候頭髮不會跟著跑：
  nobrow     把眉毛補成額頭與瀏海的底，髮線順著原本方向接起來
  brow_l/r   只有眉毛本身（照原圖量的兩條線與中間的淺藍），不含皮膚與頭髮
  brow_hair  額頭那一帶的深色髮線，蓋在眉毛上面、跟著頭、不跟著眉毛動
12-26 的舊做法用色差切，眉毛層夾到膚色三角和髮線，一抬眉頭髮就斷成鋸齒。"""
import json, os
import cv2
import numpy as np
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets/'); J = json.load(open(A + 'assets.json')); at = J['at']
# 畫布座標（1280×720）：上緣、下緣，兩端收尖
SHAPE = {'l': ([(951, 362), (957, 356.6), (962, 352.8), (966, 350.3), (970, 348.4), (975, 346.9), (979, 346.2), (983, 346), (987, 346.5), (991, 347.7)],
               [(951, 362), (958, 357.6), (964, 354), (970, 351.6), (976, 349.7), (982, 348.6), (991, 347.7)]),
         'r': ([(1056, 341.5), (1060, 338.8), (1064, 337), (1069, 335.9), (1076, 335.6), (1083, 336.3), (1090, 338), (1096, 340.4), (1102, 343.6), (1108, 347.6), (1110, 349.2)],
               [(1056, 341.5), (1062, 340), (1068, 339.1), (1076, 338.8), (1083, 339.4), (1090, 340.8), (1096, 342.6), (1103, 345.9), (1110, 349.2)])}
FILL, LINE, S = (247, 212, 188), (212, 142, 126), 16; LW, LA = .95, .78      # BGR；S＝放大畫再縮回來


def curve(p):                                              # 過點的平滑曲線
    p = np.float32(p); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 12, endpoint=False)[:, None]; a, b, c, d = q[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [p[-1:]])


DONE = []


def save(name, bgr, a):
    ys, xs = np.where(a > 2 / 255); x, y, X, Y = xs.min() - 1, ys.min() - 1, xs.max() + 2, ys.max() + 2
    DONE.append((name, np.dstack([bgr[y:Y, x:X], np.round(a[y:Y, x:X] * 255)]).clip(0, 255).astype(np.uint8)))
    J['img'][name] = f'{name}.webp'; at[name] = [int(v) for v in (x, y, X - x, Y - y)]; print(name, at[name])


h = cv2.imread(A + 'head.webp', cv2.IMREAD_UNCHANGED); C = np.zeros((720, 1280, 4), np.float32); x, y = at['head'][:2]; C[y:y + h.shape[0], x:x + h.shape[1]] = h
src = C[..., :3]; hole = np.zeros((720, 1280), np.uint8)
for side, (up, dn) in SHAPE.items():
    u, d = curve(up), curve(dn); x0, y0 = int(u[:, 0].min()) - 6, int(min(u[:, 1].min(), d[:, 1].min())) - 6; w, hh = int(np.ptp(u[:, 0])) + 12, 34
    pt = lambda p: np.int32((p - [x0, y0]) * S)
    body = np.zeros((hh * S, w * S), np.uint8); cv2.fillPoly(body, [np.vstack([pt(u), pt(d)[::-1]])], 255, cv2.LINE_AA)
    ln = np.zeros_like(body); cv2.polylines(ln, [pt(u), pt(d)], False, 255, int(LW * S), cv2.LINE_AA)
    B, L = (cv2.resize(m, (w, hh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 for m in (body, ln)); L *= LA
    a = np.maximum(B * .88, L); col = (np.float32(FILL) * (1 - L[..., None]) + np.float32(LINE) * L[..., None])
    full = np.zeros((720, 1280, 3), np.float32); full[y0:y0 + hh, x0:x0 + w] = col; fa = np.zeros((720, 1280), np.float32); fa[y0:y0 + hh, x0:x0 + w] = a
    save('brow_' + side, full, fa); hole |= cv2.dilate((fa > .02).astype(np.uint8), np.ones((3, 3), np.uint8))
# 補底：每一點試各個方向，往兩頭走到洞外，挑「兩頭顏色最像、又近」的方向內插，髮線就會順著接起來
out = src.copy(); blur = cv2.GaussianBlur(src, (0, 0), .6); ang = np.deg2rad(np.arange(20, 161, 3)); dirs = np.stack([np.cos(ang), np.sin(ang)], 1)
P = np.argwhere(hole > 0); N, D = len(P), len(dirs)
def at2(px, py): return cv2.remap(src, np.float32(px), np.float32(py), cv2.INTER_LINEAR)      # N×D 個點一次取
X0, Y0 = np.repeat(P[:, 1:2], D, 1).astype(np.float32), np.repeat(P[:, :1], D, 1).astype(np.float32); ends = []
for sg in (-1, 1):
    r = np.ones((N, D), np.float32)
    for _ in range(52):
        go = hole[np.rint(Y0 + sg * dirs[:, 1] * r).astype(int), np.rint(X0 + sg * dirs[:, 0] * r).astype(int)] > 0
        if not go.any(): break
        r[go] += .5
    r += .7; ends.append((r, [at2(X0 + sg * dirs[:, 0] * (r + k), Y0 + sg * dirs[:, 1] * (r + k)) for k in (0, 1.2, 2.4)]))
(r1, s1), (r2, s2) = ends; base = sum(np.abs(a - b).sum(2) * k for a, b, k in zip(s1, s2, (1, .7, .5))) + 5 * (r1 + r2)
# 方向要跟鄰居一致，不然髮線會抖
# 右眉外側那撮瀏海：髮線跟眉尾幾乎平行，靠顏色猜會斷，直接指定順著那撮頭髮的方向（約 60 度）
tail = (P[:, 1] >= 1084) & (P[:, 1] <= 1107); base[tail] += np.abs(np.rad2deg(ang) - 60)[None] * 60
vol = np.zeros((len(dirs), 720, 1280), np.float32); vol[:, P[:, 0], P[:, 1]] = base.T; wgt = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 1.3)
for k in range(len(dirs)): vol[k] = cv2.GaussianBlur(vol[k], (0, 0), 1.3) / np.maximum(wgt, 1e-3)
pick = vol[:, P[:, 0], P[:, 1]].argmin(0); n = np.arange(N); a, b = r1[n, pick][:, None], r2[n, pick][:, None]
out[P[:, 0], P[:, 1]] = (s1[0][n, pick] * b + s2[0][n, pick] * a) / (a + b)
soft = np.clip(cv2.GaussianBlur(cv2.dilate(hole, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), .7), 0, 1); save('nobrow', out, soft)
# 髮線層：比附近暗的細線（深紫、深藍），只取眉毛會經過的範圍
Y = out @ np.float32([.114, .587, .299]); near = cv2.morphologyEx(Y, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); dark = np.clip((near - Y - 42) / 60, 0, 1) * np.clip((175 - Y) / 40, 0, 1)
zone = np.zeros_like(hole)
for dy in range(-10, 9): zone |= np.roll(hole, dy, 0)
save('brow_hair', out, dark * cv2.GaussianBlur(zone.astype(np.float32), (0, 0), 1))
B = os.environ.get('OUT', A)                               # 試做時給 OUT=資料夾/，不動正式素材；全部算完才寫
for name, im in DONE: cv2.imwrite(f'{B}{name}.webp', im, [cv2.IMWRITE_WEBP_QUALITY, 101])
json.dump(J, open(B + 'assets.json', 'w'))
