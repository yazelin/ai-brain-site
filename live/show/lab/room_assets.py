"""合併版房間與螢幕畫面的素材；可單獨跑，export.py 跑完也會呼叫。"""
import os, json, cv2, numpy as np
LAB = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(LAB, '../src'); OUT = os.path.join(LAB, 'assets')
A = json.load(open(f'{OUT}/assets.json'))
def put(name, im, q=90):
    cv2.imwrite(f'{OUT}/{name}.webp', im, [cv2.IMWRITE_WEBP_QUALITY, q]); A['img'][name] = f'{name}.webp'; A['at'][name] = [0, 0, im.shape[1], im.shape[0]]
r = cv2.resize(cv2.imread(f'{SRC}/room/room.png'), (1280, 853), interpolation=cv2.INTER_AREA)[30:750]
put('room2', r)
put('vn', cv2.resize(cv2.imread(os.path.join(LAB, '../vn-sample.jpg')), (960, 540), interpolation=cv2.INTER_AREA), 88)
hsv = cv2.cvtColor(r, cv2.COLOR_BGR2HSV); m = ((hsv[..., 0] > 8) & (hsv[..., 0] < 32) & (hsv[..., 2] > 235) & (hsv[..., 1] > 90)).astype(np.uint8)
m[135:] = 0
n, _, st, c = cv2.connectedComponentsWithStats(m)
A['bulbs'] = [[int(c[i][0]), int(c[i][1])] for i in range(1, n) if 6 <= st[i][4] <= 220]
json.dump(A, open(f'{OUT}/assets.json', 'w')); print('bulbs', len(A['bulbs']))
g = cv2.imread(f'{SRC}/room/game.png'); h, w = g.shape[:2]; top = (int(w * 9 / 16) - h) // 2
g = cv2.copyMakeBorder(g, top, int(w * 9 / 16) - h - top, 0, 0, cv2.BORDER_CONSTANT, value=(40, 18, 12))   # 不裁，上下補深色邊
put('game', cv2.resize(g, (960, 540), interpolation=cv2.INTER_AREA), 88); json.dump(A, open(f'{OUT}/assets.json', 'w'))
for t in ('day', 'night'):                                       # 早上、半夜版房間（同一構圖）
    p = f'{SRC}/room/room-{t}.png'
    if os.path.exists(p): put(f'room_{t}', cv2.resize(cv2.imread(p), (1280, 853), interpolation=cv2.INTER_AREA)[30:750])
json.dump(A, open(f'{OUT}/assets.json', 'w'))
p = f'{SRC}/room/ghost.png'                                       # 鬼故事版面的螢幕畫面
if os.path.exists(p):
    g = cv2.resize(cv2.imread(p), (960, 540), interpolation=cv2.INTER_AREA)
    put('ghost', g, 88); json.dump(A, open(f'{OUT}/assets.json', 'w'))

import glob, subprocess, tempfile                                 # 看網頁版面的簡報：直接用該場的 PDF 一頁一張
DECK = '/home/ct/mori-universe/yaze-journal/projects/wednesday-live/1209-glitch-in-larch/deck.pdf'
with tempfile.TemporaryDirectory() as d:
    subprocess.run(['pdftoppm', '-png', '-scale-to-x', '960', '-scale-to-y', '540', DECK, f'{d}/p'], check=True)
    pages = sorted(glob.glob(f'{d}/p*.png'))
    for i, q in enumerate(pages): put(f'slide{i}', cv2.imread(q), 86)
A['slides'] = len(pages); json.dump(A, open(f'{OUT}/assets.json', 'w')); print('slides', len(pages))
p = f'{SRC}/roomx/room_a.png'                                    # 聖誕版房間
if os.path.exists(p):
    put('room_xmas', cv2.resize(cv2.imread(p), (1280, 853), interpolation=cv2.INTER_AREA)[30:750]); json.dump(A, open(f'{OUT}/assets.json', 'w'))
p = f'{SRC}/room/room-warm.png'                                   # 暖色版傍晚（比較用）
if os.path.exists(p):
    put('room_warm', cv2.resize(cv2.imread(p), (1280, 853), interpolation=cv2.INTER_AREA)[30:750]); json.dump(A, open(f'{OUT}/assets.json', 'w'))
IMGS = os.path.join(LAB, '../../../images')                      # 黑洞先生正式立繪（12-22：不自己畫；腳一律 6 隻，pet-blackhole-full 是 10 隻所以不用）
for name, f in (('hole_idle', 'pet-blackhole'), ('hole_hungry', 'pet-blackhole-hungry')):
    im = cv2.imread(f'{IMGS}/{f}.webp', cv2.IMREAD_UNCHANGED); ys, xs = np.nonzero(im[..., 3] > 8)
    im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; h, w = im.shape[:2]
    put(name, cv2.resize(im, (round(w * 640 / h), 640), interpolation=cv2.INTER_AREA), 90)
json.dump(A, open(f'{OUT}/assets.json', 'w'))
