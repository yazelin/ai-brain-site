import sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
EXPR = {
 'shy': "shy and embarrassed: strong rosy blush with small diagonal blush lines on both cheeks, eyes looking down to the side, small wavy bashful mouth, eyebrows tilted up.",
 'surprise': "very surprised: eyes wide open with small irises, eyebrows raised high, small round open mouth.",
 'dizzy': "dazed and crashed: both eyes drawn as cute anime spiral swirls, wobbly wavy mouth.",
 'pout': "sulking: puffed round cheeks, small pursed pouting mouth, slightly lowered eyebrows, eyes looking sideways.",
 'cry': "about to cry: large watery trembling eyes with big highlights and tear drops at the corners, eyebrows tilted up, small trembling frown.",
 'angry': "cute angry: eyebrows sharply slanted down, narrowed determined eyes, small open shouting mouth with one tiny fang.",
 'smug': "smug and proud: half-lidded eyes, one eyebrow raised, crooked confident cat-like grin with one tiny fang.",
 'star': "excited: both eyes shining with big yellow star highlights, eyebrows raised, wide happy open smile.",
 'flat': "speechless deadpan: eyes as two flat half-lidded lines with small irises staring straight, mouth a short straight line.",
 'wink': "playful wink: her left eye (on the right side of the image) closed in a happy arc, the other eye open, tongue slightly out at the corner of the smile.",
 'sleepy': "sleepy: eyelids heavy and nearly closed, relaxed eyebrows, tiny yawning mouth.",
 'shock': "electrocuted: eyes completely blank white circles with no irises, mouth a jagged zigzag open shape, comic manga style.",
}
def gen(k):
    body = {"prompt": "Edit reference image 1. Change only the facial expression (eyes, eyebrows, mouth, cheeks) to: " + EXPR[k] + " The mouth has no row of teeth. Keep the head at exactly the same angle, size and position, and keep the hair, face outline, face stickers, clothes, colours, line style and green background exactly the same.",
            "size": "1024x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('face.png')]}
    tag = gen11._queue()
    try:
        job = gen11.call("POST", "/v1/images/jobs", body)["id"]
        while True:
            time.sleep(15); st = gen11.call("GET", f"/v1/images/jobs/{job}")
            if st.get("status") == "succeeded":
                open(f'expr/{k}.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print(k, 'ok', flush=True); return
            if st.get("status") in ("failed", "error"): print(k, st.get("error"), flush=True); return
    finally:
        gen11._done(tag)
with ThreadPoolExecutor(3) as ex: list(ex.map(gen, EXPR))
import subprocess, os
names = [k for k in EXPR if os.path.exists(f'expr/{k}.png')]
from PIL import Image, ImageDraw
sheet = Image.new('RGB', (1600, 400 * ((len(names) + 3) // 4)), 'white'); d = ImageDraw.Draw(sheet)
for i, k in enumerate(names):
    sheet.paste(Image.open(f'expr/{k}.png').convert('RGB').resize((400, 400)), (i % 4 * 400, i // 4 * 400))
    d.rectangle([i % 4 * 400, i // 4 * 400, i % 4 * 400 + 90, i // 4 * 400 + 16], fill='black'); d.text((i % 4 * 400 + 4, i // 4 * 400 + 3), k, fill='white')
sheet.save('expr/sheet.png'); print('sheet', len(names))
