"""拿麥克風的手：膚色對到臉。原圖在 mic/，每次都從原圖改。
python3 mic20.py            → 先輸出到 work/mic/ 看
python3 mic20.py install    → 裝進 lab/assets/mic_<衣服>.webp（直播）和 GNN 的 mic-hand*.webp"""
import os,sys;HERE=os.path.dirname(os.path.abspath(__file__));os.chdir(HERE)
import cv2,numpy as np,skin20
GNN=os.path.expanduser('~/glitch-growth/studio/variants/news/gnn/');LAB='../../../lab/assets/';OUT='work/mic/';os.makedirs(OUT,exist_ok=True)
W=cv2.imread(LAB+'suit_h_wave.webp',-1).astype(np.float32);ref=skin20.shade(W[...,:3],W[...,3]/255)   # 標準手的陰影有多深
for o in ('fox','black','plain','xmas'):
    q=cv2.imread(f'mic/{o}.webp',-1).astype(np.float32);im,a=q[...,:3],q[...,3]/255
    m=((im[...,2]-im[...,0]>12)&(im[...,2]>50)&(a>.3)).astype(np.uint8);n,L=cv2.connectedComponents(m,connectivity=4);hand=(L==L[800,440])   # 從手背中間連出去的皮膚色，連不到紅色牌子和袖子
    ys,xs=np.nonzero(hand);w=cv2.GaussianBlur(cv2.dilate(hand.astype(np.float32),np.ones((3,3))),(0,0),.8)
    k=float(np.clip(ref/max(1.,skin20.shade(im,np.where(hand,a,0))),.45,1.));z=skin20.skin(im,a,depth=k,keep=.2,w=w)
    r=np.dstack([z,q[...,3:]]).clip(0,255).round().astype(np.uint8);cv2.imwrite(OUT+o+'.webp',r,[cv2.IMWRITE_WEBP_QUALITY,92]);np.save(OUT+o+'.npy',hand)
    pre=np.dstack([z*a[...,None],q[...,3:]]);s=cv2.resize(pre,(512,768),interpolation=cv2.INTER_AREA);s[...,:3]/=np.maximum(s[...,3:]/255,1/255);cv2.imwrite(OUT+o+'_s.webp',s.clip(0,255).round().astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,92])
    print(o,'範圍',xs.min(),ys.min(),xs.max(),ys.max(),'陰影收到',round(k,2),'原本',skin20.stat(im,np.where(hand,a,0)),'對色後',skin20.stat(z,np.where(hand,a,0)))
    if 'install' in sys.argv[1:]:
        import shutil;shutil.copy(OUT+o+'_s.webp',LAB+f'mic_{o}.webp');shutil.copy(OUT+o+'.webp',GNN+('mic-hand.webp' if o=='plain' else f'mic-hand-{o}.webp'));print('  裝好')
