"""上臂專用的一片（suit_ua_<衣服>）：垂手那張（suit_at）從肩膀條紋的高度到最下面那圈毛（條紋），上下兩端漸淡。python3 ua20.py black fox plain
動作裡上臂從頭到尾只用這一片畫，蓋在最上面；肩膀頂端（垂手時藏在帽子底下）和手肘的布才會隨角度慢慢換。整條上臂跟著換圖的話，抬手時看起來會閃（2026-12-29 亞澤指出）
貼圖座標跟 suit_at 共用 uvA，所以尺寸要一樣。build20.sh 會自動跑"""
import cv2,json,os,sys,numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)));AS='work/lab/assets/';J=json.load(open(AS+'assets.json'))
END={'black':(.12,.62),'fox':(.2,.95),'plain':(-.07,.05)}      # 從 b1d（最下面那圈毛或條紋的下緣）往下第幾條開始淡、第幾條淡完
TOP=(0.,.75)      # 從 sh 往下第幾條開始出現、第幾條完全蓋住
def sub(P):   # 跟 suit20.js 的 tubeSub 一樣：每列之間 4 段、每欄之間 2 段
    cr=lambda t:[(-t+2*t*t-t**3)/2,(2-5*t*t+3*t**3)/2,(t+4*t*t-3*t**3)/2,(-t*t+t**3)/2]
    def go(A,n):
        o=[]
        for i in range((len(A)-1)*n+1):
            q=min(len(A)-2,i//n);w=cr(i/n-q);p1,p2=A[q],A[q+1];p0=A[q-1] if q>0 else 2*p1-p2;p3=A[q+2] if q<len(A)-2 else 2*p2-p1;o.append(w[0]*p0+w[1]*p1+w[2]*p2+w[3]*p3)
        return np.array(o)
    return go(go(P,4).transpose(1,0,2),2).transpose(1,0,2)
for o in sys.argv[1:] or ('plain','black','fox'):
    Q=J['suit'][o];R,C,K=Q['R'],Q['C'],Q['keys'];src='suit_at_'+o if 'suit_at_'+o in J['img'] else 'suit_a_'+o;i=cv2.imread(AS+src+'.webp',-1).astype(np.float32);h,w=i.shape[:2];g=np.array(Q['uvA']).reshape(R,C,2)*[w,h];row=lambda r:g[int(r)]*(1-r%1)+g[min(R-1,int(r)+1)]*(r%1);N=28
    ext=lambda l,k:np.concatenate([[l[0]+(l[0]-l[1])*k],l,[l[-1]+(l[-1]-l[-2])*k]])      # 兩端往外延長，毛尖和輪廓線也要一起淡
    def above(a,b):   # 第 a 條以上是 1，往下淡到第 b 條變 0
        m=np.zeros((h,w),np.float32)
        for t in (np.arange(N)+.5)/N: e=ext(row(a+(b-a)*t),4);z=np.zeros((h,w),np.uint8);cv2.fillPoly(z,[(np.concatenate([[[e[0][0],-99]],e,[[e[-1][0],-99]]])*16).round().astype(np.int32)],255,cv2.LINE_AA,4);m+=z/255./N
        return m*m*(3-2*m)
    b1,sh=K.index('b1d'),K.index('sh');E=END.get(o,(.15,.7));z=i.copy();z[...,3]*=above(b1+E[0],b1+E[1])*(1-above(sh+TOP[0],sh+TOP[1]));n='suit_ua_'+o;ys=np.nonzero(z[...,3].max(1)>1)[0]
    save=lambda n,z: (cv2.imwrite(AS+n+'.webp',z.clip(0,255).round().astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,101]),J['img'].update({n:n+'.webp'}),J['at'].update({n:J['at'][src]}))
    save(n,z);print(o,'上臂取自',src,w,h,'第',ys.min(),'～',ys.max(),'列','%d KB'%(os.path.getsize(AS+n+'.webp')/1024))
    # 停住時的顏色要跟打開（ue）、舉手（us）那張一樣深：筆觸不動，只把毛圈、毛圈以上的布、以下的布各自換成那張的平均色，suit20.js 隨手抬起慢慢換過去。差不多的（12 以內）就不出圖
    fine=lambda P:cv2.resize(sub(P).astype(np.float32),None,fx=6,fy=6,interpolation=cv2.INTER_LINEAR)
    def rect(n,uv): q=cv2.imread(AS+n+'.webp',-1).astype(np.float32);hh,ww=q.shape[:2];al=q[...,3:]/255;P=fine(np.array(Q[uv]).reshape(R,C,2)*[ww,hh]);return cv2.remap(np.dstack([q[...,:3]*al,al]),P[...,0],P[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT),P
    A,PA=rect(src,'uvA');nr,nc=A.shape[:2];at=lambda r:int(r*4*nr/((R-1)*4+1));bp=K.index('b1p')
    for X,uv,m in(('be','uvE','ue'),('bs','uvU','us')):
        J['img'].pop(f'suit_{m}_{o}',None);J['at'].pop(f'suit_{m}_{o}',None)
        if os.path.exists(AS+f'suit_{m}_{o}.webp'): os.remove(AS+f'suit_{m}_{o}.webp')
        if 'suit_'+X+'_'+o not in J['img']: continue
        B,_=rect('suit_'+X+'_'+o,uv);D={}
        for k,r in(('ring',(bp+.2,b1-.2)),('up',(sh+.6,bp-.35)),('dn',(b1+.2,b1+.95))):
            g_=lambda q:cv2.GaussianBlur(q[at(r[0]):at(r[1])+1].sum(0)[None],(0,0),nc*.05)[0];a,b=g_(A),g_(B);n_=at(r[1])-at(r[0])+1;ok=(a[:,3]/n_>.8)&(b[:,3]/n_>.8);d=b[:,:3]/np.maximum(b[:,3:],1e-3)-a[:,:3]/np.maximum(a[:,3:],1e-3);x=np.arange(nc);D[k]=np.stack([np.interp(x,x[ok],d[ok,c]) for c in range(3)],-1) if ok.sum()>8 else np.zeros((nc,3))
        big=max(np.abs(v[int(nc*.12):int(nc*.9)]).max() for v in D.values());print(o,m,'顏色最多差 %.0f'%big,'出圖' if big>12 else '不用')
        if big<=12: continue
        col=lambda r:(lambda q:q[:,:3].sum(0)/q[:,3].sum())(A[at(r[0]):at(r[1])+1].reshape(-1,4));cr,cu=col((bp+.2,b1-.2)),col((sh+.6,bp-.35));ax=cr-cu      # 每一點是毛圈還是布：看顏色靠近哪一邊
        M=np.full((h,w,2),-1,np.float32);yy,xx=np.mgrid[0:nr,0:nc];ii=np.round(PA).astype(int);ok=(ii[...,0]>=0)&(ii[...,0]<w)&(ii[...,1]>=0)&(ii[...,1]<h);M[ii[ok][:,1],ii[ok][:,0]]=np.stack([yy[ok],xx[ok]],-1);H=(M[...,0]<0).astype(np.uint8);_,lab=cv2.distanceTransformWithLabels(H,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);ys_,xs_=np.nonzero(H==0);t_=np.zeros((lab.max()+1,2),np.float32);t_[lab[ys_,xs_]]=M[ys_,xs_];M=cv2.GaussianBlur(t_[lab],(0,0),1.2)      # 貼圖上每一點在網格的第幾列、第幾欄
        x=np.clip(M[...,1].round().astype(int),0,nc-1);t=np.clip(((z[...,:3]-cu)@ax)/(ax@ax),0,1);t=cv2.GaussianBlur(t.astype(np.float32),(0,0),.8)[...,None];y=M[...,0];s_=lambda v:(lambda q:q*q*(3-2*q))(np.clip(v,0,1));lo=s_((y-at(bp+.3))/(at(b1-.1)-at(bp+.3)))[...,None];q=z.copy();q[...,:3]+=D['ring'][x]*t+(D['up'][x]*(1-lo)+D['dn'][x]*lo)*(1-t);save(f'suit_{m}_{o}',q)
json.dump(J,open(AS+'assets.json','w'),ensure_ascii=False)
