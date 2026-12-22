"""MV「其實裡面全是小小的慌張」那一段的小分身：六隻慌張大叫的小格莉奇，綠底一張圖。"""
import sys, time, urllib.request
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
P = ("Reference image 1 is a music video frame: tiny panicking chibi versions of the girl float around her. Draw ONLY those tiny chibis, redrawn large and clean as a sprite sheet: six separate full-body chibi versions in a grid of 3 columns and 2 rows, evenly spaced with wide empty gaps, none touching. "
     "Each has the same chibi design, hair, antennas, hoodie, skirt and colours as the tiny ones in image 1 (match reference image 2 for character details), the > < squeezed-shut eyes and wide open shouting mouth, each with a different flailing panic pose: arms waving up, arms spread while kicking legs, hands on head, running, tumbling, both fists shaking. "
     "No large central girl, no text, no background objects, flat solid pure green #00FF00, clean anime sticker line art with a thin white outline.")
body = {"prompt": P, "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('mvref/minis.png'), gen11.b64('full_in.png')]}
tag = gen11._queue()
try:
    job = gen11.call("POST", "/v1/images/jobs", body)["id"]
    while True:
        time.sleep(12); st = gen11.call("GET", f"/v1/images/jobs/{job}")
        if st.get("status") == "succeeded":
            open('minis.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print('ok'); break
        if st.get("status") in ("failed", "error"): print(st.get("error")); sys.exit(1)
finally:
    gen11._done(tag)
