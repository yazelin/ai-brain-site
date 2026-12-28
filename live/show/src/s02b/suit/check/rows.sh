# 一次看一批手勢（冬黑或冬白）：bash check/rows.sh 輸出名 "左手勢 右手勢 …" ；每個手勢一列，看抬起、停住、放下
cd "$(dirname "$0")"; O=$1; shift; J='['; for m in $1; do J="$J{\"o\":\"${O}_$m\",\"r\":[8,78,5],\"b\":[640,330,1423,1000],\"z\":0.34,\"c\":14,\"js\":\"if(i===8)S.pose=\\\"$m\\\";if(i===50)S.pose=null\"},"; done; J="${J%,}]"
node sh20.cjs "$J" && python3 -c "
import cv2,numpy as np,sys
L='../work/look/';cv2.imwrite(L+'$O.jpg',np.vstack([cv2.imread(L+'${O}_'+m+'.png') for m in '$1'.split()]),[1,92])"
