import sys, time, urllib.request, os
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/home/ct/glitch-music/mv/tools'); import gen11
from PIL import Image
for k in ('day', 'night'): Image.open(f'wallpaper-{k}.webp').convert('RGB').save(f'ref-{k}.png')
KEEP = """Repaint image 1 at a different time of day. Change ONLY the lighting and the sky outside the window. Every object, furniture piece, lamp, string light bulb, plush toy, robot, cable and pipe stays exactly where it is in image 1, with the same shape, size and outline, same camera angle, same composition, pixel-aligned with image 1. Same anime background painting style. Image 2 shows the same bedroom at that time of day: use it only as a reference for light and colour. No people, no characters, no text."""
T = {'day': "TIME: bright morning. Blue sky with white clouds and a daylight city outside the window, sunlight falling into the room, clear fresh colours, the desk lamp, string lights, moon lamp, cat lamp and cube lantern are switched off.",
     'night': "TIME: deep midnight. Dark navy starry sky and a sleeping city with few lit windows. All room lamps and string lights are switched off; the room is dark, lit only by faint blue moonlight from the window and tiny indicator LEDs on the server racks. Shapes remain readable."}
def one(k):
    body = {"prompt": KEEP + "\n" + T[k], "size": "1536x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('room.png'), gen11.b64(f'ref-{k}.png')]}
    job = gen11.call("POST", "/v1/images/jobs", body)["id"]; print(k, 'job', job, flush=True); t0 = time.time()
    while time.time() - t0 < 900:
        st = gen11.call("GET", f"/v1/images/jobs/{job}")
        if st.get("images"):
            open(f'room-{k}.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print(k, 'ok', flush=True); return
        if st.get("status") in ("failed", "error"): print(k, 'failed', str(st.get("error"))[:300]); return
        time.sleep(10)
list(ThreadPoolExecutor(2).map(one, T))
