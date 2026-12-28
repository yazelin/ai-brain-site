"""拍手袖子的底稿：把垂手的袖子照 PC 格點彎過去，左右各一隻，放在 hole 圖的座標（4/3 倍、原點 25,-63.75）→ joint/refC_<衣服>.png
用法 python3 ref_clap.py black fox plain（先跑 clap20.py）"""
import sys,json,cv2,numpy as np
from paths import *
import clap20 as C
Z=4/3;SH=(1536,1024);H=lambda p:np.stack([(p[...,0]-25)*Z,p[...,1]*Z+85],-1)
def sub(P,nr=4,nc=2):   # 跟 suit20.js 的 tubeSub 一樣的細分
    cr=lambda t:np.array([-t+2*t*t-t**3,2-5*t*t+3*t**3,t+4*t*t-3*t**3,-t*t+t**3])/2
    def go(Q,s):
        n=len(Q);E=np.concatenate([[2*Q[0]-Q[1]],Q,[2*Q[-1]-Q[-2]]]);o=[]
        for i in range((n-1)*s+1): q=min(n-2,i//s);w=cr(i/s-q);o.append(sum(w[k]*E[q+k] for k in range(4)))
        return np.stack(o)
    return go(go(P,nr).swapaxes(0,1),nc).swapaxes(0,1)
def warp(tex,T,P,shape,r0=0,r1=None,out=None):   # tex 預乘 RGBA；T 貼圖座標、P 目標座標（細分後的格點）
    out=np.zeros(shape+(4,),np.float32) if out is None else out;r1=len(T)-1 if r1 is None else r1
    for r in range(r0,r1):
        for c in range(T.shape[1]-1):
            for tri in(((r,c),(r,c+1),(r+1,c)),((r,c+1),(r+1,c+1),(r+1,c))):
                d=np.float32([P[i] for i in tri]);s=np.float32([T[i] for i in tri]);x0,y0=np.floor(d.min(0)).astype(int)-1;x1,y1=np.ceil(d.max(0)).astype(int)+2
                if abs((d[1,0]-d[0,0])*(d[2,1]-d[0,1])-(d[1,1]-d[0,1])*(d[2,0]-d[0,0]))<.05: continue
                M=cv2.getAffineTransform(np.float32(d-[x0,y0]),s).astype(np.float32);xx,yy=np.meshgrid(np.arange(x1-x0,dtype=np.float32),np.arange(y1-y0,dtype=np.float32));u=M[0,0]*xx+M[0,1]*yy+M[0,2];v=M[1,0]*xx+M[1,1]*yy+M[1,2];m=np.zeros((y1-y0,x1-x0),np.uint8);cv2.fillConvexPoly(m,((d-[x0,y0])*16).round().astype(np.int32),255,cv2.LINE_8,4)
                q=cv2.remap(tex,u,v,cv2.INTER_LINEAR);k=(m>0)[...,None];R_=out[y0:y1,x0:x1];a=q[...,3:]/255;R_[:]=np.where(k,q+R_*(1-a),R_)
    return out
def sleeve(o,P=None):
    A=json.load(open(W+'lab/assets/assets.json'))['suit'][o];q=cv2.imread(W+f'lab/assets/suit_a_{o}.webp',-1).astype(np.float32);q[...,:3]*=q[...,3:]/255;h,w=q.shape[:2];T=sub(np.array(A['uvA']).reshape(A['R'],A['C'],2)*[w,h]);p=sub(H(C.back(np.array(A['PC']).reshape(A['R'],A['C'],2)))) if P is None else P
    o_=warp(q,T,p,SH,0,9*4);return warp(q,T,p,SH,8*4,None,o_),p      # 上臂先畫、小手臂疊上去
if __name__=='__main__':
    for o in sys.argv[1:]:
        new=json.load(open(W+'lab/assets/assets.json'))['suit'][o].get('stand');z,p=sleeve(o);bg=np.float32([255,0,0] if o=='black' and not new else [0,255,0]);M=np.float64([[-1,0,2*((407.875 if new else 403)-25)*Z],[0,1,0]]);m=cv2.warpAffine(z,M,SH[::-1]);z=z+m*(1-z[...,3:]/255);r=z[...,:3]+bg*(1-z[...,3:]/255);cv2.imwrite(R+f'joint/refC_{o}.png',r.clip(0,255).astype(np.uint8))
    I=[rd(R+f'joint/refC_{o}.png')[420:960] for o in sys.argv[1:]];cv2.imwrite(W+'look/x.png',np.vstack(I))
