"""像素塊外圍光暈：離邊 1～12 像素的顏色，設定圖 vs 現在（扣掉黑布底色）"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..');os.chdir(sys.path[0]+'/work')
import cv2,numpy as np,sys
import pix20
K=.905;cv=lambda p:((p[0]-409)*K+1031,(p[1]-316)*K+597)
def prof(im,quads):
    m=np.zeros(im.shape[:2],np.uint8)
    for q in quads: cv2.fillPoly(m,[np.round(np.float32([cv(p) for p in q])*16).astype(np.int32)],255,cv2.LINE_8,4)
    d=cv2.distanceTransform(255-m,cv2.DIST_L2,5);o=[]
    x=[cv(p) for q in quads for p in q];x0,y0=np.min(x,0)-14;x1,y1=np.max(x,0)+14;r=np.zeros_like(m);r[int(y0):int(y1),int(x0):int(x1)]=1
    for k in range(1,13):
        s=(d>=k-.5)&(d<k+.5)&(r>0)&(im[...,3]>250);p=im[s][:,:3];p=p[p.max(1)<230];o.append(np.median(p,0))
    return np.array(o)
S,P=[cv2.imread(f,-1).astype(np.float32) for f in('look/std_down.png','look/s20/down.png')]
for n,g in (('左三格',pix20.TL),('右三格',pix20.TR),('右袖下四格',pix20.LOW[1:]),('胸前青',pix20.CH[2:])):
    a,b=prof(S,[q for _,q in g]),prof(P,[q for _,q in g]);print(n);print('  設定',[tuple(int(v) for v in x[::-1]) for x in a[:12:1]]);print('  現在',[tuple(int(v) for v in x[::-1]) for x in b[:12:1]])
