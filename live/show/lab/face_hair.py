"""臉與頭髮分層（12-28 亞澤：眨眼不能動到頭髮；側髮在眼睛下面、瀏海在眼睛上面）。face_one.py 用。
來源 src/s02/layers/：hair.png＝唯一一份前髮，其他＝臉上沒有頭髮的臉。回傳 1024 方圖與透明度；頭髮的位置一律透明，只有眼睛和睫毛可以壓到側髮。"""
import os, cv2, numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../src/s02/')
rd = lambda p: cv2.resize(cv2.imread(D + p), (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32)
gray = lambda i: cv2.cvtColor(i.clip(0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
REF = rd('expr_nb/base.png')
def align(im, mask, ref=REF, mode=cv2.MOTION_TRANSLATION):
    w = np.eye(2, 3, dtype=np.float32); cc, w = cv2.findTransformECC(gray(ref), gray(im), w, mode, (3, 100, 1e-6), mask, 3)
    return cv2.warpAffine(im, w, (1024, 1024), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE), w, cc
def key(im):
    b, g, r = cv2.split(im); sp = g - np.maximum(r, b); a = np.clip((110 - sp) / 80, 0, 1)
    q = np.maximum(a, .25); g = np.where(sp > 0, np.maximum(r, b) + np.minimum(sp, 6), g)      # 邊緣混到的綠底要除回來，不然髮線發灰
    return np.where((a < .99)[..., None], np.dstack([b / q, np.minimum(g / q, np.maximum(r, b) / q), r / q]), np.dstack([b, g, r])).clip(0, 255), a
_, _a = key(rd('layers/hair.png')); _m = cv2.erode((_a > .99).astype(np.uint8) * 255, np.ones((5, 5))); _m[700:] = 0
HAIR, HA = key(align(rd('layers/hair.png'), _m, mode=cv2.MOTION_AFFINE)[0])
_rim = (cv2.dilate((HA < .98).astype(np.uint8), np.ones((9, 9))) > 0) & (HAIR.max(2) < 225)      # 髮際線：去掉綠底留下的灰綠，回到原圖的紫
_k = cv2.GaussianBlur(_rim.astype(np.float32), (0, 0), .7)[..., None]; _b, _g, _r = cv2.split(HAIR); _p = np.dstack([_b, np.minimum(_g, _r * .92), _r]); _p = _p * .62 + np.float32([222, 130, 150]) * .38; HAIR = HAIR * (1 - _k) + _p * _k
# 瀏海：眼睛上方垂下來的那幾束（其餘是側髮，眼睛壓在上面）
_z = np.zeros((1024, 1024), np.uint8); cv2.fillPoly(_z, [np.int32([[330, 0], [760, 0], [742, 318], [700, 332], [622, 300], [640, 445], [500, 440], [420, 380], [352, 300]])], 1); BANGS = _z.astype(bool)
EYEBOX = np.zeros((1024, 1024), bool); EYEBOX[300:519, 190:520] = EYEBOX[270:540, 560:900] = True
def eyes(f):                                                         # 眼睛＋睫毛：跟旁邊的皮膚差很多的大塊，內部填滿
    skin = np.median(f[230:300, 420:660].reshape(-1, 3), 0); d = np.linalg.norm(f - skin, axis=2); m = ((d > 60) & EYEBOX).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); out = np.zeros_like(m); LASHY = [False]
    for c in cs:
        x, y, w, h = cv2.boundingRect(c); touch = x <= 190 or x + w >= 900
        if cv2.contourArea(c) > 500 and not touch: cv2.drawContours(out, [c], -1, 1, cv2.FILLED)
        elif touch: LASHY[0] = True
    if LASHY[0]:                                                     # 眼尾碰到後面的頭髮、連成一塊：只取睫毛的深褐色（髮線是深藍）
        b, g, r = cv2.split(f); lash = ((np.maximum(np.maximum(b, g), r) < 150) & (r > b - 6) & EYEBOX).astype(np.uint8); n, lb, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(lash, cv2.MORPH_CLOSE, np.ones((3, 3))))
        for q in range(1, n):
            if st[q, 4] > 400: out[lb == q] = 1
    return np.clip(cv2.GaussianBlur(cv2.dilate(out, np.ones((3, 3))).astype(np.float32), (0, 0), .8), 0, 1)
SH = np.clip(cv2.GaussianBlur(np.roll(HA, 3, 0), (0, 0), 4) * 1.5, 0, 1)[..., None] * np.float32([.13, .16, .015])   # 頭髮落在皮膚上的淡影，每張都一樣
def base(f): return f * (1 - SH) * (1 - HA[..., None]) + HAIR * HA[..., None]   # 頭髮全在上面，給底圖用
def state(f):                                                        # 回傳 (顏色, 透明度)
    e = eyes(f) * ~BANGS; a = HA * (1 - e); s = SH * (1 - e[..., None]); rgb = f * (1 - s) * (1 - a[..., None]) + HAIR * a[..., None]
    solid = cv2.erode((HA > .98).astype(np.float32), np.ones((3, 3))); return rgb, np.maximum(1 - solid, e)
_m2 = np.zeros((1024, 1024), np.uint8); _m2[520:640, 420:700] = 255; _m2[300:420, 500:590] = 255   # 對位只看鼻子、額頭與下臉，不看眼睛
def face(k):                                                         # 表情會動到嘴，用五官以外的線條對到平常臉
    f = rd(f'layers/{k}.png')
    if k == 'open': m = np.zeros((1024, 1024), np.uint8); m[330:640, 300:760] = 255; return align(f, m)[0]
    o = face('open'); m = np.zeros((1024, 1024), np.uint8); m[690:1000, 380:760] = 255; m[500:560, 520:580] = 255; r, w, cc = align(f, m, o); print(k, '對位', w[:, 2].round(1), round(cc, 3)); return r if abs(w[:, 2]).max() < 6 else f
