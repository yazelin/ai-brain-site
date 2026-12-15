s = open('move6.py').read()
a = s.index("_white = (NOI.min(2)"); b = s.index("OPEN_A = cv2.GaussianBlur")
s = s[:a] + '''# 眼眶（睫毛內緣）與眼珠是照 4 倍放大圖手描的座標
def _pts(p, ox, oy): return np.array([(ox + x / 4, oy + y / 4) for x, y in p], np.float32)
EYE_L = _pts([(40,560),(80,480),(120,430),(180,370),(260,325),(340,300),(420,297),(500,310),(580,340),(650,385),(695,440),(690,520),(670,600),(630,660),(560,690),(480,715),(400,742),(300,762),(230,755),(160,720),(110,680),(70,620)], 290, 320)
EYE_R = _pts([(200,380),(260,310),(340,265),(440,242),(520,240),(600,255),(680,290),(750,345),(800,400),(808,430),(795,500),(760,560),(700,620),(640,660),(560,672),(440,665),(340,660),(280,650),(230,590),(195,500)], 570, 300)
def _fill(polys):
    m = np.zeros((4096, 4096), np.uint8)
    for p in polys: cv2.fillPoly(m, [(p * 4).astype(np.int32)], 255)
    return cv2.resize(m, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
_open = _fill([EYE_L, EYE_R]); OPEN = (_open > 0.5).astype(np.uint8)
_el = np.zeros((1024, 1024), np.uint8); cv2.ellipse(_el, (396, 450), (57, 59), 0, 0, 360, 1, -1); cv2.ellipse(_el, (689, 414), (57, 56), 0, 0, 360, 1, -1)
IRIS_M = _el & OPEN
''' + s[b:]
# 眼眶遮罩用手描的（邊緣已反鋸齒）
s = s.replace("OPEN_A = cv2.GaussianBlur(OPEN.astype(np.float32), (0, 0), 0.8)[..., None]", "OPEN_A = _open[..., None]")
s = s.replace("_sprite = face.copy(); _sm = IRIS_M.copy()", "_sprite = face.copy(); _sm = cv2.erode(IRIS_M, np.ones((3, 3)))")
# 上下緣各往外延伸
s = s.replace('''    up = np.roll(_sm, -1, 0) & (1 - _sm); _sprite[up > 0] = np.roll(_sprite, -1, 0)[up > 0]; _sm |= up''',
'''    for d in (-1, 1):
        more = np.roll(_sm, d, 0) & (1 - _sm) & _el; _sprite[more > 0] = np.roll(_sprite, d, 0)[more > 0]; _sm |= more''')
# 只有嘴和眼睛那一塊可以蓋掉清過的像素
x = "patched = np.abs(f.astype(int) - C).sum(2) > 6"
assert x in s
s = s.replace(x, x + '''
    area = np.zeros(patched.shape, bool); k = (x2 - x1) / 1024
    area[int(y1 + 315 * k) + P:int(y1 + 668 * k) + P, int(x1 + 225 * k):int(x1 + 880 * k)] = True; patched &= area''')
s = s.replace("格莉奇新版-眼睛分層.mp4", "格莉奇新版-眼睛遮罩.mp4")
open('move7.py', 'w').write(s)
