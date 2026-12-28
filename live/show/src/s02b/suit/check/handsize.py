"""每隻手的粗細跟揮手那隻比（同一隻手才對）。用法 python3 check/handsize.py [素材夾] [只看哪幾隻,逗號]
手指寬＝骨架上量到的寬度中位數（併攏、握拳的會量到好幾根，只比 OPEN 那幾隻手指分開的）；手腕＝袖口上緣那段的寬度；膚色＝亮部與陰影跟臉差多少。單位：畫布像素"""
import json,cv2,numpy as np,sys,os
from skimage.morphology import skeletonize
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/..')
R=(sys.argv[1] if len(sys.argv)>1 and sys.argv[1] else 'work/lab/assets').rstrip('/')+'/';A=json.load(open(R+'assets.json'));MB=np.float64(A['suit']['black']['hand']['MB']);K=np.hypot(MB[0][0],MB[1][0])
FACE=np.float32([253,228,227]);OPEN='wave okside one peace wait talk wipe present'.split();only=sys.argv[2].split(',') if len(sys.argv)>2 else None;base=None
N=['wave']+sorted(n[7:] for n in A['img'] if n.startswith('suit_h_') and n[7:] not in('wave','rest'))
print('%-9s%6s%8s%8s%8s%8s  %-14s %-14s'%('手','手腕','手指中','指最細','指最粗','最寬','亮部-臉','陰影'))
for n in N:
    if only and n not in only and n!='wave': continue
    im=cv2.imread(R+A['img']['suit_h_'+n],-1);x,y,w,h=A['at']['suit_h_'+n];z=w/im.shape[1]*K;a=cv2.copyMakeBorder((im[...,3]>128).astype(np.uint8),9,9,9,9,cv2.BORDER_CONSTANT)
    d=cv2.distanceTransform(a,cv2.DIST_L2,5);s=skeletonize(a>0);yy=(np.arange(a.shape[0])-9)*w/im.shape[1]+y;f=d*2*z;m=s&(yy[:,None]<470)&(f>7)&(f<26);v=f[m]
    if len(v)<8: v=np.float32([np.nan]*8)
    c=(yy>575)&(yy<605);wr=np.median(a[c].sum(1))*z if c.any() else 0;mx=a[yy<540].sum(1).max()*z
    e=cv2.erode((im[...,3]>250).astype(np.uint8),np.ones((5,5),np.uint8))>0;p=im[...,:3][e][:,::-1].astype(np.float32);p=p[p.max(1)>190];l=p.sum(1);q=lambda t:np.median(p[abs(l-np.percentile(l,t))<6],0);hi,lo=q(70),q(15)
    if n=='wave': base=(wr,np.median(v))
    print('%-9s%6.1f%8.1f%8.1f%8.1f%8.1f  %-14s %-14s%s'%(n,wr,np.median(v),np.percentile(v,10),np.percentile(v,90),mx,(hi-FACE).astype(int),lo.astype(int),'' if abs(wr/base[0]-1)<.08 and abs(hi-FACE).max()<4 and (n not in OPEN or abs(np.median(v)/base[1]-1)<.12) else '  ←跟揮手差太多'))
