"""臉與前髮分層（12-28 亞澤：眨眼動到旁邊的頭髮，頭髮和眼睛、臉要分層）。一律走 .11 重生，每張都從原圖改一次。
圖層由下到上：臉 → 兩側頭髮 side → 眼睛（眼尾壓在兩側頭髮上）→ 瀏海 bangs → 眉毛。
輸出 layers/：side、bangs、hair（兩者合在一起）都是綠底；open、half、blink、happy 與 27 種表情＝臉上沒有頭髮也沒有眉毛。
用法：python3 face_layers.py hair open        名稱後面加 _2、_3 是同一張的另一個候選
      python3 face_layers.py half blink …     其餘的臉，額頭照 layers/open.png"""
import sys, os, re, time, json, urllib.request
from concurrent.futures import ThreadPoolExecutor
from expr2 import Q, b64
HAIR = ("Edit reference image 1 into a hair-only layer for a 2D puppet rig. Keep all of her hair exactly where it is and exactly as drawn: the bangs, the long side locks in front of the cheeks, the hair on top and at the sides, the two purple hair clips, with every strand, outline, colour gradient and highlight at the same position, size and angle. Everything that is seen between and below the locks of hair is now the same flat pure green (#00FF00) as the background: the face area, neck, clothes and head devices are all flat green. The bangs end in clean sharp pointed tips against the green. The picture shows only hair and hair clips on flat green, framed exactly like image 1.")
BANGS = ("Edit reference image 1 into a bangs-only layer for a 2D puppet rig. Keep only the front bangs: the locks that hang over the forehead between the two eyes and above them, up to the crown, together with the two purple hair clips, exactly where they are and exactly as drawn, with every strand, outline, colour gradient and highlight at the same position, size and angle. The long side locks beside the cheeks, the back hair, the face, eyes, neck, clothes and head devices are all replaced by the same flat pure green (#00FF00) as the background. The bangs end in clean sharp pointed tips against the green. The picture shows only the bangs and the hair clips on flat green, framed exactly like image 1.")
SIDE = ("Edit reference image 1 into a side-hair layer for a 2D puppet rig. Keep only the long side locks that frame the face at the picture's left and right, beside the temples and cheeks, down to their pointed tips, exactly where they are and exactly as drawn, with every strand, outline, colour gradient and highlight at the same position, size and angle. Where an eyelash or eye corner lay over a side lock in image 1, the lock now runs through as a clean unbroken shape. The front bangs, the face, eyes, neck, clothes and head devices are all replaced by the same flat pure green (#00FF00) as the background. The picture shows only the side hair on flat green, framed exactly like image 1.")
HEADHAIR = HAIR.replace('head devices are all flat green', 'head devices are all flat green, and the single curved lock standing up on top of the head is flat green too') + " All the outer locks that flick out at the picture's left and right are complete up to their tips."
HEADBALD = ("Edit reference image 1 into the under-hair head layer of a 2D puppet rig. The bangs, the side locks in front of the face, the hair clips and all the locks that flick outward are taken off. What stays: the whole open face with smooth plain skin from the jaw over the temples and forehead up to a hairline near the crown, and behind it a smooth compact rounded back-hair bob in the same pale blue to lilac colours, a little smaller than the original hair outline and ending at the same height behind the jaw. The two antenna devices and the curved lock standing up on top stay exactly where they are. Reference image 2 shows the bare forehead and temples; take the skin from there. " )
HEADTOP = ("Edit reference image 1 into one layer of a 2D puppet rig that holds only three parts: the left antenna device, the right antenna device, and the single curved lock of hair standing up on top of the head. "
  "Each antenna is complete, from the glowing tip down through the purple cables and struts to the lower ends of the struts. The curved lock is complete down to its root, which tapers to a soft point. All three keep exactly the same position, size, angle, colours and line work as in image 1. "
  "Everywhere else is flat pure green (#00FF00): the picture shows just these three separate parts floating on green, framed exactly like image 1.")
HEADBARE = HEADBALD.replace('The two antenna devices and the curved lock standing up on top stay exactly where they are.', 'The two antenna devices and the curved lock standing up on top are taken off as well, so the crown is a smooth clean curve.')
assert HEADBARE != HEADBALD
ONLY = {'head_top': HEADTOP, 'head_bare': HEADBARE + 'The eyes, nose, mouth, cheek stickers and jaw line stay at exactly the same position, size and angle as in image 1. No neck and no body, only the head on flat pure green (#00FF00), framed exactly like image 1. Cute polished anime style.', 'head_hair': HEADHAIR, 'head_bald': HEADBALD + 'The eyes, nose, mouth, cheek stickers and jaw line stay at exactly the same position, size and angle as in image 1. No neck and no body, only the head on flat pure green (#00FF00), framed exactly like image 1. Cute polished anime style.', 'hair': HAIR, 'bangs': BANGS, 'side': SIDE}
# 每一束頭髮一張（12-28 亞澤：每一束髮一條彈簧）。strand_guides.py 畫紅色標記；一張圖只放互不相鄰的幾束
STRAND = ("Edit reference image 1, a hair layer of a 2D puppet rig, into a layer that holds only a few separate locks of that hair. Reference image 2 is the same picture with the wanted locks painted flat red: the red paint is only a marker. "
  "Draw just the locks marked red, in the colours, gradients, highlights and line work they have in image 1, at exactly the same position, size, angle and curve, with the same pointed tips. "
  "Where another lock covers a part of a wanted lock in image 1, finish that hidden part, so every lock is one whole closed shape with a clean outline from its root near the crown down to its tip. "
  "Everywhere else is flat pure green (#00FF00), including the space between the locks. Framed exactly like image 1. ")
SHEETS = {'lock_a': 'Two locks: the cheek lock at the picture left and the cheek lock at the picture right, which carries the two purple hair clips. Each one runs from the crown down past the temple and ends beside the cheek in its two pointed tips that curve toward the face; those tips are the lowest points of the picture, and everything below them is flat green.',
  'lock_f': 'Two slim locks: one curved lock at the lower left and one curved lock at the lower right. Each is a single slender S-shaped lock with a thin pointed root at its top end and one pointed tip at its bottom end, exactly as long and as wide as its red marker.',
  'lock_g': 'One lock: the big middle bang in the centre. Its surface is smooth and continuous from the crown to its two pointed tips: the thin crescent lock that lies on top of it in image 1 is on another layer, so here the plain bang shows in that place.',
  'lock_b': 'Three locks: the big middle bang in the centre, the outward flick at the picture left, and the lower outward flick at the picture right.',
  'lock_c': 'Four locks: the slim bang left of the centre, the bang right of the centre, and the two long lowest locks at the bottom left and bottom right.',
  'lock_d': 'Five locks: the thin crescent bang in the centre, the upper outward flick at the picture left, the upper outward flick at the picture right, and the two wide lower bundles of locks at the picture left and right.',
  'lock_e': 'Two locks: the outermost lower lock at the picture left and the outermost lower lock at the picture right.'}
SKIN = ("Edit reference image 1 into the face layer of a 2D puppet rig, the layer that lies under the hair. Change one thing: the bangs and the side locks in front of the face are taken off, so the whole face lies open: smooth plain skin from the jaw over the cheeks, temples and forehead up to the top of the head, without eyebrows and without any hair or hair shadow in front of the skin. The complete eyes are visible, including the full outer corners and eyelash tips that the hair touched before. The hair behind the head stays. ")
SAME = ("The bare forehead, temples, skin colour and shading are the same as in reference image 2, which shows the same girl's face layer; take only the skin from image 2. Her eyes, mouth and whole facial expression come from image 1 and stay exactly as they are there. ")
KEEP = ("The eyes, irises, highlights, eyelashes, eyelid creases, nose, mouth, blush, tears, sweat drops, the cyan pixel stickers on the cheek, face outline, neck and clothes stay at exactly the same position, size and angle with the same line style and colours as in image 1, on the flat green background. Cute polished anime style.")
# np_*：同一張臉，連臉頰的青色像素塊也拿掉（12-28 亞澤：像素塊改由程式畫，可以變愛心）。一樣從原圖重生
NOPIX = " One more part is on another layer: the small cyan pixel squares on the cheek, together with the tiny blue heart below the eye. In this picture that cheek is plain smooth skin with the same soft blush as the other cheek, and the lower eyelashes above it stay complete. The sides of the face meet the hair directly, as in image 1."
# 直接在分好層的臉上換眼睛和嘴（12-29 亞澤：「無言」的瞇瞇眼怪怪的。原本那張是一條直線加一顆細長的眼珠，跟其他表情畫法不同）。image 2＝半閉眼那張，眼皮、睫毛照它畫
EYES = {'flat': "a speechless, deadpan stare: both upper eyelids are lowered to one calm, almost straight line that covers the upper half of the irises, the lower eyelids stay relaxed and flat, the irises are centred and look straight at the viewer, and the mouth is one short straight horizontal line."}
EYE = ("Edit reference image 1, the face layer of a 2D puppet rig: her face lies open with no hair in front of it and without eyebrows. Change only the eyelids and the mouth, to {} Draw the eyes in the same style as the half-closed eyes in reference image 2: the thick dark upper lash line with its winged outer lash tips, the pink eyelid crease above it, the white of the eye on both sides of the iris, and the thin lower lash line with its few tiny lashes. The irises keep the full width, the blue gradient, the dark pupil and the white highlights they have in image 1; their lower half shows under the lids. Both eyes are open by the same amount and make a matching pair, following the same slight tilt of the head as in image 1. ")
def src(k): return src(k[3:]) if k.startswith('np_') else 'layers/head_src.png' if k.startswith('head_') else 'expr_nb/base.png' if k in ('hair', 'bangs', 'side', 'open') else f'{k}.png' if k in ('half', 'blink', 'happy') else f'expr_nb/{k}.png'
def gen(name):
    k = re.sub(r'_\d$', '', name); refs = [src(k)]; prompt = STRAND + SHEETS[k] if k in SHEETS else ONLY.get(k) or SKIN + KEEP
    if k in SHEETS: refs = ['layers/head_hair.png', f'layers/{k}_guide.png']
    if k in ('head_bald', 'head_bare'): refs.append('layers/open.png')
    if k not in ONLY and k not in SHEETS and k != 'open': refs.append('layers/open.png'); prompt = SKIN + SAME + KEEP
    if k.replace('np_', '') in EYES:
        n = 'np_' if k.startswith('np_') else ''; refs = [f'layers/{n}open.png', f'layers/{n}half.png']; prompt = EYE.format(EYES[k.replace('np_', '')]) + KEEP.replace('The eyes, irises, highlights, eyelashes, eyelid creases, nose, mouth, blush', 'The nose, blush').replace('' if not n else 'the cyan pixel stickers on the cheek, ', '')
    elif k.startswith('np_'):
        prompt = SKIN + (SAME if k != 'np_open' else '') + KEEP.replace('the cyan pixel stickers on the cheek, ', '') + NOPIX; refs = [src(k)] + (['layers/np_open.png'] if k != 'np_open' else [])
        assert 'cyan pixel stickers' not in prompt
    tag = Q._queue()
    try:
        job = Q.call('POST', '/v1/images/jobs', {'prompt': prompt, 'size': '1024x1024', 'quality': 'high', 'count': 1, 'reference_images_base64': [b64(r) for r in refs]})['id']; t = time.time()
        while time.time() - t < 900:
            time.sleep(8); st = Q.call('GET', f'/v1/images/jobs/{job}')
            if st.get('status') == 'succeeded':
                open(f'layers/{name}.png', 'wb').write(urllib.request.urlopen(st['images'][0]['url'], timeout=120).read())
                json.dump({'service': '.11 codex-image', 'job': job, 'prompt': prompt, 'refs': refs}, open(f'layers/{name}.json', 'w'), ensure_ascii=False, indent=1); print(name, 'ok', round(time.time() - t), flush=True); return
            if st.get('status') in ('failed', 'error'): print(name, 'FAILED', st.get('error'), flush=True); return
        print(name, '逾時', job, flush=True)
    finally: Q._done(tag)
if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__))); os.makedirs('layers', exist_ok=True)
    with ThreadPoolExecutor(6) as ex: list(ex.map(gen, sys.argv[1:]))
