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
OLDDIR = os.environ.get('ARMS_DIR', f'{LAB}/../src/s02b/armcut'); OLD = json.load(open(f'{OLDDIR}/at.json')) if os.path.exists(f'{OLDDIR}/at.json') else {'at': {}}
W_ = os.path.abspath(f'{LAB}/../src/s02b/whole')
WH = {**{p: p for p in ORIG}, 'one': 'one', 'talk': 'talk', 'okside': 'okside', 'thumb': 'thumb', 'present': 'present', 'oneR': 'one', 'talkR': 'talk', 'palms': 'palms', 'whisper': 'think'}   # 圖名 → 關節表的動作
ONLYL = ('one', 'talk', 'okside', 'thumb', 'present')
sides = lambda n: {k: v for k, v in JOINT[WH[n]].items() if not (n in ONLYL and k == 'R') and not (n[-1] == 'R' and k == 'L')}
def biggest(m, keep=600): n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8)); return np.isin(lab, [q for q in range(1, n) if st[q, 4] > keep])
STILL = ('wait', 'point', 'think', 'whisper', 'pray', 'clap')   # 手貼著身體或蓋著肩膀的：手不自己動，跟著身體走
def hands(skin, js, name, w):   # 每隻手手腕以上那一塊（含輪廓線）。手只繞著手腕轉，帽子、背帶、胸口、袖子都不受手影響（12-28 亞澤：手把身體拉歪）
    Y, X = np.mgrid[0:720, 0:1440]; res = {}; sk = cv2.morphologyEx(skin.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3))) > 0
    if name not in ('pray', 'clap', 'think', 'whisper'): sk[:, 950:1100] = False   # 脖子、鎖骨不是手
    for sd, j in js.items():
        W, T = np.float32(j['W']), np.float32(j['T']); sk2 = sk & ((X < 1025) if sd == 'L' and len(js) > 1 and name not in ('pray', 'clap') else (X >= 1025) if sd == 'R' and len(js) > 1 and name not in ('pray', 'clap') else True)
        ax = lambda T: ((X - W[0]) * (T - W)[0] + (Y - W[1]) * (T - W)[1]) / float(np.hypot(*(T - W)))
        h = biggest(sk2 & (seg(j['W'], j['T']) < 150) & (ax(T) > -12), 200); q = h & (ax(T) > 10)
        if q.any(): T = np.float32([X[q].mean(), Y[q].mean()])   # 每套重生的手角度不同：手的方向照實際畫出來的算
        h &= (ax(T) > 55) | (cv2.morphologyEx(h.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 0); h = biggest(h, 200)   # 毛邊裡零星的粉色點不算手
        g = cv2.dilate(h.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))) > 0
        rest = (w[..., 3] > 60) & ~(cv2.dilate(h.astype(np.uint8), np.ones((3, 3))) > 0)   # 手以外的：成塊的是袖口、帽子，留在身體；細線是手的輪廓，跟手走
        lump = cv2.morphologyEx(rest.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))); g &= ~(lump > 0)
        res[sd] = (g, ax(T))
    return res
def whole(job):   # 整張身體（帽T、肩膀、手臂同一張畫）→ 畫面；跟平常的身體一樣的地方換成平常身體的像素，換圖時才不會跳色
    name, o = job; s = '' if o == 'plain' else '_' + o; f = f'{W_}/{name}_{o}.png'; f = f if os.path.exists(f) else f[:-3] + 'webp'   # 原始 PNG 不進版本庫
    if not os.path.exists(f): return name, o, None, 0
    im, bd, to = key(rd(f)), canvas('body' + s), canvas('torso' + s); r = {'palms': 'cheer', 'whisper': 'think', 'oneR': 'ganba', 'talkR': 'ganba'}.get(name, name if name in ORIG else 'wave')
    M1, n1 = fit(im, gk(rd(srcpng(r, o)))); Mp = (full3(base(r, o)) @ full3(M1))[:2]; M, n = fit(im, bd)   # Mp＝原姿勢圖的位置，M＝對準平常的身體（換圖時身體不跳）
    ok_ = M is not None and n >= 15 and abs(np.hypot(M[0, 0], M[1, 0]) - .6475) < .012 and abs(M[1, 0]) < .02
    if name in ('pray', 'clap', 'wait'): M, n = fit(im, bd); Mp = M; ok_ = True   # 這兩張是用平常的身體當底畫的
    if not ok_: M = Mp
    print('  ', o, name, '對身體', n, '用' if ok_ else '不用', '兩種對法差', np.round((M @ [768, 800, 1]) - (Mp @ [768, 800, 1]), 1))
    w = warpk(im, M); js = sides(name)
    d = blur(np.abs(w[..., :3].astype(np.float32) - bd[..., :3]).mean(2), 3); m = (cv2.erode((w[..., 3] > 240).astype(np.uint8), np.ones((5, 5))) > 0) & (bd[..., 3] > 250) & (d < 40); m[585:645, 980:1110] = False
    off = np.median(w[m][:, :3].astype(int) - bd[m][:, :3], 0); print('  ', o, name, '色差', off)
    if np.abs(off).max() > 8:   # 平常那套重生時會偏紫：照認可過的原姿勢圖（裡面有手的膚色也有布）對回來；差很少就不動，免得越調越偏
        ref = bd if name in ('pray', 'clap') else canvas(f'pose_{r}{s}'); wp = warpk(im, Mp); dd = blur(np.abs(wp[..., :3].astype(np.float32) - ref[..., :3]).mean(2), 3); mm = (cv2.erode((wp[..., 3] > 240).astype(np.uint8), np.ones((5, 5))) > 0) & (ref[..., 3] > 250) & (dd < 45); mm[585:645, 980:1110] = False
        w0 = w; w = tone(wp, ref, mm)(w); rd_ = blur(((w0[..., 2] > 110) & (w0[..., 2].astype(int) > w0[..., 1].astype(int) + 70) & (w0[..., 2].astype(int) > w0[..., 0].astype(int) + 50)).astype(np.float32), .6)[..., None]; w[..., :3] = (w[..., :3] * (1 - rd_) + w0[..., :3] * rd_).astype(np.uint8); print('  ', o, name, '調色後', np.median(w[m][:, :3].astype(int) - bd[m][:, :3], 0))
    wt = {sd: weight(j) * SM((105 - np.minimum(seg(j['E'], j['W']), seg(j['W'], j['T']))) / 20) for sd, j in js.items()}; wa = None
    old = np.zeros((720, 1440), np.uint8)   # 手＋袖子的輪廓：用單獨重生的那張手臂圖框出來，不會帶到脖子和帽子
    for sd in js:
        q = f'arm{sd}_{WH[name]}{s}'; x, y, cw, ch = OLD['at'][q]; t = cv2.imread(f'{OLDDIR}/{q}.webp', -1)[..., 3]; z = np.zeros_like(old); z[y:y + ch, x:x + cw] = t[:720 - y, :1440 - x]; old = np.maximum(old, z)
    old = cv2.warpAffine(old, (full3(M) @ np.linalg.inv(full3(Mp)))[:2], (1440, 720)) > 128
    sk_ = (w[..., 2] > 200) & (w[..., 2].astype(int) > w[..., 0].astype(int) + 12)   # 手指張開時離手心比較遠：皮膚色的地方放寬
    for sd, j in js.items(): wt[sd] = np.maximum(wt[sd], (cv2.dilate(sk_.astype(np.uint8), np.ones((5, 5))) > 0) * SM((150 - seg(j['W'], j['T'])) / 20) * SM(((np.float32(j['T']) - np.float32(j['W'])) @ np.array([np.mgrid[0:720, 0:1440][1] - j['W'][0], np.mgrid[0:720, 0:1440][0] - j['W'][1]]).reshape(2, -1)).reshape(720, 1440) / float(np.hypot(*(np.float32(j['T']) - np.float32(j['W'])))) / 12 + .5))
    wa = np.maximum.reduce(list(wt.values()))
    diff = (blur(np.abs(w[..., :3].astype(np.float32) - to[..., :3]).max(2), 1.2) > 24) | (to[..., 3] < 128); ring = cv2.dilate(old.astype(np.uint8), np.ones((9, 9))) > 0
    skin = (w[..., 2] > 200) & (w[..., 2].astype(int) > w[..., 0].astype(int) + 12); ring |= (cv2.dilate(old.astype(np.uint8), np.ones((71, 71))) > 0) & (cv2.dilate(cv2.morphologyEx(skin.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3))), np.ones((5, 5))) > 0)   # 重生後手指位置會差一點：皮膚色的地方多找一圈
    if name == 'think': ring[:512, 960:1082] &= old[:512, 960:1082]   # 指尖旁邊是脖子切口，不是手
    if name == 'whisper': ring[:512, 960:1046] = False; skin[:512, 960:1046] = False; old[:512, 960:1046] = False
    diff[BADGE[1]:BADGE[3], BADGE[0]:BADGE[2]] = False   # 名牌上的紅字不是手
    a = (old | (diff & ring)) & (w[..., 3] > 40) & (wa > .02); a = cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3))); a = biggest(a, 900); a = cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))) | (a & (cv2.dilate(skin.astype(np.uint8), np.ones((5, 5))) > 0)); a = biggest(a, 900); a = ~biggest(~a, 400) & (w[..., 3] > 0); a = a & (cv2.dilate(cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))), np.ones((3, 3))) > 0); a = biggest(a, 900);   # 脖子切口的細線不算手
    arm = np.clip(blur(a, .8) * 1.3 - .1, 0, 1)
    if name in ('pray', 'clap'):   # 手在胸口正中間：直接拿跟平常身體不同的地方當手和袖子（下巴以下）
        yy = np.mgrid[0:720, 0:1440][0]; dd = blur(np.abs(w[..., :3].astype(np.float32) - bd[..., :3]).max(2), 1.5) > 26; x0, y0, x1, y1 = BADGE; lum = w[..., :3].min(2); box = np.zeros_like(dd); box[y0 - 6:y1 + 6, x0 - 8:x1 + 8] = True
        a = (dd | skin) & (yy > 484) & (w[..., 3] > 200) & (~box | (lum > 120)); nk = (cv2.erode((bd[..., 2] > 200).astype(np.uint8), np.ones((3, 3))) > 0) & (bd[..., 2].astype(int) > bd[..., 0].astype(int) + 12) & ~dd; a &= ~nk; a[:514, 960:1076] = False   # 脖子不是手
        a = cv2.morphologyEx(cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5))), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))); a = biggest(a, 2500); a = ~biggest(~a, 500); arm = np.clip(blur(a, .8) * 1.3 - .1, 0, 1)
    far = cv2.dilate(a.astype(np.uint8), np.ones((9, 9))) == 0
    k = (blur(np.abs(w[..., :3].astype(np.float32) - bd[..., :3]).mean(2), 3) < 14) & (bd[..., 3] > 250) & (w[..., 3] > 250) & far; k = cv2.morphologyEx(k.astype(np.uint8), cv2.MORPH_OPEN, np.ones((11, 11)))
    x0, y0, x1, y1 = BADGE; red = np.zeros_like(skin); red[y0:y1, x0:x1] = ((w[..., 2] > 90) & (w[..., 2].astype(int) > w[..., 1].astype(int) + 45) & (w[..., 1] < 110))[y0:y1, x0:x1]; red = cv2.dilate(red.astype(np.uint8), np.ones((3, 3))) > 0; a = a & ~red; arm = arm * ~red   # 名牌上殘留的紅字不算手
    far = cv2.dilate(a.astype(np.uint8), np.ones((3, 3))) == 0; k[y0:y1, x0:x1] = far[y0:y1, x0:x1]; k = np.clip(blur(k, 2.5), 0, 1)[..., None]; k[y0 + 4:y1 - 4, x0 + 4:x1 - 4] = far[y0 + 4:y1 - 4, x0 + 4:x1 - 4, None]; k[red] = 1; cat = np.zeros((720, 1440), np.float32); cat[644:, 1001:1093] = 1; cat[600:, 935 if name == 'wait' else 1001:1001] = 1; far2 = cv2.dilate(a.astype(np.uint8), np.ones((5, 5))) == 0; k = np.maximum(k, (blur(cat, 2) * blur(far2.astype(np.float32), 1.5))[..., None])   # 胸口的貓也用平常那一隻，換圖不會變表情   # 名牌的字由程式畫，牌面用平常身體那塊空的
    if name in ('pray', 'clap'): k = k * 0   # 這兩張的名牌、背帶、貓本來就畫對前後，整張照用
    out = w.astype(np.float32); out[..., :3] = bd[..., :3] * k + out[..., :3] * (1 - k); out = out.clip(0, 255).astype(np.uint8); fr = {}; hd = hands(skin, js, name, w)
    for sd, q in wt.items():
        z = out.copy(); near_ = q >= np.maximum.reduce([v for v in wt.values()]) - 1e-6; cuff = np.maximum(SM((60 - seg(js[sd]['E'], js[sd]['W'])) / 12), cv2.dilate(cv2.morphologyEx(skin.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5))), np.ones((7, 7))) * SM((q - .2) / .3)); yy_ = np.mgrid[0:720, 0:1440][0]; low_ = SM((yy_ - 590) / 25.) * 0
        if name not in ('pray', 'clap'): cuff = cuff * np.maximum(1 - SM((yy_ - 560) / 25.), cv2.dilate(cv2.morphologyEx(skin.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5))), np.ones((7, 7))))   # 手舉在旁邊的：前層只要手和袖口，毛球晃過去是垂在袖子前面，不會被切一半
        z[..., 3] = (z[..., 3] * arm * (np.clip(blur(hd[sd][0], 1), 0, 1) if name in ('pray', 'clap') else np.maximum(SM((q - .5) / .4) * cuff, low_)) * near_).astype(np.uint8); fr[sd] = z
    more = {}
    if name not in STILL:   # 會自己轉的手：底下那張把手拿掉，露出來的地方用平常身體同一個位置的帽子
        for sd, (h, t) in hd.items():
            m = blur((h & (t > 20)).astype(np.float32), .8)[..., None]; A0, B0 = out.astype(np.float32), bd.astype(np.float32); al = A0[..., 3:] * (1 - m) + B0[..., 3:] * m
            out = np.concatenate([(A0[..., :3] * A0[..., 3:] * (1 - m) + B0[..., :3] * B0[..., 3:] * m) / np.maximum(al, 1), al], 2).clip(0, 255).astype(np.uint8)
            hd_ = w.copy(); hd_[..., 3] = (w[..., 3] * np.clip(blur(h.astype(np.float32), .8), 0, 1)).astype(np.uint8); fr[sd][..., 3] = (fr[sd][..., 3] * (1 - m[..., 0])).astype(np.uint8); more[sd] = hd_   # 袖口（跟身體走）和手（繞手腕轉）分成兩張
    return name, o, (out, fr, more), n
BADGE = (993, 595, 1097, 636)
def wide_pose(o):   # 還用整張姿勢圖的動作，右袖也補到畫面外
    s = '' if o == 'plain' else '_' + o
    for p in 'arms hold detective cool head cheeks tehe panic'.split():
        q = f'pose_{p}{s}'
        if q not in A['at'] or not 1277 < A['at'][q][0] + A['at'][q][2] < 1283 or not os.path.exists(srcpng(p, o)): continue
        c = canvas(q); w = warpk(key(rd(srcpng(p, o))), base(p, o)); m = (c[..., 3] > 250) & (w[..., 3] > 250); m[:, :1150] = m[:, 1262:] = False
        if m.sum() < 500: print('姿勢沒補', q); continue
        d = np.abs(c[m][:, :3].astype(int) - w[m][:, :3]).mean(); t = np.clip((np.arange(1440) - 1262) / 12, 0, 1)[None, :, None]
        if d > 12: print('姿勢沒補（對不齊）', q, round(d, 1)); continue
        put(q, (c * (1 - t) + w * t).astype(np.uint8)); print('姿勢補寬', q, '差', round(d, 1), '右緣', A['at'][q][0] + A['at'][q][2])
def wide_body(o):   # 平常站著的身體以前只存到 x=1280，右袖被切直邊：從原始圖把右邊接完整，1262 以左維持原樣
    s = '' if o == 'plain' else '_' + o; src = {'plain': f'{LAB}/../src/s02/layer_nostr.png', 'black': f'{LAB}/../src/s02w/body_D.png', 'fox': f'{LAB}/../src/s02w/body_C.png'}[o]
    bd = canvas('body' + s); im = key(rd(src)); M, n = fit(im, bd); assert n > 80, (o, n); w = warpk(im, M); m = (bd[..., 3] > 250) & (w[..., 3] > 250); m[:, :1150] = m[:, 1262:] = False
    off = np.median(bd[m][:, :3].astype(int) - w[m][:, :3], 0); w[..., :3] = np.clip(w[..., :3] + off, 0, 255); t = np.clip((np.arange(1440) - 1262) / 12, 0, 1)[None, :, None]; out = (bd * (1 - t) + w * t).astype(np.uint8); print(o, '站姿補寬 對位點', n, '補色', off, '右緣', int(np.nonzero(out[..., 3].max(0) > 40)[0].max())); put('body' + s, out)
if __name__ == '__main__' and not globals().get('PROBE'):
    from multiprocessing import Pool
    outs = ARGS or ['plain', 'black', 'fox']; names = os.environ.get('ONLY', '').split() or list(WH); cv2.setNumThreads(1); bad = 0
    if not os.environ.get('ONLY'):
        for k in [k for k in A['img'] if re.match(r'(arm[LR]|af[LR]|lo[LR]|wh|torso[LR]?)(_|$)', k) and (re.sub('.*_(black|fox)$', r'\1', k) if re.search('_(black|fox)$', k) else 'plain') in outs and not re.match('torso(_|$)', k)]: A['img'].pop(k); A['at'].pop(k, None); os.path.exists(f'{OUT}/{k}.webp') and os.remove(f'{OUT}/{k}.webp')
    with Pool(5) as pool:
        for name, o, r, n in pool.imap_unordered(whole, [(n, o) for o in outs for n in names]):
            s = '' if o == 'plain' else '_' + o
            if r is None: print('缺圖', name, o); bad += 1; continue
            print(o, name, '對位點', n); out, fr, more = r; ys, xs = np.nonzero(np.maximum.reduce([out[..., 3]] + [z[..., 3] for z in [*fr.values(), *more.values()]]) > 4); x0, y0, x1, y1 = max(0, xs.min() - 2), max(0, ys.min() - 2), xs.max() + 3, min(720, ys.max() + 3)
            for q, z in [('wh_' + name, out)] + [(f'af{sd}_{name}', z) for sd, z in fr.items()] + [(f'ah{sd}_{name}', z) for sd, z in more.items()]:   # 手的前層跟整張同一個框、同一張網格，疊起來位置完全一樣
                cv2.imwrite(f'{OUT}/{q}{s}.webp', z[y0:y1, x0:x1], [cv2.IMWRITE_WEBP_QUALITY, 93]); A['img'][q + s] = f'{q}{s}.webp'; A['at'][q + s] = [int(x0), int(y0), int(x1 - x0), int(y1 - y0)]
    for o in outs: wide_body(o); wide_pose(o)
    A['rig'] = {**A.get('rig', {}), **{o: 1 for o in outs}}; A['arm'] = {n: sides(n) for n in WH}; json.dump(A, open(f'{OUT}/assets.json', 'w')); print('完成', len([k for k in A['img'] if k.startswith('wh_')]), '缺', bad)
