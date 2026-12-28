"""跟設定圖疊圖比對：python3 cmp20.py → look/x.png（左設定圖、中現在、右差異），並印出輪廓重合度與色差"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..');os.chdir(sys.path[0]+'/work')
import cv2,numpy as np,sys
from stdmap import canvas,SUITN
import os
N=sys.argv[1].split(',') if len(sys.argv)>1 else ['down','upL','upR','upB'];box=[int(v) for v in sys.argv[2].split(',')] if len(sys.argv)>2 else [640,440,1420,1130];z=float(sys.argv[3]) if len(sys.argv)>3 else 1.;x0,y0,x1,y1=box;o=[]
bg=np.float32([110,165,110])
for n in N:
    f=f'look/std_{SUITN}_{n}.png';s=cv2.imread(f,-1).astype(np.float32);p=cv2.imread(f'look/s20_{SUITN}/{n}.png',-1).astype(np.float32);sa,pa=s[...,3]/255,p[...,3]/255
    on=lambda q,a:q[...,:3]*a[...,None]+bg*(1-a[...,None]);S_,P_=on(s,sa),on(p,pa)          # p 是直通色
    T=np.ones_like(sa);T[750:,850:1202]=0;sa,pa=sa*T,pa*T      # 帽T長度 12-28 改成全身立繪的長度，貓圖以下的身體不跟設定圖比
    y=np.s_[560:1130];i=((sa>.5)&(pa>.5))[y].sum();u=((sa>.5)|(pa>.5))[y].sum();both=(sa>.95)&(pa>.95);both[:560]=0;d=np.abs(S_-P_).mean(-1);print(n.ljust(5),'輪廓重合 %.4f'%(i/u),' 缺 %d 多 %d'%(((sa>.5)&(pa<.5))[y].sum(),((sa<.5)&(pa>.5))[y].sum()),' 平均色差 %.2f'%d[both].mean(),' 色差>40 的面積 %.2f%%'%((d[both]>40).mean()*100))
    df=np.dstack([np.zeros_like(d),np.where((pa>.5)&(sa<.5),255,0),np.clip(d*3,0,255)]).astype(np.float32);r=[c[y0:y1,x0:x1] for c in(S_,P_,df)];o.append(np.hstack([cv2.resize(c,None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC if z>1 else cv2.INTER_AREA) for c in r]))
cv2.imwrite('look/x.png',np.vstack(o).clip(0,255).astype(np.uint8));print(np.vstack(o).shape)
