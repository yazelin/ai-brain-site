#!/bin/bash
# 全身動作短片（約 31 秒）：bash check/film20.sh 衣服 輸出.mp4。三段同時錄，查有沒有突然跳一格，再接成一支
set -e; cd "$(dirname "$0")/.."; export SUITN=$1 LABD=${LABD:-$PWD/work/lab}; D=$(mktemp -d); trap 'rm -r "$D"' EXIT
node check/full20.cjs $D/1.mp4 "-:站著:2.2,wave@happy:揮手:3.6,talk:說話:4.2" > $D/1.log 2>&1 &
node check/full20.cjs $D/2.mp4 "clap@laugh:拍手:3.4,think:想一想:3.2,whisper:悄悄話:3.2" > $D/2.log 2>&1 &
node check/full20.cjs $D/3.mp4 "present@happy:介紹:3.2,peace@wink:耶:3,wipe@cry:難過擦眼淚:3.4,hop:跳一下:1.8" > $D/3.log 2>&1 &
wait; for i in 1 2 3; do [ -s $D/$i.mp4 ] || { cat $D/$i.log; exit 1; }; echo "file '$D/$i.mp4'"; done > $D/l.txt
python3 check/jump20.py $D/1.mp4 $D/2.mp4 $D/3.mp4; ffmpeg -v error -y -f concat -safe 0 -i $D/l.txt -c copy "$2"; echo "$2"
