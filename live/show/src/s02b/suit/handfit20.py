"""手圖 → 設定圖：找縮放、角度、位移，讓輪廓重合度最高"""
from suit20_art import *
from scipy.optimize import minimize
def skin(im): b,g,r=[im[...,i].astype(np.float32) for i in range(3)];return ((r>150)&(r>b+8)&(r-b<140)&(g>90))|((r>90)&(r>g+35)&(r>b+25))
def big(m): m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8));n,l,s,_=cv2.connectedComponentsWithStats(m);return (l==1+np.argmax(s[1:,4])) if n>1 else m>0
def fill(m): c,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);o=np.zeros(m.shape,np.uint8);cv2.drawContours(o,c,-1,1,-1);return o.astype(np.float32)
def fit(tgt,src,cut_y,x0):   # tgt：設定圖局部（1 倍）遮罩；src：手圖遮罩；x0＝[縮放, 角度, 中心x, 中心y]；cut_y(M)：只比袖口以外
    S=3;T=cv2.resize(tgt,None,fx=S,fy=S,interpolation=cv2.INTER_LINEAR)
    def M(v): s,a=v[0],np.radians(v[1]);c,n=s*np.cos(a),s*np.sin(a);cx,cy=src_c;return np.float64([[c,-n,v[2]-c*cx+n*cy],[n,c,v[3]-n*cx-c*cy]])
    ys,xs=np.nonzero(src>.5);src_c=(xs.mean(),ys.mean())
    def loss(v):
        m=M(v)*S;w=cv2.warpAffine(src,m,(T.shape[1],T.shape[0]),flags=cv2.INTER_AREA);k=cut_y;a,b=T[k*S:] if k>0 else T[:k*S],w[k*S:] if k>0 else w[:k*S];return 1-np.minimum(a,b).sum()/max(1,np.maximum(a,b).sum())
    r=min((minimize(loss,[x0[0]*q,x0[1]+d,x0[2],x0[3]],method='Nelder-Mead',options={'initial_simplex':None,'maxiter':260,'xatol':.002,'fatol':1e-5}) for q in(.96,1.04) for d in(-5,5)),key=lambda r:r.fun);return M(r.x),r.x,1-r.fun
if __name__=='__main__':
    D=rd(R+'joint/sheet_black_a.png');U=rd(R+'joint/sheetR_black_c.png');out={}
    # 揮手：設定圖右件的左手；只比 y<270（袖口以上）
    for nm,im,bx in(('upL',D,(770,115,930,300)),('upB',U,(770,115,930,300))):
        t=fill(big(skin(im[bx[1]:bx[3],bx[0]:bx[2]])));q,a=key('hole_slim_fore_black_c','b');s=fill(big((a>.5)&skin(q)&(np.arange(1536)[:,None]<612)))
        ys,xs=np.nonzero(t>.5);M,v,iou=fit(t,s,-(bx[3]-270),(.318,0,xs.mean(),ys.mean()));M[0,2]+=bx[0];M[1,2]+=bx[1];print(nm,'重合 %.3f 縮放 %.4f 角度 %.2f'%(iou,v[0],v[1]),'手腕(500,600)→',(M@[500,600,1]).round(1));out[nm]=M.tolist()
    for k in 'ab':
        bx=(90,770,170,925);t=fill(big(skin(D[bx[1]:bx[3],bx[0]:bx[2]])));q,a=key(f'hole_s20_hand_black_{k}','b');s=fill((a>.5).astype(np.uint8));ys,xs=np.nonzero(t>.5);ss=s.copy();ss[:480]=0
        M,v,iou=fit(t,s,800-bx[1],(.14,0,xs.mean(),ys.mean()-10));M[0,2]+=bx[0];M[1,2]+=bx[1];print('垂手',k,'重合 %.3f 縮放 %.4f 角度 %.2f'%(iou,v[0],v[1]));out['down_'+k]=M.tolist()
    json.dump(out,open('hand20.json','w'))
    f=lambda z:(np.clip(z/255.,0,1)**.8*255).astype(np.uint8);o=[]
    for im,bx,fn,M in((D,(770,115,930,300),'hole_slim_fore_black_c','upL'),(U,(770,115,930,300),'hole_slim_fore_black_c','upB'),(D,(80,740,220,925),'hole_s20_hand_black_a','down_a'),(D,(80,740,220,925),'hole_s20_hand_black_b','down_b')):
        k=4;q,a=key(fn,'b');m=np.float64(out[M]);m[0,2]-=bx[0];m[1,2]-=bx[1];w=cv2.warpAffine(np.dstack([q*a[...,None],a*255]),m*k,((bx[2]-bx[0])*k,(bx[3]-bx[1])*k),flags=cv2.INTER_AREA);d=cv2.resize(im[bx[1]:bx[3],bx[0]:bx[2]],None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC);e=w[...,:3]+np.float32([226,226,226])*(1-w[...,3:]/255);x=d*.5+e*.5;h=np.hstack([f(d),f(e),f(x)]);o.append(h[:740] if h.shape[0]>740 else np.vstack([h,np.zeros((740-h.shape[0],h.shape[1],3),np.uint8)]))
    W=max(v.shape[1] for v in o);o=[np.hstack([v,np.zeros((740,W-v.shape[1],3),np.uint8)]) for v in o];cv2.imwrite(W+'look/x.png',cv2.resize(np.vstack([np.hstack(o[:2]),np.hstack(o[2:])]),None,fx=.55,fy=.55,interpolation=cv2.INTER_AREA))
