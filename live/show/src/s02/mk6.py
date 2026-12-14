s = open('move5.py').read()
def sub(a, b):
    global s; assert a in s, a; s = s.replace(a, b)
sub("def head_frame(m, e):", '''# 眼睛三層：眼白（沒眼珠的生成圖）→ 眼珠（原圖像素，可移動）→ 眼眶遮罩外維持原圖（睫毛不動）
NOI = load('noiris'); _diff = cv2.GaussianBlur(np.abs(NOI.astype(np.float32) - face).mean(2), (0, 0), 1)
_white = (NOI.min(2) > 185) & (NOI.max(2).astype(int) - NOI.min(2) < 45)
OPEN = np.zeros((1024, 1024), np.uint8); IRIS_M = np.zeros((1024, 1024), np.uint8)
for cx, cy in ((412, 430), (683, 410)):
    box = np.zeros((1024, 1024), bool); box[cy - 75:cy + 75, cx - 95:cx + 95] = True
    cand = (box & ((_diff > 16) | (_white & (_diff > 3))) & (cv2.cvtColor(NOI, cv2.COLOR_BGR2GRAY) > 120)).astype(np.uint8)
    cand = cv2.morphologyEx(cand, cv2.MORPH_CLOSE, np.ones((9, 9)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(cand); k = 1 + int(np.argmax(st[1:, 4]))
    cnt, _h = cv2.findContours((lab == k).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(OPEN, [max(cnt, key=cv2.contourArea)], -1, 1, -1)
    ir = ((_diff > 22) & box).astype(np.uint8); ir = cv2.morphologyEx(ir, cv2.MORPH_CLOSE, np.ones((11, 11)))
    cnt, _h = cv2.findContours(ir, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(IRIS_M, [max(cnt, key=cv2.contourArea)], -1, 1, -1)
IRIS_M &= cv2.dilate(OPEN, np.ones((5, 5)))
OPEN_A = cv2.GaussianBlur(OPEN.astype(np.float32), (0, 0), 0.8)[..., None]
_sprite = face.copy(); _sm = IRIS_M.copy()
for _ in range(14):                                                      # 眼珠上緣被眼皮蓋住的部分往上延伸，往下看才不會露出缺口
    up = np.roll(_sm, -1, 0) & (1 - _sm); _sprite[up > 0] = np.roll(_sprite, -1, 0)[up > 0]; _sm |= up
SPR_A = cv2.GaussianBlur(_sm.astype(np.float32), (0, 0), 0.8)[..., None]
cv2.imwrite('eye_masks.png', np.hstack([face, cv2.cvtColor(OPEN * 255, cv2.COLOR_GRAY2BGR), cv2.cvtColor(IRIS_M * 255, cv2.COLOR_GRAY2BGR)])[250:600])
GAZE = [0.0, 0.0]
_frame0 = frame
def frame(m, e):
    out = _frame0(m, e)
    if e != 'open' or (GAZE[0] == 0 and GAZE[1] == 0): return out
    M = np.float32([[1, 0, GAZE[0] * 1.7], [0, 1, GAZE[1] * 1.7]])
    spr = cv2.warpAffine(_sprite, M, (1024, 1024)).astype(np.float32); sa = cv2.warpAffine(SPR_A, M, (1024, 1024))[..., None]
    eye = spr * sa + NOI * (1 - sa)
    fc = face.astype(np.float32); eye = eye * OPEN_A + fc * (1 - OPEN_A)
    part = cv2.resize(eye.astype(np.uint8), (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA)
    orig = cv2.resize(face, (x2 - x1, y2 - y1), interpolation=cv2.INTER_AREA)
    ch = cv2.dilate((np.abs(part.astype(int) - orig).sum(2) > 6).astype(np.uint8), np.ones((3, 3))) > 0
    out[y1:y2, x1:x2][ch] = part[ch]; return out
def head_frame(m, e):''')
sub("if (m, e) not in cache: cache[(m, e)] = head_frame(m, e)", """gz = look_at(n / 30) if e == 'open' else (0.0, 0.0); GAZE[0], GAZE[1] = round(gz[0]), round(gz[1])
    key = (m, e, GAZE[0], GAZE[1])
    if key not in cache: cache[key] = head_frame(m, e)""")
sub("p['open'] = 1.0 if e == 'open' else 0.0", "p['open'] = 0.0")
sub("deform(cache[(m, e)], p)", "deform(cache[key], p)")
sub("格莉奇新版-去綠邊.mp4", "格莉奇新版-眼睛分層.mp4")
open('move6.py', 'w').write(s)
