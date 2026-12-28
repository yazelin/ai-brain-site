"""把袖子格線疊到補圖上，調 kit.py 的 cuffA/cuffB 用：SUITN=plain python3 check/grid20.py [down 變體] [up 變體] → look/grid.png"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..');os.chdir(sys.path[0])
from suit20_art import *
import rows20
from arm20 import A_IN,A_OUT,B_OUT,B_IN,F_R
def ov(f,ox,box,k,cur,extra):
    im=rd(R+f+'.png');x0,y0,x1,y1=[(box[0]-ox)*Z,box[1]*Z+85,(box[2]-ox)*Z,box[3]*Z+85];c=cv2.warpAffine(im,np.float64([[k/Z,0,-x0*k/Z],[0,k/Z,-y0*k/Z]]),(int((box[2]-box[0])*k),int((box[3]-box[1])*k)),flags=cv2.INTER_CUBIC)
    for i in range(int(box[0])//10*10+10,int(box[2]),10): cv2.line(c,(int((i-box[0])*k),0),(int((i-box[0])*k),10 if i%50 else 24),(0,0,0),1);i%50==0 and cv2.putText(c,str(i),(int((i-box[0])*k)+2,22),0,.45,(0,0,0),1,cv2.LINE_AA)
    for i in range(int(box[1])//10*10+10,int(box[3]),10): cv2.line(c,(0,int((i-box[1])*k)),(10 if i%50 else 24,int((i-box[1])*k)),(0,0,0),1);i%50==0 and cv2.putText(c,str(i),(26,int((i-box[1])*k)+4),0,.45,(0,0,0),1,cv2.LINE_AA)
    for i,(n,p) in enumerate(cur.items()):
        q=np.int32([((x-box[0])*k,(y-box[1])*k) for x,y in p]);cv2.polylines(c,[q],False,(0,0,255) if i%2 else (255,80,0),1,cv2.LINE_AA);cv2.putText(c,n,tuple(int(v) for v in q[0]+[3,-3]),0,.42,(0,0,0),1,cv2.LINE_AA)
    for p in extra: cv2.polylines(c,[np.int32([((x-box[0])*k,(y-box[1])*k) for x,y in p])],False,(0,140,0),1,cv2.LINE_AA)
    return c
b=lambda i,j:KIT[('down','up')[i]][0][:-1]+(sys.argv[i+1] if len(sys.argv)>i+1 else KIT[('down','up')[i]][0][-1])
t=[]
if os.path.exists(R+b(0,0)+'.png') or os.path.exists(R+b(0,0)+'.webp'): t.append(ov(b(0,0),25,(55,265,275,830),2.6,{**rows20.A_,**KIT.get('cuffA',(rows20.Acuf_t,))[0]},[A_IN,A_OUT]))
if os.path.exists(R+b(1,0)+'.png') or os.path.exists(R+b(1,0)+'.webp'): t.append(ov(b(1,0),750,(750,235,1000,560),4.5,{**rows20.B_,**KIT.get('cuffB',(rows20.Bcuf_t,))[0]},[B_OUT,B_IN,F_R]))
h=max(a.shape[0] for a in t);cv2.imwrite(W+'look/grid.png',np.hstack([np.vstack([z,np.zeros((h-z.shape[0],z.shape[1],3),np.uint8)]) for z in t]));print([z.shape for z in t])
