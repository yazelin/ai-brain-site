import sys, time, urllib.request, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
exec(open('mk_pad.py').read())
c = pad(base)                                   # 1672 x 1061（含補好的呆毛）
top = int(round(1672 / 1.5)) - c.shape[0]
cv2.imwrite('full_in.png', cv2.resize(np.vstack([np.full((top, 1672, 3), c[5, 100], np.uint8), c]), (1536, 1024), interpolation=cv2.INTER_AREA))
KEEP = " Keep everything that remains exactly as it is, pixel for pixel: same size, same position, same framing, same line art and colours, flat solid green #00FF00 background."
P = {'body': "Edit reference image 1. Remove the whole head: face, all hair, ahoge and both cat-ear antennas. Keep the neck, the choker and the hoodie with everything on it. Draw the parts that were hidden behind the hair completely: the whole neck up to where the chin was, and the full hood and shoulders behind." + KEEP,
     'head': "Edit reference image 1. Keep only the head: the face down to the chin, all of the hair including the side and back locks, the ahoge and both cat-ear antennas. Remove the neck, choker, hoodie, strap and everything else below, replacing it with green; where the hair was in front of the hoodie, keep the hair locks complete." + KEEP}
def gen(k):
    body = {"prompt": P[k], "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('full_in.png')]}
    tag = gen11._queue()
    try:
        job = gen11.call("POST", "/v1/images/jobs", body)["id"]
        while True:
            time.sleep(15); st = gen11.call("GET", f"/v1/images/jobs/{job}")
            if st.get("status") == "succeeded":
                open(f'layer_{k}.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print(k, 'ok', flush=True); return
            if st.get("status") in ("failed", "error"): print(k, st.get("error"), flush=True); return
    finally:
        gen11._done(tag)
with ThreadPoolExecutor(2) as ex: list(ex.map(gen, P))
