"""只看影片畫面，量一塊地方有沒有閃、有沒有抖（不看程式內部的數字，用來驗收錄好的片）：
python3 check/flick20.py 影片.mp4 "標題:x0,y0,x1,y1[,起格,止格];…"
做法：相鄰兩格先用光流對齊，對齊以後還剩下的差＝畫被換掉（閃）；這一塊整體移動的速度，跟前後兩格的平均差多少＝一頓一頓（抖）。
印每一塊的最大值、前 2% 的值、超過 4 的格數，和最大值在第幾格。手或別的部件經過這一塊也會算進去：用起格、止格避開，而且只拿來新舊比，不看單獨一個數字"""
import sys, cv2, numpy as np
def run(path, boxes):
    c = cv2.VideoCapture(path); R = {n: [] for n, _ in boxes}; V = {n: [] for n, _ in boxes}; prev = {}; F = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); i = -1; end = max(b[5] for _, b in boxes)
    while i < end:
        ok, f = c.read(); i += 1
        if not ok: break
        for n, (x0, y0, x1, y1, a0, a1) in boxes:
            if not a0 <= i <= a1: continue
            q = f[y0:y1, x0:x1]; g = cv2.cvtColor(q, cv2.COLOR_BGR2GRAY)
            if n in prev:
                p, pg = prev[n]; w = F.calc(g, pg, None); h_, w_ = g.shape; X, Y = np.meshgrid(np.arange(w_, dtype=np.float32), np.arange(h_, dtype=np.float32))
                a = cv2.remap(p, X + w[..., 0], Y + w[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); d = cv2.blur(np.abs(a.astype(np.float32) - q.astype(np.float32)).mean(2), (9, 9)); m = 12
                R[n].append(float(np.percentile(d[m:-m, m:-m], 95))); V[n].append((-np.median(w[m:-m, m:-m, 0]), -np.median(w[m:-m, m:-m, 1])))
            prev[n] = (q, g)
    out = {}
    for n, b in boxes:
        r, v = np.array(R[n]), np.array(V[n]); j = np.linalg.norm(v[1:-1] - (v[:-2] + v[2:]) / 2, axis=1); out[n] = (r, j, b[4])
    return out
if __name__ == '__main__':
    B = []
    for s in sys.argv[2].split(';'): n, v = s.split(':'); v = [int(float(t)) for t in v.split(',')]; B.append((n, tuple(v + [0, 10 ** 9][len(v) - 4:] if len(v) < 6 else v)))
    for n, (r, j, a0) in run(sys.argv[1], B).items(): print(f'{n:<10} 閃：最大 {r.max():5.1f}（第 {a0 + int(r.argmax()) + 1} 格） 前 2% {np.percentile(r, 98):5.1f} 超過 4 的 {int((r > 4).sum()):3d} 格 ｜ 抖：最大 {j.max():5.2f}（第 {a0 + int(j.argmax()) + 2} 格） 前 2% {np.percentile(j, 98):5.2f}')
