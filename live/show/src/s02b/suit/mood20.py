"""難過時的臉（12-29 亞澤看彩排：流著淚嘴巴卻在笑，至少要是平的或下彎）。
1. 新增 sad：心情難過的餘韻用。眼睛與眉毛借「擔心」那張，嘴角微微往下、沒有眼淚
2. cry、sad 說話時改用嘴角往下的張嘴；平常說話用的 a、i 嘴角往上
3. 擦眼淚的姿勢配快哭的臉，不再配含淚微笑
直播頁把「感動／難過」換成哪張臉寫在 live/lab-pet.js 的 EXPR、REST。
patch20.py 組裝時會套用；python3 mood20.py <lab.js 的路徑> 直接改那一份"""
import re,sys
P=[
("'grudge', 'relief', 'blank']);   // 第二排是 12-27 第二批","'grudge', 'relief', 'blank', 'sad', 'flat']);   // 第二排是 12-27 第二批，sad、flat 是 12-29"),
("new Set(['huff', 'sulk', 'holdlaugh',","new Set(['flat', 'huff', 'sulk', 'holdlaugh',"),
("const SMALL_MOUTH = ","const ART_OF = { sad: 'worry' }, artOf = (e) => ART_OF[e] || e;   // 借別張的眼睛和眉毛，只換嘴\nconst REST_MOUTH = { sad: ['mouth_happycry', 1025, 455, 32, 9] };   // 不說話時的嘴：微笑那條線上下翻過來，嘴角微微往下（左、上、寬、高）\nconst DOWN_TALK = new Set(['cry', 'sad']);                       // 難過時說話：張開的嘴角往下，不用平常那組往上的\nconst SMALL_MOUTH = "),
("blank: ['sleep', -8] };","blank: ['sleep', -8], sad: ['dim', -18] };"),
("relief: 'sigh', blank: 'tilt' };","relief: 'sigh', blank: 'tilt', sad: 'sigh' };"),
("worry: [4, 4], cry: [5, 5],","worry: [4, 4], cry: [5, 5], sad: [-4, -4],"),
("wry: 'dots', sulk: 'dots' }, PIX_N","wry: 'dots', sulk: 'dots', sad: 'dots' }, PIX_N"),
("cry: ['#7aa4ff', '#0e1a4a'],","cry: ['#7aa4ff', '#0e1a4a'], sad: ['#7aa4ff', '#0e1a4a'],"),
("tehe: 'holdlaugh', wipe: 'happycry',","tehe: 'holdlaugh', wipe: 'cry',"),
("relief: '鬆一口氣', blank: '放空' })","relief: '鬆一口氣', blank: '放空', sad: '難過' })"),
("const st = expr || (eyesOnly ?? eyes),","const st = artOf(expr) || (eyesOnly ?? eyes),"),
("cheekDraw(st, look); draw(","cheekDraw(ART_OF[expr] ? expr : st, look); draw("),
("const own = OWN_MOUTH.has(expr) && (","const own = !!REST_MOUTH[expr] || OWN_MOUTH.has(expr) && ("),
("if (own && expr && TEX['face_' + expr + '_nm']) part('face_' + expr + '_nm');","if (own && expr && TEX['face_' + artOf(expr) + '_nm']) part('face_' + artOf(expr) + '_nm');"),
("if (expr && !rig) part('expr_' + expr + (own ? '_nm' : ''));","if (expr && !rig) part('expr_' + artOf(expr) + (own ? '_nm' : ''));"),
("brows(look0, look, face0, ","brows(look0, look, artOf(face0), "),
("    if (own && STRETCH_MOUTH.has(expr)) {\n","""    if (own && DOWN_TALK.has(expr) && S.mouth !== 'closed' && 'aei'.includes(S.mouth)) stretch('worry', headMove);
    else if (own && REST_MOUTH[expr] && S.mouth === 'closed') { const [k, x, y, w, h] = REST_MOUTH[expr]; draw(TEX[k], [x, y + h, w, -h], { move: headMove, n: 16, ...look }); }
    else if (own && STRETCH_MOUTH.has(expr)) {\n"""),
]
def apply(s):
    mv='faceMove' if 'stretch(expr, faceMove)' in s else 'headMove'   # 測試版的五官有自己的對位
    for a,b in P:
        b=b.replace('headMove',mv) if 'STRETCH_MOUTH.has(expr)) {' in b else b
        assert s.count(a)==1,(s.count(a),a[:90]);s=s.replace(a,b)
    return s
if __name__=='__main__':
    p=sys.argv[1];s=apply(open(p).read());open(p,'w').write(s);print('改好',p,len(s))
