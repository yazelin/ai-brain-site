import cv2, numpy as np, json, subprocess
FR = '/tmp/claude-1000/s/427080823950/scratchpad/fr/'; SHOW = '/home/ct/ai-brain-site/live/show/'
base = cv2.imread('base.png'); face = cv2.imread('face.png')
x1, y1, x2, y2 = map(int, open('box.txt').read().split(','))
g = lambda i: cv2.cvtColor(i, cv2.COLOR_BGR2GRAY)
def load(k):
    im = cv2.resize(cv2.imread(f'{k}.png'), (1024, 1024), interpolation=cv2.INTER_AREA); w = np.eye(2, 3, dtype=np.float32)
    m = np.zeros(face.shape[:2], np.uint8); cv2.rectangle(m, (150, 100), (880, 950), 255, -1); cv2.ellipse(m, (548, 600), (90, 60), 0, 0, 360, 0, -1); cv2.rectangle(m, (320, 340), (780, 500), 0, -1)
    cc, w = cv2.findTransformECC(g(face), g(im), w, cv2.MOTION_TRANSLATION, (3, 100, 1e-6), m, 5); print(k, round(cc, 3), w[:, 2].round(1))
    return cv2.warpAffine(im, w, (1024, 1024), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
def region(ells):
    a = np.zeros((1024, 1024), np.float32)
    for c, ax in ells: cv2.ellipse(a, c, ax, 0, 0, 360, 1, -1)
    return cv2.GaussianBlur(a, (0, 0), 8)[..., None]
MOUTH = region([((550, 600), (80, 55))])
_e = np.zeros((1024, 1024), np.float32); cv2.rectangle(_e, (265, 318), (850, 530), 1, -1); EYES = cv2.GaussianBlur(_e, (0, 0), 8)[..., None]
V = {k: load(k) for k in ['a', 'i', 'u', 'e', 'o', 'half', 'blink', 'happy']}
def frame(mouth, eyes):
    f = face.astype(np.float32)
    if mouth != 'closed': f = V[mouth] * MOUTH + f * (1 - MOUTH)
    if eyes != 'open': f = V[eyes] * EYES + f * (1 - EYES)
    out = base.copy(); out[y1:y2, x1:x2] = cv2.resize(f.astype(np.uint8), (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA); return out
def rgba(im):
    b, gr, r = [c.astype(np.float32) for c in cv2.split(im)]
    spill = gr - np.maximum(r, b)
    alpha = np.clip((110 - spill) / 80, 0, 1)
    gr = np.where(spill > 0, np.maximum(r, b) + np.minimum(spill, 6), gr)      # 去掉綠邊
    return np.dstack([b, gr, r, alpha * 255]).astype(np.uint8)
room = cv2.imread(SHOW + 'studio.webp', cv2.IMREAD_UNCHANGED)
vn = cv2.resize(cv2.imread(SHOW + 'vn-sample.jpg'), (1280, 720))
screen = np.full((720, 1280, 3), (60, 30, 35), np.uint8)
ys, xs = np.where(room[..., 3] < 128); sx, sy, ex, ey = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
screen[sy:ey, sx:ex] = cv2.resize(vn, (ex - sx, ey - sy))
al = room[..., 3:] / 255.0; bg = (room[..., :3] * al + screen * (1 - al)).astype(np.uint8)
H0, W0 = base.shape[:2]; scale = 560 / H0
def place(layer, t):
    s = scale * (1 + 0.004 * np.sin(t * 2.1))
    M = cv2.getRotationMatrix2D((W0 / 2, H0), 0.6 * np.sin(t * 1.1), s)
    M[0, 2] += 1060 - W0 / 2; M[1, 2] += 722 - H0 + 1.5 * np.sin(t * 2.1)
    w = cv2.warpAffine(layer, M, (1280, 720), flags=cv2.INTER_AREA if s < 0.5 else cv2.INTER_LINEAR, borderValue=0)
    a = w[..., 3:] / 255.0; return (w[..., :3] * a + bg * (1 - a)).astype(np.uint8)
cache = {}
seq = json.load(open(FR + 'seq.json'))
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1280x720', '-r', '30', '-i', '-', '-i', FR + 'say.wav', '-af', 'apad', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', '/home/ct/Downloads/格莉奇新版-靜止身體加眨眼.mp4'], stdin=subprocess.PIPE)
N = len(seq) + 75
BLINK = {s + i: k for s in (45, 120, 225) for i, k in enumerate(['half', 'blink', 'blink', 'blink', 'half'])}
for n in range(N):
    m = seq[n] if n < len(seq) else 'closed'
    e = BLINK.get(n, 'happy' if n >= len(seq) + 8 else 'open')
    if (m, e) not in cache: cache[(m, e)] = rgba(frame(m, e))
    ff.stdin.write(place(cache[(m, e)], n / 30).tobytes())
ff.stdin.close(); ff.wait(); print(N / 30, 's')
