"""把定稿圖層匯出成試玩頁用的素材。在 ../src/s02 裡沿用影片版的組圖程式。"""
import os, sys, json, base64, glob
LAB = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(LAB, '../src/s02')); sys.path.insert(0, '.')
src = open('move27.py').read()
exec(src[:src.index("ff = subprocess.Popen(")])
OUT = os.path.join(LAB, 'assets'); A = {'img': {}, 'at': {}, 'glow': []}
def put(name, im, x=0, y=0, q=92):
    cv2.imwrite(f'{OUT}/{name}.webp', im, [cv2.IMWRITE_WEBP_QUALITY, q]); A['img'][name] = f'{name}.webp'; A['at'][name] = [int(x), int(y), im.shape[1], im.shape[0]]
M0 = cv2.getRotationMatrix2D((W0 / 2, H0), 0, scale); M0[0, 2] += 1025 - W0 / 2; M0[1, 2] += 722 - H0
def warp(k, M=M0):
    p = k.astype(np.float32); p[..., :3] *= p[..., 3:] / 255
    w = cv2.warpAffine(p, M, (1280, 720), flags=cv2.INTER_AREA)
    al = np.clip(w[..., 3:], 0, 255); rgb = np.divide(w[..., :3] * 255, al, out=np.zeros_like(w[..., :3]), where=al > 1)
    return np.dstack([np.clip(rgb, 0, 255), al]).astype(np.uint8)
def crop(name, im, pad_=2):
    ys, xs = np.nonzero(im[..., 3] > 4); x0, y0 = max(0, xs.min() - pad_), max(0, ys.min() - pad_)
    put(name, im[y0:ys.max() + pad_ + 1, x0:xs.max() + pad_ + 1], x0, y0)
# ---- 房間與燈 ----
f = BG0.astype(np.float32); dim = np.full((720, 1280, 1), lights_room.DIM, np.float32); dim[42:468, 45:886] = 1.0
base0 = f * dim; put('room', base0.astype(np.uint8), q=88)
for i, (roi, glow, m, mode, sp, ph) in enumerate(ROOM):
    soft_ = np.clip(cv2.GaussianBlur(m[..., 0], (0, 0), 5) * 1.6, 0, 1)[..., None]
    add = np.clip((f[roi] - base0[roi]) * soft_ + glow * 0.22, 0, 255).astype(np.uint8)
    put(f'glow{i}', add, roi[1].start, roi[0].start, q=80); A['glow'].append([f'glow{i}', mode, float(sp), float(ph)])
# ---- 身體與頭 ----
BADGE[:] = [(0, '', RED)]
crop('body', warp(put_badge(BODY_A, 0.5)))
def hf(m='closed', e='open', gz=(0, 0)):
    GAZE[0], GAZE[1] = gz; out = head_frame(m, e); GAZE[0] = GAZE[1] = 0; return out
H_BASE = warp(hf()); crop('head', H_BASE)
def patches(prefix, variants):
    ims = {k: warp(v) for k, v in variants.items()}
    d = np.max([np.abs(v.astype(int) - H_BASE).max(2) for v in ims.values()], axis=0) > 10
    ys, xs = np.nonzero(d); x0, x1_, y0, y1_ = xs.min() - 3, xs.max() + 4, ys.min() - 3, ys.max() + 4
    for k, v in ims.items(): put(f'{prefix}_{k}', v[y0:y1_, x0:x1_], x0, y0)
patches('mouth', {k: hf(k) for k in 'aiueo'})
patches('eyes', {'half': hf(e='half'), 'blink': hf(e='blink'), 'happy': hf(e='happy'), 'left': hf(gz=(-10, 1)), 'right': hf(gz=(9, 1)), 'down': hf(gz=(0, 7)), 'up': hf(gz=(2, -7))})
# ---- 表情 ----
kx = (x2 - x1) / 1024
for p in sorted(glob.glob('expr/*.png')):
    k = os.path.basename(p)[:-4]
    if k == 'sheet': continue
    e = load(f'expr/{k}'); big = k in ('pout', 'shock', 'surprise', 'huff')
    m = region([((548, 500), (400, 300) if big else (345, 245))])   # 只留給整批重做時占位；之後要再跑 face_one.py 全部表情，額頭範圍以那支為準
    pasted = base.copy(); mixed = (e * m + face * (1 - m)).astype(np.uint8)
    pasted[y1:y2, x1:x2] = cv2.resize(mixed, (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA)
    mc = np.zeros(C.shape[:2], np.float32); mc[y1 + P:y2 + P, x1:x2] = cv2.resize(m[..., 0], (x2 - x1, y2 - y1))
    out = HEAD_A.copy(); out[..., :3] = (pad(pasted) * mc[..., None] + HEAD_A[..., :3] * (1 - mc[..., None])).astype(np.uint8)
    crop(f'expr_{k}', np.dstack([warp(out)[..., :3], (warp(out)[..., 3] * (cv2.warpAffine(mc, M0, (1280, 720)) > 0.01)).astype(np.uint8)]))
# ---- 姿勢（整張換）----
def keyim(im):
    im = im.astype(np.float32); b, g_, r = im[..., 0], im[..., 1], im[..., 2]
    a = np.clip(1 - (g_ - np.maximum(r, b) - 20) / 90, 0, 1)
    im[..., 1] = np.where(g_ > np.maximum(r, b) + 4, np.maximum(r, b) + 4, g_); return np.dstack([im, a * 255]).astype(np.uint8)
full = over(HEAD_A, BODY_A); ref = (full[..., :3] * (full[..., 3:] / 255.0)).astype(np.uint8)
sift = cv2.SIFT_create(6000); k1, d1 = sift.detectAndCompute(g(ref), (full[..., 3] > 128).astype(np.uint8) * 255)
for p in sorted(glob.glob('pose/*.png')):
    k = os.path.basename(p)[:-4]
    if k not in ('think', 'point', 'cheeks', 'peace', 'head', 'detective', 'arms', 'cheer', 'cool', 'panic', 'wait', 'hold'): continue
    kd = keyim(cv2.resize(cv2.imread(p), (1536, 1024)))
    k2, d2 = sift.detectAndCompute(g(kd[..., :3]), (kd[..., 3] > 128).astype(np.uint8) * 255)
    good = [a for a, b in cv2.BFMatcher().knnMatch(d2, d1, k=2) if a.distance < 0.8 * b.distance]
    MP, inl = cv2.estimateAffinePartial2D(np.float32([k2[a.queryIdx].pt for a in good]), np.float32([k1[a.trainIdx].pt for a in good]), ransacReprojThreshold=4)
    MV = (np.vstack([M0, [0, 0, 1]]) @ np.vstack([MP, [0, 0, 1]]))[:2]
    print('pose', k, 'inliers', int(inl.sum())); crop(f'pose_{k}', warp(kd, MV.astype(np.float32)))
# ---- 吐槽貼圖 ----
for p in sorted(glob.glob('/home/ct/glitch-vn/larch/stickers/detective/[0-9][0-9]-*.webp')):
    n = os.path.basename(p)[:2]
    if n in ('01', '07', '05', '15', '04', '21', '22', '18', '06', '19', '27'):
        put(f'chibi{n}', cv2.resize(cv2.imread(p, cv2.IMREAD_UNCHANGED), (240, 240), interpolation=cv2.INTER_AREA))
# ---- 慌張小分身（3×2 一張圖切開）----
if os.path.exists('minis.png'):
    sheet = keyim(cv2.resize(cv2.imread('minis.png'), (1536, 1024)))
    for i in range(6):
        c = sheet[i // 3 * 512:(i // 3 + 1) * 512, i % 3 * 512:(i % 3 + 1) * 512]; ys, xs = np.nonzero(c[..., 3] > 20); c = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        side = max(c.shape[:2]); sq = np.zeros((side, side, 4), np.uint8); y0, x0 = (side - c.shape[0]) // 2, (side - c.shape[1]) // 2; sq[y0:y0 + c.shape[0], x0:x0 + c.shape[1]] = c
        put(f'mini{i}', cv2.resize(sq, (240, 240), interpolation=cv2.INTER_AREA))
json.dump(A, open(f'{OUT}/assets.json', 'w'))
print('total', round(sum(os.path.getsize(q) for q in glob.glob(f'{OUT}/*.webp')) / 1e6, 2), 'MB')
exec(open(os.path.join(LAB, 'room_assets.py')).read(), {'__file__': os.path.join(LAB, 'room_assets.py')})
