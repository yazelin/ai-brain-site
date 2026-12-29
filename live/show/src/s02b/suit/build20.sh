#!/bin/bash
# 從底圖重新匯出：bash build20.sh [plain] [black] [fox]（沒寫就三套，約一分半；work/ 不見了也能跑）。一套一套跑，任何一步失敗就停。
# 平常排第一：沿用平常下半身的衣服（kit.py 的 low 照抄 plain）要用它的圖。做完在 work/lab（測試版）；python3 install20.py 再組成正式包
set -e; cd "$(dirname "$0")"; mkdir -p work/look; L=work/look/build.log; : > $L
[ -d work/lab ] || { cp -r ../../../lab work/lab; echo "work/ 是空的：用正式版的臉和頭髮當底重建"; }
run(){ SUITN=$1 python3 "$2" >> $L 2>&1 || { echo "$1 $2 失敗"; tail -5 $L; exit 1; }; }
O=${*:-plain black fox}; for o in $O; do run "$o" suit20.py; done; for o in $O; do run "$o" lowparts20.py; done
python3 ua20.py $O >> $L && python3 edge20.py $O >> $L      # 上臂專用的一片、三張畫的邊緣位置（suit20.py 會先清空那套的素材，所以每次都要重做）
python3 patch20.py | tail -1; node --check work/lab/lab.js; echo 匯出完成 "$O"
