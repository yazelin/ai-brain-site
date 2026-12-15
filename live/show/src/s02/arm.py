import sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
P = ("Reference image 1 shows the character. Draw ONLY one separate layer for her: her raised waving arm, exactly in her art style, line art, colours and scale. "
     "It is the oversized pale lavender hoodie sleeve with dark-purple stripe bands and the ribbed purple cuff with the glowing cyan square button, and her small open hand with five fingers, palm facing the viewer, fingers slightly spread, cute. "
     "Placement on the same 1536x1024 canvas as reference image 1: the open hand is at the left of her face, centred near x=400 y=600, about as tall as one third of her face width plus fingers; "
     "the sleeve goes from the wrist down and slightly to the right and continues off the bottom edge of the canvas near x=500. "
     "Everything else on the canvas is flat solid pure chroma green #00FF00: the girl herself is absent, only the arm.")
def gen(n):
    body = {"prompt": P, "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('full_in.png')]}
    tag = gen11._queue()
    try:
        job = gen11.call("POST", "/v1/images/jobs", body)["id"]
        while True:
            time.sleep(15); st = gen11.call("GET", f"/v1/images/jobs/{job}")
            if st.get("status") == "succeeded":
                open(f'arm{n}.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print(n, 'ok', flush=True); return
            if st.get("status") in ("failed", "error"): print(n, st.get("error"), flush=True); return
    finally:
        gen11._done(tag)
with ThreadPoolExecutor(2) as ex: list(ex.map(gen, [1, 2]))
