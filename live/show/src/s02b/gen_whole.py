"""整張身體（12-28 第三版）：每個動作從原姿勢圖重生「只拿掉頭」的整個上半身，帽T、肩膀、手臂、胸口同一張畫完，沒有接縫。
用法 python3 gen_whole.py wave_black peace_black …。左右一律寫畫面左右。"""
import os, sys
sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
import gen_arms as H
G, P, X, F = H.G, H.P, H.X, H.F; os.makedirs('whole', exist_ok=True)
for o, b in G.BODY.items():
    for p in H.SIDE:
        P[f'whole/{p}_{o}'] = ([H.src(p, o), b], f"Edit reference image 1, an anime girl {H.POSE[p]}. Remove only her head: the face, all of the hair, the ears, the antennas, the hair clips and any tears or sparkles around the head are on another layer and are gone. Everything else stays exactly in the same place, size, angle and drawing as in image 1, as one continuous painting: the hood lying on the shoulders with its shadow on the clothes, both shoulders, both sleeves with every fold, stripe and patch running on without a break, the elbow, the cuffs, the hands with exactly the same fingers and the same thumb position, the chest, the black badge, the cat print, the strap and the bag. "
            "What the head and the hair had covered is painted in the way reference image 2 shows it for the same clothes: the bare neck up to just under the chin, the choker, the inside of the hood behind the neck and the complete upper rim of the hood. A finger or a hand that lay over the face or the hair stays complete, with nothing behind it but the clothes or the green background. " + G.END)
# 自製手勢：衣服照 whole 底圖，手臂和手照已經認可的 arms/ 那一張（亞澤 12-28：手是好的，只修連接處）
KEEP = "Edit reference image 1, a headless clothing layer of an anime girl who faces the viewer. "
def join(side, old):
    return (f"Replace only {old} with {side} shown in reference image 2: the same hand with exactly the same gesture, fingers and thumb, the same cuff, the same forearm sleeve and the same bent elbow, in the same place, size and angle in the picture as in image 2. "
            "This arm grows naturally out of the clothes, as one continuous painting: the sleeve runs without a break from the shoulder seam under the hood down to the elbow and up to the cuff, stripes and patches continue across the upper arm, the folds gather at the armpit, the hood lies on top of the shoulder and casts the same soft shadow on it as in image 1. The upper arm stays below the hood. "
            "Everything else stays exactly in the same place, size and drawing as in image 1: neck, choker, hood, chest, badge, cat print, strap, bag" )
for o in G.BODY:
    for k, base, arm, side in (('one', 'wave', 'one', 'L'), ('talk', 'wave', 'talk', 'L'), ('okside', 'wave', 'okside', 'L'), ('thumb', 'wave', 'thumb', 'L'), ('present', 'wave', 'present', 'L'), ('oneR', 'ganba', 'one', 'R'), ('talkR', 'ganba', 'talk', 'R'), ('palms', 'cheer', 'palms', 'B'), ('whisper', 'think', 'whisper', 'R')):
        if side == 'B': t = join('the two raised arms', 'the two raised arms') + '. '
        else: w = 'left' if side == 'L' else 'right'; t = join(f'the raised arm at the {w} side', f'the raised arm at the {w} side of the picture') + ', and the other arm that hangs down. There is only one raised arm. '
        P[f'whole/{k}_{o}'] = ([F(f'whole/{base}_{o}.png'), F(f'arms/{arm}_{o}.png')], KEEP + t + G.END)
    # 合掌、拍手、等一下：原姿勢圖的身體畫在別的位置，換圖會跳；改用平常的身體當底，手照原姿勢圖
    for k, hands, where in (
        ('pray', 'both hands pressed flat together in prayer', 'The pressed hands stand upright exactly in the middle, close in front of the chest and of the black badge: hands and cuffs lie on top of the badge and hide its middle, and the parts of the badge that stay visible left and right of them are at exactly the same height as in image 1. The badge and the cat print are never moved down, shrunk or repeated. The fingertips end clearly below the choker. The cuffs are plain, without any gadget, watch or square on the wrists. Both elbows are low, at the lower left and lower right edge of the body near the bottom of the picture. '),
        ('clap', 'both hands clapping, palms together', 'The hands are exactly in the middle, close in front of the chest and of the black badge, fingers pointing up and a little to the right side of the picture: hands and cuffs lie on top of the badge and hide its middle, and the parts of the badge that stay visible are at exactly the same height as in image 1. The badge and the cat print are never moved, shrunk or repeated. The fingertips end clearly below the choker. The cuffs are plain. Both elbows are low, at the lower left and lower right edge of the body near the bottom of the picture. '),
        ('wait', 'the big open palm on the left side of the picture, pushed towards the viewer in a stop gesture', 'The hand is in the same place and size relative to the shoulders as in image 2, on the left side of the picture; the other sleeve hangs down exactly as in image 1. ')):
        P[f'whole/{k}_{o}'] = ([G.BODY[o], H.src(k, o)], KEEP + f"Reference image 2 shows the same girl in the same clothes doing a gesture: {hands}. Give the headless body of image 1 this gesture, with the same hands, fingers, thumbs, cuffs and bent sleeves as in image 2. " + where +
            "The arms grow naturally out of the clothes as one continuous painting: each raised sleeve runs without a break from the shoulder seam under the hood down to the elbow and up to the cuff, with the same stripes and patches and folds at the armpit, and the hood lies on top of the shoulders with its soft shadow. A raised arm replaces the hanging sleeve on its side. "
            "Everything that the arms do not cover stays exactly in the same place, size and drawing as in image 1: neck, choker, hood, both shoulders, chest, the badge with its blank black plate, cat print, strap, bag. Above the neck there is only the green background. " + G.END)
    # 說悄悄話：手臂跟「想一想」一樣，只有手不同
    P[f'whole/whisper_{o}'] = ([F(f'whole/think_{o}.png'), F(f'arms/whisper_{o}.png')], KEEP + "Change only the hand on the right side of the picture. The pointing finger becomes a flat open hand that shields a whisper: the four fingers are straight, close together and point up and slightly to the left, the thumb rests along the palm, drawn like the hand in reference image 2 (use image 2 only for the shape of the hand). The hand starts at the same cuff, in the same place and with the same size as the hand in image 1, and the fingertips reach a little higher than the fingertip in image 1. "
        "Everything else stays exactly in the same place, size and drawing as in image 1: this cuff, the whole sleeve with its stripes, the shoulder under the hood, the hood, neck, choker, chest, badge, cat print, strap, bag and the other sleeve. " + G.END)
if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as ex: list(ex.map(X.gen, ['whole/' + k for k in ARGS]))
