#!/bin/bash
# 改前改後並排的近拍短片：bash check/before20.sh 改前的lab夾 輸出.mp4 衣服 "手勢:標籤:秒[:速度],…"。BOX=左,上,邊長 選範圍（預設畫面左邊的上臂）
set -e; cd "$(dirname "$0")/.."; D=$(mktemp -d); trap 'rm -r "$D"' EXIT; export SUITN=$3 BOX=${BOX:-690,470,440}; NEW=${LABD:-$PWD/work/lab}
LABD=$1 node check/clip20.cjs $D/a.mp4 "$(echo "$4" | sed 's/:\([^:,]*\):/:改前 \1:/g')" > $D/a.log 2>&1 & LABD=$NEW node check/clip20.cjs $D/b.mp4 "$(echo "$4" | sed 's/:\([^:,]*\):/:改後 \1:/g')" > $D/b.log 2>&1 & wait
[ -s $D/a.mp4 ] && [ -s $D/b.mp4 ] || { cat $D/*.log; exit 1; }
ffmpeg -v error -y -i $D/a.mp4 -i $D/b.mp4 -filter_complex "[0]scale=960:960[a];[1]scale=960:960[b];[a][b]hstack" -c:v libx264 -threads 4 -preset veryfast -crf 18 -pix_fmt yuv420p -movflags +faststart "$2"; echo "$2"
