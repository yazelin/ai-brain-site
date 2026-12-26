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
Q12 = ('arms', 'cheeks', 'cheer', 'cool', 'detective', 'head', 'hold', 'panic', 'peace', 'point', 'think', 'wait'); XP = os.path.join(LAB, '../src/s02x'); CO = os.path.join(LAB, '../src/color_orig')
# 四套補齊（12-27）：平常那套改沒有帽繩的 8 張＋雙手合十、聖誕裝 13 張、冬裝兩套的雙手合十
NEWQ = ('wave', 'clap', 'tehe', 'wipe', 'ganba')          # 12-27 新姿勢：平常那張直接從全圖改，對位對全圖；其他三套對平常那張
JOBS = [(q, t) for q in NEWQ for t in ('plain', 'xmas', 'black', 'fox')] + [(q, t) for t in ('black', 'fox') for q in Q12 + ('pray',)] + [(q, 'plain') for q in ('arms', 'cheer', 'cool', 'detective', 'head', 'peace', 'point', 'think', 'pray')] + [(q, 'xmas') for q in Q12 + ('pray',)]
XMAS_SRC = {'cheer', 'head', 'hold', 'peace', 'pray'}      # 這幾張是從聖誕裝原圖改的，對位也對它
def source(q, tag):
    if q in NEWQ: return keyim(cv2.resize(cv2.imread(f'{X}/{q}_plain.png'), (1536, 1024)))
    if q == 'pray' or (tag == 'xmas' and q in XMAS_SRC): return keyim(cv2.resize(cv2.imread(f'{XP}/pose_{q}.png'), (1536, 1024)))
    return src0(q)
full_M = lambda M: np.vstack([M, [0, 0, 1]])
ONLY = set(sys.argv[1:])                                   # 指定 姿勢_衣服 就只做那幾張
for q, tag in JOBS:
    if ONLY and f'{q}_{tag}' not in ONLY: continue
    kd = keyim(cv2.resize(cv2.imread(f'{X}/{q}_{tag}.png'), (1536, 1024))); r = (q, tag == 'xmas' and q in XMAS_SRC)
    if r not in REF:
        s0 = source(q, tag); near_ = 'hold' if q == 'pray' else q                          # 同一姿勢各套共用；聖誕原圖特徵太少，先對平常那張同姿勢（雙手合十當初是從捧著改的）
        if r[1] or q == 'pray': sn = src0(near_); (Ma, ia), (Mb, ib) = fit(sn, k1, d1), fit(s0, *feat(sn)); REF[r] = ((full_M(Ma) @ full_M(Mb))[:2], min(ia, ib), *feat(s0), s0)
        else: REF[r] = (*fit(s0, k1, d1), *feat(s0), s0)
    MP, i1, k0, d0, s0 = REF[r]; MQ, i2 = fit(kd, k0, d0); base = (full_M(M0) @ full_M(MP))[:2]
    w = warp_by(kd, (full_M(base) @ full_M(MQ))[:2].astype(np.float32)); n = f'pose_{q}' + ('' if tag == 'plain' else '_' + tag); same = 0
    if (tag == 'plain' and q != 'pray' and q not in NEWQ) or (tag == 'xmas' and q in XMAS_SRC):              # 只拿掉帽繩的圖：沒改到的地方用原圖像素，臉才不會變
        o = warp_by(s0, base.astype(np.float32)).astype(np.float32); d = cv2.GaussianBlur(np.abs(w[..., :3].astype(np.float32) - o[..., :3]).mean(2), (0, 0), 2.5)
        m = ((d < 13) & (o[..., 3] > 250) & (w[..., 3] > 250)).astype(np.uint8); m = cv2.GaussianBlur(cv2.erode(m, np.ones((5, 5))).astype(np.float32), (0, 0), 2)[..., None]
        same = round(float((m > .9).sum() / (w[..., 3] > 0).sum()), 2); w = (o * m + w * (1 - m)).round().astype(np.uint8)
    if tag != 'plain' and n in brow_color.POSE: w[..., :3] = brow_color.fix(w[..., :3], *brow_color.POSE[n])
    ys, xs = np.nonzero(w[..., 3] > 4); x0, y0 = max(0, xs.min() - 2), max(0, ys.min() - 2); c = w[y0:ys.max() + 3, x0:xs.max() + 3]
    for dst in ([CO, OUT] if tag == 'plain' else [OUT]): cv2.imwrite(f'{dst}/{n}.webp', c, [cv2.IMWRITE_WEBP_QUALITY, 95 if tag == 'plain' else 92])   # 平常那套之後還要跑 recolor.py，從 color_orig 算
    A['img'][n] = f'{n}.webp'; A['at'][n] = [int(x0), int(y0), c.shape[1], c.shape[0]]
    print(n, '對位點', i1, i2, '轉', round(float(np.degrees(np.arctan2(MQ[1, 0], MQ[0, 0]))), 2), '縮', round(float(np.hypot(MQ[0, 0], MQ[1, 0])), 3), A['at'][n], '沿用原圖', same)
json.dump(A, open(f'{OUT}/assets.json', 'w'))
