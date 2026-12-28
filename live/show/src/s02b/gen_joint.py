"""關節分件（12-28 第五版，照 Live2D 的拆法）：身體連上臂一張、小手臂含空袖口一張、手含長手腕一張。都從 whole/ 已完成的整張圖重生，位置不變。
疊法由下到上：身體＋上臂 → 頭 → 袖口內側 → 手（用袖口當遮罩）→ 小手臂與袖口前緣。小手臂繞手肘轉，手繞手腕轉。
用法 python3 gen_joint.py bodyL_black foreL_black hand_wave_black …。左右一律寫畫面左右。"""
import os, sys
sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
import gen as G
P, X = G.P, G.X; os.makedirs('joint', exist_ok=True); F = lambda n: os.path.abspath(n)
BASE = {'L': 'wave', 'R': 'ganba', 'B': 'cheer'}
WHO = {'L': 'the raised arm at the left side of the picture', 'R': 'the raised arm at the right side of the picture', 'B': 'each of the two raised arms'}
HANDS = {'wave': 'L', 'talk': 'L', 'one': 'L', 'thumb': 'L', 'okside': 'L', 'present': 'L', 'ganba': 'R', 'peace': 'R', 'point': 'R', 'wipe': 'R', 'think': 'R', 'whisper': 'R'}
for o in G.BODY:
    for s, b in BASE.items():
        P[f'joint/body{s}_{o}'] = ([F(f'whole/{b}_{o}.png')], f"Edit reference image 1, a headless clothing layer for a 2D puppet. For {WHO[s]}, the forearm sleeve, the cuff and the hand are on another layer: they are gone. What stays of this arm is only the upper arm sleeve, from the shoulder under the hood down to the elbow, exactly where it is in image 1. "
            "The part of the upper arm and of the elbow that the forearm had covered is painted too: a complete sleeve with a smooth, round, closed elbow at its lower end near the bottom edge of the picture, with the same fabric, bands, folds and outline. Where the forearm, cuff and hand were beyond the upper arm, there is only green background. "
            "Everything else stays exactly in the same place, size and drawing as in image 1: neck, choker, hood, both shoulders, chest, badge, cat print, strap, bag" + ("" if s == 'B' else ", and the other sleeve that hangs down") + ". " + G.END)
    # 手臂後面的底圖：手臂保持原圖一整片去彎，這張只在手臂移開時露出來
    for s in 'LR':
        for v in 'ab':
            P[f'joint/back{s}_{o}_{v}'] = ([F(f'whole/{BASE[s]}_{o}.png')], f"Edit reference image 1, a headless clothing layer for a 2D puppet. Take away only the front part of {WHO[s]}: the forearm sleeve that stands upright in front, its cuff and its hand. They are on another layer. "
                "Paint what is behind them, as a seamless continuation of what is visible right beside them: the upper arm behind the forearm keeps exactly the visible part, curve, fluffy band and folds of image 1, and that same band and the same black fabric simply run on a little further outward behind the place of the forearm, ending in a soft rounded outline. The hood edge and the shoulder run on in the same line and stay complete. No vertical edge or seam where the forearm was. Further out there is only green background. "
                "Everything that is visible in image 1 beside the forearm stays exactly in the same place, size and drawing: upper arm, neck, choker, hood, shoulders, chest, badge, cat print, strap, bag and the other sleeve that hangs down. " + G.END)
    for s in 'LR':
        P[f'joint/fore{s}_{o}'] = ([F(f'whole/{BASE[s]}_{o}.png')], f"Edit reference image 1 into one layer of a 2D puppet. In this picture only the forearm sleeve of {WHO[s]} remains, exactly in the same place, size, angle and drawing as in image 1: the sleeve from the elbow at its lower end up to the cuff at its upper end, with the same bands and patches: " + G.LOOK[o] + ". "
            "The hand is gone. The cuff is empty: its opening is seen slightly from above as a flat oval, the front rim of the cuff lies in front, and behind it the inner lining at the back of the cuff is visible in soft shadow. The elbow end is complete and painted all the way: a smooth round closed end like a capsule, with a clean outline all around. "
            "Everything else is on other layers and is gone, only green background is there: hand, upper arm, shoulder, hood, neck, chest, badge, cat print, strap, bag and the other arm. " + G.END)
    for h, s in HANDS.items():
        P[f'joint/hand_{h}_{o}'] = ([F(f'arms/{h}_{o}.png')], f"Edit reference image 1 into one layer of a 2D puppet. In this picture only the bare hand at the {'left' if s == 'L' else 'right'} side of the picture remains, exactly in the same place, size, angle and drawing as in image 1, with exactly the same gesture, the same fingers and the same thumb position. "
            "The sleeve and the cuff are gone. Below the hand the bare wrist and forearm that the cuff had covered are painted: a slim smooth forearm of the same skin that continues straight down from the wrist, in the direction where the sleeve was, about as long as the palm, with the same line art. "
            "Everything else is gone, only green background is there: both sleeves, cuffs, and any other hand. " + G.END)
# 手臂後面的上臂（第二次，12-28 亞澤：白毛反折成 U 形）：先畫好白帶該走的弧度當底稿，只請它把底稿畫成完稿
for v in 'cde':
    P[f'joint/backL_black_{v}'] = ([F('joint/ref_backL_black.png'), F('whole/wave_black.png')], "Reference image 1 is a headless clothing layer for a 2D puppet in which one patch at the left side of the picture, the outer half of the upper arm sleeve, is only a flat rough sketch: flat black with a flat white band. Finish that patch as a proper painting in the style of the rest of the picture. "
        "The upper arm is one simple rounded sleeve that hangs from the shoulder. The white fleece band goes around it like a ring: it keeps exactly the course of the sketch, one single smooth arc that rises from the lower right and flattens toward the left outline, the same width all along, fluffy tufts along both edges, soft lavender shadow. The black fabric gets the same soft folds, colour and thin outline as the finished part right beside it, with no visible border between the patch and the finished part. "
        "On the black fabric of this upper arm there are no patches, no squares and no other decoration. The green area stays plain green. Reference image 2 only shows the material and the colours; the raised forearm and the hand in it are not drawn. "
        "Everything outside the patch stays exactly in the same place, size and drawing as in image 1. " + G.END)
# 整條手臂放大到滿版生一次（12-28 亞澤：手糊、手掌有紋）。參考：現用手臂的輪廓＋最早原圖的手；藍底，膚色與黑布不會被綠底染色。檔名 hole 開頭＝直式 1024x1536
for v in 'abc':
    P[f'hole_arm_wave_black_{v}'] = ([F('joint/ref_arm_wave_black.png'), X.SRC + 'pose/wave.png'], "Redraw reference image 1 as one clean, sharp, high-resolution layer of a 2D puppet: one raised arm of an anime girl, waving, with forearm sleeve, cuff and open hand in one piece. Keep exactly the same position, size, outline, angle and proportions in the picture, the same five fingers and thumb, the same cuff, the same fluffy white bands, the same small white square and the same three pink pixel patches. "
        "The hand is drawn like the clean hand of the girl in reference image 2: smooth even skin in the same light pink peach tone, soft simple cel shading, only two very faint short palm lines, evenly coloured smooth fingers, and one thin continuous dark brown-red outline around the hand. "
        "The sleeve fabric is the same deep neutral charcoal black with a slight violet tint as in image 1, with crisp folds and one thin continuous outline; the bands and the cuff are snow white fleece with soft lavender shadows and crisp little tufts along the edges. "
        "At the bottom, below the lowest white band, the black sleeve continues and closes as a smooth rounded elbow, complete, with a clean outline all around; it is not cut off. "
        "The background is one flat solid pure blue #0000FF, with no blue on the arm, no glow and no shadow on the background, no text. ")
# 沒有圖案的小手臂（12-28）：身體改成全程同一張，粉紅方塊與白框本來就在上臂，小手臂只留白帶。一樣從 ref 重生，不拿 a/b/c 再改
for v in 'def':
    r, p = P['hole_arm_wave_black_c']; q = p.replace("the same cuff, the same fluffy white bands, the same small white square and the same three pink pixel patches. ", "the same cuff and the same two fluffy white bands. The black fabric between the bands and between the band and the cuff is plain black cloth with only soft folds: the small white square and the pink pixel patches are on another part of the costume, so this sleeve is plain. ")
    assert q != p; P[f'hole_arm_wave_black_{v}'] = (r, q)
if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as ex: list(ex.map(X.gen, [k if k.startswith('hole') else 'joint/' + k for k in ARGS]))
