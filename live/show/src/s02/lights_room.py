import numpy as np, cv2
# 房間的燈：只挑各區域裡亮且有顏色的像素，疊一層光暈，各自呼吸、閃爍
DIM = 0.72

def build(bg):
    H, W = bg.shape[:2]; f = bg.astype(np.float32)
    mx = f.max(2); sat = mx - f.min(2)
    lit = ((mx > 195) & (sat > 55)) | ((mx > 238) & (sat > 25))
    core = (mx > 232).astype(np.uint8); core[:, :] &= (cv2.dilate(lit.astype(np.uint8), np.ones((9, 9))) > 0)     # 燈中心偏白的部分也算
    lit = cv2.morphologyEx((lit | (core > 0)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9))) > 0
    out = []
    def add(mask, mode, speed=1.0, phase=0.0, power=1.0):
        ys, xs = np.nonzero(mask > 0.05)
        if len(xs) < 4: return
        x0, x1, y0, y1 = max(0, xs.min() - 36), min(W, xs.max() + 37), max(0, ys.min() - 36), min(H, ys.max() + 37)
        m = mask[y0:y1, x0:x1][..., None]; src = f[y0:y1, x0:x1] * m
        g = cv2.GaussianBlur(src, (0, 0), 3) * 0.45 + cv2.GaussianBlur(src, (0, 0), 11) * 0.9
        out.append(((slice(y0, y1), slice(x0, x1)), g * power, m, mode, speed, phase))
    def box(*b):
        m = np.zeros((H, W), np.float32)
        for x0, y0, x1, y1 in b: m[y0:y1, x0:x1] = 1
        return m * lit
    rng = np.random.default_rng(4)
    # 燈串與窗外燈火、星星：一顆一顆各自閃
    def each(boxm, mode, groups, power, speed):
        n, lab = cv2.connectedComponents((boxm > 0).astype(np.uint8))
        who = rng.integers(0, groups, n)
        for k in range(groups):
            add(np.isin(lab, [i for i in range(1, n) if who[i] == k]).astype(np.float32), mode, speed * (0.8 + 0.15 * k), k * 6.28 / groups, power)
    warm = (f[..., 2] > 235) & (f[..., 1] > 170) & (f[..., 2] - f[..., 0] > 35)                        # 只挑暖色燈泡，不含窗簾
    fairy = box((0, 0, 1280, 68)) * warm; fairy[0:30, 640:668] = 0
    each(fairy, 'breathe', 4, 1.0, 2.2)
    each(box((1062, 62, 1240, 372)), 'twinkle', 5, 0.7, 2.6)
    add(box((975, 105, 1034, 168)), 'breathe', 1.3, 0.0, 0.9)                                                # 月亮
    add(box((43, 31, 80, 42), (852, 31, 886, 42), (43, 467, 80, 479), (852, 467, 886, 479)), 'voice', 1.6, 0.0)   # 螢幕框：講話時跟著亮
    add(box((434, 31, 526, 42), (438, 467, 522, 479)), 'voice', 1.6, 1.6)
    add(box((32, 128, 46, 208), (886, 128, 898, 208)), 'voice', 1.6, 3.1)
    add(box((32, 348, 46, 410), (886, 362, 898, 410)), 'voice', 1.6, 4.6)
    add(box((236, 593, 706, 606)), 'breathe', 1.1, 1.0)                                                      # 桌下燈條
    add(box((118, 596, 185, 640), (765, 596, 828, 640)), 'breathe', 1.1, 2.4, 0.7)
    add(box((126, 496, 200, 564)), 'breathe', 0.9, 0.5, 0.28)                                                # 貓燈
    add(box((756, 512, 804, 564)), 'breathe', 1.0, 2.0, 0.4)                                                 # 方塊燈
    add(box((214, 478, 296, 535)), 'breathe', 1.5, 3.6, 0.8)                                                 # 耳機
    yellow = (f[..., 2] > 225) & (f[..., 1] > 180) & (f[..., 0] < 165)                              # 只挑黃色的星星，不把後面的抱枕框進去
    add(cv2.GaussianBlur(box((1148, 436, 1224, 502)) * yellow, (0, 0), 1.5), 'breathe', 1.2, 4.2, 0.6)                                               # 星星抱枕
    add(box((924, 402, 1170, 466)), 'breathe', 1.0, 5.0, 0.8)                                                # 牆角燈線
    each(box((0, 68, 30, 480), (930, 70, 1100, 96), (900, 320, 1100, 420), (932, 274, 978, 312), (968, 220, 994, 246), (330, 505, 352, 522), (640, 0, 670, 30)), 'twinkle', 3, 0.8, 1.7)
    return out

def apply(bg, lights, t, voice):
    f = bg.astype(np.float32)
    dim = np.full(bg.shape[:2] + (1,), DIM, np.float32); dim[42:468, 45:886] = 1.0           # 整個房間壓暗，螢幕畫面不動
    img = f * dim
    for roi, glow, m, mode, sp, ph in lights:
        s = 0.5 + 0.5 * np.sin(t * sp + ph)
        if mode == 'breathe': k = 0.2 + 0.8 * s
        elif mode == 'twinkle': k = 0.15 + 0.85 * s ** 3
        else: k = min(1.0, 0.25 + 0.35 * s + 4.0 * voice)
        soft = np.clip(cv2.GaussianBlur(m[..., 0], (0, 0), 5) * 1.6, 0, 1)[..., None]
        img[roi] += (f[roi] - img[roi]) * soft * k + glow * (0.22 * k)          # 亮起來最多回到原本亮度，再加一點柔光
    return np.clip(img, 0, 255).astype(np.uint8)
