"""設定圖／現在 並排提亮：python3 side20.py '[[圖名,[x0,y0,x1,y1]],…]' 倍率 上限 → look/side.png"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..');os.chdir(sys.path[0]+'/work')
import cv2,numpy as np,sys,json
J=json.loads(sys.argv[1]);z=float(sys.argv[2]);top=float(sys.argv[3]) if len(sys.argv)>3 else 110.;o=[]
for n,(x0,y0,x1,y1) in J:
    c=[]
    for f in (f'look/std_{n}.png',f'look/s20/{n}.png'):
        a=cv2.imread(f,-1).astype(np.float32)[y0:y1,x0:x1];al=a[...,3:]/255;x=a[...,:3]*al+np.float32([60,75,60])*(1-al);x=255*(x.clip(0,top)/top)**(1/1.5);c.append(cv2.resize(x,None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC))
    o.append(np.hstack(c))
w=max(q.shape[1] for q in o);cv2.imwrite('look/side.png',np.vstack([np.pad(q,((0,6),(0,w-q.shape[1]),(0,0)),constant_values=255) for q in o]).clip(0,255).astype(np.uint8))
