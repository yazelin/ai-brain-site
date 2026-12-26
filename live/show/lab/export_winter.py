"""冬裝的身體圖層（12-26）：對位到平常那套後匯出 assets/body_<款>、pom。原圖在 ../src/s02w（gen.py），帽繩和毛球是 lab.js 另外畫的，衣服圖上不可以有。
   進 git 的是 webp；要重跑先把 ../src/s02w/*.webp 轉回同名 png。"""
import os, sys
LAB = os.path.dirname(os.path.abspath(__file__)); src = open(f'{LAB}/export_xmas.py').read(); __file__ = f'{LAB}/export_xmas.py'
exec(src[:src.index("for name, im in (('body'")]); X = os.path.join(LAB, '../src/s02w')
for k, f in (('snow', 'body_A'), ('cloud', 'body_B'), ('fox', 'body_C'), ('black', 'body_D')):
    w = warp(put_badge(align(f, BODY_A, False), 0.5)); ys, xs = np.nonzero(w[..., 3] > 4); x0, y0 = max(0, xs.min() - 2), max(0, ys.min() - 2); c = w[y0:ys.max() + 3, x0:xs.max() + 3]; n = 'body_' + k
    cv2.imwrite(f'{OUT}/{n}.webp', c, [cv2.IMWRITE_WEBP_QUALITY, 92]); A['img'][n] = f'{n}.webp'; A['at'][n] = [int(x0), int(y0), c.shape[1], c.shape[0]]; print(n, A['at'][n], '平常', A['at']['body'])
p = rgba(cv2.imread(f'{X}/pom.png')); ys, xs = np.nonzero(p[..., 3] > 40); p = p[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; p = cv2.resize(p, (128, round(128 * p.shape[0] / p.shape[1])), interpolation=cv2.INTER_AREA)
L = p[..., :3].astype(np.float32); L = np.clip(255 - (255 - L) * 2.6 - np.clip(cv2.GaussianBlur(L, (0, 0), 5) - L, 0, 60) * 2.2, 60, 255); p[..., :3] = np.maximum(L, [215, 150, 140]).astype(np.uint8)   # 毛絲陰影加深，縮到 50 點才看得見
cv2.imwrite(f'{OUT}/pom.webp', p, [cv2.IMWRITE_WEBP_QUALITY, 95]); A['img']['pom'] = 'pom.webp'; A['at']['pom'] = [0, 0, p.shape[1], p.shape[0]]; json.dump(A, open(f'{OUT}/assets.json', 'w'))
# ---- 12 個姿勢（黑底白刷毛、白色長毛）：做法同 export.py 的姿勢段 ----
sys.path.insert(0, LAB); import brow_color
full = over(HEAD_A, BODY_A); ref = (full[..., :3] * (full[..., 3:] / 255.0)).astype(np.uint8); k1, d1 = sift.detectAndCompute(g(ref), (full[..., 3] > 128).astype(np.uint8) * 255)
def keyim(im):
    im = im.astype(np.float32); b, g_, r = im[..., 0], im[..., 1], im[..., 2]; top = np.maximum(r, b)
    a = np.clip(1 - (g_ - top - 14) / 80, 0, 1); im[..., 1] = np.where(g_ > top + 2, top + 2, g_); return np.dstack([im, a * 255]).astype(np.uint8)
def warp_by(k, M):
    p = k.astype(np.float32); p[..., :3] *= p[..., 3:] / 255; w = cv2.warpAffine(p, M, (1280, 720), flags=cv2.INTER_AREA); al = np.clip(w[..., 3:], 0, 255)
    return np.dstack([np.clip(np.divide(w[..., :3] * 255, al, out=np.zeros_like(w[..., :3]), where=al > 1), 0, 255), al]).astype(np.uint8)
REF = {}; src0 = lambda q: keyim(cv2.resize(cv2.imread(os.path.expanduser(f'~/ai-brain-site/live/show/src/s02/pose/{q}.png')), (1536, 1024)))                 # 先對到同一個姿勢的原圖（構圖一樣、特徵多），再用原圖的對位
def feat(kd): return sift.detectAndCompute(g(kd[..., :3]), (kd[..., 3] > 128).astype(np.uint8) * 255)
def fit(kd, ka, da):
    k2, d2 = feat(kd); good = [a for a, b in cv2.BFMatcher().knnMatch(d2, da, k=2) if a.distance < 0.8 * b.distance]
    M, inl = cv2.estimateAffinePartial2D(np.float32([k2[a.queryIdx].pt for a in good]), np.float32([ka[a.trainIdx].pt for a in good]), ransacReprojThreshold=4); return M, int(inl.sum())
for tag in ('black', 'fox'):
    for q in ('arms', 'cheeks', 'cheer', 'cool', 'detective', 'head', 'hold', 'panic', 'peace', 'point', 'think', 'wait'):
        kd = keyim(cv2.resize(cv2.imread(f'{X}/{q}_{tag}.png'), (1536, 1024)))
        if q not in REF: REF[q] = (*fit(src0(q), k1, d1), *feat(src0(q)))      # 同一姿勢兩套共用
        MP, i1, k0, d0 = REF[q]; MQ, i2 = fit(kd, k0, d0)
        w = warp_by(kd, ((np.vstack([M0, [0, 0, 1]]) @ np.vstack([MP, [0, 0, 1]]) @ np.vstack([MQ, [0, 0, 1]]))[:2]).astype(np.float32)); n = f'pose_{q}_{tag}'
        if n in brow_color.POSE: w[..., :3] = brow_color.fix(w[..., :3], *brow_color.POSE[n])
        ys, xs = np.nonzero(w[..., 3] > 4); x0, y0 = max(0, xs.min() - 2), max(0, ys.min() - 2); c = w[y0:ys.max() + 3, x0:xs.max() + 3]
        cv2.imwrite(f'{OUT}/{n}.webp', c, [cv2.IMWRITE_WEBP_QUALITY, 92]); A['img'][n] = f'{n}.webp'; A['at'][n] = [int(x0), int(y0), c.shape[1], c.shape[0]]
        print(n, '對位點', i1, i2, '轉', round(float(np.degrees(np.arctan2(MQ[1, 0], MQ[0, 0]))), 2), A['at'][n], '平常', A['at']['pose_' + q])
json.dump(A, open(f'{OUT}/assets.json', 'w'))
