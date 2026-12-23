"""GNN 新聞台的兩套身體（主播裝、記者裝）：衣服整個換掉，只剩頸圈跟原圖一樣，所以用頸圈那一塊對位。
   PYTHONPATH 與 S02 用法同 export_xmas.py。用法 python3 export_news.py body_anchor=body_anchor_b body_reporter=body_reporter"""
import os, sys, json
LAB = os.path.dirname(os.path.abspath(__file__)); X = os.path.join(LAB, '../src/s02x'); OUT = os.path.join(LAB, 'assets'); args = sys.argv[1:]
src = open(os.path.join(LAB, 'export_xmas.py')).read(); __file__ = os.path.join(LAB, 'export_xmas.py')
exec(src[:src.index('sift = ')])
A = json.load(open(f'{OUT}/assets.json')); inv = cv2.invertAffineTransform(M0)
def spot(x, y): return inv @ np.array([x, y, 1.0])
cx, cy = spot(1046, 527); r = 34                                   # 頸圈燈在畫面上 (1046,527)，換回底圖座標
base = BODY_A[..., :3]; T = base[int(cy - 30):int(cy + 14), int(cx - r):int(cx + r)]
for a in args:
    k, f = a.split('=')
    im = cv2.resize(cv2.imread(f'{X}/{f}.png'), (1672, 1115), interpolation=cv2.INTER_LANCZOS4)[_top:]
    best = max(((cv2.minMaxLoc(cv2.matchTemplate(im, cv2.resize(T, None, fx=s, fy=s), cv2.TM_CCOEFF_NORMED))[1::2], s) for s in np.arange(.9, 1.101, .01)), key=lambda z: z[0][0])
    (score, (tx, ty)), s = best; dx, dy = int(cx - r) - tx / s, int(cy - 30) - ty / s
    print(k, '吻合', round(score, 3), '縮放', round(s, 2), '位移', round(dx, 1), round(dy, 1)); assert score > .8
    im = cv2.warpAffine(im, np.float32([[1 / s, 0, dx], [0, 1 / s, dy]]), (base.shape[1], base.shape[0]), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    w = warp(clean(rgba(im))); ys, xs = np.nonzero(w[..., 3] > 4); x0, y0 = max(0, xs.min() - 2), max(0, ys.min() - 2); c = w[y0:ys.max() + 3, x0:xs.max() + 3]
    cv2.imwrite(f'{OUT}/{k}.webp', c, [cv2.IMWRITE_WEBP_QUALITY, 92]); A['img'][k] = f'{k}.webp'; A['at'][k] = [int(x0), int(y0), c.shape[1], c.shape[0]]; print(k, A['at'][k], '平常', A['at']['body'])
json.dump(A, open(f'{OUT}/assets.json', 'w'))
