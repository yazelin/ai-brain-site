"""冬裝的身體圖層（12-26）：對位到平常那套後匯出 assets/body_<款>、pom。原圖在 ../src/s02w（gen.py），帽繩和毛球是 lab.js 另外畫的，衣服圖上不可以有。
   進 git 的是 webp；要重跑先把 ../src/s02w/*.webp 轉回同名 png。"""
import os
LAB = os.path.dirname(os.path.abspath(__file__)); src = open(f'{LAB}/export_xmas.py').read(); __file__ = f'{LAB}/export_xmas.py'
exec(src[:src.index("for name, im in (('body'")]); X = os.path.join(LAB, '../src/s02w')
for k, f in (('snow', 'body_A'), ('cloud', 'body_B'), ('fox', 'body_C'), ('black', 'body_D')):
    w = warp(put_badge(align(f, BODY_A, False), 0.5)); ys, xs = np.nonzero(w[..., 3] > 4); x0, y0 = max(0, xs.min() - 2), max(0, ys.min() - 2); c = w[y0:ys.max() + 3, x0:xs.max() + 3]; n = 'body_' + k
    cv2.imwrite(f'{OUT}/{n}.webp', c, [cv2.IMWRITE_WEBP_QUALITY, 92]); A['img'][n] = f'{n}.webp'; A['at'][n] = [int(x0), int(y0), c.shape[1], c.shape[0]]; print(n, A['at'][n], '平常', A['at']['body'])
p = rgba(cv2.imread(f'{X}/pom.png')); ys, xs = np.nonzero(p[..., 3] > 40); p = p[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; p = cv2.resize(p, (128, round(128 * p.shape[0] / p.shape[1])), interpolation=cv2.INTER_AREA)
L = p[..., :3].astype(np.float32); L = np.clip(255 - (255 - L) * 2.6 - np.clip(cv2.GaussianBlur(L, (0, 0), 5) - L, 0, 60) * 2.2, 60, 255); p[..., :3] = np.maximum(L, [215, 150, 140]).astype(np.uint8)   # 毛絲陰影加深，縮到 50 點才看得見
cv2.imwrite(f'{OUT}/pom.webp', p, [cv2.IMWRITE_WEBP_QUALITY, 95]); A['img']['pom'] = 'pom.webp'; A['at']['pom'] = [0, 0, p.shape[1], p.shape[0]]; json.dump(A, open(f'{OUT}/assets.json', 'w'))
