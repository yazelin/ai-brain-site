"""白色方框的角度（四重對稱矩）與大小：設定圖 vs 現在"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..');os.chdir(sys.path[0]+'/work')
import cv2,numpy as np
def box(f,b):
    a=cv2.imread(f,-1).astype(np.float32);x0,y0,x1,y1=b;c=a[y0:y1,x0:x1,:3]*(a[y0:y1,x0:x1,3:]/255);w=(c.min(-1)>140).astype(np.uint8);n,l,s,ce=cv2.connectedComponentsWithStats(w)
    for i in range(1,n):
        if 25<s[i][2]<62 and 25<s[i][3]<62:
            ys,xs=np.nonzero(l==i);cx,cy=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2;cx,cy=xs.mean(),ys.mean();z=(xs-cx)+1j*(ys-cy);t=np.degrees(np.angle((z**4).sum()))/4;t=t-45 if t>0 else t+45   # 方框四角最遠：角方向在 45 度
            u=z*np.exp(-1j*np.radians(t));q=lambda v:np.percentile(v,99)-np.percentile(v,1);return round(cx+x0,1),round(cy+y0,1),round(t,1),round(q(u.real),1),round(q(u.imag),1)
if __name__=='__main__':
    for n,b in (('down',(690,740,900,960)),('upL',(690,640,800,800))): print(n,'設定圖',box(f'look/std_{n}.png',b),' 現在',box(f'look/s20/{n}.png',b))
