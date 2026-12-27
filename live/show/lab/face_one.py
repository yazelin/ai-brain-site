"""做表情圖，不動其他素材：python3 face_one.py 名稱 …（不給名稱＝expr_nb 裡全部）；接著要跑 mouths.py <名稱> 做說話用的嘴。
表情圖一律沒有眉毛（12-28 亞澤）：先畫好表情放 src/s02/expr/，用 src/s02/expr_nobrow.py 重生成沒有眉毛的 expr_nb/<名稱>.png，這支只吃 expr_nb。
眉毛是獨立一層，形狀在 brow_shapes.json（左右眉各有 up、dn 兩條 25 點的邊，畫布座標、從畫面左到右），由 lab.js 畫；新表情要在那裡加同名的形狀。
  --brows  重做平常那張臉的 nobrow（沒有眉毛的額頭，來源 expr_nb/base.png）與 brow_hair（瀏海髮線），並把形狀寫進 assets.json
  --detective  補偵探姿勢圖上淡淡的第二對眉毛（整批重做姿勢圖之後才要跑）"""
import os, sys
LAB = os.path.dirname(os.path.abspath(__file__)); NB = os.path.join(LAB, '../src/s02/layers/'); opts = [a for a in sys.argv[1:] if a.startswith('--')]; jobs = [a for a in sys.argv[1:] if not a.startswith('--')] or ([] if opts else sorted(p[:-4] for p in os.listdir(NB) if p.endswith('.png') and p[:-4] not in ('hair', 'open', 'half', 'blink', 'happy') and not p[:-4].endswith('_2') and 'bangs' not in p and 'side' not in p))
code = open(os.path.join(LAB, 'export.py')).read(); s02 = os.path.join(LAB, '../src/s02'); sys.path[:0] = [s02]
G = {'__file__': os.path.join(LAB, 'export.py'), '__name__': 'export'}
exec(code[:code.index('# ---- 房間與燈 ----')], G)
G['A'] = A = G['json'].load(open(f"{G['OUT']}/assets.json"))
cv2, np = G['cv2'], G['np']; x1, y1, x2, y2, P = (G[k] for k in ('x1', 'y1', 'x2', 'y2', 'P'))
_z = np.zeros((1024, 1024), np.float32); cv2.fillPoly(_z, [np.int32([[250, 225], [330, 196], [700, 196], [770, 250], [785, 330], [785, 440], [235, 440], [235, 330]])], 1); BROWZONE = cv2.GaussianBlur(_z, (0, 0), 8)[..., None]
import face_hair as LY
def put_layer(name, k, area):                                        # 臉的圖層：頭髮的位置是透明的，睫毛眼尾可以壓到側髮
    rgb, al = LY.state(k if isinstance(k, np.ndarray) else LY.face(k)); full, _ = paste(rgb, np.ones((1024, 1024, 1), np.float32)); _, a = paste(rgb, (al * area[..., 0])[..., None]); G['crop'](name, np.dstack([full[..., :3], (np.clip(a, 0, 1) * full[..., 3]).astype(np.uint8)]))
def paste(e, m):                                                     # 1024 方圖照臉的位置貼回頭上，換成畫布座標；回傳整張圖和範圍
    pasted = G['base'].copy(); pasted[y1:y2, x1:x2] = cv2.resize((e * m + G['face'] * (1 - m)).clip(0, 255).astype(np.uint8), (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA)
    mc = np.zeros(G['C'].shape[:2], np.float32); mc[y1 + P:y2 + P, x1:x2] = cv2.resize(m[..., 0], (x2 - x1, y2 - y1))
    out = G['HEAD_A'].copy(); out[..., :3] = (G['pad'](pasted) * mc[..., None] + out[..., :3] * (1 - mc[..., None])).astype(np.uint8); return G['warp'](out), cv2.warpAffine(mc, G['M0'], (1280, 720))
if '--brows' in opts:                                                # 平常的臉：hairface 是乾淨的頭髮與額頭（墊在每張臉下面），eyes_* 只有臉和眼睛
    z = np.zeros((1024, 1024), np.float32); cv2.fillPoly(z, [np.int32([[180, 215], [420, 196], [600, 192], [752, 202], [905, 262], [905, 520], [860, 545], [235, 545], [180, 520]])], 1)
    z = cv2.GaussianBlur(z, (0, 0), 6)[..., None]; op = LY.face('open'); full, _ = paste(LY.base(op), np.ones_like(z)); _, a = paste(op, z)
    G['crop']('nobrow', np.dstack([full[..., :3], (np.clip(a, 0, 1) * full[..., 3]).astype(np.uint8)]))
    Y = full[..., :3].astype(np.float32) @ np.float32([.114, .587, .299]); near = cv2.morphologyEx(Y, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); dark = np.clip((near - Y - 42) / 60, 0, 1) * np.clip((175 - Y) / 40, 0, 1)
    bz = np.zeros((1024, 1024), np.float32); cv2.fillPoly(bz, [np.int32([[250, 235], [420, 200], [600, 196], [748, 206], [782, 262], [782, 300], [700, 300], [600, 440], [500, 400], [400, 348], [262, 360]])], 1); hair_only, _ = paste(LY.HAIR, np.ones_like(z)); _, ba = paste(op, (bz * LY.HA)[..., None])
    G['crop']('brow_hair', np.dstack([hair_only[..., :3], (dark * np.clip(ba * 2 - 1, 0, 1) * 255).astype(np.uint8)]))
    ez = np.zeros((1024, 1024), np.float32); ez[250:528, 196:890] = 1; ez = cv2.GaussianBlur(ez, (0, 0), 6)[..., None]
    put_layer('eyes_open', op, ez)
    for k in ('half', 'blink', 'happy'): put_layer(f'eyes_{k}', k, ez)
    for k, (gx, gy) in {'left': (-10, 1), 'right': (9, 1), 'down': (0, 7), 'up': (2, -7)}.items():      # 轉眼：眼眶裡換成移動過的眼珠
        Mg = np.float32([[1, 0, gx * 1.7], [0, 1, gy * 1.7]]); sp = cv2.warpAffine(G['_sprite'], Mg, (1024, 1024)).astype(np.float32); sa = cv2.warpAffine(G['SPR_A'], Mg, (1024, 1024))[..., None]
        put_layer(f'eyes_{k}', (sp * sa + G['NOI'] * (1 - sa)) * G['OPEN_A'] + op * (1 - G['OPEN_A']), ez)
    A['brows'] = G['json'].load(open(os.path.join(LAB, 'brow_shapes.json')))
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
    put_layer(f'expr_{k}', k, m); print(k, A['at'][f'expr_{k}'])
M = G['M0']; f = (x2 - x1) / 1024; print('1024 圖 → 畫布：x', M[0, 0] * f, M[0, 0] * (x1 + 0) + M[0, 2], 'y', M[1, 1] * f, M[1, 1] * (y1 + P) + M[1, 2])
G['json'].dump(A, open(f"{G['OUT']}/assets.json", 'w'))
