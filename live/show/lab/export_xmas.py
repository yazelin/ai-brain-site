"""聖誕造型的身體與戴帽頭部，對位到平常那套的格子後匯出（assets/body_xmas、head_xmas）。
   原圖在 ../src/s02x（gen.py 產的）；s02 的 PNG 底圖不進 git，用 S02 指到有底圖的資料夾。"""
import os, sys, json
LAB = os.path.dirname(os.path.abspath(__file__)); X = os.path.join(LAB, '../src/s02x'); OUT = os.path.join(LAB, 'assets')
os.chdir(os.environ.get('S02', os.path.join(LAB, '../src/s02'))); sys.path.insert(0, '.')
src = open('move27.py').read(); exec(src[:src.index("ff = subprocess.Popen(")])
M0 = cv2.getRotationMatrix2D((W0 / 2, H0), 0, scale); M0[0, 2] += 1025 - W0 / 2; M0[1, 2] += 722 - H0
def warp(k):
    p = k.astype(np.float32); p[..., :3] *= p[..., 3:] / 255
    w = cv2.warpAffine(p, M0, (1280, 720), flags=cv2.INTER_AREA); al = np.clip(w[..., 3:], 0, 255)
    return np.dstack([np.clip(np.divide(w[..., :3] * 255, al, out=np.zeros_like(w[..., :3]), where=al > 1), 0, 255), al]).astype(np.uint8)
sift = cv2.SIFT_create(6000)
# 捧禮物那張的胸牌畫得比較小，只拿頭對位
FULL_A = over(HEAD_A, BODY_A)
def align(name, base_a, reuse):
    im = cv2.resize(cv2.imread(f'{X}/{name}.png'), (1672, 1115), interpolation=cv2.INTER_LANCZOS4)[_top:]
    k1, d1 = sift.detectAndCompute(g(base_a[..., :3]), (base_a[..., 3] > 200).astype(np.uint8) * 255)
    k2, d2 = sift.detectAndCompute(g(im), _fg(im).astype(np.uint8) * 255)
    good = [a for a, b in cv2.BFMatcher().knnMatch(d2, d1, k=2) if a.distance < 0.8 * b.distance]
    M, inl = cv2.estimateAffinePartial2D(np.float32([k2[a.queryIdx].pt for a in good]), np.float32([k1[a.trainIdx].pt for a in good]), ransacReprojThreshold=3)
    print(name, '對位點', int(inl.sum()), '縮放', round(float(np.hypot(M[0, 0], M[1, 0])), 4), '位移', M[:, 2].round(1))
    im = cv2.warpAffine(im, M, (base_a.shape[1], base_a.shape[0]), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    out = clean(rgba(im))
    if reuse:                                           # 跟原圖幾乎一樣的地方（臉、頭髮）直接用原圖像素，眼睛嘴巴的貼片才接得上
        d = cv2.GaussianBlur(np.abs(im.astype(np.float32) - base_a[..., :3]).mean(2), (0, 0), 3)
        same = ((d < 22) & (base_a[..., 3] > 250) & (out[..., 3] > 250)).astype(np.uint8)
        same = cv2.GaussianBlur(cv2.erode(same, np.ones((3, 3))).astype(np.float32), (0, 0), 1.5)[..., None]
        print('沿用原圖', round(float((same > .9).sum() / (out[..., 3] > 0).sum()), 2)); out = (base_a * same + out * (1 - same)).astype(np.uint8)
    return out
A = json.load(open(f'{OUT}/assets.json')); BADGE[:] = [(0, '', RED)]
for name, im in (('body', put_badge(align('body', BODY_A, False), 0.5)), ('head', degreen(align('head', HEAD_A, True), 520 + P)),
                 *((f'pose_{k}', align(f'pose_{k}', HEAD_A if k == 'hold' else FULL_A, False)) for k in ('cheer', 'peace', 'hold', 'head'))):
    w = warp(im); ys, xs = np.nonzero(w[..., 3] > 4); x0, y0 = max(0, xs.min() - 2), max(0, ys.min() - 2); c = w[y0:ys.max() + 3, x0:xs.max() + 3]
    k = f'{name}_xmas'; cv2.imwrite(f'{OUT}/{k}.webp', c, [cv2.IMWRITE_WEBP_QUALITY, 92]); A['img'][k] = f'{k}.webp'; A['at'][k] = [int(x0), int(y0), c.shape[1], c.shape[0]]; print(k, A['at'][k], '平常', A['at'].get(name))
json.dump(A, open(f'{OUT}/assets.json', 'w'))
