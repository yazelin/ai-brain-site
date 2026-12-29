#!/bin/bash
# 跟站正設定圖比：bash check/std20.sh 衣服 [輸出.png]。拍站正、舉手、拍手、介紹四張，組成並排＋疊圖，印每個高度的寬度差
set -e; cd "$(dirname "$0")/.."; O=${1:-black}; mkdir -p work/look/std; export SUITN=$O CH=1900 HEAD=1 LABD=${LABD:-$PWD/work/lab}
node check/still20.cjs work/look/std/$O "rest,up" & node check/uf20.cjs work/look/std/$O "clap:0,-167,0,0,0,1" & node check/pose20.cjs work/look/std/$O present & wait
python3 check/sheet20.py $O work/look/std/$O "${2:-work/look/std/$O.png}"
