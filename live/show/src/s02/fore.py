import sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
P = ("Reference image 1 shows the character. Draw ONLY one foreground puppet layer to be placed on top of this exact picture: her raised forearm with the oversized lavender hoodie sleeve (dark purple stripes, ribbed purple cuff with cyan square button) and her small open waving hand, palm facing the viewer, five fingers. "
     "Same canvas and scale as reference image 1. The forearm is on the RIGHT side of the picture, exactly where her right-hand-side sleeve is now: the thick sleeve rises from the bottom edge of the canvas, near that sleeve, and goes up; the hand ends up beside her cheek, a little to the outside of her hair; hand height about two thirds of her face height. "
     "The sleeve is wide and puffy, wide enough to cover the hanging sleeve behind it, and it is cut off by the bottom edge of the canvas. Everything else is flat solid pure chroma green #00FF00: no girl, no head, no body, only this one arm.")
def gen(n):
    body = {"prompt": P, "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('base.png')]}
    tag = gen11._queue()
    try:
        job = gen11.call("POST", "/v1/images/jobs", body)["id"]
        while True:
            time.sleep(15); st = gen11.call("GET", f"/v1/images/jobs/{job}")
            if st.get("status") == "succeeded":
                open(f'pose/fore{n}.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print(n, 'ok', flush=True); return
            if st.get("status") in ("failed", "error"): print(n, st.get("error"), flush=True); return
    finally:
        gen11._done(tag)
with ThreadPoolExecutor(2) as ex: list(ex.map(gen, [1, 2]))
