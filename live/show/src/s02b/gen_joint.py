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
if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as ex: list(ex.map(X.gen, ['joint/' + k for k in ARGS]))
