"""只匯出指定的表情，不動其他素材：python3 face_one.py 名稱=圖.png …（圖是照 face.png 產的 1024 方圖）
輸出到 assets/expr_<名稱>.webp 並更新 assets.json；接著要跑 mouths.py <名稱> 做說話用的嘴。
不給名稱，或加 --brows：重做平常的眉毛層（nobrow、brow_l、brow_r）。"""
import os, sys
import brow_color
LAB = os.path.dirname(os.path.abspath(__file__)); jobs = [(k, os.path.abspath(p)) for k, p in (a.split('=', 1) for a in sys.argv[1:] if '=' in a)]
code = open(os.path.join(LAB, 'export.py')).read(); s02 = os.path.join(LAB, '../src/s02'); sys.path[:0] = [s02]
G = {'__file__': os.path.join(LAB, 'export.py'), '__name__': 'export'}
exec(code[:code.index('# ---- 房間與燈 ----')], G)
G['A'] = A = G['json'].load(open(f"{G['OUT']}/assets.json"))
cv2, np = G['cv2'], G['np']; x1, y1, x2, y2, P = (G[k] for k in ('x1', 'y1', 'x2', 'y2', 'P'))
_z = np.zeros((1024, 1024), np.float32); cv2.fillPoly(_z, [np.int32([[250, 225], [330, 196], [700, 196], [770, 250], [785, 330], [785, 440], [235, 440], [235, 330]])], 1); BROWZONE = cv2.GaussianBlur(_z, (0, 0), 8)[..., None]
if not jobs or '--brows' in sys.argv:   # 平常的眉毛拆成一層：nobrow＝把眉毛補成頭髮的底，brow_l、brow_r＝透明底的眉毛
    nb = G['load']('nobrow'); f = G['face']; H = G['C'].shape[:2]
    def canvas(im): c = np.zeros(H + im.shape[2:], im.dtype); c[y1 + P:y2 + P, x1:x2] = cv2.resize(im, (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA); return c
    allm = np.zeros((1024, 1024), np.float32)
    for side, pts in (('l', [[296, 322], [322, 292], [362, 274], [416, 270]]), ('r', [[596, 256], [646, 240], [702, 246], [756, 270]])):
        band = np.zeros((1024, 1024), np.uint8); cv2.polylines(band, [np.int32(pts)], False, 1, 26); d = np.abs(cv2.GaussianBlur(f, (0, 0), .8).astype(np.float32) - cv2.GaussianBlur(nb, (0, 0), .8)).max(2) * band
        a = np.clip((d - 14) / 26, 0, 1); n, lb, st, _ = cv2.connectedComponentsWithStats((a > .2).astype(np.uint8)); keep = np.isin(lb, [i for i in range(1, n) if st[i, 4] > 150]); full = cv2.morphologyEx(cv2.dilate(keep.astype(np.uint8), np.ones((3, 3))), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))); a = cv2.GaussianBlur(full.astype(np.float32), (0, 0), 1)   # 眉毛中間的淺色也要留，不能只留描邊
        allm = np.maximum(allm, cv2.GaussianBlur(cv2.dilate(band, np.ones((9, 9))).astype(np.float32), (0, 0), 4)); print('brow', side, [int(v) for v in st[:, 4]][1:])
        cc = G['HEAD_A'].copy(); cc[..., :3] = canvas(f); cc[..., 3] = 255; w = G['warp'](cc); G['crop']('brow_' + side, np.dstack([w[..., :3], (cv2.warpAffine(canvas(a), G['M0'], (1280, 720)) * 255).astype(np.uint8)]))
    mc = canvas(allm); out = G['HEAD_A'].copy(); out[..., :3] = (canvas(nb) * mc[..., None] + out[..., :3] * (1 - mc[..., None])).astype(np.uint8); w = G['warp'](out)
    G['crop']('nobrow', np.dstack([w[..., :3], (cv2.warpAffine(mc, G['M0'], (1280, 720)) * 255).astype(np.uint8)]))
    # 偵探姿勢的圖上除了自己的眉毛，還淡淡留著平常那對：細線補掉
    # src/s02/detective_brow.webp 是把額頭（畫布 900,250 起 260 見方）重畫過的，只取右眉那塊和放大鏡外那一小截
    q = f"{G['OUT']}/pose_detective.webp"; im = cv2.imread(q, cv2.IMREAD_UNCHANGED); ox, oy = A['at']['pose_detective'][:2]; k = np.zeros((1024, 1024), np.float32)
    for pts in ([[590, 262], [828, 262], [838, 352], [885, 440], [800, 455], [640, 490], [590, 470]], [[262, 290], [430, 290], [430, 400], [395, 392], [345, 360], [300, 342], [262, 334]]): cv2.fillPoly(k, [np.int32(pts)], 1)
    k = cv2.resize(cv2.GaussianBlur(k, (0, 0), 5), (260, 260), interpolation=cv2.INTER_AREA)[..., None]; new = cv2.resize(cv2.imread(os.path.join(s02, 'detective_brow.webp')), (260, 260), interpolation=cv2.INTER_AREA)
    r = im[250 - oy:510 - oy, 900 - ox:1160 - ox, :3]; r[:] = (new * k + r * (1 - k)).astype(np.uint8); cv2.imwrite(q, im, [cv2.IMWRITE_WEBP_QUALITY, 95])
    print([(k, A['at'][k]) for k in ('nobrow', 'brow_l', 'brow_r')])
for k, path in jobs:
    e = G['load'](os.path.splitext(path)[0]); big = k in ('pout', 'shock', 'surprise', 'huff')
    m = np.maximum(G['region']([((548, 500), (400, 300) if big else (345, 245))]), BROWZONE)   # 一定要含整個額頭：平常的眉毛要蓋掉、表情自己抬高的眉毛不能切掉（12-26 雙層眉毛）
    if k in brow_color.FACE: e = brow_color.fix(e, *brow_color.FACE[k], 2)
    pasted = G['base'].copy(); pasted[y1:y2, x1:x2] = cv2.resize((e * m + G['face'] * (1 - m)).astype(np.uint8), (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA)
    mc = np.zeros(G['C'].shape[:2], np.float32); mc[y1 + P:y2 + P, x1:x2] = cv2.resize(m[..., 0], (x2 - x1, y2 - y1))
    out = G['HEAD_A'].copy(); out[..., :3] = (G['pad'](pasted) * mc[..., None] + out[..., :3] * (1 - mc[..., None])).astype(np.uint8); w = G['warp'](out)
    G['crop'](f'expr_{k}', np.dstack([w[..., :3], (w[..., 3] * (cv2.warpAffine(mc, G['M0'], (1280, 720)) > 0.01)).astype(np.uint8)])); print(k, A['at'][f'expr_{k}'])
M = G['M0']; f = (x2 - x1) / 1024; print('1024 圖 → 畫布：x', M[0, 0] * f, M[0, 0] * (x1 + 0) + M[0, 2], 'y', M[1, 1] * f, M[1, 1] * (y1 + P) + M[1, 2])
G['json'].dump(A, open(f"{G['OUT']}/assets.json", 'w'))
