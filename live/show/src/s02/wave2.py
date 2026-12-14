import sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
POSE = {
 'waveA': "one hand raised beside her face waving at the viewer, open palm facing the camera, fingers spread, hand and forearm tilted slightly outward away from her face, happy open smile.",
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
gen('waveA')
# 第二格：只把手和前臂往臉的方向斜
POSE['waveB'] = "keep everything identical and only tilt the raised forearm and open hand toward her face by about 20 degrees around the elbow, as the second frame of a two-frame wave."
_b64 = gen11.b64
gen11.b64 = lambda p: _b64('pose/waveA.png')
gen('waveB')
