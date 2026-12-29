#!/bin/bash
# 動作檢查一次跑完：bash check/run20.sh [衣服…]（預設三套）。同時最多 4 個，每項只印最後幾行；完整輸出在 work/look/run/。只跑幾項：ONLY="len20 snap20" bash check/run20.sh fox
cd "$(dirname "$0")/.."; D=work/look/run; mkdir -p $D; O=${*:-black fox plain}; ALL=${ONLY:-steady20 snap20 shake20 width20 len20 over20 wrist20 openfit20}
for c in $ALL; do for o in $O; do case $c in openfit20) r="python3 check/openfit20.py $o";; wrist20) r="node check/wrist20.cjs clap";; *) r="node check/$c.cjs";; esac; echo "SUITN=$o timeout ${TMO:-240} $r > $D/$c-$o.txt 2>&1 || echo 沒跑完 >> $D/$c-$o.txt"; done; done | xargs -P 4 -d '\n' -I{} bash -c '{}'
python3 - "$D" "$ALL" "$O" "${LINES_:-2}" <<'E'
import sys
D,C,O,n=sys.argv[1:];bad=[]
for c in C.split():
    for o in O.split():
        L=[l for l in open(f'{D}/{c}-{o}.txt').read().split('\n') if l.strip() and not l.startswith(('用時','[1500'))]
        if not L or L[-1]=='沒跑完': bad.append(f'{c} {o}');e=[l for l in L if 'Error' in l][:1];print(f'[{c} {o}] 沒跑完：{(e or ["超過時限或沒有輸出"])[0][:200]}')
        else: print(f'[{c} {o}] '+'｜'.join(L[-int(n):])[:300])
if bad: print('沒跑完 '+str(len(bad))+' 項：'+'、'.join(bad));sys.exit(1)
E
