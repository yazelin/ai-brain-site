"""把畫成深褐、深藍的眉毛改回她平常的淺藍眉（12-26 亞澤）。face_one.py 與 recolor.py 共用。"""
import cv2
import numpy as np


def fix(bgr, lines, thick, scale=1):
    """lines＝每條眉毛的中線（畫圖座標），只動中線附近比皮膚暗的像素。"""
    band = np.zeros(bgr.shape[:2], np.uint8)
    for p in lines: cv2.polylines(band, [np.int32(np.float32(p) * 8)], False, 255, thick, cv2.LINE_8, 3)
    f = bgr.astype(np.float32); Y = f @ np.float32([.114, .587, .299]); w = cv2.GaussianBlur((band > 0).astype(np.float32), (0, 0), .8 * scale) * np.clip((205 - Y) / 45, 0, 1)
    new = np.stack([np.interp(Y, [30, 90, 160, 215], c) for c in ([196, 222, 240, 246], [112, 146, 186, 214], [96, 122, 166, 206])], 2)
    return (f * (1 - w[..., None]) + new * w[..., None]).clip(0, 255).astype(bgr.dtype)


FACE = {'huff': ([[[328, 322], [396, 356], [464, 387]], [[596, 384], [650, 356], [710, 308]]], 30), 'angry': ([[[332, 309], [400, 350], [468, 381]], [[596, 376], [650, 344], [698, 302]]], 14)}   # 1024 方圖座標
_COOL = ([[[963, 345], [978, 351], [993, 357]], [[1059, 350], [1069, 342], [1080, 332]]], 8)      # 畫布座標
_DET = ([[[1059, 364], [1080, 355], [1106, 337]]], 9)
_ARMS = ([[[950, 371], [978, 375], [1003, 379]], [[1060, 371], [1084, 362], [1110, 352]]], 6)
POSE = {f'pose_{q}{o}': v for q, v in (('cool', _COOL), ('detective', _DET), ('arms', _ARMS)) for o in ('', '_black', '_fox', '_xmas')}
