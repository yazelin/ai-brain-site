import sys, time, urllib.request, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/home/ct/glitch-music/mv/tools'); import gen11
P = """A background illustration for a ghost story visual novel, in the same anime background painting style as image 1. Scene: a long corridor in an old high-rise building at midnight, exposed pipes on the ceiling, peeling concrete walls, a row of closed apartment doors, one door at the far end slightly open with darkness behind it, a single weak flickering ceiling lamp casting a greenish pool of light, deep shadows. Quiet, uneasy atmosphere, suitable for all ages, no blood. No people, no characters, no ghost, no text."""
body = {"prompt": P, "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('room-night.png')]}
job = gen11.call("POST", "/v1/images/jobs", body)["id"]; print('job', job, flush=True); t0 = time.time()
while time.time() - t0 < 900:
    st = gen11.call("GET", f"/v1/images/jobs/{job}")
    if st.get("images"):
        open('ghost.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print('ok'); break
    if st.get("status") in ("failed", "error"): print('failed', str(st.get("error"))[:300]); sys.exit(1)
    time.sleep(10)
