"""第二批 12 張表情（12-27）：走 .11 codex-image 排隊，底圖同 expr.py 的 face.png。用法 python3 expr2.py [名稱 …]，輸出 expr/<名稱>.png 與 .json。"""
import sys, os, time, json, base64, io, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
sys.path.insert(0, os.path.expanduser('~/octaink/art'))
import imgq as Q
EXPR = {
 'laugh': "laughing out loud: both eyes squeezed shut in happy upward arcs (like ^ ^), eyebrows raised and relaxed, a big wide open laughing mouth with a soft pink tongue, warm blush, one tiny laughing tear at the outer corner of one eye.",
 'happycry': "smiling through happy tears: eyes open, big and shimmering with tears, two clear teardrops rolling down the cheeks, inner ends of the eyebrows tilted up, a gentle warm closed-mouth smile, rosy cheeks. Touched and happy, not sad.",
 'holdlaugh': "trying hard not to laugh: eyes narrowed into amused crescents but still showing blue irises that look away to the side, lips pressed tightly together in a wobbly squiggly line whose corners curl up, both cheeks slightly puffed and pink, eyebrows raised unevenly.",
 'wry': "a wry, awkward smile: eyes half closed and curved, inner ends of the eyebrows tilted up in resignation, a small crooked closed smile with only one corner lifted, one small light-blue sweat drop on the temple at the right side of the picture.",
 'mischief': 'a mischievous, scheming little grin: eyes slightly narrowed and sparkling, looking sideways, eyebrows slanted down playfully, a small closed cat-like smile shaped like a soft letter w, about as wide as the mouth in image 1 or slightly wider, one tiny fang tip, light blush. Cute prankster.',
 'worry': "worried about someone: eyes open and round, looking straight at the viewer with slightly trembling highlights, inner ends of the eyebrows clearly tilted up, a small slightly open mouth with the corners down. No tears, no sweat.",
 'confused': "puzzled: one eye a little wider than the other, irises looking up to the side, one eyebrow raised high and the other lowered, a small closed mouth pushed slightly to one side.",
 'focus': 'earnestly concentrating: eyes open, upper eyelids lowered just a little, both irises parallel and centred in the eyes as in image 1 looking straight at the viewer, with bright highlights, eyebrows lowered slightly and level, a tiny closed mouth pressed into a short line with a hint of a pout, faint blush. Earnest and adorable.',
 'guilty': 'guilty, caught doing something: eyes a little narrowed, the blue irises keep their normal large size and look away to the side of the picture, eyebrows tilted up unevenly, a small stiff wavy closed smile, one light-blue sweat drop on the cheek at the right side of the picture. Cute and sheepish.',
 'grudge': "frustrated and unwilling to lose: watery eyes glaring at the viewer, eyebrows slanted down and drawn together, lower lip pushed up in a tight trembling closed mouth curved down, reddish cheeks, tiny tears held back at the eye corners. Cute, not frightening.",
 'relief': "deeply relieved: both eyes gently closed in soft downward arcs, eyebrows relaxed and slightly tilted up, a small open mouth breathing out with a soft smile, light blush, one tiny white puff of breath beside the mouth.",
 'blank': 'daydreaming, mind wandering far away: both eyes half-lidded with relaxed drooping upper eyelids, the large irises keep the same blue, the dark pupil and two soft highlights of image 1 and drift parallel toward the upper corner of the picture at the left side, eyebrows relaxed and slightly raised, a tiny slightly open mouth. Cute, dreamy and absent-minded.',
}
FMT = ("Edit reference image 1. Change only the facial expression (eyes, eyebrows, mouth, cheeks) to: {} "
       "She has exactly one pair of eyebrows: thin, soft pale blue like her hair, drawn over the bangs; the eyebrows from image 1 are gone and replaced by the new pair. Eyelashes and eye outlines keep the same dark violet line style and the irises keep the same blue. The mouth shows no row of teeth. "
       "Keep the head at exactly the same angle, size and position, and keep the hair, bangs, face outline, skin tone, the cyan pixel stickers on the cheek, clothes, colours, line style and green background exactly the same. Cute polished anime style.")
def b64(p):
    b = io.BytesIO(); Image.open(p).convert('RGB').save(b, 'PNG'); return base64.b64encode(b.getvalue()).decode()
def gen(k):
    prompt = FMT.format(EXPR[k]); tag = Q._queue()
    try:
        job = Q.call('POST', '/v1/images/jobs', {'prompt': prompt, 'size': '1024x1024', 'quality': 'high', 'count': 1, 'reference_images_base64': [b64('face.png')]})['id']; t = time.time()
        while time.time() - t < 900:
            time.sleep(10); st = Q.call('GET', f'/v1/images/jobs/{job}')
            if st.get('status') == 'succeeded':
                open(f'expr/{k}.png', 'wb').write(urllib.request.urlopen(st['images'][0]['url'], timeout=120).read())
                json.dump({'service': '.11 codex-image', 'job': job, 'prompt': prompt, 'refs': ['face.png']}, open(f'expr/{k}.json', 'w'), ensure_ascii=False, indent=1); print(k, 'ok', round(time.time() - t), flush=True); return
            if st.get('status') in ('failed', 'error'): print(k, 'FAILED', st.get('error'), flush=True); return
        print(k, '逾時', job, flush=True)
    finally: Q._done(tag)
if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    with ThreadPoolExecutor(6) as ex: list(ex.map(gen, sys.argv[1:] or EXPR))
