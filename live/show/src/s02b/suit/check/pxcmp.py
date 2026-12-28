"""像素塊放大：每一組左設定圖、右現在 → look/x.png"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..');os.chdir(sys.path[0]+'/work')
import cv2,numpy as np
o=[]
for n,(x0,y0,x1,y1) in (('down',(1195,680,1275,840)),('down',(1105,600,1150,650)),('down',(765,900,815,950)),('down',(1235,900,1295,950))):
    c=[]
    for f in(f'look/std_{n}.png',f'look/s20/{n}.png'):
        a=cv2.imread(f,-1).astype(np.float32)[y0:y1,x0:x1];al=a[...,3:]/255;x=a[...,:3]*al+np.float32([170,190,170])*(1-al);c.append(cv2.resize(x,None,fx=7,fy=7,interpolation=cv2.INTER_CUBIC))
    o.append(np.hstack(c))
r=np.vstack([np.pad(q,((0,8),(0,840-q.shape[1]),(0,0))) for q in o[1:]]);h=max(o[0].shape[0],r.shape[0]);cv2.imwrite('look/x.png',np.hstack([np.pad(q,((0,h-q.shape[0]),(0,8),(0,0))) for q in (o[0],r)]).clip(0,255).astype(np.uint8))
