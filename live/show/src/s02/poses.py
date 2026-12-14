import sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
POSE = {
 'think': "one hand raised with index finger touching her chin, eyes looking up, thinking.",
 'point': "one arm stretched toward the viewer, index finger pointing straight at the camera, confident grin.",
 'cheeks': "both hands cupping her own cheeks, strong blush, happy shy eyes.",
 'peace': "one hand beside her face making a V peace sign, playful wink.",
 'head': "both hands holding her head, eyes squeezed shut > <, panicking, mouth wide open.",
 'detective': "wearing a plaid deerstalker detective hat, holding a magnifying glass up to one eye so that eye looks enlarged, smug smile.",
 'arms': "both arms crossed over her chest, eyes half-lidded and unimpressed.",
 'cheer': "both fists raised beside her face, cheering, sparkling eyes, big open smile.",
}
def gen(k):
    body = {"prompt": "Edit reference image 1. Change the pose and expression to: " + POSE[k] + " Draw natural small anime hands of correct proportion (palm about two thirds of the face height), five fingers, with both arms connected correctly from the shoulders inside the same oversized hoodie sleeves. Keep the same character, same head size and position, same framing as a bust, same hoodie, ERROR badge, strap, choker, antennas, ahoge, hair clips, face stickers, line style and colouring, on flat solid pure green #00FF00.",
            "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('full_in.png')]}
    tag = gen11._queue()
    try:
        job = gen11.call("POST", "/v1/images/jobs", body)["id"]
        while True:
            time.sleep(15); st = gen11.call("GET", f"/v1/images/jobs/{job}")
            if st.get("status") == "succeeded":
                open(f'pose/{k}.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print(k, 'ok', flush=True); return
            if st.get("status") in ("failed", "error"): print(k, st.get("error"), flush=True); return
    finally:
        gen11._done(tag)
with ThreadPoolExecutor(3) as ex: list(ex.map(gen, POSE))
import os
from PIL import Image, ImageDraw
names = [k for k in POSE if os.path.exists(f'pose/{k}.png')]
sheet = Image.new('RGB', (1600, 370 * ((len(names) + 3) // 4)), 'white'); d = ImageDraw.Draw(sheet)
for i, k in enumerate(names):
    im = Image.open(f'pose/{k}.png').convert('RGB').resize((1536, 1024)).crop((368, 0, 1168, 740)).resize((400, 370))
    x, y = i % 4 * 400, i // 4 * 370; sheet.paste(im, (x, y)); d.rectangle([x, y, x + 90, y + 16], fill='black'); d.text((x + 4, y + 3), k, fill='white')
sheet.save('pose/sheet.png'); print('sheet', len(names))
