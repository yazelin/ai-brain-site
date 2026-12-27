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
    im = cv2.imread(f'assets/{n}.webp', cv2.IMREAD_UNCHANGED); x, y, w, h = A['at'][n]; c = np.zeros((720, 1280, 4), np.uint8); c[y:y + h, x:x + w] = im; return c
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
    if k in A.get('rig', {}):            # 拆好部件的衣服：全部疊起來要跟整張身體一樣，關節與部件都要在
        P = [q + sfx for q in ('chest', 'slvL', 'slvR', 'strap', 'bag', 'hood')]; lost = [q for q in P + [q + sfx for q in ('foL', 'foR', 'cufL', 'cufR')] if not os.path.exists(f'assets/{q}.webp')]
        if lost: err.append('缺部件 ' + '、'.join(lost))
        else:
            o = np.zeros((720, 1280, 4), np.float32)
            for q in P:
                px, py, pw, ph = A['at'][q]; im = cv2.imread(f'assets/{q}.webp', -1).astype(np.float32); al = im[..., 3:] / 255; v = o[py:py + ph, px:px + pw]; im = im[:v.shape[0], :v.shape[1]]; al = al[:v.shape[0], :v.shape[1]]
                v[..., :3] = im[..., :3] * al + v[..., :3] * (1 - al); v[..., 3:] = np.maximum(v[..., 3:], al * 255)
            o = o.astype(np.uint8); old = a > 220; hole = float((old & (o[..., 3] < 120)).sum() / old.sum()); og = o.astype(int); gp = int(((og[..., 1] > np.maximum(og[..., 2], og[..., 0]) + 12) & (og[..., 3] > 60)).sum())
            if hole > .02: err.append(f'部件疊起來少了 {hole:.1%}')
            if gp > 20: err.append(f'部件殘留綠邊 {gp} 點')
            for part, r_, (dx, dy, sc) in (('部件項圈', .4, shift(base, o, (503, 528, 1000, 1085))), ('部件名牌', .25, shift(base, o, (592, 640, 985, 1100)))):
                if sc < r_ or max(abs(dx), abs(dy)) > 3: err.append(f'{part}偏了 {dx},{dy} 點（相似 {sc}）')
            print(f'  部件 {name}：缺角 {hole:.2%}、綠邊 {gp} 點')
    miss = [q for q in POSES if code and f'pose_{q}_{code}' not in A['at']]
    print('不過' if err else '通過', f'{name}（{code or "平常"}）', '；'.join(err) or f'項圈偏 {neck[:2]} 相似 {neck[2]}、名牌偏 {badge[:2]} 相似 {badge[2]}', f'｜姿勢缺 {len(miss)}/{len(POSES)}' + ('，這些姿勢只會換表情、不擺手' if miss else ''))
    bad += bool(err)
sys.exit(1 if bad else 0)
