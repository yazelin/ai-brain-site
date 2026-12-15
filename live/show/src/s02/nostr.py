import sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
P = ("Edit reference image 1. Only one change: remove the two dark purple drawstring cords that hang from the hoodie, including their round eyelets and their tips, and paint the hoodie fabric that was behind them "
     "with the same pale lavender colour, soft shading and fold lines as the fabric around. Keep everything else exactly identical: framing, size, position, strap, cubes, badge, chain, cat print, pouch, line art, colours, flat solid green #00FF00 background.")
def gen(n):
    body = {"prompt": P, "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('layer_body.png')]}
    tag = gen11._queue()
    try:
        job = gen11.call("POST", "/v1/images/jobs", body)["id"]
        while True:
            time.sleep(15); st = gen11.call("GET", f"/v1/images/jobs/{job}")
            if st.get("status") == "succeeded":
                open(f'layer_nostr{n}.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print(n, 'ok', flush=True); return
            if st.get("status") in ("failed", "error"): print(n, st.get("error"), flush=True); return
    finally:
        gen11._done(tag)
with ThreadPoolExecutor(2) as ex: list(ex.map(gen, [1, 2]))
