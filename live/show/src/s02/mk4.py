s = open('move3.py').read()
def sub(a, b):
    global s; assert a in s, a; s = s.replace(a, b)
# 兩層：身體不動、頭整顆轉；看得到的地方一律用原本的像素，生成圖只提供被擋住的部分和分界
sub("RED, MINT, PINK, CYAN = ", '''C = pad(base); _top = 1115 - C.shape[0]
_fg = lambda im: (im[..., 1].astype(int) - np.maximum(im[..., 0], im[..., 2])) < 60
def layer(name, mask_box):
    im = cv2.resize(cv2.imread(f'layer_{name}.png'), (1672, 1115), interpolation=cv2.INTER_LANCZOS4)[_top:]
    m = np.zeros(C.shape[:2], np.uint8); x0, y0, x1, y1 = mask_box; m[y0:y1, x0:x1] = 255
    w = np.eye(2, 3, dtype=np.float32); cc, w = cv2.findTransformECC(g(C), g(im), w, cv2.MOTION_AFFINE, (3, 200, 1e-7), m, 5)
    im = cv2.warpAffine(im, w, (C.shape[1], C.shape[0]), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    diff = cv2.GaussianBlur(np.abs(im.astype(np.float32) - C).mean(2), (0, 0), 3)
    same = ((diff < 22) & _fg(C) & _fg(im)).astype(np.uint8)
    same = cv2.GaussianBlur(cv2.erode(same, np.ones((3, 3))).astype(np.float32), (0, 0), 1.5)[..., None]
    print(name, 'align', round(cc, 3), 'original pixels share', round(float((same[..., 0] > 0.9).sum() / _fg(im).sum()), 2))
    return (C * same + im * (1 - same)).astype(np.uint8)
BODY = layer('body', (450, 760, 1220, 1060)); HEADL = layer('head', (600, 250, 1080, 720))
BODY_A = rgba(BODY); HEAD_A = rgba(HEADL)
def head_frame(m, e):
    f = pad(frame(m, e)); patched = np.abs(f.astype(int) - C).sum(2) > 6
    out = HEAD_A.copy(); out[..., :3][patched] = f[patched]; return out
def over(top, bottom):
    a = top[..., 3:].astype(np.float32) / 255; b = bottom[..., 3:].astype(np.float32) / 255; oa = a + b * (1 - a)
    rgb = (top[..., :3] * a + bottom[..., :3] * b * (1 - a)) / np.maximum(oa, 1e-6)
    return np.dstack([rgb, oa * 255]).astype(np.uint8)
RED, MINT, PINK, CYAN = ''')
sub("cache[(m, e)] = rgba(pad(frame(m, e)))", "cache[(m, e)] = head_frame(m, e)")
sub("ff.stdin.write(place(deform(put_badge(cache[(m, e)], n / 30), p), n / 30).tobytes())", "ff.stdin.write(place(over(deform(cache[(m, e)], p), put_badge(BODY_A, n / 30)), n / 30).tobytes())")
# 頭是獨立一層，整層一起轉
sub("HEAD = np.repeat(np.clip((668 + P - yy) / 78, 0, 1), W0, axis=1).astype(np.float32)", "HEAD = np.ones((H0, W0), np.float32)")
sub("(838, 625 + P), p['head']", "(838, 585 + P), p['head']")
sub("格莉奇新版-胸牌呆毛.mp4", "格莉奇新版-兩層.mp4")
open('move4.py', 'w').write(s)
