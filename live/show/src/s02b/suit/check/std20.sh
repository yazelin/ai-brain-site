# 四個標準姿勢（不畫頭、停住）跟設定圖疊圖比對：bash check/std20.sh
cd "$(dirname "$0")" && node s20.cjs s20_${SUITN:-black} '[{"n":"down","still":1,"nohead":1,"pose":[0,0]},{"n":"upL","still":1,"nohead":1,"pose":[1,0]},{"n":"upR","still":1,"nohead":1,"pose":[0,1]},{"n":"upB","still":1,"nohead":1,"pose":[1,1]}]' && python3 cmp20.py
