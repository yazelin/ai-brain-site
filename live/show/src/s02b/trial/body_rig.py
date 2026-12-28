#!/usr/bin/env python3
"""手臂匯出（12-28 第二版）。平常站著用整張 body（陰影照原畫）；舉手時用 torso（少了袖子的身體）＋整隻手臂 arm<L|R>_<手勢>。
原圖在 ../src/s02b/arms（gen_arms.py）。手臂照原本的姿勢圖對位；顏色照原圖調，原圖看得到帽子、背帶的地方手臂讓開。
用法 [ONLY='wait whisper'] python3 body_rig.py [代號 …]。肩、肘、腕、指尖座標在下面的 JOINT，三套共用。af<L|R>_… 是同一張的前半截（手與前臂），畫在頭的前面。"""
import os, sys, json, re
LAB = os.path.dirname(os.path.abspath(__file__)); src = open(f'{LAB}/../lab/export_xmas.py').read(); ARGS = sys.argv[1:]; __file__ = f'{LAB}/export_xmas.py'
exec(src[:src.index("for name, im in (('body'")]); B = os.path.join(LAB, '../src/s02b/arms'); v1 = None
def key(im):   # 綠底轉透明，邊緣去綠
    im = im.astype(np.float32); b, g_, r = im[..., 0], im[..., 1], im[..., 2]; top = np.maximum(r, b); a = np.clip(1 - (g_ - top - 10) / 90, 0, 1); a[a < .04] = 0; im[..., 1] = np.where(g_ > top, top, g_)
    rim_ = cv2.dilate((a < .5).astype(np.uint8), np.ones((7, 7))) > 0; r_ = im[..., 2]; cy = rim_ & (np.minimum(im[..., 0], im[..., 1]) > r_ + 6); im[..., 2] = np.where(cy, np.maximum(r_, im[..., 1] * .98), r_)
    k = np.clip(a, .25, 1)[..., None]; return np.dstack([np.clip(im / np.where(a[..., None] < .98, k, 1) * np.where(a[..., None] < .98, np.maximum(k, .6), 1), 0, 255), a * 255]).astype(np.uint8)
def canvas(name):   # 素材貼回畫面；右邊多留 160 點，手移進畫面時袖子才不會被裁平
    x, y, w, h = A['at'][name]; im = cv2.imread(f'{OUT}/{name}.webp', -1); im = im if im.shape[2] == 4 else np.dstack([im, np.full(im.shape[:2], 255, np.uint8)]); im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA) if im.shape[:2] != (h, w) else im
    c = np.zeros((720, 1440, 4), np.uint8); hh, ww = min(h, 720 - y), min(w, 1440 - x); c[y:y + hh, x:x + ww] = im[:hh, :ww]; return c
def kp(im, up=1): return sift.detectAndCompute(cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2GRAY), cv2.erode((im[..., 3] > 200).astype(np.uint8) * 255, np.ones((3, 3))))
def fit(im, ref, thr=2.5):
    (k2, d2), (k1, d1) = kp(im), kp(ref); good = [a for a, b in cv2.BFMatcher().knnMatch(d2, d1, k=2) if a.distance < .8 * b.distance]
    if len(good) < 8: return None, 0
    M, inl = cv2.estimateAffinePartial2D(np.float32([k2[a.queryIdx].pt for a in good]), np.float32([k1[a.trainIdx].pt for a in good]), ransacReprojThreshold=thr); return M, int(inl.sum()) if M is not None else 0
def warpk(k, M):
    p = k.astype(np.float32); p[..., :3] *= p[..., 3:] / 255; w = cv2.warpAffine(p, M.astype(np.float32), (1440, 720), flags=cv2.INTER_AREA); al = np.clip(w[..., 3:], 0, 255); return np.dstack([np.clip(np.divide(w[..., :3] * 255, al, out=np.zeros_like(w[..., :3]), where=al > 1), 0, 255), al]).astype(np.uint8)
def tone(im, ref, m):   # 顏色對齊原圖：明暗、冷暖都照同一塊布的原圖像素調（三次曲線）
    a, b = im[m][:, :3].astype(float) / 255, ref[m][:, :3].astype(float); F = lambda q: np.concatenate([q, q ** 2, q[:, [0]] * q[:, [1]], q[:, [1]] * q[:, [2]], np.ones((len(q), 1))], 1)
    X, *_ = np.linalg.lstsq(F(a), b, rcond=None); return lambda z: np.dstack([(F(z[..., :3].reshape(-1, 3) / 255.) @ X).reshape(z.shape[0], z.shape[1], 3).clip(0, 255), z[..., 3]]).astype(np.uint8)
def put(name, w):
    ys, xs = np.nonzero(w[..., 3] > 4); x0, y0 = max(0, xs.min() - 2), max(0, ys.min() - 2); im = w[y0:ys.max() + 3, x0:xs.max() + 3]
    cv2.imwrite(f'{OUT}/{name}.webp', im, [cv2.IMWRITE_WEBP_QUALITY, 93]); A['img'][name] = f'{name}.webp'; A['at'][name] = [int(x0), int(y0), im.shape[1], im.shape[0]]
blur = lambda m, s: cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)
ORIG = 'wave peace point think ganba cheer wait pray clap wipe'.split(); FROM = {'one': 'cheer', 'palms': 'cheer', 'talk': 'cheer', 'okside': 'cheer', 'thumb': 'cheer', 'present': 'wave', 'whisper': 'think', 'prayL': 'pray', 'prayR': 'pray', 'clapL': 'clap', 'clapR': 'clap'}
MAIN = os.path.expanduser('~/ai-brain-site/live/show/src/s02/pose/'); _c = {}
full3 = lambda M: np.vstack([M, [0, 0, 1]])
def srcpng(p, o): w = f'{LAB}/../src/s02w/{p}_{o}.png'; return w if os.path.exists(w) else MAIN + f'{p}.png'
rd = lambda p: cv2.resize(cv2.imread(p), (1536, 1024), interpolation=cv2.INTER_LANCZOS4)
gk = lambda im: key(im) if (im[5, 5, 1] > 180 and im[5, 5, 0] < 120) else np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
def score(im, ref, M):   # 重生圖套上去後，跟原圖同位置像不像（只看手臂裡面、有細節的灰階）
    h, w = ref.shape[:2]; a = cv2.warpAffine(im, M, (w, h)); m = (cv2.erode((a[..., 3] > 230).astype(np.uint8), np.ones((5, 5))) > 0) & (ref[..., 3] > 0)
    if m.sum() < .3 * (im[..., 3] > 230).sum() * abs(np.linalg.det(M[:, :2])): return -1
    g1, g2 = (cv2.GaussianBlur(cv2.cvtColor(q[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.5) for q in (a, ref)); u, v = g1[m], g2[m]; d = np.abs((u - np.median(u)) - (v - np.median(v))); return float((d < 22).mean())
def near(im, ref):   # 同一張圖改出來的，但模型有時會整張放大：特徵點與「沒動」都試，挑最像的再微調
    c = [np.float64([[1, 0, 0], [0, 1, 0]])]; (k2, d2), (k1, d1) = kp(im), kp(ref); mt = cv2.BFMatcher().knnMatch(d2, d1, k=2)
    for q in (.7, .8, .88):
        good = [a for a, b in mt if a.distance < q * b.distance]
        for t in (2, 4, 7):
            if len(good) >= 4:
                M, _ = cv2.estimateAffinePartial2D(np.float32([k2[a.queryIdx].pt for a in good]), np.float32([k1[a.trainIdx].pt for a in good]), ransacReprojThreshold=t, maxIters=8000)
                if M is not None and .5 < np.hypot(M[0, 0], M[1, 0]) < 1.2 and abs(np.arctan2(M[1, 0], M[0, 0])) < .2: c.append(M)
    best = max(((score(im, ref, M), i) for i, M in enumerate(c))); M, b = c[best[1]], best[0]
    ys, xs = np.nonzero(im[..., 3] > 200); C = np.float64([xs.mean(), ys.mean()])
    for st in (8, 4, 2, 1, .5):   # 平移、縮放、轉角輪流小步找更像的
        go = True
        while go:
            go = False
            for dx, dy, dz, dr in ((st, 0, 0, 0), (-st, 0, 0, 0), (0, st, 0, 0), (0, -st, 0, 0), (0, 0, st / 300, 0), (0, 0, -st / 300, 0), (0, 0, 0, st / 300), (0, 0, 0, -st / 300)):
                R = np.float64([[(1 + dz) * np.cos(dr), -(1 + dz) * np.sin(dr)], [(1 + dz) * np.sin(dr), (1 + dz) * np.cos(dr)]]); c0 = M @ [*C, 1]; N = np.hstack([R @ M[:, :2], (R @ (M[:, 2] - c0) + c0 + [dx, dy])[:, None]]); v = score(im, ref, N)
                if v > b + 1e-4: M, b, go = N, v, True
    return M, round(b, 3)
def base(p, o):   # 原姿勢圖 → 畫面
    if (p, o) not in _c:
        s = '' if o == 'plain' else '_' + o; M, n = fit(gk(rd(srcpng(p, o))), canvas(f'pose_{p}{s}')); assert n > 100, (p, o, n); _c[p, o] = M; print(o, p, '原圖對位點', n, '縮放', round(float(np.hypot(M[0, 0], M[1, 0])), 4))
    return _c[p, o]
def arm(name, o):   # 重生的手臂 → 畫面
    im = rd(f'{B}/{name}_{o}.png'); r = FROM.get(name, name); M, n = near(key(im), gk(rd(srcpng(name, o))) if name == r else key(rd(f'{B}/{r}_{o}.png')))
    T = base(r, o) if name == r else base(r, o); M2 = full3(T) @ full3(M) if name == r else full3(T) @ full3(near(key(rd(f'{B}/{r}_{o}.png')), gk(rd(srcpng(r, o))))[0]) @ full3(M)
    print('  ', name, '相似', n, M.round(3).tolist()); return warpk(key(im), M2[:2])
# 關節（畫面座標，三套共用）：S 肩、E 肘、W 腕、T 指尖；L、R＝畫面左、右。R 沒寫就用 L 左右翻
mir = lambda j: {k: [2051 - v[0], v[1]] for k, v in j.items()}
J_ = lambda *a: dict(zip('SEWT', map(list, a)))
UP = J_((903, 570), (786, 682), (862, 542), (880, 444)); up_ = lambda t: {'L': {**UP, 'T': list(t)}, 'R': mir({**UP, 'T': list(t)})}
JOINT = {'wave': {'L': J_((885, 560), (780, 682), (822, 530), (805, 405))}, 'peace': {'R': J_((1133, 570), (1250, 690), (1230, 470), (1133, 380))}, 'point': {'R': J_((1186, 530), (1192, 682), (1155, 588), (1149, 530))}, 'think': {'R': J_((1187, 565), (1244, 686), (1135, 580), (1080, 484))},
         'whisper': {'R': J_((1187, 565), (1244, 686), (1135, 580), (1078, 466))},
         'ganba': {'R': J_((1160, 570), (1224, 682), (1195, 547), (1183, 473))}, 'cheer': up_((880, 444)), 'one': up_((884, 392)), 'palms': up_((866, 390)), 'talk': up_((850, 420)), 'okside': up_((870, 400)), 'thumb': up_((880, 420)), 'wait': {'L': J_((932, 582), (817, 686), (840, 584), (829, 415))}, 'present': {'L': J_((885, 560), (800, 690), (706, 545), (620, 480))},
         'pray': {'L': J_((888, 547), (842, 700), (991, 634), (1031, 524)), 'R': J_((1175, 547), (1221, 700), (1083, 634), (1042, 524))}, 'clap': {'L': J_((890, 559), (844, 691), (1005, 593), (1108, 490)), 'R': J_((1172, 559), (1224, 691), (1080, 602), (1112, 490))}, 'wipe': {'R': J_((1170, 600), (1210, 700), (1138, 513), (1115, 409))}}
SM = lambda v: (lambda q: q * q * (3 - 2 * q))(np.clip(v, 0, 1))
def seg(a, b): yy, xx = np.mgrid[0:720, 0:1440].astype(np.float32); d = np.float32(b) - np.float32(a); t = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / float(d @ d), 0, 1); return np.hypot(xx - a[0] - t * d[0], yy - a[1] - t * d[1])
def weight(j):   # 前臂與手的權重（跟 lab.js armSkin 同一條算法）；袖口整圈算前臂，不跟旁邊的肩膀混
    yy, xx = np.mgrid[0:720, 0:1440].astype(np.float32); f = np.float32(j['W']) - np.float32(j['E']); L = float(np.hypot(*f)); px, py = xx - j['E'][0], yy - j['E'][1]; u, v = (px * f[0] + py * f[1]) / L / L, (-px * f[1] + py * f[0]) / L
    return np.maximum(SM(.5 + (seg(j['S'], j['E']) - np.minimum(seg(j['E'], j['W']), seg(j['W'], j['T']))) / 60), SM((u - .55) / .25) * SM((64 - np.abs(v)) / 16))
EDGE = {'wait_plain': 75, 'wait_black': 75, 'wait_fox': 28}   # 袖子原本就比較寬的姿勢，邊線往胸口多讓幾點
def mix(im, ref, bd, tn, js, p, o):   # 顏色對齊原姿勢圖；肩膀那一段照原本袖子的邊線收，帽子蓋著的地方讓開。前臂、袖口、手不碰
    out = tn(im).astype(np.float32); yy, xx = np.mgrid[0:720, 0:1440].astype(np.float32)
    cover = (blur(np.abs(ref[..., :3].astype(np.float32) - bd[..., :3]).mean(2), 1.6) < 11) & (bd[..., 3] > 250) & (ref[..., 3] > 250); cover = cv2.morphologyEx(cv2.morphologyEx(cover.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9))), cv2.MORPH_OPEN, np.ones((13, 13)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(cover); hood = np.clip(blur(np.isin(lab, [q for q in range(1, n) if st[q, 4] > 2500]), 1.5), 0, 1) * SM((612 - yy) / 26)
    for sd, j in js.items():
        half = xx < 1025 if sd == 'L' else xx >= 1025
        if p in ('pray', 'clap'): half = np.ones_like(half); hood = hood * 0
        far = np.minimum(seg(j['E'], j['W']), seg(j['W'], j['T'])); d = (xx - 1146 - (yy - 560) * .08 if sd == 'R' else 905 - (yy - 560) * .08 - xx) + EDGE.get(p + '_' + o, 0)
        cut_ = np.maximum(hood * SM((far - 46) / 20), (1 - SM((d + 4) / 5)) * SM((far - (72 if p == 'wait' else 58)) / 6)); out[..., 3] *= np.where(half, 1 - cut_, 1)
    out[..., 3] = np.minimum(out[..., 3], np.clip(blur(out[..., 3] / 255, .7) * 1.7 - .7, 0, 1) * 255)   # 往內收半點，毛邊外緣的黑點不留
    n, lab, st, _ = cv2.connectedComponentsWithStats((out[..., 3] > 40).astype(np.uint8)); keep = np.isin(lab, [q for q in range(1, n) if st[q, 4] > 1800]).astype(np.uint8); out[..., 3] *= cv2.dilate(keep, np.ones((5, 5))); return out.clip(0, 255).astype(np.uint8)   # 讓開後剩下的碎片不留
def one_arm(job):
    name, o = job; s = '' if o == 'plain' else '_' + o; r = FROM.get(name, name)
    if not os.path.exists(f'{B}/{name}_{o}.png'): return name, o, None
    im, ref, bd = arm(name, o), canvas(f'pose_{r}{s}'), canvas('torso' + s); src_ = im if name == r else arm(r, o)
    d = blur(np.abs(src_[..., :3].astype(np.float32) - ref[..., :3]).mean(2), 3); m = (cv2.erode((src_[..., 3] > 240).astype(np.uint8), np.ones((5, 5))) > 0) & (ref[..., 3] > 250) & (d < 60); tn = tone(src_, ref, m)
    p = name.rstrip('LR'); w = mix(im, ref, bd, tn, {k: v for k, v in JOINT[p].items() if name[-1] not in 'LR' or k == name[-1]}, p, o)
    out = {}
    for sd, j in JOINT[p].items():
        if name[-1] in 'LR' and name[-1] != sd: continue
        z = w.copy()
        if len(JOINT[p]) == 2 and name[-1] not in 'LR': z[(np.s_[:, 1025:] if sd == 'L' else np.s_[:, :1025])] = 0
        out[f'{sd}_{p}'] = z
    return name, o, out
def torsos(o):
    s = '' if o == 'plain' else '_' + o; BODY = {'plain': f'{LAB}/../src/s02/layer_nostr.png', 'black': f'{LAB}/../src/s02w/body_D.png', 'fox': f'{LAB}/../src/s02w/body_C.png'}[o]; bd = canvas('body' + s); srcb = key(rd(BODY)); M, n = fit(srcb, bd); assert n > 80, n
    # 特徵點夠多就只信特徵點；比整張像不像會被少掉的袖子騙
    t = key(rd(f'{B}/../torso_{o}.png')); M2, v = fit(t, srcb); M2, v = (M2, v) if v > 100 else near(t, srcb);
    w = warpk(t, (full3(M) @ full3(M2))[:2]); print(o, '身體', n, '對位', round(float(v), 2)); d = blur(np.abs(w[..., :3].astype(np.float32) - bd[..., :3]).mean(2), 3); m = (cv2.erode((w[..., 3] > 240).astype(np.uint8), np.ones((5, 5))) > 0) & (bd[..., 3] > 250) & (d < 60); out = tone(w, bd, m)(w).astype(np.float32)
    k = (blur(np.abs(out[..., :3] - bd[..., :3]).mean(2), 3) < 16) & (bd[..., 3] > 250) & (w[..., 3] > 250); k = cv2.morphologyEx(k.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15))); k = cv2.morphologyEx(k, cv2.MORPH_OPEN, np.ones((9, 9))); k[575:, 960:1095] = 1; k[:, 1000:1050] = 1; k[590:, :932] = 0; k[590:, 1142:] = 0; k = k * (w[..., 3] > 250)   # 兩側不留原本袖子的殘影
    k = np.clip(blur(k, 2.5), 0, 1)[..., None]; out[..., :3] = bd[..., :3] * k + out[..., :3] * (1 - k); out = out.clip(0, 255).astype(np.uint8); out[:, 1010:1041] = bd[:, 1010:1041]
    for nm, sl in (('torso', None), ('torsoL', np.s_[:, 1025:]), ('torsoR', np.s_[:, :1025])):
        z = out.copy()
        if sl: z[sl] = bd[sl]
        put(nm + s, z)
if __name__ == '__main__' and not globals().get('PROBE'):
    from multiprocessing import Pool
    outs = ARGS or ['plain', 'black', 'fox']; names = [n for n in ORIG if n not in ('pray', 'clap')] + list(FROM); names = os.environ.get('ONLY', '').split() or names; cv2.setNumThreads(1)
    for k in [k for k in A['img'] if re.match(r'(chest|slv[LR]|strap|bag|hood|fo[LR]|cuf[LR]|hand)(_|$)', k)]: A['img'].pop(k); A['at'].pop(k, None); os.path.exists(f'{OUT}/{k}.webp') and os.remove(f'{OUT}/{k}.webp')   # 第一版的零件
    for o in outs: torsos(o)
    with Pool(6) as pool:
        for name, o, out in pool.imap_unordered(one_arm, [(n, o) for o in outs for n in names]):
            s = '' if o == 'plain' else '_' + o
            if out is None: print('缺圖', name, o); continue
            print(o, name)
            for q, z in out.items():
                j = JOINT[q[2:]][q[0]]; put('arm' + q + s, z); wf = weight(j); f = z.copy(); f[..., 3] = (f[..., 3] * SM((wf - .5) / .4)).astype(np.uint8); put('af' + q + s, f)   # af＝手與前臂，畫在頭的前面
    old = A.get('rig', {}); A['rig'] = {**{k: 1 for k in old if k in ('plain', 'black', 'fox')}, **{o: 1 for o in outs}}; A['arm'] = JOINT; json.dump(A, open(f'{OUT}/assets.json', 'w')); print('完成', len([k for k in A['img'] if k.startswith('arm')]))
