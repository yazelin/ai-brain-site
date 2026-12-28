"""設定圖與現在並排放大：SUITN=fox python3 check/zoom20.py '<JSON：[[姿勢,x0,y0,x1,y1],…]>' 倍率 輸出.jpg [底色 b,g,r]（座標是畫布座標）"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..');os.chdir(sys.path[0]+'/work')
import cv2,numpy as np,json
from kit import SUITN
L=json.loads(sys.argv[1]);k=float(sys.argv[2]);bg=np.float32([float(v) for v in (sys.argv[4] if len(sys.argv)>4 else '120,70,60').split(',')]);o=[]
for n,x0,y0,x1,y1 in L:
    r=[]
    for f in(f'look/std_{SUITN}_{n}.png',f'look/s20_{SUITN}/{n}.png'):
        q=cv2.imread(f,-1).astype(np.float32);a=q[...,3:]/255;c=(q[...,:3]*a+bg*(1-a))[y0:y1,x0:x1];r.append(cv2.resize(c.clip(0,255).astype(np.uint8),None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC));r.append(np.full((r[-1].shape[0],6,3),255,np.uint8))
    o.append(np.hstack(r[:-1]))
w=max(v.shape[1] for v in o);cols=int(sys.argv[5]) if len(sys.argv)>5 else 1
h=max(v.shape[0] for v in o);o=[cv2.copyMakeBorder(v,0,h-v.shape[0]+6,0,w-v.shape[1]+10,cv2.BORDER_CONSTANT) for v in o]
while len(o)%cols:o.append(np.zeros_like(o[0]))
z=np.vstack([np.hstack(o[i:i+cols]) for i in range(0,len(o),cols)]);cv2.imwrite(sys.argv[3],z,[1,93]);print(z.shape)
