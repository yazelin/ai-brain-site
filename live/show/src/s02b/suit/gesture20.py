"""說話時的手勢節奏（12-29 亞澤看彩排：幾乎每說一句就舉手放下）。
原本每句開口 0.5 秒就抬手、講完就放下；彩排一句只有兩秒，一分鐘抬 12～19 次。
patch20.py 組裝時會套用；python3 gesture20.py <lab.js 的路徑> 直接改那一份"""
import sys
OLD=("  // 說話手勢：開口 0.5 秒後才抬手，不搶指定的姿勢；拿著麥克風時只用另一隻手\n",
"  if (S.talk && !RB.wasTalk) { RB.saidAt = S.t; RB.side = 1 - RB.side; RB.kind = (RB.n = (RB.n || 0) + 1) % 3 === 0 ? 'up' : ''; } RB.wasTalk = !!S.talk;\n",
"  const said = S.t - (RB.saidAt ?? -9), auto = S.talk && !(edge && micUp()) && !S.pose && said > 0.5 && (said - 0.5) % 5.2 < 3.2 && !S.noHands ? (micUp() ? 1 : edge ? 0 : (RB.side + Math.floor((said - 0.5) / 5.2)) % 2) : -1;\n",
"(auto === i ? talkArm(k, ex, RB.kind) : null)","function rigStep() {\n")
NEW=("  // 說話手勢：不搶指定的姿勢；拿著麥克風時只用另一隻手\n","",
"  const auto = talkGesture(edge, ex);\n",
"(auto === i ? RB.ges.T : null)",
"""// 說話時手多半垂著，靠頭、肩膀、身體帶語氣。連續講了一陣子才抬一次手，抬起來就比完一段（換句、換氣不放下），比完歇一會兒；情緒強的那句可以早一點抬
const GEST_HOLD = [3.4, 4.8], GEST_REST = [16, 28], GEST_EARLY = 9, GEST_GAP = 1.4, GEST_HOT = new Set(['surprise', 'shock', 'star', 'laugh', 'angry', 'rage', 'smug', 'mischief']);
function talkGesture(edge, ex) {                                   // 回傳現在該抬哪隻手（0 畫面左、1 畫面右、-1 都垂著）
  let g = RB.ges; if (!g || S.t < g.last - 0.5) g = RB.ges = { i: -1, side: 1, n: 0, last: -99, run: S.t, until: 0, rest: S.t + rnd(4, 9), T: null };
  if (S.talk) { if (S.t - g.last > GEST_GAP) g.run = S.t; g.last = S.t; }                 // run：這一段話從什麼時候開始（停頓不到 1.4 秒算同一段）
  const no = S.pose || S.noHands || (edge && micUp()); if (S.pose) g.rest = Math.max(g.rest, S.t + 8);                    // 剛比完指定的動作，先歇一下
  if (g.i >= 0) { if (no || S.t > g.until || S.t - g.last > GEST_GAP || (edge && g.i && !micUp())) { g.i = -1; g.rest = Math.max(g.rest, S.t + rnd(...GEST_REST)); } return g.i; }
  if (no || !S.talk || S.t - g.run < 1 || S.t < g.rest - (GEST_HOT.has(ex) ? GEST_EARLY : 0)) return -1;
  g.side = 1 - g.side; g.i = micUp() ? 1 : edge ? 0 : g.side; g.until = S.t + rnd(...GEST_HOLD); g.T = talkArm(g.i ? 'R' : 'L', ex, ++g.n % 3 === 0); return g.i;
}
function rigStep() {
""")
def apply(s):
    for a,b in zip(OLD,NEW): assert s.count(a)==1,(s.count(a),a[:80]);s=s.replace(a,b)
    return s
if __name__=='__main__':
    p=sys.argv[1];s=apply(open(p).read());open(p,'w').write(s);print('改好',p,len(s))
