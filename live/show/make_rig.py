#!/usr/bin/env python3
"""直播頁自己的骨架設定：以 glitch2d/rig.json 為底，加上 MV 版的「笑著張口」和腮紅。
   首頁桌寵照舊用 glitch2d/rig.json。底稿改了就重跑：python3 live/show/make_rig.py"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
rig = json.loads((HERE / '../../glitch2d/rig.json').read_text())
for spec in rig['textures'].values():
    spec['src'] = '../' + spec['src']
rig['textures']['blush'] = {'src': 'blush.webp'}
parts = rig['parts']
i = next(k for k, p in enumerate(parts) if p['id'] == 'mouth')
o = parts[i]
o.update(slot='mouth', variant='o', label='張嘴・O 型（驚訝、難過）')
parts.insert(i + 1, {**o, 'id': 'mouth-smile', 'label': '張嘴・笑口', 'variant': 'default',
                     'uv': [1009, 933, 150, 116], 'rect': [480, 466, 40, 31]})
face = next(k for k, p in enumerate(parts) if p['id'] == 'face')
for side, x in (('left', 392), ('right', 556)):
    parts.insert(face + 1, {'id': f'blush-{side}', 'label': f'腮紅・{side}', 'texture': 'blush', 'uv': [0, 0, 240, 120],
                            'rect': [x, 448, 56, 28], 'node': 'head', 'type': 'blush', 'face': True, 'explode': [0, 0]})
# 臉是歪的：嘴要跟兩眼的連線平行（原本幾乎水平，看起來嘴歪），位置不動
TILT = math.radians(-7.5)
for p in parts:
    if p['id'] in ('mouth', 'mouth-smile', 'lip'):
        a, b, c, d, tx, ty = p['adjustment']
        x, y, w, h = p['rect']
        cx, cy = x + w / 2, y + h / 2
        nx, ny = a * cx + c * cy + tx, b * cx + d * cy + ty
        k = math.hypot(a, b)
        a2, b2 = k * math.cos(TILT), k * math.sin(TILT)
        p['adjustment'] = [a2, b2, -b2, a2, nx - (a2 * cx - b2 * cy), ny - (b2 * cx + a2 * cy)]
(HERE / 'rig.json').write_text(json.dumps(rig, ensure_ascii=False))
print('ok', len(parts), 'parts')
