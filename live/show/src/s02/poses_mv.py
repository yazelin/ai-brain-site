"""MV 裡有、試玩台沒有的四個姿勢。圖 1＝試玩台的分層角色底圖，圖 2＝MV 的那一格（只參考姿勢與表情）。"""
import sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
POSE = {
 'cool': "a playful wink (one eye closed) with a big toothy grin, one hand proudly pointing with its index finger down at the red ERROR badge on her own chest, the other hand on her hip.",
 'panic': "a forced, awkward little smile hiding her panic, a sweat drop on her cheek, eyes slightly wavering, both hands fidgeting and clasped together low in front of her stomach, shoulders drawn up.",
 'wait': "one hand stretched forward toward the viewer with the open palm facing the camera in a 'wait a moment' gesture (moderate foreshortening, the palm not covering her face), eyes open, small flustered smile.",
 'hold': "both hands cupped together in front of her chest holding a small softly glowing cube of light, eyes gently closed or looking down at it, warm happy smile, a faint warm glow on her face.",
}
def gen(k):
    body = {"prompt": "Edit reference image 1. Change only the pose and facial expression to: " + POSE[k] + " Reference image 2 shows the intended pose and mood; take only the gesture and expression from it, not its background or framing. Draw natural small anime hands of correct proportion (palm about two thirds of the face height), five fingers, both arms connected correctly from the shoulders inside the same oversized hoodie sleeves. Keep the exact character of image 1: same head size and position, same bust framing, same hoodie, ERROR badge, strap, choker, antennas, ahoge, hair clips, face stickers, line style and colouring, on flat solid pure green #00FF00.",
            "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('full_in.png'), gen11.b64(f'mvref/{k}.png')]}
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
with ThreadPoolExecutor(3) as ex: list(ex.map(gen, sys.argv[1:] or POSE))
from PIL import Image
import os
s = Image.new('RGB', (1600, 370), 'white')
for i, k in enumerate(POSE):
    if os.path.exists(f'pose/{k}.png'): s.paste(Image.open(f'pose/{k}.png').convert('RGB').resize((1536, 1024)).crop((368, 0, 1168, 740)).resize((400, 370)), (i * 400, 0))
s.save('/home/ct/.claude/jobs/b9331e0e/tmp/posemv.jpg')
