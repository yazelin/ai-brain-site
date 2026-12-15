import cv2, numpy as np, subprocess
def key(p):
    im = cv2.resize(cv2.imread(p), (1536, 1024), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    b, g, r = im[..., 0], im[..., 1], im[..., 2]
    a = np.clip(1 - (g - np.maximum(r, b) - 20) / 90, 0, 1)
    im[..., 1] = np.where(g > np.maximum(r, b) + 4, np.maximum(r, b) + 4, g)          # 去綠邊
    return im, a
A, aa = key('pose/waveA.png'); B, ab = key('pose/waveB.png')
# 用身體下半對齊，避免切換時整個人跳
m = np.zeros(aa.shape, np.uint8); m[600:1000, 450:900] = 255
w = np.eye(2, 3, dtype=np.float32)
_, w = cv2.findTransformECC(cv2.cvtColor(A.astype(np.uint8), 6), cv2.cvtColor(B.astype(np.uint8), 6), w, cv2.MOTION_TRANSLATION, (3, 200, 1e-6), m, 5)
B = cv2.warpAffine(B, w, (1536, 1024), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP); ab = cv2.warpAffine(ab, w, (1536, 1024), flags=cv2.WARP_INVERSE_MAP)
S = 0.59; size = (int(1536 * S), int(1024 * S)); L, T = 564, 720 - size[1]
frames = []
for im, a in ((A, aa), (B, ab)):
    c = cv2.resize(np.dstack([im * a[..., None], a]).astype(np.float32), size, interpolation=cv2.INTER_AREA)
    bg = cv2.imread('bg0.png').astype(np.float32) * 0.8
    x1 = min(1280, L + size[0]); roi = bg[T:720, L:x1]; c = c[:, :x1 - L]
    roi[:] = c[..., :3] + roi * (1 - c[..., 3:4]); frames.append(np.clip(bg, 0, 255).astype(np.uint8))
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1280x720', '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '/home/ct/Downloads/格莉奇揮手-兩格.mp4'], stdin=subprocess.PIPE)
for n in range(120): ff.stdin.write(frames[(n // 6) % 2].tobytes())
ff.stdin.close(); ff.wait()
cv2.imwrite('flip.png', frames[1])
