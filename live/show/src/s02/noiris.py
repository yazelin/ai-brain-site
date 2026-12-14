import sys, time, urllib.request
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
body = {"prompt": "Edit reference image 1. Remove both irises and pupils and their highlights, so each eye shows only the plain white of the eye with a soft shadow just under the upper eyelid. Keep the eyelids, lashes, eye shape and everything else exactly the same: same framing, face, hair, mouth, colours and green background.",
        "size": "1024x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('face.png')]}
tag = gen11._queue()
try:
    job = gen11.call("POST", "/v1/images/jobs", body)["id"]
    while True:
        time.sleep(15); st = gen11.call("GET", f"/v1/images/jobs/{job}")
        if st.get("status") == "succeeded":
            open('noiris.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print('ok'); break
        if st.get("status") in ("failed", "error"): print(st.get("error")); sys.exit(2)
finally:
    gen11._done(tag)
