"""做表情圖，不動其他素材：python3 face_one.py 名稱 …（不給名稱＝expr_nb 裡全部）；接著要跑 mouths.py <名稱> 做說話用的嘴。
表情圖一律沒有眉毛（12-28 亞澤）：先畫好表情放 src/s02/expr/，用 src/s02/expr_nobrow.py 重生成沒有眉毛的 expr_nb/<名稱>.png，這支只吃 expr_nb。
眉毛是獨立一層，形狀在 brow_shapes.json（左右眉各有 up、dn 兩條 25 點的邊，畫布座標、從畫面左到右），由 lab.js 畫；新表情要在那裡加同名的形狀。
  --brows  重做平常那張臉的 nobrow（沒有眉毛的額頭，來源 expr_nb/base.png）與 brow_hair（瀏海髮線），並把形狀寫進 assets.json
  --detective  補偵探姿勢圖上淡淡的第二對眉毛（整批重做姿勢圖之後才要跑）"""
import os, sys
LAB = os.path.dirname(os.path.abspath(__file__)); NB = os.path.join(LAB, '../src/s02/expr_nb/'); opts = [a for a in sys.argv[1:] if a.startswith('--')]; jobs = [a for a in sys.argv[1:] if not a.startswith('--')] or ([] if opts else sorted(p[:-4] for p in os.listdir(NB) if p.endswith('.png') and not p.startswith('base')))
code = open(os.path.join(LAB, 'export.py')).read(); s02 = os.path.join(LAB, '../src/s02'); sys.path[:0] = [s02]
G = {'__file__': os.path.join(LAB, 'export.py'), '__name__': 'export'}
exec(code[:code.index('# ---- 房間與燈 ----')], G)
G['A'] = A = G['json'].load(open(f"{G['OUT']}/assets.json"))
cv2, np = G['cv2'], G['np']; x1, y1, x2, y2, P = (G[k] for k in ('x1', 'y1', 'x2', 'y2', 'P'))
_z = np.zeros((1024, 1024), np.float32); cv2.fillPoly(_z, [np.int32([[250, 225], [330, 196], [700, 196], [770, 250], [785, 330], [785, 440], [235, 440], [235, 330]])], 1); BROWZONE = cv2.GaussianBlur(_z, (0, 0), 8)[..., None]
def load_nb(k): return cv2.resize(cv2.imread(f'{NB}{k}.png'), (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32)
def paste(e, m):                                                     # 1024 方圖照臉的位置貼回頭上，換成畫布座標；回傳整張圖和範圍
    pasted = G['base'].copy(); pasted[y1:y2, x1:x2] = cv2.resize((e * m + G['face'] * (1 - m)).clip(0, 255).astype(np.uint8), (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA)
    mc = np.zeros(G['C'].shape[:2], np.float32); mc[y1 + P:y2 + P, x1:x2] = cv2.resize(m[..., 0], (x2 - x1, y2 - y1))
    out = G['HEAD_A'].copy(); out[..., :3] = (G['pad'](pasted) * mc[..., None] + out[..., :3] * (1 - mc[..., None])).astype(np.uint8); return G['warp'](out), cv2.warpAffine(mc, G['M0'], (1280, 720))
if '--brows' in opts:
    z = np.zeros((1024, 1024), np.float32); cv2.fillPoly(z, [np.int32([[250, 235], [420, 200], [600, 196], [748, 206], [782, 262], [782, 296], [700, 296], [610, 312], [572, 340], [560, 400], [500, 400], [470, 360], [400, 348], [330, 356], [262, 400]])], 1)
    z = cv2.GaussianBlur(z, (0, 0), 5)[..., None]; w, a = paste(load_nb('base'), z); full, _ = paste(load_nb('base'), np.ones_like(z))
    G['crop']('nobrow', np.dstack([full[..., :3], (np.clip(a, 0, 1) * full[..., 3]).astype(np.uint8)]))
    Y = full[..., :3].astype(np.float32) @ np.float32([.114, .587, .299]); near = cv2.morphologyEx(Y, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); dark = np.clip((near - Y - 42) / 60, 0, 1) * np.clip((175 - Y) / 40, 0, 1)
    G['crop']('brow_hair', np.dstack([full[..., :3], (dark * np.clip(a * 2 - 1, 0, 1) * 255).astype(np.uint8)]))
    A['brows'] = G['json'].load(open(os.path.join(LAB, 'brow_shapes.json')))
    for k in ('brow_l', 'brow_r'): A['img'].pop(k, None); A['at'].pop(k, None)
if '--detective' in opts:
    # 偵探姿勢的圖上除了自己的眉毛，還淡淡留著平常那對：細線補掉
    # src/s02/detective_brow.webp 是把額頭（畫布 900,250 起 260 見方）重畫過的，只取右眉那塊和放大鏡外那一小截
    q = f"{G['OUT']}/pose_detective.webp"; im = cv2.imread(q, cv2.IMREAD_UNCHANGED); ox, oy = A['at']['pose_detective'][:2]; k = np.zeros((1024, 1024), np.float32)
    for pts in ([[590, 262], [828, 262], [838, 352], [885, 440], [800, 455], [640, 490], [590, 470]], [[262, 290], [430, 290], [430, 400], [395, 392], [345, 360], [300, 342], [262, 334]]): cv2.fillPoly(k, [np.int32(pts)], 1)
    k = cv2.resize(cv2.GaussianBlur(k, (0, 0), 5), (260, 260), interpolation=cv2.INTER_AREA)[..., None]; new = cv2.resize(cv2.imread(os.path.join(s02, 'detective_brow.webp')), (260, 260), interpolation=cv2.INTER_AREA)
    r = im[250 - oy:510 - oy, 900 - ox:1160 - ox, :3]; r[:] = (new * k + r * (1 - k)).astype(np.uint8); cv2.imwrite(q, im, [cv2.IMWRITE_WEBP_QUALITY, 95])
for k in jobs:
    big = k in ('pout', 'shock', 'surprise', 'huff')
    m = np.maximum(G['region']([((548, 500), (400, 300) if big else (345, 245))]), BROWZONE)   # 一定要含整個額頭：頭上原本畫死的眉毛要蓋掉
    w, a = paste(load_nb(k), m); G['crop'](f'expr_{k}', np.dstack([w[..., :3], (w[..., 3] * (a > 0.01)).astype(np.uint8)])); print(k, A['at'][f'expr_{k}'])
M = G['M0']; f = (x2 - x1) / 1024; print('1024 圖 → 畫布：x', M[0, 0] * f, M[0, 0] * (x1 + 0) + M[0, 2], 'y', M[1, 1] * f, M[1, 1] * (y1 + P) + M[1, 2])
G['json'].dump(A, open(f"{G['OUT']}/assets.json", 'w'))
