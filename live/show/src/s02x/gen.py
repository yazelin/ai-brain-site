"""聖誕造型產圖：走 .11 codex-image，共用 ~/.cache/cg_jobs 排隊。用法 python3 gen.py full|body|head …"""
import sys, time, urllib.request, json, base64, io, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
sys.path.insert(0, os.path.expanduser('~/octaink/art'))
import imgq as Q
SRC = os.path.expanduser('~/ai-brain-site/live/show/src/s02/')
def b64(p):
    b = io.BytesIO(); Image.open(p).convert('RGB').save(b, 'PNG'); return base64.b64encode(b.getvalue()).decode()
OUTFIT = ("Christmas version of the same oversized hoodie: the lavender fabric becomes warm Christmas red, the dark purple stripes become deep wine red, "
          "fluffy white fur trim along the hood edge, the drawstrings end in small white pom-poms, the scattered pixel patches on the sleeves become small white and icy-blue pixel snowflakes. "
          "The black badge with red ERROR letters, the white pixel cat print, the diagonal dark strap with its pink and blue dice cubes and the black choker with cyan light stay the same and in the same places. ")
HAT = ("She wears a small soft red Santa hat with a fluffy white fur brim and a white pom-pom, sitting tilted on the top of her head toward the right side of the picture, between the two antennas. "
       "Both antennas stay fully visible in the same place, the ahoge curls out in front of the hat brim in the same place, the bangs and the two purple hair clips stay visible. "
       "A thin string of tiny warm gold and pink fairy lights is wound around the lower stem of each antenna. ")
KEEP = "Same character, same face, same hair colours, same line art and soft anime colouring, same size, same position, same framing, on a flat solid pure green #00FF00 background with clean edges. All decorations are red, white, gold, pink or icy blue. "
P = {
 'full': (['full_in.png'], "Edit reference image 1. Change only her clothes and add a hat. " + OUTFIT + HAT + "Pose and expression stay exactly as in image 1. " + KEEP),
 'body': (['layer_nostr.png', 'X/full.png'], "Edit reference image 1, a headless clothing layer without drawstrings. Repaint the hoodie in place so that it is the same Christmas hoodie as in reference image 2. " + OUTFIT.replace("the drawstrings end in small white pom-poms, ", "") + "Unlike image 2, there are no drawstrings: the chest is plain red fabric beside the badge, as in image 1. The neck, choker, shape, folds and outline stay exactly as in image 1, and there is still no head and no hair. " + KEEP),
 'head': (['layer_head.png', 'X/full.png'], "Edit reference image 1, a head-only layer. Add the same Santa hat and antenna fairy lights as in reference image 2. " + HAT + "The face, eyes, mouth and hair stay exactly as in image 1, and there is still no neck and no clothing. " + KEEP),
}
POSES = {'cheer': '', 'peace': '', 'head': '',
         'hold': 'Replace the glowing cube in her hands with a small wrapped Christmas gift box, white paper with a red ribbon bow, held in both hands at the same place; remove the glow on her face. '}
for k, extra in POSES.items():
    P['pose_' + k] = ([f'pose/{k}.png', 'X/full.png'], "Edit reference image 1. Dress her in the same Christmas hoodie, Santa hat and antenna fairy lights as in reference image 2. " + OUTFIT + HAT + extra + "Her pose, both arms, hands, fingers, facial expression, eyes and mouth stay exactly as in image 1. " + KEEP)
P['pose_pray'] = (['pose/hold.png', 'X/full.png'], "Edit reference image 1. Dress her in the same Christmas hoodie, Santa hat and antenna fairy lights as in reference image 2. " + OUTFIT + HAT + "Remove the glowing cube and its glow. Both her hands are pressed together palm to palm in front of her chest, fingers pointing up, in a cute pleading 'please, I beg you' gesture, five fingers on each hand, below her chin and not covering her face. Pleading expression: big round shiny upturned eyes, slightly raised worried eyebrows, small closed wavy mouth, light blush. Head, hair, antennas, shoulders and framing stay in the same place as in image 1. " + KEEP)
# 帽子當機時頭上會變成的東西：都從沒戴帽子的頭部層改，臉跟頭髮不動
GAG = {'chicken': 'a whole golden-brown roast Christmas chicken sitting on top of her head like a hat, drumsticks sticking up with little white paper frills, glossy and plump',
       'tree': 'a small bushy blue-teal Christmas tree growing from the top of her head, with red, gold and pink baubles and a big gold star on its tip, dusted with white snow; the tree is icy blue-teal, never green',
       'fedora': 'the camel-tan gentleman fedora hat with a dark band from reference image 2, slightly too big for her, tilted on her head',
       'missing': "a Santa hat whose texture failed to load: the same hat shape but covered entirely in a flat magenta and black checkerboard, with a few loose square pixels floating off its edge"}
for k, what in GAG.items():
    P['head_' + k] = (['layer_head.png'] + (['X/hole_idle_in.png'] if k == 'fedora' else []), f"Edit reference image 1, a head-only layer. Add {what}. It sits between the two antennas, on top of the hair and above the bangs, about as wide as the space between the antennas and no taller than one third of her head height. Both antennas stay fully visible in the same place, the ahoge curls out in front of it, the bangs and hair clips stay visible. "
                      "A thin string of tiny warm gold and pink fairy lights is wound around the lower stem of each antenna. The face, eyes, mouth and hair stay exactly as in image 1, no neck and no clothing. Same line art and soft anime colouring, same size, same position, same framing, on a flat solid pure green #00FF00 background with clean edges.")
for k in ('hole_idle', 'hole_hungry'):
    P[k] = ([f'X/{k}_in.png'], "Edit reference image 1. Add only one thing: a cosy chunky-knit red scarf with white stripes and white fringe wrapped around his neck, one end hanging down his chest. Everything else stays exactly as in image 1: face, eyes, hat, suit, every tentacle leg with the same number, shape and position, same pose, size, framing, line art and colours, on the flat solid pure green #00FF00 background with clean edges.")
# GNN 新聞台（亞澤 12-23）：坐主播台穿主播裝、不拿麥克風；連線現場穿記者裝、拿麥克風。只換身體，頭沿用聖誕帽那顆
NEWS_KEEP = ("Remove the hood, the hoodie, the chest badge, the cat print, the diagonal strap and the dice cubes completely. The bare neck and the black choker with the cyan light stay exactly in the same place and size as in image 1. "
             "The shoulders and both upper arms keep the same width, slope and outline position as in image 1, and the clothing is cut off by the bottom edge of the picture in the same way. There is still no head and no hair. "
             "Same line art and soft anime colouring as image 2, same framing, on a flat solid pure green #00FF00 background with clean edges. No text, no letters, no logos anywhere. No green on the clothes. ")
for k in ('body_anchor', 'body_anchor_b'):
    P[k] = (['layer_nostr.png', 'X/full.png'], "Edit reference image 1, a headless clothing layer of an anime girl seen from the front. Replace the hoodie with a TV news anchor outfit: a neat tailored navy blue blazer with crisp notched lapels and thin gold piping, a white collared blouse, a neat red ribbon bow tie at the collar just below the choker, and a tiny icy-blue snowflake pin on the lapel at the right side of the picture. Both arms hang down naturally, no hands visible, nothing held. " + NEWS_KEEP)
for k in ('body_reporter', 'body_reporter_b'):
    P[k] = (['layer_nostr.png', 'X/full.png'], "Edit reference image 1, a headless clothing layer of an anime girl seen from the front. Replace the hoodie with a field reporter outfit: a khaki beige multi-pocket press vest worn over a white collared shirt with sleeves, and a red lanyard with a blank white press card hanging on the chest. "
            "The arm at the left side of the picture is bent and its hand comes up in front of the chest, holding a black handheld microphone upright with a natural closed grip, exactly one hand with four fingers and a thumb wrapped around the handle. The round foam top of the microphone is just below the chin, at the height of the choker and a little to the left of the neck, and does not cover the neck. Around the microphone neck is a plain blank red cube-shaped microphone flag whose flat square front faces the viewer. The other arm hangs down, no other hand visible. " + NEWS_KEEP)
def gen(k):
    refs, prompt = P[k]
    refs = [r[2:] if r.startswith('X/') else r if r.startswith('/') else SRC + r for r in refs]   # 絕對路徑照用（冬裝 s02w 用）
    tag = Q._queue()
    try:
        job = Q.call('POST', '/v1/images/jobs', {'prompt': prompt, 'size': '1024x1536' if k.startswith('hole') else '1536x1024', 'quality': 'high', 'count': 1, **({'reference_images_base64': [b64(r) for r in refs]} if refs else {})})['id']
        t = time.time()
        while time.time() - t < 900:
            time.sleep(8); st = Q.call('GET', f'/v1/images/jobs/{job}')
            if st.get('status') == 'succeeded':
                open(f'{k}.png', 'wb').write(urllib.request.urlopen(st['images'][0]['url'], timeout=120).read())
                json.dump({'service': '.11 codex-image', 'job': job, 'prompt': prompt, 'refs': [os.path.basename(r) for r in refs]}, open(f'{k}.json', 'w'), ensure_ascii=False, indent=1)
                print(k, 'ok', round(time.time() - t), 's', flush=True); return
            if st.get('status') in ('failed', 'error'): print(k, 'FAILED', st.get('error'), flush=True); return
        print(k, '逾時', job)
    finally: Q._done(tag)
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex: list(ex.map(gen, sys.argv[1:]))
