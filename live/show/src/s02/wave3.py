import sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
P = ("Reference image 1 is the original artwork of this girl; keep her identity, line art, shading and colours exactly as clean as in it. Draw one animation sheet of TWO frames side by side, left half and right half, on one flat solid pure chroma green #00FF00 background. "
     "Each frame is the same bust of her from the head to the chest: head with ahoge and both antennas, the oversized hoodie with the ERROR badge, strap with three cube tiles and choker, happy open smile, waving at the viewer with the hand on the RIGHT side of the image raised beside her face, palm facing the camera, five fingers, hand about two thirds of the face height. "
     "The two frames are identical in head, face, hair, body, size and height on the canvas; the only difference: in the left frame the forearm and hand lean outward away from her face, in the right frame they lean inward toward her face. No hearts, speech bubbles or decorations, no dividing line, leave green space between the two girls.")
def gen(n):
    body = {"prompt": P, "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('/home/ct/glitch-music/mv/art/raw/s02.png')]}
    tag = gen11._queue()
    try:
        job = gen11.call("POST", "/v1/images/jobs", body)["id"]
        while True:
            time.sleep(15); st = gen11.call("GET", f"/v1/images/jobs/{job}")
            if st.get("status") == "succeeded":
                open(f'pose/sheet2_{n}.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print(n, 'ok', flush=True); return
            if st.get("status") in ("failed", "error"): print(n, st.get("error"), flush=True); return
    finally:
        gen11._done(tag)
with ThreadPoolExecutor(2) as ex: list(ex.map(gen, [1, 2]))
