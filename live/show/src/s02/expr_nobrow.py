"""表情圖重生成「沒有眉毛」的版本（12-28 亞澤：不要用補的，用重生的）。眉毛另外一層，由 lab.js 畫。
規矩：以後的表情圖一律不畫眉毛。走 .11 codex-image 排隊，每張都從原圖改一次，不拿改過的再改。
用法：python3 expr_nobrow.py base            先做平常的臉（輸出 expr_nb/base.png）
      python3 expr_nobrow.py [名稱 …]        27 張表情，輸出 expr_nb/<名稱>.png 與 .json"""
import sys, os, time, json, urllib.request
from concurrent.futures import ThreadPoolExecutor
from expr2 import Q, b64
KEEP = ("Everything else stays exactly the same as in image 1: the head at exactly the same angle, size and position, every strand and outline of the hair and bangs, eyes, irises, highlights, eyelashes, eyelid creases, mouth, cheeks, blush, tears and sweat drops, skin tone, the cyan pixel stickers on the cheek, hair clips, clothes, colours, line style and the flat green background. Cute polished anime style.")
BASE = ("Edit reference image 1. Change one thing only: repaint the forehead and the bangs so that she has no eyebrows. Where the two thin pale blue eyebrow strokes were, there is now smooth plain skin between the locks, and the locks of the bangs run through as clean unbroken shapes with their own outlines. The area between the upper eyelid creases and the hairline is plain skin and hair. ")
FACE = ("Edit reference image 1. Change one thing only: repaint the forehead and the bangs so that she has no eyebrows. Where the two thin eyebrow strokes were in image 1, there is now smooth plain skin between the locks, and the locks of the bangs run through as clean unbroken shapes with their own outlines, with the same bangs as in reference image 2 (image 2 shows the same girl with a bare forehead, for the forehead and bangs only). The area between the upper eyelid creases and the hairline is plain skin and hair. Her eyes, mouth and whole facial expression come from image 1 and stay exactly as they are there. ")
def gen(k):
    refs = ['face.png'] if k.startswith('base') else [f'expr/{k}.png', 'expr_nb/base.png']; prompt = (BASE if k.startswith('base') else FACE) + KEEP; tag = Q._queue()
    try:
        job = Q.call('POST', '/v1/images/jobs', {'prompt': prompt, 'size': '1024x1024', 'quality': 'high', 'count': 1, 'reference_images_base64': [b64(r) for r in refs]})['id']; t = time.time()
        while time.time() - t < 900:
            time.sleep(8); st = Q.call('GET', f'/v1/images/jobs/{job}')
            if st.get('status') == 'succeeded':
                open(f'expr_nb/{k}.png', 'wb').write(urllib.request.urlopen(st['images'][0]['url'], timeout=120).read())
                json.dump({'service': '.11 codex-image', 'job': job, 'prompt': prompt, 'refs': refs}, open(f'expr_nb/{k}.json', 'w'), ensure_ascii=False, indent=1); print(k, 'ok', round(time.time() - t), flush=True); return
            if st.get('status') in ('failed', 'error'): print(k, 'FAILED', st.get('error'), flush=True); return
        print(k, '逾時', job, flush=True)
    finally: Q._done(tag)
if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__))); os.makedirs('expr_nb', exist_ok=True)
    want = sys.argv[1:] or sorted({os.path.splitext(f)[0] for f in os.listdir('expr')} - {'sheet', 'angry_1215'})
    with ThreadPoolExecutor(6) as ex: list(ex.map(gen, want))
