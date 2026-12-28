"""放大並排：python3 check/pp20.py 輸出.jpg 放大 "檔:x0,y0,x1,y1" …（畫布座標；N=每列幾個）
檔＝still20／uf20 拍的去背 PNG；h:joint/sheetF_…、h:joint/sheetC_…、h:hole_… 是設定圖與底圖，會自動換成畫布座標"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..')
import cv2,numpy as np
from paths import R,rd
def onto(n):   # 設定圖、底圖 → 畫布（1500×1900）
    full=os.path.basename(n).startswith(('sheetF_','sheetU_'));k,x,y=(1.063,512,411) if full else (1/1.4733,512,506.33);im=rd(R+n+'.png');assert im is not None,n
    return cv2.warpAffine(im,np.float32([[k,0,1031-x*k],[0,k,597-y*k]]),(1500,1900),flags=cv2.INTER_CUBIC)
if __name__=='__main__':
    z=float(sys.argv[2]);n=int(os.environ.get('N',4));I=[]
    for a in sys.argv[3:]:
        f,b=a.rsplit(':',1);x0,y0,x1,y1=[int(v) for v in b.split(',')]
        if f.startswith('h:'): v=onto(f[2:])
        else:
            v=cv2.imread(f,-1).astype(np.float32)
            if v.shape[2]==4: k=v[...,3:]/255;v=v[...,:3]*k+np.float32([176,169,166])*(1-k)
            v=v.clip(0,255).astype(np.uint8)
        q=cv2.resize(v[y0:y1,x0:x1],None,fx=z,fy=z,interpolation=cv2.INTER_CUBIC);cv2.putText(q,a.split('/')[-1][:46],(6,16),0,.45,(0,0,200),1);I.append(q)
    h=max(v.shape[0] for v in I);w=max(v.shape[1] for v in I);I=[cv2.copyMakeBorder(v,0,h-v.shape[0]+6,0,w-v.shape[1]+6,cv2.BORDER_CONSTANT,value=(40,40,40)) for v in I]
    while len(I)%n and len(I)>n: I.append(np.full_like(I[0],40))
    o=np.vstack([np.hstack(I[i:i+n]) for i in range(0,len(I),n)]);cv2.imwrite(sys.argv[1],o);print(o.shape)
