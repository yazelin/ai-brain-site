"""兩次 s20.cjs 的截圖相減，只看指定範圍以外：python3 check/diffup.py 舊夾 新夾 [左,上,右,下＝預期會不同的範圍]"""
import os,sys,cv2,numpy as np;os.chdir(os.path.dirname(os.path.abspath(__file__))+'/../work/look')
A,B=sys.argv[1:3];x0,y0,x1,y1=[int(v) for v in (sys.argv[3] if len(sys.argv)>3 else '810,750,1242,1180').split(',')]
for n in('down','upL','upR','upB'):
    a,b=[cv2.imread(f'{k}/{n}.png',-1).astype(np.float32) for k in(A,B)];p=lambda q:np.dstack([q[...,:3]*q[...,3:]/255,q[...,3:]]);m=np.abs(p(a)-p(b)).max(-1)>12;al=m.sum();m[y0:y1,x0:x1]=0;c=cv2.connectedComponentsWithStats(m.astype(np.uint8))[2][1:]
    print(B,n,'範圍外不同',int(m.sum()),'（全部',int(al),'）',[tuple(int(v) for v in c[i][:5]) for i in np.argsort(-c[:,4])[:3]] if len(c) else '')
