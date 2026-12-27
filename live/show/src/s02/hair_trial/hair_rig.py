"""頭髮獨立擺動用的圖層（12-28 試版）：head_bare 沒有前髮的頭、hair_all 整片前髮、hair_bangs 瀏海（蓋在眼睛上）、hair_shade 頭髮落在臉上的影子、
face_<狀態> 完整的臉、lash_<狀態> 眼睛與睫毛（壓在側髮上）。要先跑過 face_one.py。"""
import sys; sys.argv = [sys.argv[0], '--none'] + sys.argv[1:]
src = open('face_one.py').read(); exec(src[:src.index("if '--brows' in opts:")])
bx, by, bs = map(int, open('layers/head_box.txt').read().split(',')); H0, W0 = G['HEAD_A'].shape[:2]
hrd = lambda n: cv2.resize(cv2.imread(f'layers/{n}.png'), (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32)
HS = hrd('head_src'); T = np.float32([[bs / 1024, 0, bx], [0, bs / 1024, by]])
def fit(im, m): return LY.align(im, m, HS, cv2.MOTION_AFFINE)
def to_head(rgb, a): r = cv2.warpAffine(rgb, T, (W0, H0), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE); al = cv2.warpAffine(a.astype(np.float32), T, (W0, H0), flags=cv2.INTER_AREA); return np.dstack([r, np.clip(al, 0, 1) * 255]).clip(0, 255).astype(np.uint8)
def mask1024(poly, blur=6): z = np.zeros((1024, 1024), np.float32); cv2.fillPoly(z, [np.int32(poly)], 1); return cv2.GaussianBlur(z, (0, 0), blur) if blur else z
# ---- 前髮 ----
hh = hrd(sys.argv[2] if len(sys.argv) > 2 else 'head_hair'); _, a0 = LY.key(hh); m = cv2.erode((a0 > .99).astype(np.uint8) * 255, np.ones((5, 5))); hh, w, cc = fit(hh, m); print('前髮對位', w.round(3).tolist(), round(cc, 3))
hair, ha = LY.key(hh); rim = (cv2.dilate((ha < .98).astype(np.uint8), np.ones((7, 7))) > 0) & (hair.max(2) < 225); k_ = cv2.GaussianBlur(rim.astype(np.float32), (0, 0), .6)[..., None]
p = np.dstack([hair[..., 0], np.minimum(hair[..., 1], hair[..., 2] * .92), hair[..., 2]]) * .62 + np.float32([222, 130, 150]) * .38; hair = hair * (1 - k_) + p * k_
f2h = np.linalg.inv(np.vstack([T, [0, 0, 1]])) @ np.array([[(x2 - x1) / 1024, 0, x1], [0, (y2 - y1) / 1024, y1 + P], [0, 0, 1]])   # 臉的 1024 → 頭的 1024
bz = cv2.warpPerspective(LY.BANGS.astype(np.float32), f2h, (1024, 1024))
BANG = bz > .5
#G['crop']('hair_bangs', G['warp'](to_head(hair, ha * (bz > .5))))
sh = np.clip(cv2.GaussianBlur(np.roll(ha, 5, 0), (0, 0), 5) * 1.2, 0, 1) * .2
# ---- 沒有前髮的頭：臉的地方留現在的像素 ----
hb = hrd(sys.argv[3] if len(sys.argv) > 3 else 'head_bare_2'); hb = cv2.warpAffine(hb, np.float32([[1, 0, 2.5], [0, .995, 38]]), (1024, 1024), borderMode=cv2.BORDER_REPLICATE)   # 五官另外畫在上面，這張只露出後腦；頭頂要縮在前髮裡面，所以用下巴和頭頂兩點定位
bald, ba = LY.key(hb); old, oa = LY.key(HS); crown = mask1024([[0, 0], [1024, 0], [1024, 330], [800, 290], [720, 215], [512, 190], [320, 215], [230, 290], [0, 330]], 5) * 0
# ---- 天線與呆毛：壓在頭髮上面；支架末端跟原圖一樣藏在前髮後面 ----
ht = hrd('head_top'); _, ta = LY.key(ht); ht, w, cc = fit(ht, cv2.erode((ta > .99).astype(np.uint8) * 255, np.ones((3, 3)))); print('天線對位', w.round(3).tolist(), round(cc, 3)); top, ta = LY.key(ht)
like = cv2.GaussianBlur((cv2.GaussianBlur(np.abs(top - old).max(2), (0, 0), 2.5) < 60).astype(np.float32), (0, 0), 2.5); like = np.clip((like - .3) / .35, 0, 1); yy, xx = np.mgrid[0:1024, 0:1024]; like = np.where((yy < 345) & ~((yy > 290) & (xx > 305) & (xx < 700)), 1, like)
G['crop']('head_top', G['warp'](to_head(top, ta * like)))
G['crop']('hair_all', G['warp'](to_head(hair, ha))); G['crop']('hair_bangs', G['warp'](to_head(hair, ha * BANG)))
G['crop']('head_bare', G['warp'](to_head(bald, ba)))
# ---- 每張臉 ----
op = LY.face('open'); skin = ((op[..., 2] > op[..., 0] + 4) & (op[..., 2] > 190)).astype(np.uint8); skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((5, 5))); skin[770:] = 0; cs, _ = cv2.findContours(skin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); FACE = np.zeros_like(skin); cv2.drawContours(FACE, [max(cs, key=cv2.contourArea)], -1, 1, cv2.FILLED)
FACE = cv2.morphologyEx(FACE, cv2.MORPH_CLOSE, np.ones((25, 25))); FACE = cv2.GaussianBlur(cv2.erode(FACE, np.ones((15, 15))).astype(np.float32), (0, 0), 3)
_, s_a = paste(op, np.ones((1024, 1024, 1), np.float32)); shw = G['warp'](to_head(np.full((1024, 1024, 3), 1, np.float32) * np.float32([96, 70, 190]), sh * cv2.warpPerspective(FACE, f2h, (1024, 1024)))); G['crop']('hair_shade', shw)
def two(name, f):
    full, _ = paste(f, np.ones((1024, 1024, 1), np.float32)); _, a = paste(f, FACE[..., None]); G['crop'](f'face_{name}', np.dstack([full[..., :3], (np.clip(a, 0, 1) * 255).astype(np.uint8)])); _, e = paste(f, LY.eyes(f)[..., None]); G['crop'](f'lash_{name}', np.dstack([full[..., :3], (np.clip(e, 0, 1) * 255).astype(np.uint8)]))
two('open', op)
for k in ('half', 'blink', 'happy', 'surprise', 'laugh', 'angry', 'smug'): two(k, LY.face(k))
for k, (gx, gy) in {'left': (-10, 1), 'right': (9, 1), 'down': (0, 7), 'up': (2, -7)}.items():
    Mg = np.float32([[1, 0, gx * 1.7], [0, 1, gy * 1.7]]); sp = cv2.warpAffine(G['_sprite'], Mg, (1024, 1024)).astype(np.float32); sa = cv2.warpAffine(G['SPR_A'], Mg, (1024, 1024))[..., None]
    two(k, (sp * sa + G['NOI'] * (1 - sa)) * G['OPEN_A'] + op * (1 - G['OPEN_A']))
A['hair'] = 1; G['json'].dump(A, open(f"{G['OUT']}/assets.json", 'w')); print({k: A['at'][k] for k in ('head', 'head_bare', 'hair_all', 'hair_bangs', 'face_open', 'lash_open')})
