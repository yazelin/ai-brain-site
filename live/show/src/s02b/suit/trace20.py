"""沿著圖上的深色線描出精確位置（每套新衣服量切線用）：python3 trace20.py 圖 原點x 'x,y x,y …' [取幾點] → 印出線中心與半寬（設定圖座標）"""
import sys,cv2,numpy as np
def trace(im,ox,P,n=24,rad=5.,lo=150.,least=.3):   # lo：比這個暗才算線（最亮的色版）；least：線至少要這麼「粗」才吸過去
    P=np.asarray(P,float);d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];u=np.linspace(0,d[-1],160);q=np.stack([np.interp(u,d,P[:,i]) for i in(0,1)],1);k=np.hanning(15)/np.hanning(15).sum()
    sm=lambda v:np.convolve(np.pad(v,7,'reflect',reflect_type='odd'),k,'valid');L=cv2.GaussianBlur(im.astype(np.float32).max(-1),(0,0),.7);s=np.arange(-rad,rad+.01,.2);W=np.zeros(160)
    for r in range(3):
        q=np.stack([sm(q[:,0]),sm(q[:,1])],1);t=np.gradient(q,axis=0);t/=np.hypot(*t.T)[:,None];m=np.stack([-t[:,1],t[:,0]],1);c=q[:,None]+m[:,None]*s[None,:,None];v=cv2.remap(L,((c[...,0]-ox)*4/3).astype(np.float32),(c[...,1]*4/3+85).astype(np.float32),cv2.INTER_LINEAR)
        w=np.clip((lo-v)/60,0,1)*np.exp(-(s/rad*1.3)**2);k0=w.sum(1);o=np.where(k0>least,(w*s).sum(1)/np.maximum(k0,1e-3),0.);q=q+m*o[:,None];W=(np.clip((lo-v)/60,0,1)*(abs(s-o[:,None])<4)).sum(1)*.2/2
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))];u=np.linspace(0,d[-1],n);return np.stack([np.interp(u,d,q[:,i]) for i in(0,1)],1),np.interp(u,d,W)
if __name__=='__main__':
    p=[tuple(map(float,v.split(','))) for v in sys.argv[3].split()];q,w=trace(cv2.imread(sys.argv[1]),float(sys.argv[2]),p,int(sys.argv[4]) if len(sys.argv)>4 else 24)
    print('['+','.join('(%.1f,%.1f)'%tuple(v) for v in q)+']');print('半寬',w.round(1).tolist())
