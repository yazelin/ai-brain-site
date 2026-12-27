#!/usr/bin/env python3
"""身體部件匯出（12-28）：chest 軀幹、slv 垂下的袖子（當上臂）、hood 帽子與脖子、fo 前臂（cuf 是袖口前緣，壓在手腕上）、hand 手勢。原圖在 ../src/s02b（gen.py）。
用法 python3 body_rig.py [代號 …｜hands 只做手勢]。關節座標寫進 assets.json 的 rig。"""
import os, sys, re
LAB = os.path.dirname(os.path.abspath(__file__)); src = open(f'{LAB}/export_xmas.py').read(); ARGS = sys.argv[1:]; __file__ = f'{LAB}/export_xmas.py'
exec(src[:src.index("for name, im in (('body'")]); B = os.path.join(LAB, '../src/s02b')
BODY = {'plain': f'{LAB}/../src/s02/layer_nostr.png', 'black': f'{LAB}/../src/s02w/body_D.png', 'fox': f'{LAB}/../src/s02w/body_C.png'}
rd = lambda p: cv2.resize(cv2.imread(p), (1672, 1115), interpolation=cv2.INTER_LANCZOS4)[_top:]
def key(im):   # 綠底轉透明，邊緣去綠
    im = im.astype(np.float32); b, g_, r = im[..., 0], im[..., 1], im[..., 2]; top = np.maximum(r, b); a = np.clip(1 - (g_ - top - 10) / 90, 0, 1); a[a < .04] = 0; im[..., 1] = np.where(g_ > top, top, g_)
    rim_ = cv2.dilate((a < .5).astype(np.uint8), np.ones((7, 7))) > 0; r_ = im[..., 2]; cy = rim_ & (np.minimum(im[..., 0], im[..., 1]) > r_ + 6); im[..., 2] = np.where(cy, np.maximum(r_, im[..., 1] * .98), r_)   # 毛邊透出來的青色
    k = np.clip(a, .25, 1)[..., None]; return np.dstack([np.clip(im / np.where(a[..., None] < .98, k, 1) * np.where(a[..., None] < .98, np.maximum(k, .6), 1), 0, 255), a * 255]).astype(np.uint8)
def feat(im): return sift.detectAndCompute(g(im), _fg(im).astype(np.uint8) * 255)
def fit(im, ref):
    (k2, d2), (k1, d1) = feat(im), feat(ref); good = [a for a, b in cv2.BFMatcher().knnMatch(d2, d1, k=2) if a.distance < .8 * b.distance]
    M, inl = cv2.estimateAffinePartial2D(np.float32([k2[a.queryIdx].pt for a in good]), np.float32([k1[a.trainIdx].pt for a in good]), ransacReprojThreshold=3); return M, int(inl.sum())
def fit_a(im): k1, d1 = sift.detectAndCompute(g(BODY_A[..., :3]), (BODY_A[..., 3] > 200).astype(np.uint8) * 255); k2, d2 = feat(im); good = [a for a, b in cv2.BFMatcher().knnMatch(d2, d1, k=2) if a.distance < .8 * b.distance]; M, inl = cv2.estimateAffinePartial2D(np.float32([k2[a.queryIdx].pt for a in good]), np.float32([k1[a.trainIdx].pt for a in good]), ransacReprojThreshold=3); return M, int(inl.sum())
full3 = lambda M: np.vstack([M, [0, 0, 1]])
def put(name, im, x=0, y=0): cv2.imwrite(f'{OUT}/{name}.webp', im, [cv2.IMWRITE_WEBP_QUALITY, 93]); A['img'][name] = f'{name}.webp'; A['at'][name] = [int(x), int(y), im.shape[1], im.shape[0]]
def crop(name, w): ys, xs = np.nonzero(w[..., 3] > 4); x0, y0 = max(0, xs.min() - 2), max(0, ys.min() - 2); put(name, w[y0:ys.max() + 3, x0:xs.max() + 3], x0, y0); return x0, y0, xs, ys
def warpk(k, M):
    p = k.astype(np.float32); p[..., :3] *= p[..., 3:] / 255; w = cv2.warpAffine(p, M.astype(np.float32), (1280, 720), flags=cv2.INTER_AREA); al = np.clip(w[..., 3:], 0, 255); return np.dstack([np.clip(np.divide(w[..., :3] * 255, al, out=np.zeros_like(w[..., :3]), where=al > 1), 0, 255), al]).astype(np.uint8)
def pieces(p, n, h):   # 一張圖上並排的 n 件，切開、縮成指定高度
    im = key(cv2.imread(p)); lab_n, lab, st, _ = cv2.connectedComponentsWithStats((im[..., 3] > 60).astype(np.uint8)); ids = sorted(sorted(range(1, lab_n), key=lambda i: -st[i, 4])[:n], key=lambda i: st[i, 0]); assert len(ids) == n and st[ids, 4].min() > 5000, p; out = []; hh = max(st[i, 3] for i in ids)
    for i in ids:
        x, y, w, q, _ = st[i]; c = im[max(0, y - 4):y + q + 4, max(0, x - 4):x + w + 4].copy(); m = cv2.dilate((lab == i).astype(np.uint8), np.ones((7, 7)))[max(0, y - 4):y + q + 4, max(0, x - 4):x + w + 4]; c[..., 3] *= m; z = (h if isinstance(h, (int, float)) else h[len(out)]) / hh * (1 if isinstance(h, (int, float)) else hh / q)
        f = c.astype(np.float32); f[..., :3] *= f[..., 3:] / 255; f = cv2.resize(f, None, fx=z, fy=z, interpolation=cv2.INTER_AREA); al = f[..., 3:]; out.append(np.dstack([np.clip(np.divide(f[..., :3] * 255, al, out=np.zeros_like(f[..., :3]), where=al > 1), 0, 255), al]).clip(0, 255).astype(np.uint8))
    return out
RIG = A.setdefault('rig', {})
src = open(f'{LAB}/recolor.py').read(); q_ = {}; exec(src[src.index('BAND = ['):src.index('# 畫布座標')], {'float': float, 'os': os}, q_); BXS = np.array([b[0] for b in q_['BAND']]); BCO = np.array([b[1] for b in q_['BAND']], float)
def cool(im, y0=None):   # 平常那套調回定稿的冰藍（跟 recolor.py 同一條色帶）；y0＝這張圖在畫面上的高度，None 就當作胸口的高度
    rgb = im[..., 2::-1].astype(float); r, g_, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]; mx, mn = rgb.max(2), rgb.min(2); d = np.maximum(mx - mn, 1e-6)
    hue = np.where(mx == r, (g_ - b) / d % 6, np.where(mx == g_, (b - r) / d + 2, (r - g_) / d + 4)) * 60
    w = cv2.GaussianBlur((np.clip((hue - 222) / 10, 0, 1) * np.clip((290 - hue) / 12, 0, 1) * (mx - mn > 5)).astype(np.float32), (0, 0), .4); Y = .299 * r + .587 * g_ + .114 * b
    med = np.median(Y[(w > .9) & (Y > 150) & (im[..., 3] > 200)]); Y = Y * (1 + (REF / med - 1) * np.clip((Y - 90) / 60, 0, 1)); new = np.stack([np.interp(Y, BXS, BCO[:, i]) for i in range(3)], 2)
    ys = np.arange(im.shape[0])[:, None, None] + y0 if y0 is not None else np.full((im.shape[0], 1, 1), 600.); t = np.clip((ys - 540) / 200, 0, 1) * np.clip((Y[..., None] - 140) / 50, 0, 1); new = new + t * np.array([4, -9, 1]); gray = new.mean(2, keepdims=True); new = gray + (new - gray) * 1.3
    out = im.copy(); out[..., 2::-1] = (rgb * (1 - w[..., None]) + new * w[..., None]).round().clip(0, 255).astype(np.uint8); return out
o_ = cv2.imread(f'{LAB}/../src/color_orig/body.webp', -1)[..., :3].astype(float); Yo = o_ @ np.array([.114, .587, .299]); vio = (o_[..., 0] > o_[..., 1] + 8) & (o_[..., 0] > o_[..., 2]); REF = float(np.median(Yo[vio & (Yo > 150)]))
STRAP = {'fox': [(880, 516), (918, 590), (915, 594), (922, 608), (928, 619), (933, 618), (943, 638), (940, 641), (953, 664), (954, 667), (969, 692), (983, 717), (989, 717), (991, 721), (1029, 721), (1012, 700), (1014, 700), (1000, 677), (998, 676), (986, 650), (972, 625), (968, 624), (960, 606), (963, 605), (955, 585), (950, 579), (945, 579), (910, 507)],
         'plain': [(894, 528), (923, 590), (919, 592), (929, 618), (936, 617), (945, 637), (942, 640), (955, 667), (970, 692), (984, 717), (990, 717), (993, 721), (1028, 721), (1012, 700), (1013, 699), (1001, 677), (987, 650), (974, 626), (971, 625), (961, 609), (965, 605), (955, 580), (948, 579), (919, 521)]}; STRAP['black'] = STRAP['plain']
BAG = [(1059, 721), (1140, 688), (1149, 692), (1167, 721)]
LIP = {'plain': (20, .90), 'black': (26, .80), 'fox': (27, .62)}   # 袖口：開口最低點離頂端幾點、開口寬度佔袖口幾成
for o in [k for k in ARGS if k != 'hands'] if ARGS else list(BODY):
    s = '' if o == 'plain' else '_' + o; ref = rd(BODY[o]); Ma, i0 = fit_a(ref); base = full3(M0) @ full3(Ma); tone = cool if o == 'plain' else (lambda im, y0=None: im); W_ = {}
    for k in ('torso', 'chest', 'hood', 'sleeves'):
        im = rd(f'{B}/{k}_{o}.png'); M, n = fit(im, ref); W_[k] = warpk(key(im), (base @ full3(M))[:2]); W_[k] = tone(W_[k], 0); print(o, k, '對位點', n, '縮放', round(float(np.hypot(M[0, 0], M[1, 0])), 3))
    old = cv2.imread(f'{OUT}/body{s}.webp', -1); x, y, w, h = A['at']['body' + s]; cv = np.zeros((720, 1280, 4), np.uint8); cv[y:y + h, x:x + w] = old
    b_ = np.s_[596:635, 996:1096]; W_['chest'][b_] = np.where(cv[b_][..., 3:] > 250, cv[b_], W_['chest'][b_]); crop('chest' + s, W_['chest']); crop('hood' + s, W_['hood'])   # 名牌用現在的（空白底，字由程式打）
    q = W_['chest']; init = np.zeros((720, 1280), np.uint8); cv2.fillPoly(init, [np.int32(STRAP[o]), np.int32(BAG)], 1); g_m = np.where(cv2.erode(init, np.ones((5, 5))) > 0, 1, np.where(cv2.dilate(init, np.ones((7, 7))) > 0, np.where(init > 0, 3, 2), 0)).astype(np.uint8)
    if o != 'black': cv2.grabCut(cv2.cvtColor(q, cv2.COLOR_BGRA2BGR), g_m, None, np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_MASK)
    m = cv2.medianBlur(np.isin(g_m, (1, 3)).astype(np.uint8), 3).astype(np.float32); m = cv2.GaussianBlur(m, (0, 0), .7)
    for nm, x_ in (('strap', np.s_[:, 1035:]), ('bag', np.s_[:, :1035])): z = q.copy(); mm = m.copy(); mm[x_] = 0; z[..., 3] = (z[..., 3] * mm).astype(np.uint8); crop(nm + s, z)   # 背帶、小包壓在袖子上面，另外疊一份
    J = {}
    for side, sl in (('L', np.s_[:, :1025]), ('R', np.s_[:, 1025:])):
        z = np.zeros_like(W_['sleeves']); z[sl] = W_['sleeves'][sl]; x0, y0, xs, ys = crop(f'slv{side}{s}', z); r = ys.min() + 34; J[side] = [round(float(xs[abs(ys - r) < 3].mean()), 1), float(r)]
    up = pieces(f'{B}/arm_{o}.png', 4, [215, 235, 215, 235]); dy, fw = LIP[o]
    for side, im in (('L', up[1]), ('R', up[3])):
        im = tone(im); put(f'fo{side}{s}', im); a = im[..., 3] > 128; xs = np.nonzero(a[dy])[0]; cx, hw = (xs[0] + xs[-1]) / 2, (xs[-1] - xs[0]) / 2 * fw; yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]
        lip = np.where(abs(xx - cx) < hw, dy * .5 + dy * .5 * np.sqrt(np.clip(1 - ((xx - cx) / hw) ** 2, 0, 1)), 0); c = im[:70].copy(); c[..., 3] = (c[..., 3] * np.clip(yy[:70] - lip[:70] + .5, 0, 1)).astype(np.uint8); put(f'cuf{side}{s}', c); J[side] += [round(float(cx), 1), dy]
    RIG[o] = J; print(J)
tone_ = lambda im: np.median(im[(im[..., 3] > 250) & (im[..., 2] > 200)][:, :3].astype(float), 0); SK = None
for f, names in (('hands_a', ('palm', 'vee', 'fist', 'one')), ('hands_b', ('thumb', 'back', 'ok', 'side')), ('hands_c', ('aim', 'tear', 'stop', 'show'))):
    ims = pieces(f'{B}/{f}.png', 4, 118); now = np.mean([tone_(im) for im in ims], 0); SK = now if SK is None else SK; print(f, '膚色', now.round(), '→', SK.round())
    for n, im in zip(names, ims):
        im[..., :3] = np.clip(im[..., :3] * (SK / now), 0, 255).astype(np.uint8); ys, xs = np.nonzero(im[-14:, :, 3] > 200); put('hand_' + n, im); RIG.setdefault('hand', {})[n] = round(float(xs.mean()), 1)   # 手腕中心；三張手勢圖的膚色對齊第一張
for k in [k for k, f in A['img'].items() if not os.path.exists(f'{OUT}/{f}') and k not in ('game',) and not k.startswith('slide')]: A['img'].pop(k); A['at'].pop(k, None); print('清單移除不存在的', k)
json.dump(A, open(f'{OUT}/assets.json', 'w'))
