# 影片逐格差：突然跳一下的格子（比前後都大很多）：python3 jump20.py 影片…
import cv2,numpy as np,sys
for f in sys.argv[1:]:
    v=cv2.VideoCapture(f);p=None;d=[]
    while 1:
        ok,q=v.read()
        if not ok: break
        q=cv2.resize(q[70:],(540,640),interpolation=cv2.INTER_AREA).astype(np.int16)
        if p is not None: e=np.abs(q-p).max(-1);d.append((float((e>40).mean()*100),float(e.mean())))
        p=q
    a=np.array([x[0] for x in d]);n=len(a);o=[]
    for i in range(2,n-2):
        m=max(np.median(a[max(0,i-4):i+5]),.12);nb=max(a[i-1],a[i+1])
        if a[i]>2.6*m and a[i]>1.8*nb and a[i]>.5: o.append((i+1,round(a[i],2),round(nb,2)))
    print(f.split('/')[-1],'格數',n+1,'最大變動 %.2f%%'%a.max(),'在第',int(a.argmax())+1,'格；突跳',o)
