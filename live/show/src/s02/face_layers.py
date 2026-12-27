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
ONLY = {'hair': HAIR, 'bangs': BANGS, 'side': SIDE}
SKIN = ("Edit reference image 1 into the face layer of a 2D puppet rig, the layer that lies under the hair. Change one thing: the bangs and the side locks in front of the face are taken off, so the whole face lies open: smooth plain skin from the jaw over the cheeks, temples and forehead up to the top of the head, without eyebrows and without any hair or hair shadow in front of the skin. The complete eyes are visible, including the full outer corners and eyelash tips that the hair touched before. The hair behind the head stays. ")
SAME = ("The bare forehead, temples, skin colour and shading are the same as in reference image 2, which shows the same girl's face layer; take only the skin from image 2. Her eyes, mouth and whole facial expression come from image 1 and stay exactly as they are there. ")
KEEP = ("The eyes, irises, highlights, eyelashes, eyelid creases, nose, mouth, blush, tears, sweat drops, the cyan pixel stickers on the cheek, face outline, neck and clothes stay at exactly the same position, size and angle with the same line style and colours as in image 1, on the flat green background. Cute polished anime style.")
def src(k): return 'expr_nb/base.png' if k in ('hair', 'bangs', 'side', 'open') else f'{k}.png' if k in ('half', 'blink', 'happy') else f'expr_nb/{k}.png'
def gen(name):
    k = re.sub(r'_\d$', '', name); refs = [src(k)]; prompt = ONLY.get(k) or SKIN + KEEP
    if k not in ONLY and k != 'open': refs.append('layers/open.png'); prompt = SKIN + SAME + KEEP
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
