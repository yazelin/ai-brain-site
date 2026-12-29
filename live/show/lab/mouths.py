#!/usr/bin/env python3
"""自帶嘴的表情也要能說話（12-22 亞澤：嘴一定要會動）。在 export.py 之後跑。

smug、star、angry、shock、shy 的表情圖自己畫了嘴，直接疊 mouth_ 會露出原嘴或方形補丁。
這支從現有圖做出三種素材，寫進 assets/assets.json：
  expr_<表情>_nm   同一張表情圖，嘴的位置補成皮膚（說話時用）
  mouth_<表情>     那張表情原本的嘴，透明底（star、angry、shock 說話時照嘴型拉高壓扁）
  mouth_cut_<a…>   一般說話嘴型去掉方形膚色底（smug、shy 這種一條線的嘴，說話時疊在補好的臉上）
"""
import json
import sys
import cv2
import numpy as np

D = 'assets'
A = json.load(open(f'{D}/assets.json'))
# 畫布座標的嘴框（x0, y0, x1, y1），12-22 逐張放大量的
BOX = {'smug': (1012, 434, 1078, 468), 'flat': (1024, 455, 1051, 466), 'star': (1008, 443, 1071, 492), 'angry': (1021, 441, 1058, 477), 'rage': (1010, 437, 1071, 486), 'huff': (1020, 438, 1051, 460), 'sulk': (1016, 445, 1061, 466),   # 12-26 生氣重畫成四種
      
       'shock': (999, 434, 1079, 494), 'shy': (1021, 444, 1062, 462),
       # 12-27 第二批 12 張
       'laugh': (1004, 432, 1070, 497), 'happycry': (1018, 448, 1064, 464), 'holdlaugh': (1005, 436, 1069, 460), 'wry': (1024, 445, 1071, 467), 'mischief': (1018, 447, 1062, 462), 'worry': (1025, 456, 1053, 469),
       'confused': (1044, 453, 1059, 461), 'focus': (1030, 460, 1048, 466), 'guilty': (1021, 453, 1062, 464), 'grudge': (1015, 453, 1063, 466), 'relief': (1022, 451, 1059, 472), 'blank': (1032, 455, 1049, 469),
       'cry': (1018, 453, 1063, 469), 'surprise': (1026, 449, 1050, 477)}   # 12-23 加：看劇情感動、驚訝時要能邊說邊保持表情
# 姿勢圖的嘴也畫死在圖上，說話時一動不動（12-23 亞澤：開張著講）。聖誕裝用得到的五張同樣處理
POSE_BOX = {'cheer_xmas': (1012, 443, 1066, 494), 'head_xmas': (1006, 441, 1072, 491), 'hold_xmas': (1020, 453, 1062, 467),
            'peace_xmas': (1020, 446, 1062, 479), 'pray_xmas': (1018, 450, 1060, 464)}

# 12-26 冬裝兩套（跟平常那套對位後完全重合，框共用），平常那套也一起補
for _q, _b in {'arms': (1027, 463, 1053, 474), 'cheeks': (1020, 451, 1062, 465), 'cheer': (1012, 443, 1066, 494), 'cool': (1019, 446, 1064, 459), 'detective': (1027, 432, 1080, 457), 'head': (1006, 441, 1072, 491),
               'hold': (1020, 453, 1062, 466), 'panic': (1012, 451, 1067, 466), 'peace': (1020, 446, 1062, 479), 'point': (1020, 454, 1059, 468), 'think': (1043, 442, 1056, 458), 'wait': (1016, 459, 1059, 478)}.items():
    for _o in ('', '_black', '_fox', '_xmas'): POSE_BOX.setdefault(_q + _o, _b)
for _o in ('', '_black', '_fox'): POSE_BOX['pray' + _o] = POSE_BOX['pray_xmas']   # 12-27 四套都有雙手合十

for _q, _b in {'wave': (1015, 444, 1065, 485), 'clap': (1012, 441, 1064, 489), 'wipe': (1018, 450, 1065, 462), 'ganba': (1021, 455, 1059, 467)}.items():   # 12-27 新姿勢；摀嘴偷笑看不到嘴
    for _o in ('', '_black', '_fox', '_xmas'): POSE_BOX[_q + _o] = _b


def load(name):
    im = cv2.imread(f'{D}/{name}.webp', cv2.IMREAD_UNCHANGED)
    assert im is not None, name
    if im.shape[2] == 3:   # 一般嘴型是不透明的方塊
        im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    return im


def save(name, im, rect):
    cv2.imwrite(f'{D}/{name}.webp', im, [cv2.IMWRITE_WEBP_QUALITY, 95])
    A['img'][name] = f'{name}.webp'
    A['at'][name] = [int(v) for v in rect]


def mouth_mask(bgr, alpha, core=None):
    """嘴線與口腔：比周圍皮膚差很多的像素，輪廓內部填滿；只留碰到嘴中心的那幾塊（腮紅、頭髮不動）。"""
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    edge = np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    skin = np.median(edge, axis=0)
    dist = np.linalg.norm(lab - skin, axis=2)
    m = ((dist > 14) & (alpha > 200)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    fill = np.zeros_like(m)
    cv2.drawContours(fill, cs, -1, 1, cv2.FILLED)
    h, w = m.shape
    if core is None:
        core = (w // 2 - w // 5, h // 2 - h // 4, w // 2 + w // 5, h // 2 + h // 4)
    cx0, cy0, cx1, cy1 = core
    n, lbl, st, _ = cv2.connectedComponentsWithStats(fill)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= 6 and (lbl[cy0:cy1, cx0:cx1] == i).any():
            keep[lbl == i] = 1
    return keep


ONLY = set(sys.argv[1:])   # 指定名稱就只做那幾張，其他素材不重壓
for kind, e, (x0, y0, x1, y1) in [('expr_', e, b) for e, b in BOX.items()] + [('pose_', e, b) for e, b in POSE_BOX.items()]:
    name = kind + e
    if ONLY and e not in ONLY:
        continue
    ex, ey, ew, eh = A['at'][name]
    im = load(name)
    assert im.shape[1] == ew and im.shape[0] == eh, name
    PAD = 8
    x0, y0, x1, y1 = x0 - PAD, y0 - PAD, x1 + PAD, y1 + PAD
    bx0, by0, bx1, by1 = x0 - ex, y0 - ey, x1 - ex, y1 - ey
    roi = im[by0:by1, bx0:bx1]
    m = mouth_mask(roi[..., :3], roi[..., 3])
    # 補皮膚：遮罩外擴 2 像素再修補，免得留下嘴線的暗邊
    full = np.zeros(im.shape[:2], np.uint8)
    full[by0:by1, bx0:bx1] = cv2.dilate(m, np.ones((5, 5), np.uint8))
    nm = im.copy()
    nm[..., :3] = cv2.inpaint(im[..., :3], full * 255, 4, cv2.INPAINT_TELEA)
    if kind == 'pose_':   # 整張姿勢圖很大，只存補好的那一小塊
        save(name + '_nm', nm[by0:by1, bx0:bx1], (x0, y0, x1 - x0, y1 - y0))
    else:
        save(name + '_nm', nm, A['at'][name])
    # 原嘴：外擴 1 像素、邊緣柔化，透明底
    a = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3), np.uint8)).astype(np.float32), (3, 3), 0)
    ys, xs = np.nonzero(a > 0.02)
    cy0, cy1, cx0, cx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    cut = roi[cy0:cy1, cx0:cx1].copy()
    cut[..., 3] = (a[cy0:cy1, cx0:cx1] * roi[cy0:cy1, cx0:cx1, 3]).clip(0, 255).astype(np.uint8)
    save('mouth_' + e, cut, (x0 + cx0, y0 + cy0, cx1 - cx0, cy1 - cy0))

# 一般嘴型去掉膚色方底
for k in '' if ONLY else 'aeiou':
    name = 'mouth_' + k
    im = load(name)
    m = mouth_mask(im[..., :3], im[..., 3])
    a = cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3), np.uint8)).astype(np.float32), (3, 3), 0)
    out = im.copy()
    out[..., 3] = (a * im[..., 3]).clip(0, 255).astype(np.uint8)
    save('mouth_cut_' + k, out, A['at'][name])

json.dump(A, open(f'{D}/assets.json', 'w'))
print('ok', sorted(k for k in A['img'] if k.endswith('_nm') or k.startswith('mouth_')))
