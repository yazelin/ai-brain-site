# 停住那一格放大：bash check/hold.sh 輸出名 "手勢 手勢 …" [倍率] [x0,y0,x1,y1] [每列幾個]
cd "$(dirname "$0")"; O=$1; Z=${3:-1.15}; B=${4:-640,330,1423,900}; C=${5:-4}; J='['; for m in $2; do J="$J{\"o\":\"${O}_$m\",\"r\":[42,43,1],\"b\":[$B],\"z\":$Z,\"c\":1,\"js\":\"if(i===8)S.pose=\\\"$m\\\"\"},"; done; J="${J%,}]"
node sh20.cjs "$J" && python3 -c "
import cv2,numpy as np
L='../work/look/';o=[cv2.imread(L+'${O}_'+m+'.png') for m in '$2'.split()]
while len(o)%$C:o.append(np.zeros_like(o[0]))
cv2.imwrite(L+'$O.jpg',np.vstack([np.hstack(o[i:i+$C]) for i in range(0,len(o),$C)]),[1,93])"; for m in $2; do rm -f ../work/look/${O}_$m.png; done
