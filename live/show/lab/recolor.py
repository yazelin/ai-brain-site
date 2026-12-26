"""把衣服顏色調回定稿（12-26 亞澤：有幾張發紫，格莉奇本來不是那種色的衣服）。
定稿＝全身立繪 glitch-vn/art/sprite-glitch.png：亮面冰藍、陰影淡紫、條紋與帽裡藍紫。不要照 images/avatar.webp（暗背景、衣服偏灰），照它調會整件變灰。直播這套從底圖就偏淡紫，姿勢圖又各偏各的。
做法：衣服上藍紫色的像素，照明暗換成定稿的顏色（所有圖用同一條色帶，自然就一致）；粉色、青色像素點、膚色、頭髮、臉不動。
原圖留在 src/color_orig/，每次都從原圖算，可以重跑：python3 recolor.py [檢查圖.jpg]。新姿勢圖直接放進 assets 後跑一次即可。"""
import cv2, json, os, shutil, sys
import numpy as np
import brow_color
os.chdir(os.path.dirname(os.path.abspath(__file__))); A = json.load(open('assets/assets.json')); O = '../src/color_orig'; os.makedirs(O, exist_ok=True)
NAMES = ['body'] + sorted(k for k in A['img'] if k.startswith('pose_') and not k.endswith('_nm') and not k.endswith(('_xmas', '_black', '_fox')))
# 進來的亮度 → 定稿顏色（RGB）
BAND = [(0, (12, 10, 26)), (35, (43, 40, 84)), (82, (90, 84, 152)), (130, (129, 122, 190)), (165, (168, 160, 229)), (188, (189, 190, 242)), (207, (205, 219, 252)), (228, (220, 238, 255)), (255, (255, 255, 255))]
# 畫布座標：袖子蓋在頭髮前面的範圍（頭的圖層裡，只有這些地方算衣服）與不是衣服的範圍（帽子）
PUNCH = float(os.environ.get('PUNCH', 1.3))
SLEEVE = {
    'pose_cheeks': [[[903, 503], [1000, 503], [1000, 545], [903, 545]], [[1070, 503], [1162, 503], [1162, 545], [1070, 545]]],
    'pose_cheer': [[[907, 484], [935, 489], [962, 499], [962, 512], [907, 512]]],
    'pose_head': [[[800, 370], [828, 371], [852, 385], [879, 406], [874, 425], [863, 465], [862, 505], [800, 505]], [[1212, 369], [1262, 392], [1262, 508], [1203, 508], [1196, 460], [1172, 420], [1186, 395]]],
    'pose_hold': [[[868, 482], [900, 484], [925, 495], [1000, 500], [1080, 500], [1150, 495], [1180, 482], [1206, 486], [1206, 535], [868, 535]]],
    'pose_panic': [[[856, 495], [861, 468], [875, 460], [895, 462], [915, 470], [940, 481], [958, 496], [973, 510], [973, 545], [856, 545]], [[1092, 512], [1120, 498], [1145, 486], [1165, 472], [1180, 459], [1195, 459], [1208, 475], [1212, 545], [1092, 545]]],
    'pose_peace': [[[1188, 500], [1183, 485], [1193, 470], [1225, 441], [1230, 427], [1264, 427], [1264, 512], [1190, 512]]],
    'pose_wave': [[[785, 503], [862, 503], [862, 560], [785, 560]]],
    'pose_tehe': [[[1058, 532], [1110, 497], [1136, 530], [1160, 545], [1160, 600], [1070, 600]]],
    'pose_wipe': [[[1100, 508], [1160, 485], [1168, 515], [1182, 560], [1107, 560]]],
    'pose_ganba': [[[1163, 535], [1228, 512], [1236, 560], [1165, 572]]],
    'pose_wait': [[[881, 486], [905, 484], [935, 492], [964, 506], [964, 540], [881, 540]]],
}
NOT_ABOVE = {'pose_detective': 420}   # 這條線以上不是衣服（天線、偵探帽）；沒寫的是 365

def canvas(name, path=None):
    im = cv2.imread(path or f"assets/{A['img'][name]}", cv2.IMREAD_UNCHANGED); x, y, w, h = A['at'][name]; assert im.shape[:2] == (h, w), name
    c = np.zeros((900, 1500, 4), np.uint8); c[y:y + h, x:x + w] = im; return c


def poly(ps):
    m = np.zeros((900, 1500), np.uint8)
    for p in ps: cv2.fillPoly(m, [np.int32(p)], 1)
    return m


head = (canvas('head')[..., 3] > 60).astype(np.uint8); xs = np.array([b[0] for b in BAND]); cols = np.array([b[1] for b in BAND], float)
SKIN_FIX = {'pose_arms'}; REF = None
SKIN = np.median(canvas('head')[472:486, 1030:1056, :3].reshape(-1, 3).astype(float), 0)
sheet = []
for k in NAMES:
    src = f'{O}/{k}.webp'
    if not os.path.exists(src): shutil.copy(f"assets/{A['img'][k]}", src)
    c = canvas(k, src); rgb = c[..., 2::-1].astype(float); r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]; mx, mn = rgb.max(2), rgb.min(2); d = np.maximum(mx - mn, 1e-6)
    hue = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    w = np.clip((hue - 222) / 10, 0, 1) * np.clip((290 - hue) / 12, 0, 1) * (mx - mn > 5)
    cloth = (c[..., 3] > 0).astype(np.uint8)
    if k != 'body': cloth = cloth * (1 - head) | (cloth * poly(SLEEVE.get(k, [])))
    cloth[:0 if k == 'body' else NOT_ABOVE.get(k, 365)] = 0; w = w * cv2.GaussianBlur(cloth.astype(np.float32), (0, 0), .6) * (cloth > 0)
    Y = .299 * r + .587 * g + .114 * b; med = np.median(Y[(w > .9) & (Y > 150)]); REF = REF or med   # 淺色布料的亮度也對齊平常那張（偵探畫得比較暗）
    Y = Y * (1 + (REF / med - 1) * np.clip((Y - 90) / 60, 0, 1)); new = np.stack([np.interp(Y, xs, cols[:, i]) for i in range(3)], 2)
    # 立繪的帽 T 是上面冰藍、往下淡紫的漸層；直播房間的光會把顏色吃淡，所以彩度補 PUNCH 倍
    t = np.clip((np.arange(900)[:, None, None] - 540) / 200, 0, 1) * np.clip((Y[..., None] - 140) / 50, 0, 1); new = new + t * np.array([4, -9, 1]); gray = new.mean(2, keepdims=True); new = gray + (new - gray) * PUNCH
    out = c.copy(); out[..., 2::-1] = (rgb * (1 - w[..., None]) + new * w[..., None]).round().clip(0, 255).astype(np.uint8)
    # 膚色：只有交叉手整張臉偏粉，量下巴照比例調回。其他逐張看過正常（張嘴的圖下巴那塊會量到嘴，不能自動判）
    if k in SKIN_FIX:
        q = out[472:486, 1030:1056, :3].reshape(-1, 3).astype(float); have = np.median(q, 0); gain = np.clip(SKIN / have, .9, 1.25)
        if np.abs(SKIN - have).max() > 9:
            f = out[..., 2::-1].astype(float); mx, mn = f.max(2), f.min(2); sat = (mx - mn) / np.maximum(mx, 1); warm = (f[..., 0] >= f[..., 1]) & (f[..., 0] >= f[..., 2]) & (f[..., 1] > f[..., 2] - 14)
            m = cv2.GaussianBlur((warm * np.clip((mx - 170) / 40, 0, 1) * np.clip((.42 - sat) / .1, 0, 1)).astype(np.float32), (0, 0), 1)[..., None]; m = m * (out[..., 3:] > 0)
            out[..., :3] = (out[..., :3] * (1 + (gain - 1) * m)).clip(0, 255).astype(np.uint8); print(k, '膚色', have[::-1].astype(int), '→', SKIN[::-1].astype(int))
    if k in brow_color.POSE: out[..., :3] = brow_color.fix(out[..., :3], *brow_color.POSE[k])
    x, y, ww, hh = A['at'][k]; cv2.imwrite(f"assets/{A['img'][k]}", out[y:y + hh, x:x + ww], [cv2.IMWRITE_WEBP_QUALITY, 95])
    if len(sys.argv) > 1:
        q = out if len(sys.argv) < 3 else np.dstack([(c[..., :3] * .5 + np.dstack([0 * w, 255 * w, 0 * w]) * .5).astype(np.uint8), c[..., 3]])
        if k == 'body': h_ = canvas('head'); a = h_[..., 3:] / 255.; q = np.dstack([(h_[..., :3] * a + q[..., :3] * (1 - a)).astype(np.uint8), np.maximum(q[..., 3], h_[..., 3])])
        q = q[140:720, 700:1280]; a = q[..., 3:] / 255.; q = cv2.resize((q[..., :3] * a + 255 * (1 - a)).astype(np.uint8), (440, 440), interpolation=cv2.INTER_AREA); cv2.putText(q, k, (5, 18), 0, .6, (0, 0, 200), 2); sheet.append(q)
if sheet:
    while len(sheet) % 4: sheet.append(np.full_like(sheet[0], 255))
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(sheet[i:i + 4]) for i in range(0, len(sheet), 4)]))
print(len(NAMES), '張')
