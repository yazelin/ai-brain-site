"""破洞檢查跟另一版比：python3 check/holediff.py 新.json 舊.json。只列新版才有、或比舊版大一倍以上的洞（手臂跟帽子之間本來就有的空隙兩版都會列出來）"""
import json,sys
A,B=[dict(json.load(open(p))) for p in sys.argv[1:3]];n=0
for ps,c in A.items():
    o=B.get(ps,[]);new=[h for h in c if h[4]>=2 and not any(abs(h[0]-q[0])<26 and abs(h[1]-q[1])<26 and h[2]<=q[2]*2+4 for q in o)]
    if new: n+=len(new);print(ps.ljust(8),' ｜ '.join(f"({x},{y}) {k}px@{t} 共{f}格" for x,y,k,t,f in sorted(new,key=lambda h:-h[4])))
print('新出現的洞',n,'個')
