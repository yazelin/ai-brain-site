"""冬季限定（12-26 亞澤：不要灰，要白、毛茸茸）。產圖走 .11，做法同 s02x/gen.py。用法 python3 gen.py A B C"""
import importlib.util, os, sys
from concurrent.futures import ThreadPoolExecutor
s = importlib.util.spec_from_file_location('xg', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../s02x/gen.py')); X = importlib.util.module_from_spec(s); s.loader.exec_module(X)
SAME = ("The black badge with red ERROR letters, the pixel cat print, the diagonal dark strap with its pink and blue dice cubes and the black choker with cyan light stay the same and in the same places. "
        "The white stays clean, bright snow white; its soft shadows are pale icy blue with a hint of pink. Pose, face, expression, hair, hair clips and both antennas stay exactly as in image 1. "
        "Same character, same face, same hair colours, same line art and soft anime colouring, same size, same position, same framing, on a flat solid pure green #00FF00 background with clean edges. ")
KIND = {
 'A': "Winter limited edition of the same oversized hoodie: the whole garment is thick fluffy snow-white sherpa teddy fleece with a visible soft curly pile and a fuzzy outline, the sleeve stripes become pale icy-blue fleece bands, the hood lining becomes soft baby-pink plush, the drawstrings become white cords ending in fluffy white pom-poms, the scattered pixel patches on the sleeves become small icy-blue and pink pixel snowflakes. ",
 'B': "Winter limited edition of the same oversized hoodie: bright snow-white fabric, with very thick long fluffy white fur trim all around the hood edge framing her neck like a big soft cloud, fluffy white fur panels on the shoulders, the sleeve stripes become clear periwinkle-blue, the hood lining becomes icy-blue plush, the drawstrings end in big fluffy white pom-poms, the scattered pixel patches on the sleeves become small icy-blue and pink pixel snowflakes. ",
 'C': "Winter limited edition of the same oversized hoodie: the whole garment is long plush snow-white faux fur like a fluffy white arctic fox, very soft tufts along the outline of the hood, shoulders and sleeves, the sleeve stripes become soft lavender fur bands, the hood lining becomes lavender plush, the drawstrings end in fluffy white pom-poms, a few tiny icy-blue sparkles on the fur. ",
}
# 反相（12-26 亞澤）：原本淡藍的衣身變暗黑，原本深藍的條紋、帽裡、帽繩變白色刷毛
INV = ("Inverted-colour winter edition of the same oversized hoodie. Everything that is light lavender-blue fabric in image 1 (body, sleeves, outside of the hood, cuffs) becomes deep charcoal black fabric, almost pure black, with soft cool dark-navy highlights on the folds so the shape stays readable. "
       "Everything that is dark purple in image 1 (the sleeve stripes, the small square mark on the sleeve, the inside lining of the hood) becomes thick fluffy snow-white brushed fleece with a visible soft fuzzy pile and fuzzy edges that stand out slightly from the black fabric. A band of the white fluffy lining also shows along the hood opening. The drawstrings become white cords ending in small fluffy white pom-poms. "
       "The scattered pixel patches on the sleeves stay as pink and cyan glowing pixels. The pixel cat print stays white with pink and cyan and gets a white outline so it reads on black. ")
KIND['D'] = KIND['E'] = INV
for k, t in KIND.items(): X.P[k] = (['full_in.png'], 'Edit reference image 1. Change only her clothes. ' + t + (SAME.replace('The white stays clean, bright snow white; its soft shadows are pale icy blue with a hint of pink. ', 'The black stays neutral and dark, not purple; the white fleece stays clean bright snow white. ') if k in 'DE' else SAME))
NOSTR = {k: t.replace('the drawstrings become white cords ending in fluffy white pom-poms, ', '').replace('the drawstrings end in big fluffy white pom-poms, ', '').replace('the drawstrings end in fluffy white pom-poms, ', '').replace('The drawstrings become white cords ending in small fluffy white pom-poms. ', '') for k, t in KIND.items()}
for k, t in NOSTR.items():
    X.P['body_' + k] = (['layer_nostr.png', os.path.abspath(k + '.png')], "Edit reference image 1, a headless clothing layer without drawstrings. Repaint the hoodie in place so that it is the same winter hoodie as in reference image 2. " + t + "Unlike image 2, there are no drawstrings, no cords, no pom-poms and no eyelet holes: the chest beside the badge is plain fabric, as in image 1. "
        "The neck, choker, badge, strap, dice cubes, shape, folds and outline stay exactly in the same places as in image 1; the fluff may stick out a little past the outline. There is still no head and no hair. The white stays clean, bright snow white. "
        "Same line art and soft anime colouring, same size, same position, same framing, on a flat solid pure green #00FF00 background with clean edges. ")
X.P['pom'] = ([], "One single round fluffy snow-white fur pom-pom, seen from the front, anime cel-shaded illustration with soft clean line art and fine fur tufts all around its outline, shading in very pale icy blue at the bottom, bright white on top. It is centred and fills about 60 percent of the picture height. No cord, no string, no loop, no shadow, nothing else in the picture. Flat solid pure green #00FF00 background with clean edges.")
# 12 個姿勢（12-26 亞澤選黑底白刷毛＋白色長毛）：衣服照沒有帽繩的身體圖畫，帽繩與毛球由 lab.js 畫
POSES = ['arms', 'cheeks', 'cheer', 'cool', 'detective', 'head', 'hold', 'panic', 'peace', 'point', 'think', 'wait']
for tag, kd in (('black', 'D'), ('fox', 'C')):
    for q in POSES:
        arm = {'cheeks': "Both elbows are bent: each forearm in its thick sleeve rises in front of the chest from the bottom of the picture up to the cheek, clearly drawn on top of the hood and the chest exactly as in image 1, ending in a cuff at the wrist just below each hand. ",
               'peace': "She has exactly two arms: the arm at the left side of the picture hangs down, the arm at the right side is bent and raised with the V sign beside her eye, its elbow at the lower right. The chest beside the badge at the right side is plain hoodie fabric that continues straight into that one raised sleeve. ",
               'head': "Both arms are raised: the sleeves go up beside the head exactly as in image 1. ", 'arms': "Both arms are crossed in front of the chest exactly as in image 1, covering the cat print. "}.get(q, '')
        X.P[f'{q}_{tag}'] = ([f'pose/{q}.png', os.path.abspath(f'body_{kd}.png')], "Edit reference image 1. Repaint only her hoodie so that she wears exactly the hoodie shown in reference image 2 (image 2 is a clothing layer without a head). " + NOSTR[kd] +
            "The hoodie has no drawstrings at all: remove the two cords and their eyelets from image 1, the chest beside the badge is plain fabric with only its folds. Both sleeve cuffs at the wrists are thick fluffy snow-white fleece bands, the same on both arms. "
            + arm + "Her pose, both arms, both hands, every finger, anything she holds or wears on her head, her facial expression, eyes, eyebrows, mouth, hair, hair clips, antennas, choker, ERROR badge, pixel cat print, dark strap and dice cubes stay exactly as in image 1. "
            "Same line art and soft anime colouring, same size, same position, same framing, on a flat solid pure green #00FF00 background with clean edges. ")
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex: list(ex.map(X.gen, sys.argv[1:]))
