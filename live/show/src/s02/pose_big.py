import sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
P = ("Edit reference image 1. Two changes only. First: remove the whole head (face, all hair, ahoge, both antennas), drawing the complete neck, choker and hood behind it. "
     "Second: the arm on the LEFT side of the image is now raised in a small cute wave: the upper arm stays close to her side, the elbow bent near the bottom of the chest, the forearm going up, "
     "and her small open hand with five fingers, palm facing the viewer, beside where her cheek was. It is the same one sleeve, continuous from the left shoulder, so that side has no hanging sleeve any more; "
     "the open hand is a proper anime-proportion hand, clearly large: from the wrist to the middle fingertip it is about three quarters of the height of her face (on this 1536x1024 canvas about 150 pixels tall, spanning roughly from y=535 to y=690), with the fingertips reaching about eye level. "
     "Keep the other arm, the hoodie front, badge, strap, pouch, size, position, framing, line art and colours exactly the same, on flat solid green #00FF00.")
def gen(n):
    body = {"prompt": P, "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('full_in.png')]}
    tag = gen11._queue()
    try:
        job = gen11.call("POST", "/v1/images/jobs", body)["id"]
        while True:
            time.sleep(15); st = gen11.call("GET", f"/v1/images/jobs/{job}")
            if st.get("status") == "succeeded":
                open(f'big{n}.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print(n, 'ok', flush=True); return
            if st.get("status") in ("failed", "error"): print(n, st.get("error"), flush=True); return
    finally:
        gen11._done(tag)
with ThreadPoolExecutor(2) as ex: list(ex.map(gen, [1, 2]))
