#!/usr/bin/env python3
"""新衣服的自動檢查（規格見 衣服標準.md）。用法：python3 wear_check.py [代號 …]，不給代號就檢查 WEAR 表裡全部。
有一項不過就回退出碼 1。缺姿勢只列出來，不算失敗。"""
import json, os, re, sys
import cv2, numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
A = json.load(open('assets/assets.json')); js = open('lab.js').read()
i = js.index('const WEAR = {'); WEAR = re.findall(r"^  (\w+|''): \{ name: '([^']+)'", js[i:js.index('\n};', i)], re.M)
POSES = sorted(k[5:] for k in A['at'] if k.startswith('pose_') and not k.endswith('_nm') and '_' not in k[5:])
def full(n):
    im = cv2.imread(f'assets/{n}.webp', cv2.IMREAD_UNCHANGED); x, y, w, h = A['at'][n]; c = np.zeros((720, 1440, 4), np.uint8); v = c[y:y + h, x:x + w]; v[:] = im[:v.shape[0], :v.shape[1]]; return c
def edge(c, r):
    y0, y1, x0, x1 = r; g = cv2.cvtColor(c[y0:y1, x0:x1, :3], cv2.COLOR_BGR2GRAY).astype(np.float32); return cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
def shift(base, c, r, m=9):          # 在前後 m 點內找最像的位置，回傳偏了多少
    y0, y1, x0, x1 = r; t = edge(base, r); big = edge(c, (y0 - m, y1 + m, x0 - m, x1 + m)); v = cv2.matchTemplate(big, t, cv2.TM_CCOEFF_NORMED); _, s, _, (x, y) = cv2.minMaxLoc(v); return x - m, y - m, round(s, 2)
# 名牌四周是布料，換材質後相似度會低一點，所以名牌門檻放寬、主要看位置
base = full('body'); bad = 0
for code, name in WEAR:
    code = code.strip("'")
    if sys.argv[1:] and code not in sys.argv[1:]: continue
    n = 'body_' + code if code else 'body'; err = []
    if n not in A['at'] or not os.path.exists(f'assets/{n}.webp'): print(f'不過 {name}（{code}）：沒有 {n}'); bad += 1; continue
    c = full(n); x, y, w, h = A['at'][n]; b, g, r, a = [c[..., k].astype(int) for k in range(4)]
    if y < 444: err.append(f'帽子前緣太高 y={y}，會蓋到下巴（最高 444）')
    if (c[716, 880:1240, 3] > 200).mean() < .99: err.append('底部沒有畫到畫面下緣')
    if (c[560:716, 900:1180, 3] < 200).any(): err.append('身體中間有破洞')
    green = int(((g > np.maximum(r, b) + 12) & (a > 60)).sum())
    if green > 20: err.append(f'殘留綠邊 {green} 點')
    neck, badge = shift(base, c, (503, 528, 1000, 1085)), shift(base, c, (592, 640, 985, 1100))
    for part, (dx, dy, s) in (('項圈', neck), ('名牌', badge)):
        if s < (.4 if part == '項圈' else .25): err.append(f'找不到{part}（相似度 {s}）')
        elif max(abs(dx), abs(dy)) > 3: err.append(f'{part}偏了 {dx},{dy} 點')
    k = code or 'plain'; sfx = '_' + code if code else ''
    if k in A.get('rig', {}):            # 能動手的衣服：每個動作一張整張身體，檔案齊全、沒綠邊、胸口跟平常的身體疊得起來，而且每隻手要跟原姿勢圖同一隻（左右鏡射過就會不像）
        need_ = ['wh_' + p + sfx for p in A['arm']] + [f'{h}{sd}_{p}{sfx}' for p, v in A['arm'].items() for sd in v for h in ('af',)] + [f'ah{sd}_{p}{sfx}' for p, v in A['arm'].items() for sd in v if p not in ('wait', 'point', 'think', 'whisper', 'pray', 'clap')]; lost = [q for q in need_ if q not in A['at'] or not os.path.exists(f'assets/{q}.webp')]
        if lost: err.append('缺手臂圖 ' + '、'.join(lost))
        def cv_(q):
            x, y, w_, h_ = A['at'][q]; im = cv2.imread(f'assets/{q}.webp', -1); im = im if im.shape[2] == 4 else np.dstack([im, np.full(im.shape[:2], 255, np.uint8)]); c = np.zeros((720, 1440, 4), np.uint8); v = c[y:y + h_, x:x + w_]; v[:] = im[:v.shape[0], :v.shape[1]]; return c
        b_, worst = cv_('body' + sfx), 0
        def cvh(q):   # 前層＋會轉的手，疊成一張看
            o_, k_ = cv_(q).copy(), 'ah' + q[2:]
            if k_ in A['at']: h_ = cv_(k_); m_ = h_[..., 3] > o_[..., 3]; o_[m_] = h_[m_]
            return o_
        for p, v in A['arm'].items():    # 換成整張身體時，沒被手擋住的帽子、胸口要跟平常的身體疊得起來（對位錯會跳一下、看到雙影）
            if 'wh_' + p + sfx in lost or any(f'af{sd}_{p}{sfx}' in lost for sd in v): continue
            t_ = cv_('wh_' + p + sfx); hand = np.maximum.reduce([cvh(f'af{sd}_{p}{sfx}')[..., 3] for sd in v]); r_ = np.s_[455:545, 1110:1200] if p in ('pray', 'clap') else np.s_[500:700, 975:1110]   # 合掌、拍手的手就擋在胸口，改比帽緣
            ok = (cv2.dilate(hand, np.ones((15, 15)))[r_] < 9) & (b_[r_][..., 3] > 240); ed = lambda im: cv2.GaussianBlur(im[..., :3], (0, 0), 1.2).astype(int)
            d_ = float((np.abs(ed(t_)[r_] - ed(b_)[r_]).mean(2) > 30)[ok].mean()) if ok.sum() > 1500 else 0; worst = max(worst, d_)
            if d_ > .12: err.append(f'{p} 的身體跟平常的身體對不齊（{d_:.0%} 不同）')
        low = 1
        for q in need_:
            if q in lost: continue
            c = cv_(q).astype(int); gp = int(((c[..., 1] > np.maximum(c[..., 2], c[..., 0]) + 14) & (c[..., 3] > 60)).sum())
            if gp > 25: err.append(f'{q} 殘留綠邊 {gp} 點')
        for p, v in A['arm'].items():
            if f'pose_{p}{sfx}' not in A['at']: continue
            ref = cv_(f'pose_{p}{sfx}')
            for sd, J in v.items():
                if f'af{sd}_{p}{sfx}' in lost: continue
                (wx, wy), (tx, ty) = J['W'], J['T']; r = 70; cx, cy = int((wx + tx) / 2), int((wy + ty) / 2); b = np.s_[max(0, cy - r):cy + r, max(0, cx - r):cx + r]; h = cvh(f'af{sd}_{p}{sfx}')[b]
                gx = lambda im: cv2.GaussianBlur(cv2.cvtColor(im[..., :3].astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.5)
                def like(h_):    # 只比手的皮膚部分；前後左右各挪 30 點找最像的
                    m = ((h_[..., 3] > 200) & (h_[..., 2].astype(int) > h_[..., 0].astype(int) + 8)).astype(np.float32); R_ = cv2.copyMakeBorder(gx(ref[b]), 30, 30, 30, 30, cv2.BORDER_REPLICATE); return float(cv2.minMaxLoc(cv2.matchTemplate(R_, gx(h_), cv2.TM_CCOEFF_NORMED, mask=m))[1]) if m.sum() > 300 else 0
                s1, s2 = like(h), like(h[:, ::-1]); low = min(low, s1)
                if s1 < .4 or (p not in ('pray', 'clap') and s1 < s2 + .05):   # 合掌、拍手兩手左右對稱，鏡射分不出來，只看像不像
                    err.append(f'{p} 畫面{"左" if sd == "L" else "右"}手跟原姿勢圖不像（{s1:.2f}，鏡射 {s2:.2f}），左右手可能反了')
        print(f'  手臂 {name}：{len(need_)} 張，手跟原姿勢圖最低相似 {low:.2f}，身體對位最多差 {worst:.0%}')
    miss = [q for q in POSES if code and f'pose_{q}_{code}' not in A['at']]
    print('不過' if err else '通過', f'{name}（{code or "平常"}）', '；'.join(err) or f'項圈偏 {neck[:2]} 相似 {neck[2]}、名牌偏 {badge[:2]} 相似 {badge[2]}', f'｜姿勢缺 {len(miss)}/{len(POSES)}' + ('，這些姿勢只會換表情、不擺手' if miss else ''))
    bad += bool(err)
sys.exit(1 if bad else 0)
