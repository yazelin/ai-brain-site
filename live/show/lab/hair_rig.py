"""頭髮獨立擺動用的圖層（12-28 試版）：head_bare 沒有前髮的頭、hair_all 整片前髮、hair_bangs 瀏海（蓋在眼睛上）、hair_shade 頭髮落在臉上的影子、
face_<狀態> 完整的臉、lash_<狀態> 眼睛與睫毛（壓在側髮上）。要先跑過 face_one.py。"""
import sys; sys.argv = [sys.argv[0], '--none'] + sys.argv[1:]
import os; LABDIR = os.getcwd(); src = open('face_one.py').read(); exec(src[:src.index("if '--brows' in opts:")])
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
# ---- 天線與呆毛：壓在頭髮上面；支架末端跟原圖一樣藏在前髮後面 ----
ht = hrd('head_top'); _, ta = LY.key(ht); ht, w, cc = fit(ht, cv2.erode((ta > .99).astype(np.uint8) * 255, np.ones((3, 3)))); print('天線對位', w.round(3).tolist(), round(cc, 3)); top, ta = LY.key(ht)
yy, xx = np.mgrid[0:1024, 0:1024]; AH = (xx > 345) & (xx < 620)
# 髮頂分前後兩片（12-28 亞澤：天線根部像把頭髮切斷）：外圈 → 天線 → 前面這片蓋住支架末端 → 呆毛。支架保留完整，不切
LINE = [(210, 479), (220, 455), (240, 412), (260, 380), (280, 355), (300, 331), (340, 299), (380, 275), (430, 259), (505, 262), (560, 246), (620, 258), (660, 279), (680, 290), (700, 305), (720, 321), (740, 341), (760, 361), (780, 390), (800, 421), (820, 460), (830, 479)]
FRONT = cv2.dilate((mask1024([(a, b) for a, b in LINE] + [(830, 1023), (210, 1023)], 0) > .5).astype(np.uint8), np.ones((5, 5))).astype(np.float32); FRONT = cv2.GaussianBlur(FRONT, (0, 0), .8)
G['crop']('head_ant', G['warp'](to_head(top, ta * ~AH))); G['crop']('head_ahoge', G['warp'](to_head(top, ta * AH)))
low = np.clip((yy - 262) / 30, 0, 1); ash = np.clip(cv2.GaussianBlur(cv2.dilate(ta * ~AH, np.ones((13, 13))), (0, 0), 4) * 1.1, 0, 1) * low * .5 * (ha > .5); G['crop']('hair_antsh', G['warp'](to_head(np.full((1024, 1024, 3), 1, np.float32) * np.float32([170, 84, 104]), ash)))
# ---- 每一束自己一層、一條彈簧（12-28 亞澤）。root＝開始會動的地方，tip＝髮尾，座標是 head_hair 的 1024 方圖；f 快慢 z 收斂 ----
STR = [  # 由後到前；eye=1 的蓋在眼睛上
 ('BL', 'lock_d', (230, 520), (260, 860), 6.0, .30, -1), ('BR', 'lock_d', (810, 520), (790, 860), 6.3, .30, -1), ('L4', 'lock_e_2', (190, 600), (127, 835), 8.6, .15, 0), ('R4', 'lock_e_2', (905, 640), (950, 790), 9.6, .15, 0),
 ('L5', 'lock_f_3', (215, 580), (270, 890), 7.6, .17, 0), ('R5', 'lock_f_3', (850, 580), (880, 860), 8.1, .17, 0), ('L6', 'lock_c_2', (245, 680), (378, 943), 7.0, .16, 0), ('R6', 'lock_c_2', (815, 660), (720, 937), 7.4, .16, 0),
 ('L2', 'lock_d', (200, 420), (82, 495), 12.5, .17, 0), ('R2', 'lock_d', (820, 420), (985, 522), 11.6, .17, 0), ('L3', 'lock_b_2', (235, 430), (27, 557), 10.4, .16, 0), ('R3', 'lock_b_2', (840, 540), (998, 633), 11.0, .16, 0),
 ('L1', 'lock_a_3', (270, 420), (400, 740), 8.8, .22, 0), ('R1', 'lock_a_3', (775, 470), (690, 730), 9.4, .22, 0),
 ('B1', 'lock_c_2', (370, 400), (340, 610), 12.0, .22, 1), ('B4', 'lock_c_2', (640, 400), (725, 583), 12.6, .22, 1), ('B2', 'lock_g', (500, 390), (560, 640), 10.6, .24, 1), ('B3', 'lock_d', (450, 380), (570, 520), 13.5, .18, 1)]
# 髮尾最多擺幾個像素 [往畫面右, 往畫面左]：往眼睛那邊的上限用 eye_limit.py 量（12-28 亞澤：左右束不能晃過眼睛，會插進眼睛裡）
LIM = {'L1': [-3, 26], 'R1': [-26, 5], 'B1': [-5, 14], 'B4': [-14, 4], 'B2': [-5, 11], 'B3': [-9, 11]}
def soften(im, al): r = (cv2.dilate((al < .98).astype(np.uint8), np.ones((7, 7))) > 0) & (im.max(2) < 225); k = cv2.GaussianBlur(r.astype(np.float32), (0, 0), .6)[..., None]; q = np.dstack([im[..., 0], np.minimum(im[..., 1], im[..., 2] * .92), im[..., 2]]) * .62 + np.float32([222, 130, 150]) * .38; return im * (1 - k) + q * k
import cv2 as _c
_dots = []
for q in ((200, 300), (900, 300), (200, 900)):
    d = np.zeros((1024, 1024), np.float32); _c.circle(d, q, 9, 1, -1); al = G['warp'](to_head(np.dstack([d * 255] * 3), d))[..., 3].astype(np.float64); yy_, xx_ = np.mgrid[0:al.shape[0], 0:al.shape[1]]; _dots.append((float((xx_ * al).sum() / al.sum()), float((yy_ * al).sum() / al.sum())))
C = _c.getAffineTransform(np.float32([(200, 300), (900, 300), (200, 900)]), np.float32(_dots)); pt = lambda q: [round(float(v), 1) for v in C @ np.array([q[0], q[1], 1.])]
_sheet = {}
def align_or_none(im, al):
    try: return LY.align(im, _c.erode((al > .99).astype(np.uint8) * 255, np.ones((5, 5))), hh, _c.MOTION_EUCLIDEAN)
    except _c.error: return im, np.eye(2, 3), 0.
def sheet(n):
    if n not in _sheet:
        im = hrd(n); _, al = LY.key(im); w0 = align_or_none(im, al); ok = w0[2] > .5 and abs(w0[1][:, 2]).max() < 30; im2 = w0[0] if ok else im; print('束對位', n, w0[1].round(2).tolist(), round(w0[2], 3), '' if ok else '不採用'); r, al = LY.key(im2); _sheet[n] = (soften(r, al), al, _c.connectedComponentsWithStats((al > .5).astype(np.uint8), connectivity=4)[1])
    return _sheet[n]
import strand_masks as SM, re
yy, xx = np.mgrid[0:1024, 0:1024]
STRANDS = []; UPPER = []; UNION = np.zeros((1024, 1024), np.float32)
def tone(r, al):   # 顏色照原本的頭髮：只調大範圍的色調，線條與亮部不動
    m = ((al > .95) & (ha > .95) & (np.abs(cv2.GaussianBlur(r, (0, 0), 4) - cv2.GaussianBlur(hair, (0, 0), 4)).max(2) < 75)).astype(np.float32); b = lambda v, s_: cv2.GaussianBlur(v, (0, 0), s_); k = b(m, 22) + 1e-4
    return np.clip(r + (b(hair * m[..., None], 22) - b(r * m[..., None], 22)) / k[..., None] * np.clip(k * 6, 0, 1)[..., None], 0, 255)
for n, sh_, root, tip, f_, z_, eye in STR:
    r, al, lab = sheet(sh_); m_ = SM.pick(n, lab, tip)
    al2 = al * _c.dilate(m_.astype(np.uint8), np.ones((3, 3))); r = tone(r, al2); UNION = np.maximum(UNION, al2); G['crop']('hair_' + n, G['warp'](to_head(r, al2))); STRANDS.append(dict(n=n, r=pt(root), t=pt(tip), f=f_, z=z_, eye=eye, lim=LIM.get(n, [-26, 26])))
    if n in ('L1', 'R1'): UPPER.append((n, r, al2))   # 臉頰那束的上半（含髮夾）在原圖壓著瀏海，下半在眼睛後面，所以上半多畫一次
for n, r, al2 in UPPER: G['crop'](f'hair_{n}u', G['warp'](to_head(r, al2 * np.clip((505 - np.mgrid[0:1024, 0:1024][0]) / 40, 0, 1))))
side_ = np.clip((np.abs(xx - 512) - 190) / 40, 0, 1); cap = np.clip((405 + 50 * side_ - yy) / 55, 0, 1); G['crop']('hair_cap', G['warp'](to_head(hair, ha * cap * FRONT))); G['crop']('hair_capb', G['warp'](to_head(hair, ha * cap)))
rest = cv2.morphologyEx(((ha > .5) & (UNION < .5)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5))); G['crop']('hair_rest', G['warp'](to_head(hair, ha * cv2.dilate(rest, np.ones((9, 9))))))   # 各束之間的空隙：不動，墊在最後面
A['strands'] = STRANDS
# ---- 沒有前髮的頭：臉的地方留現在的像素 ----
hb = hrd(sys.argv[3] if len(sys.argv) > 3 else 'head_bare_2'); hb = cv2.warpAffine(hb, np.float32([[1, 0, 2.5], [0, .995, 30]]), (1024, 1024), borderMode=cv2.BORDER_REPLICATE)   # 五官另外畫在上面，這張只露出後腦；頭頂要縮在前髮裡面，所以用下巴和頭頂兩點定位
bald, ba = LY.key(hb); old, oa = LY.key(HS); crown = mask1024([[0, 0], [1024, 0], [1024, 330], [800, 290], [720, 215], [512, 190], [320, 215], [230, 290], [0, 330]], 5) * 0
G['crop']('head_bare', G['warp'](to_head(bald, ba)))
# ---- 每張臉 ----
def paste(e, m):   # 同 face_one.py，但臉的範圍內一律當實心：底圖在下巴外是透明的，不補會讓下巴線滲進黑色
    #                                                   # 1024 方圖照臉的位置貼回頭上，換成畫布座標；回傳整張圖和範圍
    pasted = G['base'].copy(); pasted[y1:y2, x1:x2] = cv2.resize((e * m + G['face'] * (1 - m)).clip(0, 255).astype(np.uint8), (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA)
    mc = np.zeros(G['C'].shape[:2], np.float32); mc[y1 + P:y2 + P, x1:x2] = cv2.resize(m[..., 0], (x2 - x1, y2 - y1))
    out = G['HEAD_A'].copy(); out[..., :3] = (G['pad'](pasted) * mc[..., None] + out[..., :3] * (1 - mc[..., None])).astype(np.uint8); out[..., 3] = np.maximum(out[..., 3], (cv2.dilate(mc, np.ones((9, 9))) > 0) * 255); return G['warp'](out), cv2.warpAffine(mc, G['M0'], (1280, 720))
def outline(f):   # 臉到輪廓線外緣為止（12-28 亞澤：頭髮插進臉裡）。輪廓線一定要留在臉上，後面的頭髮才會被線擋住
    k = ((f[..., 2] > f[..., 0] + 4) & (f[..., 2] > 190)).astype(np.uint8); k = cv2.morphologyEx(k, cv2.MORPH_OPEN, np.ones((5, 5))); k[770:] = 0; cs, _ = cv2.findContours(k, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); m = np.zeros((1124, 1124), np.uint8)
    cv2.fillConvexPoly(m, cv2.convexHull(max(cs, key=cv2.contourArea) + 50), 1); el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)); return cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_CLOSE, el(41)), el(11))[50:-50, 50:-50]
op = LY.face('np_open'); EDGE = outline(op); FACE = cv2.GaussianBlur(cv2.dilate(EDGE, np.ones((41, 41))).astype(np.float32), (0, 0), 6)
_, s_a = paste(op, np.ones((1024, 1024, 1), np.float32)); shw = G['warp'](to_head(np.full((1024, 1024, 3), 1, np.float32) * np.float32([96, 70, 190]), sh * cv2.warpPerspective(FACE, f2h, (1024, 1024)))); G['crop']('hair_shade', shw)
NOMOUTH = np.ones((1024, 1024), np.float32); NOMOUTH[468:, 400:650] = 0   # 張大的嘴上緣很黑，會被當成睫毛
def two(name, f):
    full, _ = paste(f, np.ones((1024, 1024, 1), np.float32)); ed = outline(f); ed = np.maximum(ed if .93 < ed.sum() / EDGE.sum() < 1.12 else EDGE, cv2.erode(EDGE, np.ones((13, 13)))); print(name, '臉範圍', round(float(ed.sum() / EDGE.sum()), 3)); _, a = paste(f, cv2.GaussianBlur(ed.astype(np.float32), (0, 0), .9)[..., None]); G['crop'](f'face_{name}', np.dstack([full[..., :3], (np.clip(a, 0, 1) * 255).astype(np.uint8)])); _, e = paste(f, (LY.eyes(f) * NOMOUTH)[..., None]); G['crop'](f'lash_{name}', np.dstack([full[..., :3], (np.clip(e, 0, 1) * 255).astype(np.uint8)]))
two('open', op)
import glob
EXPR = sorted(os.path.basename(p)[3:-4] for p in glob.glob('layers/np_*.png') if not re.search(r'_\d\.png$', p) and 'np_open' not in p)
if os.environ.get('FACES'): EXPR = os.environ['FACES'].split(',')   # 只重做指定的臉
for k in EXPR: two(k, LY.face('np_' + k))
for k, (gx, gy) in {'left': (-10, 1), 'right': (9, 1), 'down': (0, 7), 'up': (2, -7)}.items():
    Mg = np.float32([[1, 0, gx * 1.7], [0, 1, gy * 1.7]]); sp = cv2.warpAffine(G['_sprite'], Mg, (1024, 1024)).astype(np.float32); sa = cv2.warpAffine(G['SPR_A'], Mg, (1024, 1024))[..., None]
    two(k, (sp * sa + G['NOI'] * (1 - sa)) * G['OPEN_A'] + op * (1 - G['OPEN_A']))
# 說話時換嘴：每張臉另外存一小塊「沒有嘴」的補丁，做法跟 mouths.py 相同
_src = open(LABDIR + '/mouths.py').read(); _g = {}; exec(_src[:_src.index("ONLY = set(")].replace("A = json.load(open(f'{D}/assets.json'))", "A = None").replace("D = 'assets'", f"D = {G['OUT']!r}"), _g)
for k, (x0, y0, x1, y1) in _g['BOX'].items():
    if k not in EXPR: continue
    fx, fy, fw, fh = A['at']['face_' + k]; im = cv2.imread(f"{G['OUT']}/face_{k}.webp", cv2.IMREAD_UNCHANGED); x0, y0, x1, y1 = x0 - 16, y0 - 14, x1 + 16, y1 + (5 if y1 > 484 else 14); bx0, by0, bx1, by1 = x0 - fx, y0 - fy, x1 - fx, y1 - fy
    roi = im[by0:by1, bx0:bx1]; m_ = _g['mouth_mask'](roi[..., :3], roi[..., 3]); m_[(yy[:m_.shape[0], :m_.shape[1]] > m_.shape[0] - 3)] = 0; assert m_.mean() < .5, k + ' 嘴的範圍太大，可能連到下巴'; full = np.zeros(im.shape[:2], np.uint8); full[by0:by1, bx0:bx1] = cv2.dilate(m_, np.ones((5, 5), np.uint8)); nm = im.copy(); nm[..., :3] = cv2.inpaint(im[..., :3], full * 255, 4, cv2.INPAINT_TELEA)
    pa = nm[by0:by1, bx0:bx1].copy(); h_, w_ = pa.shape[:2]; ed = np.minimum(np.minimum.outer(np.minimum(np.arange(h_), np.arange(h_)[::-1]), np.full(w_, 99)), np.minimum(np.arange(w_), np.arange(w_)[::-1])[None]); pa[..., 3] = (pa[..., 3] * np.clip(ed / 4, 0, 1)).astype(np.uint8)
    cv2.imwrite(f"{G['OUT']}/face_{k}_nm.webp", pa, [cv2.IMWRITE_WEBP_QUALITY, 95]); A['img'][f'face_{k}_nm'] = f'face_{k}_nm.webp'; A['at'][f'face_{k}_nm'] = [x0, y0, x1 - x0, y1 - y0]
for k in [k for k, f in A['img'].items() if not os.path.exists(f"{G['OUT']}/{f}")]: print('清單有、檔案沒有，移除', k); A['img'].pop(k); A['at'].pop(k, None)   # 留著會讓 GNN 出片直接失敗
A['hair'] = 1; G['json'].dump(A, open(f"{G['OUT']}/assets.json", 'w')); print(STRANDS[0], STRANDS[-1])
