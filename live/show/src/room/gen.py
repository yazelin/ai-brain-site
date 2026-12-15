import sys, json, time, urllib.request, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/home/ct/glitch-music/mv/tools'); import gen11
from PIL import Image
Image.open('old.webp').convert('RGB').save('old.png')
s = Image.open('../../studio.webp').convert('RGBA'); d = Image.new('RGBA', s.size, (40, 36, 80, 255)); d.alpha_composite(s); d.convert('RGB').save('deco.png')
PROMPT = """Image 1 is Glitch's bedroom (the room to keep). Image 2 is her livestream room (source of decorations and warmth).
Repaint image 1 as her livestream room. Keep image 1's room layout, camera angle, anime background painting style, exposed ceiling pipes, concrete wall, server racks, robot figures on the shelf, sticky notes, the window with the city skyline and curtains on the right, the bed, and the wooden desk with keyboard and mouse.
Add the cozy decorations from image 2: warm string fairy lights along the top, the crescent moon lamp, the glowing cat lamp, the pink cat-ear headphones on a stand, the three plush toys (cat, rabbit, penguin), the cube lantern, trailing potted plants, the round fluffy rug, the star cushion, soft neon accent lines.
The floating holographic screen is switched off and absent: the wall above the desk is a plain calm dark concrete area, free of screens, frames, posters and shelves, covering the middle-left of the picture. On the desk sits one small round hologram projector puck glowing soft cyan, centred under that empty wall.
Wide view, keep important things away from the very top and bottom edges. No people, no characters, no text."""
body = {"prompt": PROMPT, "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('old.png'), gen11.b64('deco.png')]}
job = gen11.call("POST", "/v1/images/jobs", body)["id"]; print('job', job, flush=True); t0 = time.time()
while time.time() - t0 < 900:
    st = gen11.call("GET", f"/v1/images/jobs/{job}")
    if st.get("images"):
        open('room.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print('ok'); break
    if st.get("status") in ("failed", "error"): print('failed', str(st.get("error"))[:300]); sys.exit(1)
    time.sleep(10)
