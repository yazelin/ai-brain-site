"""腋下、手肘提亮並排：上排設定圖、下排現在（gamma 1.8）"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..');os.chdir(sys.path[0]+'/work')
import cv2,numpy as np
from stdmap import canvas
o=[]
for n,b in (('upL',(690,600,930,860)),('upB',(1120,600,1380,860)),('down',(690,600,930,860)),('down',(1130,600,1370,860))):
    s=cv2.imread(f'look/std_{n}.png',-1).astype(np.float32);p=cv2.imread(f'look/s20/{n}.png',-1).astype(np.float32);x0,y0,x1,y1=b;c=[]
    for q in (s,p):
        a=q[y0:y1,x0:x1,3:]/255;r=q[y0:y1,x0:x1,:3]*a+np.float32([170,190,170])*(1-a);r=255*(r.clip(0,255)/255)**(1/1.8);c.append(cv2.resize(r,(560,560*(y1-y0)//(x1-x0)),interpolation=cv2.INTER_CUBIC)[:560])
    h=min(k.shape[0] for k in c);o.append(np.vstack([k[:h] for k in c]))
h=min(k.shape[0] for k in o);cv2.imwrite('look/pit.png',np.hstack([k[:h] for k in o]).clip(0,255).astype(np.uint8))
