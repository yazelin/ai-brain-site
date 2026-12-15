import sys, time, urllib.request, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/home/ct/glitch-music/mv/tools'); import gen11
P = """Repaint image 1 with a warmer, cozier evening light. Change ONLY lighting and colour. Every object, furniture piece, lamp, string light bulb, plush toy, robot, cable and pipe stays exactly where it is in image 1, with the same shape, size and outline, same camera angle and composition, pixel-aligned with image 1. Same anime background painting style.
MOOD: a snug early evening at home. Golden-orange sunset outside the window, warm amber light from the string lights, desk lamp, moon lamp, cat lamp and cube lantern filling the room, soft honey-toned wood, cream bedding and rug, warm brown shadows. The purple and cyan neon accents become faint and subtle. Gentle, comfortable, homey. No people, no characters, no text."""
body = {"prompt": P, "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('room-neon.png')]}
job = gen11.call("POST", "/v1/images/jobs", body)["id"]; print('job', job, flush=True); t0 = time.time()
while time.time() - t0 < 900:
    st = gen11.call("GET", f"/v1/images/jobs/{job}")
    if st.get("images"):
        open('room-warm.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print('ok'); break
    if st.get("status") in ("failed", "error"): print('failed', str(st.get("error"))[:300]); sys.exit(1)
    time.sleep(10)
