"""錄好的每一格檢查：python3 chk20.py 段號… → 袖寬範圍（跟設定圖比）、偏綠像素、逐格差異突然變大的格、手腕位移"""
import os,sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/..');os.chdir(sys.path[0]+'/work')
import json,sys,glob,cv2,numpy as np
from multiprocessing import Pool
R=['肩','上臂白毛','上臂中','肘上','肘','肘下','白毛2','小臂中','白毛3','袖口']
def m(f):
    a=cv2.imread(f).astype(np.int16);g=a[...,1]-np.maximum(a[...,0],a[...,2]);return int((g>8).sum()),a[330:1180:4,480:1560:4]
def spikes(d,k=2.2):
    d=np.array(d);o=[]
    for i in range(3,len(d)-3):
        n=np.r_[d[i-3:i],d[i+1:i+4]]
        if d[i]>k*max(n.max(),.6): o.append((i+1,round(float(d[i]),1),round(float(n.max()),1)))
    return o
if __name__=='__main__':
    with Pool(6) as P:
        for k in sys.argv[1:]:
            L=json.load(open(f'look/r20/{k}.json'));f=sorted(glob.glob(f'look/r20/{k}/*.jpg'));r=P.map(m,f,8);d=[float(np.abs(r[i][1]-r[i-1][1]).mean()) for i in range(1,len(r))]
            print('段',k,len(f),'格  偏綠最多',max(x[0] for x in r),' 突跳',spikes(d),' 退回舊身體',sum(l is None for l in L))
            for side in(0,1):
                q=[l[side] for l in L if l];w=np.array([x['wd'] for x in q]);u=np.array([x['w'] for x in q])
                if u.max()<.5: continue
                A=w[u<.001].mean(0) if (u<.001).any() else w[0];B=w[u>.99].mean(0);hi=np.maximum(A,B);x=(w/hi).max(0);c=np.array([x['c'][2] for x in q]);v=np.hypot(*np.diff(c,axis=0).T)
                print('  ','左右'[side],'袖寬最寬時÷設定圖較寬那張：',' '.join(f'{n}{t:.2f}' for n,t in zip(R,x)),' 手腕一格最多',round(v.max(),0),'突跳',spikes(v,1.6))
