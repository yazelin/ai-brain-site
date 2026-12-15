import cv2, numpy as np, subprocess
def key(p):
    im = cv2.resize(cv2.imread(p), (1536, 1024), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    b, g, r = im[..., 0], im[..., 1], im[..., 2]
    a = np.clip(1 - (g - np.maximum(r, b) - 20) / 90, 0, 1)
    im[..., 1] = np.where(g > np.maximum(r, b) + 4, np.maximum(r, b) + 4, g)          # 去綠邊
    return im, a
S2 = cv2.imread('pose/sheet2_1.png'); H, W = S2.shape[:2]
def keyim(im):
    im = im.astype(np.float32); b, g, r = im[..., 0], im[..., 1], im[..., 2]
    a = np.clip(1 - (g - np.maximum(r, b) - 20) / 90, 0, 1)
    im[..., 1] = np.where(g > np.maximum(r, b) + 4, np.maximum(r, b) + 4, g); return im, a
A, aa = keyim(S2[:, :W // 2]); B, ab = keyim(S2[:, W // 2:])
# 用胸口那塊對齊兩格
ys, xs = np.nonzero(aa > 0.5); y1 = ys.max(); cx = int((xs.min() + xs.max()) / 2)
m = np.zeros(aa.shape, np.uint8); m[y1 - 260:y1 - 20, cx - 190:cx + 60] = 255
g1 = cv2.cvtColor(np.clip(A, 0, 255).astype(np.uint8), 6); g2 = cv2.cvtColor(np.clip(B, 0, 255).astype(np.uint8), 6)
_, loc0 = cv2.minMaxLoc(cv2.matchTemplate(g2, g1[y1 - 230:y1 - 40, cx - 130:cx + 30], cv2.TM_CCOEFF_NORMED))[1::2]
dx, dy = loc0[0] - (cx - 130), loc0[1] - (y1 - 230)
M = np.float32([[1, 0, -dx], [0, 1, -dy]]); B = cv2.warpAffine(B, M, (A.shape[1], A.shape[0])); ab = cv2.warpAffine(ab, M, (A.shape[1], A.shape[0]))
# 臉和身體兩格完全用第一格；只有「手臂那一大塊有變的地方」換成第二格
d = cv2.GaussianBlur((np.abs(A - B).max(2)).astype(np.float32), (0, 0), 2)
n, lab, st, _ = cv2.connectedComponentsWithStats((d > 20).astype(np.uint8))
arm = (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
arm = cv2.dilate(arm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
arm = cv2.morphologyEx(arm, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
w_ = cv2.GaussianBlur(arm.astype(np.float32), (0, 0), 3)[..., None]
B = A * (1 - w_) + B * w_; ab = aa * (1 - w_[..., 0]) + ab * w_[..., 0]
print('changed share', round(float(arm.mean()), 3))
# 手掌的位置（兩格各自的最高點附近），畫揮動線用
skin = lambda im: ((im[..., 2] > 200) & (im[..., 2] - im[..., 0] > 15) & (im[..., 1] > 150) & (arm > 0)).astype(np.uint8)
def palm(im):
    n, lab, st, cen = cv2.connectedComponentsWithStats(skin(im)); i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])); return cen[i], st[i, cv2.CC_STAT_HEIGHT] / 2
palms = [palm(A), palm(B)]
S = 0.80; A, aa, B, ab = A[:y1 - 3], aa[:y1 - 3], B[:y1 - 3], ab[:y1 - 3]
size = (int(A.shape[1] * S), int(A.shape[0] * S)); L, T = int(1020 - cx * S), 720 - size[1]
if T < 0: A, aa, B, ab = [v[int(-T / S) + 1:] for v in (A, aa, B, ab)]; size = (size[0], int(A.shape[0] * S)); T = 720 - size[1]
print('offset', dx, dy, 'place', L, T)
frames = []
for im, a in ((A, aa), (B, ab)):
    c = cv2.resize(np.dstack([im * a[..., None], a]).astype(np.float32), size, interpolation=cv2.INTER_AREA)
    bg = cv2.imread('bg0.png').astype(np.float32) * 0.8
    x1 = min(1280, L + size[0]); roi = bg[T:720, L:x1]; c = c[:, :x1 - L]
    roi[:] = c[..., :3] + roi * (1 - c[..., 3:4]); frames.append(np.clip(bg, 0, 255).astype(np.uint8))
# 揮動線：第一格畫在手的左上（手剛往外掃過），第二格畫在右上
for i, fr in enumerate(frames):
    (cx_, cy_), r = palms[i]; c = (int(L + cx_ * S), int(T + cy_ * S)); r = r * S
    big = cv2.resize(fr, None, fx=3, fy=3); c3 = (c[0] * 3, c[1] * 3)
    a0, a1 = ((188, 238) if i == 0 else (302, 352))
    for k, (rr, shrink, th) in enumerate(((1.28, 0, 5), (1.55, 9, 4))):
        ax = (int(r * rr * 3), int(r * rr * 3))
        cv2.ellipse(big, c3, ax, 0, a0 + shrink, a1 - shrink, (150, 60, 110), (th + 3) * 3, cv2.LINE_AA)
        cv2.ellipse(big, c3, ax, 0, a0 + shrink, a1 - shrink, (255, 255, 255), th * 3, cv2.LINE_AA)
    frames[i] = cv2.resize(big, (1280, 720), interpolation=cv2.INTER_AREA)
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1280x720', '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '/home/ct/Downloads/格莉奇揮手-兩格3.mp4'], stdin=subprocess.PIPE)
for n in range(120): ff.stdin.write(frames[(n // 6) % 2].tobytes())
ff.stdin.close(); ff.wait()
cv2.imwrite('flip.png', np.hstack([frames[0][240:620, 800:1270], frames[1][240:620, 800:1270]]))
