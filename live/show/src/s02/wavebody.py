import sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
P = ("Reference image 1 shows the character; keep the line art, shading and colours exactly as clean as in it. Draw one animation sheet of TWO frames side by side on flat solid pure chroma green #00FF00. "
     "Each frame is only her HEADLESS torso, for a layered puppet: no head, no face, no hair; show the neck with the choker and the complete hood behind it, the oversized hoodie with the ERROR badge, chain, pixel cat, strap with three cube tiles and pouch, and NO drawstring cords. "
     "She waves with the arm on the LEFT side of the image: sleeve going out sideways from the shoulder and forearm up, small open hand with five fingers, palm facing the camera, held well away to the side, clear of the hood and of where her hair would be, hand at about neck height. The other arm hangs as in the reference. "
     "The two frames are identical in torso, size and position; only difference: left frame the forearm leans outward, right frame it leans inward by about 25 degrees. No decorations, no dividing line.")
def gen(n):
    body = {"prompt": P, "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('base.png')]}
    tag = gen11._queue()
    try:
        job = gen11.call("POST", "/v1/images/jobs", body)["id"]
        while True:
            time.sleep(15); st = gen11.call("GET", f"/v1/images/jobs/{job}")
            if st.get("status") == "succeeded":
                open(f'pose/body2_{n}.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print(n, 'ok', flush=True); return
            if st.get("status") in ("failed", "error"): print(n, st.get("error"), flush=True); return
    finally:
        gen11._done(tag)
with ThreadPoolExecutor(2) as ex: list(ex.map(gen, [1, 2]))
