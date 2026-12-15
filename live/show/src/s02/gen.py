import sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/ct/glitch-music/mv/tools')
import gen11
NOTEETH = " The mouth has no row of teeth: inside it is only soft pink and darker red, like the cute anime style of this character."
SHAPES = {
 'a': "open for 'ah': a small rounded half-moon open mouth with a flat top edge, one tiny white fang at one upper corner, a pink tongue; its height less than the height of one eye." + NOTEETH,
 'i': "for 'ee': a small wide flat smiling open mouth, clearly wider than tall and only slightly open." + NOTEETH,
 'u': "for 'oo': a very small round pursed mouth, tiny." + NOTEETH,
 'e': "for 'eh': a small medium-open mouth, a little wider than tall, smaller than for 'ah'." + NOTEETH,
 'o': "for 'oh': a small round oval open mouth, clearly smaller than half the width of one eye." + NOTEETH,
 'half': None, 'blink': None, 'happy': None,
}
EYES = {'half': "both eyes half closed, upper eyelids lowered to the middle of the eyes, as in the middle of a blink",
        'blink': "both eyes fully closed, each eye one soft downward-curved lash line, as in a blink",
        'happy': "both eyes happily closed in laughing upward-arched curves ^ ^"}
def gen(k):
    what = f"Change only the eyes: {EYES[k]}." if k in EYES else f"Change only the mouth, at exactly the same position: {SHAPES[k]}"
    body = {"prompt": "Edit reference image 1. " + what + " Keep everything else exactly the same: same framing, same face, hair, colours, lighting and green background. Same anime line style.",
            "size": "1024x1024", "quality": "high", "count": 1, "reference_images_base64": [gen11.b64('face.png')]}
    tag = gen11._queue()
    try:
        job = gen11.call("POST", "/v1/images/jobs", body)["id"]
        while True:
            time.sleep(15); st = gen11.call("GET", f"/v1/images/jobs/{job}")
            if st.get("status") == "succeeded":
                open(f'{k}.png', 'wb').write(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read()); print(k, 'ok', flush=True); return
            if st.get("status") in ("failed", "error"): print(k, st.get("error"), flush=True); return
    finally:
        gen11._done(tag)
with ThreadPoolExecutor(3) as ex: list(ex.map(gen, SHAPES))
